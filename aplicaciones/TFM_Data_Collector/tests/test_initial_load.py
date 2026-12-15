"""Contrato vigente con PostgreSQL real desechable y proveedores sin red externa."""

import copy
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from tfm_data_collector import __main__ as cli
from tfm_data_collector.application.initial_load_service import InitialLoadService
from tfm_data_collector.infrastructure.fred_provider import FredProvider
from tfm_data_collector.infrastructure.initial_load_repository import (
    InitialLoadRepository,
)
from tfm_data_collector.infrastructure.yfinance_instrument_provider import (
    YFinanceInstrumentProvider,
)
from tfm_data_collector.load_policy import MAX_OBSERVATION_DATE

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 12, tzinfo=UTC)


@pytest.fixture
def engine():
    """Instala raw desde cero solo en el DSN explícito del ejecutor desechable."""
    dsn = os.environ.get("INITIAL_LOAD_TEST_DSN")
    if not dsn:
        pytest.skip("Requiere PostgreSQL desechable explícito")
    result = create_engine(dsn)
    owned = False
    try:
        with result.connect().execution_options(isolation_level="AUTOCOMMIT") as c:
            c.exec_driver_sql((ROOT / "sql/001_initial_raw.sql").read_text())
        owned = True
        yield result
    finally:
        if owned:
            with result.begin() as c:
                c.execute(text("DROP SCHEMA raw CASCADE"))
        result.dispose()


def frame(dates=("2026-10-20", "2026-10-21", "2026-10-22")):
    """Precios de frontera con valores exactos y nulos."""
    return pd.DataFrame(
        {
            "Close": [1.0000000000000002] * len(dates),
            "Adj Close": [float("nan")] * len(dates),
            "Volume": [0] * len(dates),
        },
        index=pd.DatetimeIndex(dates, tz="America/New_York"),
    )


def yahoo(monkeypatch, data=None, symbol="SPY"):
    """Proveedor real con el transporte de yfinance sustituido por datos locales."""
    calls = []
    data = frame() if data is None else data

    def history(**kwargs):
        calls.append(kwargs)
        return data.copy()

    monkeypatch.setattr(
        "tfm_data_collector.infrastructure.yfinance_instrument_provider.yf.Ticker",
        lambda s: SimpleNamespace(
            history=history, get_info=lambda: {"symbol": s, "longName": "Prueba"}
        ),
    )
    return YFinanceInstrumentProvider(symbol), calls


def fred(monkeypatch, dates=("2026-10-20", "2026-10-21")):
    """FRED real con dos páginas simuladas y valores originales sin convertir."""
    provider, calls = FredProvider("clave-de-prueba"), []

    def request(endpoint, params):
        calls.append((endpoint, params.copy()))
        if endpoint == "series":
            return {
                "seriess": [
                    {"id": params["series_id"], "observation_start": "1950-01-01"}
                ]
            }
        offset = params["offset"]
        rows = [
            {
                "date": stamp,
                "value": "." if i == 0 else "1.0000000000000002",
                "realtime_start": "2026-12-12",
                "realtime_end": "9999-12-31",
            }
            for i, stamp in enumerate(dates)
        ]
        return {
            "count": len(rows),
            "offset": offset,
            "observations": rows[offset : offset + 1],
        }

    monkeypatch.setattr(provider, "_request", request)
    return provider, calls


def wiki_page(rows, cursor=None):
    """Respuesta WIKI con campos originales y cursor explícito."""
    return {
        "datatable": {
            "columns": [{"name": "ticker"}, {"name": "date"}, {"name": "close"}],
            "data": rows,
        },
        "meta": {"next_cursor_id": cursor},
    }


def wiki(pages=None):
    """Dos páginas de universo completo, sin selección por ticker."""
    pages = (
        pages
        if pages is not None
        else [
            wiki_page([["AAA", "2017-01-03", None]], "siguiente"),
            wiki_page([["BBB", "2018-03-27", 1.0000000000000002]]),
        ]
    )
    calls = []

    def fetch(cursor):
        calls.append(cursor)
        result = pages[len(calls) - 1]
        if isinstance(result, Exception):
            raise result
        return copy.deepcopy(result)

    return SimpleNamespace(fetch_page=fetch), calls


