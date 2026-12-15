"""Pruebas sobre bases desechables independientes, con entradas y resultados conocidos."""

import os
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo
from psycopg.types.json import Jsonb

from tfm_etl_raw_to_clean import ETLService, Settings


@pytest.fixture
def database() -> Iterator[tuple[str, str]]:
    """Crea una base por prueba únicamente en el servidor local expresamente indicado."""
    admin = os.environ.get("TFM_TEST_ADMIN_DSN")
    if not admin:
        pytest.skip("Definir TFM_TEST_ADMIN_DSN para PostgreSQL desechable")
    config = conninfo_to_dict(admin)
    if not config.get("host", "").startswith("/tmp/"):
        pytest.fail("Las pruebas exigen un socket local dentro de /tmp")
    name = "tfm_etl_test_" + uuid4().hex
    dsn = make_conninfo(admin, dbname=name)
    with psycopg.connect(admin, autocommit=True) as conn:
        conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    try:
        with psycopg.connect(dsn) as conn:
            conn.execute(Path(__file__).with_name("raw_schema.sql").read_text())
        ETLService(Settings(dsn)).initialize_calendar(name)
        yield dsn, name
    finally:
        with psycopg.connect(admin, autocommit=True) as conn:
            conn.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(name)))


def populate(dsn: str) -> None:
    """Prepara huecos de FRED, selección temporal y reglas WIKI con muestras suficientes."""
    with psycopg.connect(dsn) as conn:
        conn.execute(
            "INSERT INTO raw.instruments(instrument_id,ticker) VALUES(91,'^GSPC'),(92,'^SP500TR')"
        )
        conn.execute("""INSERT INTO raw.daily_prices(instrument_id,price_date,volume,downloaded_at)
            VALUES(91,'2026-10-21',100,now()),(92,'2026-10-21',0,now()),
                  (91,'2026-10-22',200,now()),(91,'1949-12-30',0,now())""")
        for download, series, values in [
            (31, "DGS10", ["2.01", ".", "2.04"]),
            (32, "DGS2", ["1.00", ".", "1.02"]),
            (33, "T10Y2Y", ["1.01", ".", "1.02"]),
        ]:
            conn.execute("INSERT INTO raw.fred_series(series_id) VALUES(%s)", (series,))
            conn.execute(
                "INSERT INTO raw.fred_downloads(download_id,series_id) VALUES(%s,%s)",
                (download, series),
            )
            for ordinal, (day, value) in enumerate(
                zip(["2026-10-19", "2026-10-20", "2026-10-21"], values)
            ):
                conn.execute(
                    "INSERT INTO raw.fred_observations VALUES(%s,%s,%s,%s,%s,%s,%s)",
                    (download, ordinal, day, value, day, day, Jsonb({"value": value})),
                )
        conn.execute("INSERT INTO raw.wiki_downloads(download_id) VALUES('fixture')")
        conn.execute("INSERT INTO raw.wiki_pages(download_id,page_number) VALUES('fixture',1)")
        days = conn.execute(
            "SELECT calendar_date FROM control.market_calendar WHERE status='OPEN' "
            "AND calendar_date BETWEEN '2017-10-23' AND '2017-11-17' "
            "AND calendar_date<>'2017-11-08' ORDER BY 1"
        ).fetchall()
        for ordinal, (day,) in enumerate(days):
            original = {
                "ticker": "A",
                "date": str(day),
                "open": 10,
                "high": 12,
                "low": 8,
                "close": 10,
                "adj_open": 5,
                "adj_high": 6,
                "adj_low": 4,
                "adj_close": 5,
                "volume": 100,
                "adj_volume": 50,
                "ex-dividend": 0,
                "split_ratio": 1,
            }
            if ordinal == 7:
                original.update(volume=0, adj_volume=0)
            if ordinal == 8:
                original.update(open=None, adj_open=None)
            if ordinal == 9:
                original.update(open=15, adj_open=7.5)
            if ordinal == 10:
                original.update(
                    open=None, high=None, low=None, adj_open=None, adj_high=None, adj_low=None
                )
            conn.execute(
                "INSERT INTO raw.wiki_prices VALUES('fixture',1,%s,'A',%s,%s)",
                (ordinal, day, Jsonb(original)),
            )


