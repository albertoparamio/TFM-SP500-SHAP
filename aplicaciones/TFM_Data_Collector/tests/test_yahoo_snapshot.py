"""Paso 4: igualdad íntegra, respaldos y bloqueo real en PostgreSQL desechable."""

import os
from datetime import UTC, date, datetime
from decimal import Decimal
from zipfile import BadZipFile

import pandas as pd
import pytest
from sqlalchemy import create_engine, text

from tfm_data_collector.infrastructure.yahoo_snapshot import (
    YahooHistoricalArchive,
    YahooSnapshotRepository,
    compare_and_backup,
    pack,
)
from tfm_data_collector.infrastructure.yahoo_temporary_archive import (
    YahooTemporaryArchive,
    _json,
)


def frame():
    """Datos con precisión, nulos, columna extra y un festivo sin filtrar."""
    return pd.DataFrame(
        {"Close": [1.0000000000000002, float("nan"), -0.0], "Extra": ["a", None, "b"]},
        index=pd.date_range("2026-07-02", periods=3, tz="America/New_York"),
    )


def snapshot(count=3):
    """Estado SQL: conserva fechas de descarga y metadatos, no los inventa."""
    return {
        "storage": "legacy_daily_prices",
        "instrument": {
            "instrument_id": 1,
            "ticker": "SPY",
            "metadata": {"nested": [True, None, 2**63], "text": "ñ"},
        },
        "schema": {"daily_prices": [{"name": "close", "type": "DOUBLE PRECISION"}]},
        "rows": [
            {
                "price_date": date(2026, 7, 2 + i),
                "close": 1.0000000000000002,
                "extra": Decimal("0.12345678901234567890"),
                "downloaded_at": datetime(2026, 7, 5, tzinfo=UTC),
            }
            for i in range(count)
        ],
    }


def test_backup_roundtrip_and_first_daily_copy(tmp_path):
    archives = YahooHistoricalArchive(tmp_path)
    state = snapshot()
    path = archives.save(state)
    assert _json(pack(archives.read(path))) == _json(pack(state))
    assert archives.save(state) == path
    assert len(list(tmp_path.rglob("*.zip"))) == 1
    assert not list(tmp_path.rglob("*.partial"))
    assert path.name == f"SPY_{datetime.now():%y%m%d}.zip"
    assert path.parent.name == "SPY"
    state["rows"][0]["close"] = 9.0
    assert archives.save(state) == path
    assert archives.read(path)["rows"][0]["close"] != 9.0


def test_existing_corrupt_backup_is_not_overwritten(tmp_path):
    archives = YahooHistoricalArchive(tmp_path)
    path = archives.save(snapshot())
    path.write_bytes(b"damaged")
    with pytest.raises(BadZipFile):
        archives.read(path)
    assert path.read_bytes() == b"damaged"


def test_backup_readback_failure_not_published(tmp_path, monkeypatch):
    archives = YahooHistoricalArchive(tmp_path)

    def fail(path):
        raise OSError("read failure")

    monkeypatch.setattr(archives, "read", fail)
    with pytest.raises(OSError):
        archives.save(snapshot())
    assert not list(tmp_path.rglob("*.zip"))
    assert len(list(tmp_path.rglob("*.partial"))) == 1


@pytest.mark.parametrize("change", ["price", "extra", "order", "timezone"])
def test_same_count_and_last_date_ignores_values(tmp_path, change):
    data = frame()
    if change == "price":
        data["Close"] = 999.0
    elif change == "extra":
        data["New"] = 123
    elif change == "order":
        data = data.iloc[::-1]
    else:
        data.index = data.index.tz_localize(None).tz_localize("America/Chicago")
    temporary = YahooTemporaryArchive(tmp_path / "temp").save("SPY", data, {})
    archives = YahooHistoricalArchive(tmp_path / "backup")
    result = compare_and_backup("SPY", temporary, snapshot(), archives)
    assert result.status == "unchanged"
    assert result.backup is None
    assert not archives.directory.exists()


@pytest.mark.parametrize("days", [-1, 1])
def test_same_count_different_last_date_replaces(tmp_path, days):
    data = frame()
    data.index += pd.Timedelta(days=days)
    temporary = YahooTemporaryArchive(tmp_path / "temp").save("SPY", data, {})
    archives = YahooHistoricalArchive(tmp_path / "backup")
    result = compare_and_backup("SPY", temporary, snapshot(), archives)
    assert result.status == "changed"
    assert archives.read(result.backup) == snapshot()


def test_more_rows_same_last_date_replaces(tmp_path):
    data = frame()
    extra = data.iloc[:1].copy()
    extra.index -= pd.Timedelta(days=1)
    data = pd.concat([extra, data])
    temporary = YahooTemporaryArchive(tmp_path / "temp").save("SPY", data, {})
    result = compare_and_backup(
        "SPY", temporary, snapshot(), YahooHistoricalArchive(tmp_path / "backup")
    )
    assert result.status == "changed"


@pytest.mark.parametrize("state", [None, snapshot(0)])
def test_initial_has_no_backup(tmp_path, state):
    temporary = YahooTemporaryArchive(tmp_path / "temp").save("SPY", frame(), {})
    archives = YahooHistoricalArchive(tmp_path / "backup")
    assert compare_and_backup("SPY", temporary, state, archives).status == "initial"
    assert not archives.directory.exists()