def counts(engine):
    """Cuenta las ocho tablas de la base aislada."""
    with engine.connect() as c:
        return {
            name: c.execute(text(f"SELECT count(*) FROM raw.{name}")).scalar_one()
            for tables in InitialLoadRepository.TABLES.values()
            for name in tables
        }


def snapshot(engine):
    """Compara todo el contenido antes/después, sin depender de identificadores."""
    with engine.connect() as c:
        return {
            name: c.execute(
                text(f"SELECT to_jsonb(t)::text FROM raw.{name} t ORDER BY 1")
            )
            .scalars()
            .all()
            for tables in InitialLoadRepository.TABLES.values()
            for name in tables
        }


def test_yahoo_initial_cutoff_local_date_and_values(engine, monkeypatch):
    provider, calls = yahoo(
        monkeypatch, frame(("2026-10-20", "2026-10-21 23:30", "2026-10-22"))
    )
    assert all(n == 0 for n in counts(engine).values())
    assert InitialLoadService(InitialLoadRepository(engine)).yahoo(provider) == 2
    assert calls[0]["end"] == "2026-10-22"
    assert calls[0]["period"] == "max"
    with engine.connect() as c:
        rows = c.execute(
            text(
                "SELECT price_date, close, adjusted_close, volume FROM raw.daily_prices ORDER BY price_date"
            )
        ).all()
    assert rows == [
        (date(2026, 10, 20), 1.0000000000000002, None, 0),
        (date(2026, 10, 21), 1.0000000000000002, None, 0),
    ]


def test_fred_initial_all_pages_cutoff_and_original_text(engine, monkeypatch):
    provider, calls = fred(monkeypatch)
    assert (
        InitialLoadService(InitialLoadRepository(engine)).fred(provider, "DGS10") == 2
    )
    requests = [
        params for endpoint, params in calls if endpoint == "series/observations"
    ]
    assert [p["offset"] for p in requests] == [0, 1]
    assert all(
        p["observation_start"] == "1950-01-01" and p["observation_end"] == "2026-10-21"
        for p in requests
    )
    with engine.connect() as c:
        rows = c.execute(
            text(
                "SELECT observation_date,value_original,original->>'value' FROM raw.fred_observations ORDER BY ordinal"
            )
        ).all()
    assert rows == [
        (date(2026, 10, 20), ".", "."),
        (date(2026, 10, 21), "1.0000000000000002", "1.0000000000000002"),
    ]


def test_wiki_initial_complete_universe(engine):
    provider, calls = wiki()
    assert InitialLoadService(InitialLoadRepository(engine)).wiki(provider) == 2
    assert calls == [None, "siguiente"]
    with engine.connect() as c:
        assert c.execute(
            text("SELECT complete,row_count FROM raw.wiki_downloads")
        ).one() == (True, 2)
        assert c.execute(
            text(
                "SELECT ticker,price_date,original->'close' FROM raw.wiki_prices ORDER BY ticker"
            )
        ).all() == [
            ("AAA", date(2017, 1, 3), None),
            ("BBB", date(2018, 3, 27), 1.0000000000000002),
        ]


@pytest.mark.parametrize("source", ["yahoo", "fred", "wiki"])
def test_repeat_rejected_before_fetch_preserves_all_data(engine, monkeypatch, source):
    service = InitialLoadService(InitialLoadRepository(engine))
    if source == "yahoo":
        provider, calls = yahoo(monkeypatch)
        run = lambda: service.yahoo(provider)
    elif source == "fred":
        provider, calls = fred(monkeypatch)
        run = lambda: service.fred(provider, "DGS10")
    else:
        provider, calls = wiki()
        run = lambda: service.wiki(provider)
    run()
    before, request_count = snapshot(engine), len(calls)
    with pytest.raises(ValueError, match="ya contiene datos"):
        run()
    assert len(calls) == request_count
    assert snapshot(engine) == before