def test_reconstruction_and_audit(database: tuple[str, str]) -> None:
    """Comprueba redondeo, diferencial, selección, precios sintéticos y conservación RAW."""
    dsn, name = database
    populate(dsn)
    with psycopg.connect(dsn) as conn:
        before = conn.execute(
            "SELECT md5(string_agg(original::text,'' ORDER BY ordinal)) FROM raw.wiki_prices"
        ).fetchone()
    result = ETLService(Settings(dsn)).run(name, commit=True)
    assert result["committed"] is True
    with psycopg.connect(dsn) as conn:
        assert conn.execute(
            "SELECT count(*),min(volume),max(volume) FROM clean.etl_daily_prices"
        ).fetchone() == (2, 100, 100)
        values = conn.execute(
            "SELECT download_id,value_original,original->>'value' FROM clean.etl_fred_observations WHERE observation_date='2026-10-20' ORDER BY 1"
        ).fetchall()
        assert values == [(31, "2.03", "."), (32, "1.01", "."), (33, "1.02", ".")]
        row = conn.execute(
            "SELECT ordinal,original FROM clean.etl_wiki_prices WHERE price_date='2017-11-08'"
        ).fetchone()
        assert row and row[0] < 0 and row[1]["volume"] == 100 and row[1]["adj_volume"] == 50
        assert (
            conn.execute(
                "SELECT count(*) FROM clean.control_etl_audit WHERE action='UPDATE'"
            ).fetchone()[0]
            >= 8
        )
        assert (
            conn.execute(
                "SELECT md5(string_agg(original::text,'' ORDER BY ordinal)) FROM raw.wiki_prices"
            ).fetchone()
            == before
        )


def test_simulation_rolls_back(database: tuple[str, str]) -> None:
    """Una simulación válida revierte incluso el esquema creado durante el ensayo."""
    dsn, name = database
    populate(dsn)
    ETLService(Settings(dsn)).run(name)
    with psycopg.connect(dsn) as conn:
        assert conn.execute("SELECT to_regnamespace('clean')").fetchone() == (None,)


def test_occupied_clean_is_preserved(database: tuple[str, str]) -> None:
    """No se eliminan ni alteran tablas existentes ajenas o propias de la aplicación."""
    dsn, name = database
    with psycopg.connect(dsn) as conn:
        conn.execute(
            "CREATE SCHEMA clean;CREATE TABLE clean.sentinel(v integer);INSERT INTO clean.sentinel VALUES(123)"
        )
    with pytest.raises(ValueError, match="contiene datos"):
        ETLService(Settings(dsn)).run(name, commit=True)
    with psycopg.connect(dsn) as conn:
        assert conn.execute("SELECT * FROM clean.sentinel").fetchall() == [(123,)]


def test_failed_rule_is_atomic(database: tuple[str, str]) -> None:
    """Un hueco sin vecinos provoca reversión de la carga completa."""
    dsn, name = database
    populate(dsn)
    with psycopg.connect(dsn) as conn:
        conn.execute("UPDATE raw.fred_observations SET value_original='.' WHERE download_id=31")
    with pytest.raises(ValueError, match="huecos FRED"):
        ETLService(Settings(dsn)).run(name, commit=True)
    with psycopg.connect(dsn) as conn:
        assert conn.execute("SELECT to_regnamespace('clean')").fetchone() == (None,)


def test_wrong_destination(database: tuple[str, str]) -> None:
    """La identidad de destino debe coincidir antes de ejecutar DDL."""
    dsn, _ = database
    with pytest.raises(ValueError, match="destino"):
        ETLService(Settings(dsn)).run("otra_base", commit=True)