@pytest.mark.parametrize("count", [0, 2])
def test_empty_or_short_download_rejected_before_backup(tmp_path, count):
    data = frame().iloc[:count]
    if count == 0:
        data.index = data.index.as_unit("s")
    temporary = YahooTemporaryArchive(tmp_path / "temp").save("SPY", data, {})
    archives = YahooHistoricalArchive(tmp_path / "backup")
    with pytest.raises(ValueError):
        compare_and_backup("SPY", temporary, snapshot(), archives)
    assert temporary.exists()
    assert not archives.directory.exists()


def test_wrong_symbol_rejected(tmp_path):
    temporary = YahooTemporaryArchive(tmp_path).save("QQQ", frame(), {})
    with pytest.raises(ValueError, match="instrumento"):
        compare_and_backup(
            "SPY", temporary, snapshot(), YahooHistoricalArchive(tmp_path)
        )


def test_corrupt_temporary_rejected(tmp_path):
    temporary = tmp_path / "broken.zip"
    temporary.write_bytes(b"broken")
    with pytest.raises(BadZipFile):
        compare_and_backup(
            "SPY", temporary, snapshot(), YahooHistoricalArchive(tmp_path)
        )


@pytest.fixture
def database():
    """Requiere DSN explícito de una base vacía; nunca lee .env ni la producción.

    CREATE SCHEMA sin IF NOT EXISTS impide usar una base raw existente. Solo
    elimina el esquema que esta prueba haya creado correctamente.
    """
    dsn = os.environ.get("YAHOO_SNAPSHOT_TEST_DSN")
    if not dsn:
        pytest.skip("Requiere PostgreSQL desechable explícito")
    engine = create_engine(dsn)
    owned = False
    try:
        with engine.begin() as connection:
            connection.execute(text("CREATE SCHEMA raw"))
            connection.execute(
                text("""CREATE TABLE raw.instruments (
                instrument_id integer PRIMARY KEY, ticker text UNIQUE, metadata jsonb);
                CREATE TABLE raw.daily_prices (
                instrument_id integer REFERENCES raw.instruments, price_date date,
                close double precision, downloaded_at timestamptz,
                PRIMARY KEY (instrument_id, price_date));
                INSERT INTO raw.instruments VALUES (1, 'SPY', '{"a": 1}');
                INSERT INTO raw.daily_prices VALUES
                (1, '2026-07-02', 1.25, '2026-07-05T00:00:00Z');""")
            )
        owned = True
        yield engine
    finally:
        if owned:
            with engine.begin() as connection:
                connection.execute(text("DROP SCHEMA raw CASCADE"))
        engine.dispose()


def test_postgres_exclusion_release_and_independent_symbols(database):
    repo = YahooSnapshotRepository(database)
    with repo.locked("SPY"):
        with pytest.raises(RuntimeError, match="curso"), repo.locked(" spy "):
            pytest.fail("Same symbol acquired twice")
        with repo.locked("QQQ"):
            pass
    with pytest.raises(ValueError), repo.locked("SPY"):
        raise ValueError("simulate failure")
    with repo.locked("SPY"):
        pass


def test_legacy_backup_manifest_remains_readable(tmp_path):
    """Las copias anteriores con hash son legibles sin calcularlo ni validarlo."""
    import json
    from zipfile import ZipFile

    archives = YahooHistoricalArchive(tmp_path)
    path = archives.save(snapshot())
    with ZipFile(path) as archive:
        manifest = json.loads(archive.read("manifest.json"))
        data = archive.read("data.json")
    manifest["data_sha256"] = "old-unused-value"
    with ZipFile(path, "w") as archive:
        archive.writestr("manifest.json", json.dumps(manifest))
        archive.writestr("data.json", data)
    assert archives.read(path) == snapshot()


def test_daily_rollover_and_ticker_path(tmp_path, monkeypatch):
    import tfm_data_collector.infrastructure.yahoo_snapshot as module
    class Clock(datetime):
        day = 28
        @classmethod
        def now(cls):
            return cls(2026, 10, cls.day, 12)
    monkeypatch.setattr(module, "datetime", Clock)
    state = snapshot()
    state["instrument"]["ticker"] = "^GSPC"
    for row in state["rows"]:
        row.pop("downloaded_at")
    archive = YahooHistoricalArchive(tmp_path)
    first = archive.save(state)
    Clock.day = 29
    second = archive.save(state)
    assert first.name == "^GSPC_261028.zip"
    assert second.name == "^GSPC_261029.zip"
    assert first.parent.name == "^GSPC"
    assert first.exists() and second.exists()


def test_daily_copy_rejects_other_instrument_identity(tmp_path):
    archive = YahooHistoricalArchive(tmp_path)
    state = snapshot()
    path = archive.save(state)
    before = path.read_bytes()
    state["instrument"]["instrument_id"] = 2
    with pytest.raises(ValueError, match="otro instrumento"):
        archive.save(state)
    assert path.read_bytes() == before


def test_corrupt_daily_copy_blocks_reuse(tmp_path):
    archive = YahooHistoricalArchive(tmp_path)
    path = archive.save(snapshot())
    path.write_bytes(b"corrupt")
    with pytest.raises(BadZipFile):
        archive.save(snapshot())
    assert path.read_bytes() == b"corrupt"