@pytest.mark.parametrize("source", ["yahoo", "fred", "wiki"])
def test_future_or_empty_input_leaves_all_tables_empty(engine, monkeypatch, source):
    service = InitialLoadService(InitialLoadRepository(engine))
    with pytest.raises(ValueError):
        if source == "yahoo":
            provider, _ = yahoo(monkeypatch, frame(("2026-10-22",)))
            service.yahoo(provider)
        elif source == "fred":
            provider, _ = fred(monkeypatch, ("2026-10-21", "2026-10-22"))
            service.fred(provider, "DGS10")
        else:
            provider, _ = wiki([wiki_page([["AAA", "2019-01-01", 1]])])
            service.wiki(provider)
    assert all(n == 0 for n in counts(engine).values())


def test_repository_rejects_yahoo_future_even_without_provider(engine):
    with pytest.raises(ValueError, match="posterior"):
        InitialLoadRepository(engine).load_yahoo("SPY", frame(), {"symbol": "SPY"}, NOW)
    assert all(n == 0 for n in counts(engine).values())


def test_repository_rejects_fred_future_even_without_provider(engine, monkeypatch):
    provider, _ = fred(monkeypatch, ("2026-10-22",))
    payload = provider.fetch("DGS10", date(1950, 1, 1), date(2026, 10, 22))
    payload["downloaded_at"] = NOW.isoformat()
    with pytest.raises(ValueError, match="posterior"):
        InitialLoadRepository(engine).load_fred(payload)
    assert all(n == 0 for n in counts(engine).values())


def test_wiki_failed_second_page_never_inserts(engine):
    provider, _ = wiki(
        [wiki_page([["AAA", "2018-01-01", 1]], "next"), RuntimeError("fallo simulado")]
    )
    with pytest.raises(RuntimeError):
        InitialLoadService(InitialLoadRepository(engine)).wiki(provider)
    assert all(n == 0 for n in counts(engine).values())


@pytest.mark.parametrize(
    "bad",
    [
        [wiki_page([], None)],
        [
            wiki_page([["AAA", "2018-01-01", 1]], "next"),
            wiki_page([["BBB", "2018-02-01", 1]], "next"),
        ],
        [wiki_page([["AAA", "fecha-invalida", 1]])],
    ],
)
def test_wiki_invalid_response_is_atomic(engine, bad):
    provider, _ = wiki(bad)
    with pytest.raises(ValueError):
        InitialLoadService(InitialLoadRepository(engine)).wiki(provider)
    assert all(n == 0 for n in counts(engine).values())


@pytest.mark.parametrize(
    "source,table",
    [("yahoo", "daily_prices"), ("fred", "fred_observations"), ("wiki", "wiki_prices")],
)
@pytest.mark.parametrize("deferred", [False, True])
def test_insert_and_commit_failures_roll_back_whole_unit(
    engine, monkeypatch, source, table, deferred
):
    with engine.begin() as c:
        c.execute(
            text(
                "CREATE FUNCTION raw.reject_row() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'fallo simulado'; END $$"
            )
        )
        trigger = (
            f"CREATE CONSTRAINT TRIGGER fail AFTER INSERT ON raw.{table} DEFERRABLE INITIALLY DEFERRED"
            if deferred
            else f"CREATE TRIGGER fail BEFORE INSERT ON raw.{table}"
        )
        c.execute(text(trigger + " FOR EACH ROW EXECUTE FUNCTION raw.reject_row()"))
    service = InitialLoadService(InitialLoadRepository(engine))
    with pytest.raises(SQLAlchemyError, match="fallo simulado"):
        if source == "yahoo":
            provider, _ = yahoo(monkeypatch)
            service.yahoo(provider)
        elif source == "fred":
            provider, _ = fred(monkeypatch)
            service.fred(provider, "DGS10")
        else:
            provider, _ = wiki()
            service.wiki(provider)
    assert all(n == 0 for n in counts(engine).values())