def test_calendar_is_not_overwritten(database: tuple[str, str]) -> None:
    """El calendario se instala una vez y nunca se reemplaza silenciosamente."""
    dsn, name = database
    with pytest.raises(ValueError, match="ya contiene"):
        ETLService(Settings(dsn)).initialize_calendar(name)


def test_settings_hide_secret() -> None:
    """La representación del objeto no revela datos de conexión."""
    assert "secret" not in repr(Settings("password=secret"))


def test_calendar_mismatch_rolls_back(database: tuple[str, str]) -> None:
    """Una variación del calendario exige revisión y no produce un CLEAN parcial."""
    dsn, name = database
    populate(dsn)
    with psycopg.connect(dsn) as conn:
        conn.execute(
            "UPDATE control.market_calendar SET status='CLOSED' WHERE calendar_date='2026-10-21'"
        )
    with pytest.raises(ValueError, match="calendario difiere"):
        ETLService(Settings(dsn)).run(name, commit=True)
    with psycopg.connect(dsn) as conn:
        assert conn.execute("SELECT to_regnamespace('clean')").fetchone() == (None,)


def test_yahoo_window_and_holiday(database: tuple[str, str]) -> None:
    """Comprueba la media 5+5, una exclusión de VIX y la conservación de MODEL."""
    dsn, name = database
    populate(dsn)
    with psycopg.connect(dsn) as conn:
        conn.execute(
            "CREATE SCHEMA model;CREATE TABLE model.sentinel(v text);INSERT INTO model.sentinel VALUES('conservar')"
        )
        conn.execute(
            "INSERT INTO raw.instruments(instrument_id,ticker) VALUES(93,'XLI'),(94,'^VIX')"
        )
        conn.execute("""INSERT INTO raw.daily_prices(instrument_id,price_date,volume,downloaded_at)
            SELECT 93,DATE '1999-01-26'+n,CASE WHEN n=0 THEN 0 ELSE 100+n END,now()
            FROM generate_series(-5,5) n""")
        conn.execute(
            "INSERT INTO raw.daily_prices(instrument_id,price_date,volume,downloaded_at) VALUES(94,'2026-01-19',0,now())"
        )
    ETLService(Settings(dsn)).run(name, commit=True)
    with psycopg.connect(dsn) as conn:
        assert conn.execute(
            "SELECT volume FROM clean.etl_daily_prices WHERE instrument_id=93 AND price_date='1999-01-26'"
        ).fetchone() == (100,)
        assert conn.execute(
            "SELECT count(*) FROM clean.etl_daily_prices WHERE instrument_id=94"
        ).fetchone() == (0,)
        assert conn.execute("SELECT * FROM model.sentinel").fetchall() == [("conservar",)]


def test_wiki_edge_compensation(database: tuple[str, str]) -> None:
    """El primer volumen usa diez muestras posteriores y redondea únicamente la imputación."""
    dsn, name = database
    populate(dsn)
    with psycopg.connect(dsn) as conn:
        conn.execute("""UPDATE raw.wiki_prices SET original=original ||
            jsonb_build_object('volume',CASE WHEN ordinal=0 THEN 0 ELSE 100+ordinal END,
                               'adj_volume',CASE WHEN ordinal=0 THEN 0 ELSE (100+ordinal)::numeric/2 END)""")
    ETLService(Settings(dsn)).run(name, commit=True)
    with psycopg.connect(dsn) as conn:
        assert (
            conn.execute(
                "SELECT (original->>'volume')::numeric FROM clean.etl_wiki_prices WHERE ordinal=0"
            ).fetchone()[0]
            == 106
        )


def test_inspection_is_read_only(database: tuple[str, str]) -> None:
    """La operación por defecto solicita una transacción de solo lectura al servidor."""
    dsn, _ = database
    assert ETLService(Settings(dsn)).inspect()["readonly"] == "on"


def test_proposals_reuse_database_objects(database: tuple[str, str]) -> None:
    """Miles de símbolos reutilizan un único objeto temporal y no acumulan bloqueos."""
    from psycopg.rows import dict_row

    from tfm_etl_raw_to_clean.repository import Repository

    dsn, _ = database
    with psycopg.connect(dsn, row_factory=dict_row) as conn:
        repo = Repository(conn)
        query = """SELECT 1 instrument_id,DATE '2017-01-03' price_date,
                   '{}'::jsonb old_row,1::bigint new_value,'{}'::jsonb details WHERE false"""
        for _ in range(3000):
            assert repo.apply("TEST", "sin_cambios", "etl_daily_prices", query, "volume") == 0
        assert (
            repo.rows(
                "SELECT count(*) n FROM pg_class WHERE relnamespace=pg_my_temp_schema() "
                "AND relname LIKE 'proposed_%'"
            )[0]["n"]
            == 1
        )


def test_original_fractional_volumes_are_preserved(database: tuple[str, str]) -> None:
    """Los decimales de origen no reciben el redondeo reservado a las imputaciones."""
    dsn, name = database
    populate(dsn)
    with psycopg.connect(dsn) as conn:
        conn.execute("""UPDATE raw.wiki_prices SET original=original ||
            '{"volume":123.75,"adj_volume":61.875}'::jsonb WHERE ordinal=0""")
    ETLService(Settings(dsn)).run(name, commit=True)
    with psycopg.connect(dsn) as conn:
        assert conn.execute(
            "SELECT original->>'volume',original->>'adj_volume' FROM clean.etl_wiki_prices WHERE ordinal=0"
        ).fetchone() == ("123.75", "61.875")


def test_calendar_ends_at_experiment_cutoff(database: tuple[str, str]) -> None:
    """La inicialización conserva el día límite y no recrea las 71 fechas eliminadas."""
    from datetime import date

    dsn, _ = database
    with psycopg.connect(dsn) as conn:
        assert conn.execute(
            "SELECT count(*),max(calendar_date) FROM control.market_calendar"
        ).fetchone() == (36454, date(2026, 10, 21))
        assert conn.execute(
            "SELECT status FROM control.market_calendar WHERE calendar_date='2026-10-21'"
        ).fetchone() == ("OPEN",)


def test_missing_accepted_session_is_rejected(database: tuple[str, str]) -> None:
    """La cobertura sigue siendo obligatoria dentro del intervalo aceptado."""
    from psycopg.rows import dict_row

    from tfm_etl_raw_to_clean.repository import Repository

    dsn, _ = database
    populate(dsn)
    with psycopg.connect(dsn, row_factory=dict_row) as conn:
        conn.execute("DELETE FROM control.market_calendar WHERE calendar_date='2026-10-21'")
        with pytest.raises(ValueError, match="sin calendario"):
            ETLService(Settings(dsn)).preflight(Repository(conn))


def test_future_fred_and_wiki_do_not_require_calendar(database: tuple[str, str]) -> None:
    """Los límites de cada fuente se aplican antes de exigir cobertura del calendario."""
    dsn, name = database
    populate(dsn)
    with psycopg.connect(dsn) as conn:
        conn.execute("""INSERT INTO raw.fred_observations VALUES
            (31,99,'2026-10-22','.','2026-10-22','2026-10-22','{"value":"."}')""")
        conn.execute("""INSERT INTO raw.wiki_prices VALUES
            ('fixture',1,99,'A','2027-01-04','{"ticker":"A","date":"2027-01-04"}')""")
    result = ETLService(Settings(dsn)).run(name, commit=True)
    assert result["sources"]["FRED"]["excluded"] == 1
    assert result["sources"]["WIKI"]["excluded"] == 1
    with psycopg.connect(dsn) as conn:
        assert conn.execute(
            "SELECT count(*) FROM clean.etl_fred_observations WHERE observation_date>'2026-10-21'"
        ).fetchone() == (0,)
        assert conn.execute(
            "SELECT count(*) FROM clean.etl_wiki_prices WHERE price_date>'2018-12-31'"
        ).fetchone() == (0,)
        assert conn.execute("SELECT count(*) FROM raw.wiki_prices WHERE ordinal=99").fetchone() == (
            1,
        )