def test_wiki_sql_failure_on_second_page_rolls_back_first(engine):
    with engine.begin() as c:
        c.execute(
            text(
                "CREATE FUNCTION raw.reject_second() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN IF NEW.page_number = 1 THEN RAISE EXCEPTION 'pagina dos'; END IF; RETURN NEW; END $$"
            )
        )
        c.execute(
            text(
                "CREATE TRIGGER fail BEFORE INSERT ON raw.wiki_prices FOR EACH ROW EXECUTE FUNCTION raw.reject_second()"
            )
        )
    with pytest.raises(SQLAlchemyError, match="pagina dos"):
        InitialLoadService(InitialLoadRepository(engine)).wiki(wiki()[0])
    assert all(n == 0 for n in counts(engine).values())


def test_concurrent_initial_load_does_not_duplicate(engine, monkeypatch):
    provider, _ = fred(monkeypatch)
    payload = provider.fetch_initial("DGS10", MAX_OBSERVATION_DATE)
    payload["downloaded_at"] = NOW.isoformat()

    def attempt(_):
        try:
            return InitialLoadRepository(engine).load_fred(payload)
        except ValueError:
            return "rechazado"

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(attempt, range(2)))
    assert sorted(str(x) for x in results) == ["2", "rechazado"]
    assert counts(engine)["fred_observations"] == 2


def test_installer_refuses_existing_raw_without_changes(engine):
    before = snapshot(engine)
    with pytest.raises(SQLAlchemyError):
        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as c:
            c.exec_driver_sql((ROOT / "sql/001_initial_raw.sql").read_text())
    assert snapshot(engine) == before


def test_optional_old_migrations_not_required_but_compatible(engine, monkeypatch):
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as c:
        for name in [
            "002_yahoo_complete_history.sql",
            "003_yahoo_count_date.sql",
            "004_fred_current_download.sql",
        ]:
            c.exec_driver_sql((ROOT / "migrations" / name).read_text())
    service = InitialLoadService(InitialLoadRepository(engine))
    assert service.yahoo(yahoo(monkeypatch)[0]) == 2
    assert service.fred(fred(monkeypatch)[0], "DGS10") == 2


def test_cli_all_sources_real_services_and_empty_raw(engine, monkeypatch, capsys):
    yp, _ = yahoo(monkeypatch)
    fp, _ = fred(monkeypatch)
    wp, _ = wiki()
    monkeypatch.setattr(
        cli,
        "dotenv_values",
        lambda *a, **k: {"FRED_API_KEY": "test", "NASDAQ_DATA_LINK_API_KEY": "test"},
    )
    monkeypatch.setattr(
        cli, "Database", lambda _: SimpleNamespace(engine=engine, close=lambda: None)
    )
    monkeypatch.setattr(cli, "YFinanceInstrumentProvider", lambda symbol: yp)
    monkeypatch.setattr(cli, "FredProvider", lambda _: fp)
    monkeypatch.setattr(cli, "WikiProvider", lambda _: wp)
    monkeypatch.setattr(
        cli,
        "load_catalog",
        lambda: {
            "sources": {
                "yahoo": {
                    "enabled": True,
                    "instruments": [{"symbol": "SPY", "enabled": True}],
                },
                "fred": {
                    "enabled": True,
                    "series": [{"symbol": "DGS10", "enabled": True}],
                },
                "wiki": {"enabled": True, "dataset": "WIKI/PRICES"},
            }
        },
    )
    monkeypatch.setattr("sys.argv", ["program", "download"])
    cli.DownloadCommand().run()
    assert capsys.readouterr().out.count("2 filas") == 3
    assert counts(engine) == {
        "instruments": 1,
        "daily_prices": 2,
        "fred_series": 1,
        "fred_downloads": 1,
        "fred_observations": 2,
        "wiki_downloads": 1,
        "wiki_pages": 2,
        "wiki_prices": 2,
    }
    before = snapshot(engine)
    with pytest.raises(SystemExit) as exc:
        cli.DownloadCommand().run()
    assert exc.value.code == 1
    assert snapshot(engine) == before


def test_cli_complete_catalog_leaves_other_schemas_untouched(engine, monkeypatch):
    """Carga 22 Yahoo, cinco FRED y WIKI sin tocar clean/control/model."""
    yahoo(monkeypatch)
    fp, _ = fred(monkeypatch)
    wp, _ = wiki()
    monkeypatch.setattr(
        cli,
        "dotenv_values",
        lambda *a, **k: {"FRED_API_KEY": "test", "NASDAQ_DATA_LINK_API_KEY": "test"},
    )
    monkeypatch.setattr(
        cli, "Database", lambda _: SimpleNamespace(engine=engine, close=lambda: None)
    )
    monkeypatch.setattr(cli, "FredProvider", lambda _: fp)
    monkeypatch.setattr(cli, "WikiProvider", lambda _: wp)
    owned = []
    try:
        for schema in ["clean", "control", "model"]:
            with engine.begin() as c:
                c.execute(text(f"CREATE SCHEMA {schema}"))
                c.execute(text(f"CREATE TABLE {schema}.audit_sentinel (value text)"))
                c.execute(
                    text(f"INSERT INTO {schema}.audit_sentinel VALUES ('intacto')")
                )
            owned.append(schema)
        monkeypatch.setattr("sys.argv", ["program", "download"])
        cli.DownloadCommand().run()
        assert counts(engine) == {
            "instruments": 22,
            "daily_prices": 44,
            "fred_series": 5,
            "fred_downloads": 5,
            "fred_observations": 10,
            "wiki_downloads": 1,
            "wiki_pages": 2,
            "wiki_prices": 2,
        }
        with engine.connect() as c:
            for schema in owned:
                assert c.execute(
                    text(f"SELECT value FROM {schema}.audit_sentinel")
                ).scalars().all() == ["intacto"]
    finally:
        with engine.begin() as c:
            for schema in owned:
                c.execute(text(f"DROP SCHEMA {schema} CASCADE"))


def test_initial_new_symbol_preserves_previous_instrument(engine, monkeypatch):
    """Una carga distinta no modifica valores ni metadatos de instrumentos previos."""
    service = InitialLoadService(InitialLoadRepository(engine))
    provider, _ = yahoo(monkeypatch, symbol="SPY")
    service.yahoo(provider)
    with engine.connect() as c:
        before = (
            c.execute(
                text(
                    "SELECT to_jsonb(p)::text FROM raw.daily_prices p WHERE instrument_id=1 ORDER BY price_date"
                )
            )
            .scalars()
            .all()
        )
    provider, _ = yahoo(monkeypatch, symbol="QQQ")
    service.yahoo(provider)
    with engine.connect() as c:
        assert (
            c.execute(
                text(
                    "SELECT to_jsonb(p)::text FROM raw.daily_prices p WHERE instrument_id=1 ORDER BY price_date"
                )
            )
            .scalars()
            .all()
            == before
        )
    assert counts(engine)["instruments"] == 2


@pytest.mark.parametrize(
    "source,table,field",
    [
        ("yahoo", "daily_prices", "price_date"),
        ("fred", "fred_observations", "observation_date"),
        ("wiki", "wiki_prices", "price_date"),
    ],
)
def test_persisted_date_corruption_is_detected_before_commit(
    engine, monkeypatch, source, table, field
):
    """La comprobación SQL final detecta un trigger que introduce fechas prohibidas."""
    with engine.begin() as c:
        c.execute(
            text(
                f"CREATE FUNCTION raw.bad_date() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN NEW.{field} := NEW.{field} + INTERVAL '30 years'; RETURN NEW; END $$"
            )
        )
        c.execute(
            text(
                f"CREATE TRIGGER bad_date BEFORE INSERT ON raw.{table} FOR EACH ROW EXECUTE FUNCTION raw.bad_date()"
            )
        )
    service = InitialLoadService(InitialLoadRepository(engine))
    with pytest.raises(ValueError, match="posterior"):
        if source == "yahoo":
            service.yahoo(yahoo(monkeypatch)[0])
        elif source == "fred":
            service.fred(fred(monkeypatch)[0], "DGS10")
        else:
            service.wiki(wiki()[0])
    assert all(n == 0 for n in counts(engine).values())


def test_empty_fred_response_never_inserts(engine, monkeypatch):
    with pytest.raises(ValueError, match="vacía"):
        InitialLoadService(InitialLoadRepository(engine)).fred(
            fred(monkeypatch, ())[0], "DGS10"
        )
    assert all(n == 0 for n in counts(engine).values())
