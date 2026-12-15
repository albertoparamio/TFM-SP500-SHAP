"""Sustitución real en PostgreSQL desechable; Yahoo siempre es un doble local."""

import os
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest
from pandas.testing import assert_frame_equal
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from tfm_data_collector.application.replace_yahoo_service import ReplaceYahooService
from tfm_data_collector.infrastructure.yahoo_replacement_repository import (
    YahooReplacementRepository,
)
from tfm_data_collector.infrastructure.yahoo_snapshot import (
    YahooHistoricalArchive,
    pack,
)
from tfm_data_collector.infrastructure.yahoo_temporary_archive import (
    YahooTemporaryArchive,
    _json,
)


@pytest.fixture
def engine():
    """Solo DSN explícito; CREATE SCHEMA impide tocar un raw preexistente."""
    dsn = os.environ.get("YAHOO_REPLACEMENT_TEST_DSN")
    if not dsn:
        pytest.skip("Requiere PostgreSQL desechable explícito")
    engine = create_engine(dsn)
    owned = False
    try:
        with engine.begin() as c:
            c.execute(
                text("""CREATE SCHEMA raw;
            CREATE TABLE raw.instruments (
              instrument_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
              ticker text UNIQUE NOT NULL, name text, instrument_type text,
              currency text, exchange text, timezone text, metadata jsonb);
            CREATE TABLE raw.daily_prices (
              instrument_id integer REFERENCES raw.instruments, price_date date,
              open double precision, high double precision, low double precision,
              close double precision, adjusted_close double precision, volume bigint,
              dividends double precision, stock_splits double precision,
              capital_gains double precision, downloaded_at timestamptz NOT NULL,
              PRIMARY KEY (instrument_id, price_date));""")
            )
        owned = True
        migration = (
            Path(__file__).resolve().parents[1]
            / "migrations/002_yahoo_complete_history.sql"
        )
        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as c:
            c.exec_driver_sql(migration.read_text())
            c.exec_driver_sql(
                (migration.parent / "003_yahoo_count_date.sql").read_text()
            )
        yield engine
    finally:
        if owned:
            with engine.begin() as c:
                c.execute(text("DROP SCHEMA raw CASCADE"))
        engine.dispose()


def sample(size=3):
    """Nulos, precisión, columnas extra y fechas de fin de semana sin filtrado."""
    return pd.DataFrame(
        {
            "Close": [1.0000000000000002] * size,
            "Adj Close": [float("nan")] * size,
            "Volume": [0] * size,
            "Extra": pd.array([2**63 + 7] * size, dtype="uint64"),
            "Text": ["ñ"] * size,
            "Bool": pd.array([pd.NA] * size, dtype="boolean"),
        },
        index=pd.date_range("2026-07-02", periods=size, tz="America/New_York"),
    )


def service(engine, tmp_path, data, symbol="SPY"):
    provider = SimpleNamespace(
        symbol=symbol,
        download_to_temporary=lambda store: store.save(symbol, data, {"period": "max"}),
        fetch_metadata=lambda: {"symbol": symbol, "quoteType": "ETF"},
    )
    return ReplaceYahooService(
        provider,
        YahooReplacementRepository(engine),
        YahooHistoricalArchive(tmp_path / "history"),
        YahooTemporaryArchive(tmp_path / "temp"),
    )


def read(engine, symbol="SPY"):
    repo = YahooReplacementRepository(engine)
    with repo.locked(symbol) as c:
        return repo.read(c, symbol)


def test_initial_repeat_change_and_extra_fields(engine, tmp_path):
    data = sample()
    runner = service(engine, tmp_path, data)
    initial = runner.execute()
    assert initial.status == "initial" and initial.rows == 3 and initial.backup is None
    state = read(engine)
    assert_frame_equal(
        runner.repository.frame_from_snapshot(state), data, check_freq=False
    )
    repeated = runner.execute()
    assert repeated.status == "unchanged" and repeated.rows == 0
    assert _json(pack(state)) == _json(pack(read(engine)))
    assert not list((tmp_path / "temp").glob("*"))
    data.loc[data.index[1], "Text"] = "changed middle"
    ignored = runner.execute()
    assert ignored.status == "unchanged" and ignored.backup is None
    assert _json(pack(state)) == _json(pack(read(engine)))
    assert not list((tmp_path / "history").rglob("*.zip"))
    data.index += pd.Timedelta(days=1)
    changed = runner.execute()
    assert changed.status == "changed" and changed.rows == 3
    assert _json(pack(runner.archives.read(changed.backup))) == _json(pack(state))
    assert read(engine)["series"]["version_id"] != state["series"]["version_id"]
    assert len(list((tmp_path / "history").rglob("*.zip"))) == 1


def test_more_rows_and_short_rejected(engine, tmp_path):
    service(engine, tmp_path, sample()).execute()
    assert service(engine, tmp_path, sample(4)).execute().rows == 4
    state = read(engine)
    with pytest.raises(ValueError, match="menos filas"):
        service(engine, tmp_path, sample(2)).execute()
    assert _json(pack(state)) == _json(pack(read(engine)))


def test_legacy_transition_preserves_old_backup(engine, tmp_path):
    with engine.begin() as c:
        c.execute(
            text("""INSERT INTO raw.instruments(ticker) VALUES ('SPY');
          INSERT INTO raw.daily_prices(instrument_id,price_date,close,downloaded_at)
          VALUES (1,'2026-07-02',99,'2026-07-03T00:00:00Z');""")
        )
    old = read(engine)
    runner = service(engine, tmp_path, sample())
    result = runner.execute()
    assert result.status == "changed"
    assert _json(pack(runner.archives.read(result.backup))) == _json(pack(old))
    assert len(read(engine)["rows"]) == 3
    assert runner.execute().status == "unchanged"


def test_failure_after_delete_rolls_back_prices_metadata_and_version(engine, tmp_path):
    service(engine, tmp_path, sample()).execute()
    old = read(engine)
    with engine.begin() as c:
        c.execute(
            text("""CREATE FUNCTION raw.reject_row() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN RAISE EXCEPTION 'injected write failure'; END $$;
        CREATE TRIGGER injected BEFORE INSERT ON raw.daily_prices
        FOR EACH ROW EXECUTE FUNCTION raw.reject_row();""")
        )
    with pytest.raises(SQLAlchemyError, match="injected write failure"):
        service(engine, tmp_path, sample(4)).execute()
    assert _json(pack(read(engine))) == _json(pack(old))
    assert list((tmp_path / "temp").rglob("download.zip"))
    assert list((tmp_path / "history").rglob("*.zip"))


def test_corruption_during_write_detected_before_commit(engine, tmp_path):
    service(engine, tmp_path, sample()).execute()
    old = read(engine)
    with engine.begin() as c:
        c.execute(
            text("""CREATE FUNCTION raw.corrupt_row() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN NEW.close := 999; RETURN NEW; END $$;
        CREATE TRIGGER injected BEFORE INSERT ON raw.daily_prices
        FOR EACH ROW EXECUTE FUNCTION raw.corrupt_row();""")
        )
    with pytest.raises(ValueError, match="Columnas SQL"):
        service(engine, tmp_path, sample(4)).execute()
    assert _json(pack(read(engine))) == _json(pack(old))


def test_other_instrument_unchanged(engine, tmp_path):
    service(engine, tmp_path, sample(), "QQQ").execute()
    other = read(engine, "QQQ")
    service(engine, tmp_path, sample()).execute()
    service(engine, tmp_path, sample(4)).execute()
    assert _json(pack(read(engine, "QQQ"))) == _json(pack(other))


def test_failure_initial_leaves_no_instrument(engine, tmp_path):
    data = sample()
    data["Volume"] = 2**64  # fuera del bigint SQL; payload no debe ocultar fallo SQL
    with pytest.raises(SQLAlchemyError):
        service(engine, tmp_path, data).execute()
    assert read(engine) is None


def test_wrong_metadata_and_duplicate_date_rejected(engine, tmp_path):
    runner = service(engine, tmp_path, sample())
    runner.provider.fetch_metadata = lambda: {"symbol": "OTHER"}
    with pytest.raises(ValueError, match="Metadatos"):
        runner.execute()
    assert read(engine) is None
    data = sample()
    data.index = pd.DatetimeIndex([data.index[0]] * len(data))
    with pytest.raises(ValueError, match="una observación"):
        service(engine, tmp_path, data).execute()
    assert read(engine) is None


def test_changed_since_backup_is_not_overwritten(engine, tmp_path, monkeypatch):
    service(engine, tmp_path, sample()).execute()
    runner = service(engine, tmp_path, sample(4))
    original = runner.archives.save

    def save_then_alter(state):
        path = original(state)
        with engine.begin() as c:
            c.execute(
                text(
                    "UPDATE raw.instruments SET name='external change' WHERE ticker='SPY'"
                )
            )
        return path

    monkeypatch.setattr(runner.archives, "save", save_then_alter)
    with pytest.raises(RuntimeError, match="cambió"):
        runner.execute()
    assert read(engine)["instrument"]["name"] == "external change"
    assert len(read(engine)["rows"]) == 3


def test_migration_repeat_preserves_rows(engine, tmp_path):
    service(engine, tmp_path, sample()).execute()
    before = read(engine)
    migration = (
        Path(__file__).resolve().parents[1]
        / "migrations/002_yahoo_complete_history.sql"
    )
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as c:
        c.exec_driver_sql(migration.read_text())
        c.exec_driver_sql((migration.parent / "003_yahoo_count_date.sql").read_text())
    assert _json(pack(read(engine))) == _json(pack(before))


def test_deferred_commit_failure_rolls_back(engine, tmp_path):
    """Comprueba un error al confirmar, no solo durante INSERT."""
    service(engine, tmp_path, sample()).execute()
    old = read(engine)
    with engine.begin() as c:
        c.execute(
            text("""CREATE FUNCTION raw.fail_commit() RETURNS trigger LANGUAGE plpgsql AS $$
          BEGIN RAISE EXCEPTION 'injected commit failure'; END $$;
          CREATE CONSTRAINT TRIGGER injected AFTER INSERT OR UPDATE ON raw.yahoo_series
          DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION raw.fail_commit();""")
        )
    with pytest.raises(SQLAlchemyError, match="injected commit failure"):
        service(engine, tmp_path, sample(4)).execute()
    assert _json(pack(read(engine))) == _json(pack(old))
    assert list((tmp_path / "temp").rglob("download.zip"))


def test_cleanup_failure_is_warning_after_commit(engine, tmp_path, monkeypatch):
    original = Path.unlink

    def fail_only_download(path, *args, **kwargs):
        if path.name == "download.zip":
            raise PermissionError("injected cleanup failure")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "unlink", fail_only_download)
    result = service(engine, tmp_path, sample()).execute()
    assert result.rows == 3 and result.cleanup_warning
    assert len(read(engine)["rows"]) == 3


def test_multibatch_write_and_schema_preflight(engine, tmp_path):
    result = service(engine, tmp_path, sample(1001)).execute()
    assert result.rows == 1001
    assert len(read(engine)["rows"]) == 1001
    with engine.begin() as c:
        c.execute(text("ALTER TABLE raw.daily_prices DROP COLUMN source_payload"))
    runner = service(engine, tmp_path, sample())

    def forbidden(store):
        pytest.fail("No download before successful schema preflight")

    runner.provider.download_to_temporary = forbidden
    with pytest.raises(RuntimeError, match="esquema"):
        runner.execute()


def test_missing_003_blocks_download(engine, tmp_path):
    with engine.begin() as c:
        c.execute(text("ALTER TABLE raw.yahoo_series ADD COLUMN content_hash text"))
    runner = service(engine, tmp_path, sample())

    def forbidden(store):
        pytest.fail("No download before migration 003")

    runner.provider.download_to_temporary = forbidden
    with pytest.raises(RuntimeError, match="003"):
        runner.execute()


def test_legacy_same_count_date_unchanged(engine, tmp_path):
    with engine.begin() as c:
        c.execute(
            text("""INSERT INTO raw.instruments(ticker) VALUES ('SPY');
        INSERT INTO raw.daily_prices(instrument_id,price_date,close,downloaded_at)
        VALUES (1,'2026-07-02',99,'2026-07-03T00:00:00Z');""")
        )
    before = read(engine)
    result = service(engine, tmp_path, sample(1)).execute()
    assert result.status == "unchanged" and result.backup is None
    assert _json(pack(before)) == _json(pack(read(engine)))


def test_003_removes_old_hash_preserving_data_and_manifest(engine, tmp_path):
    service(engine, tmp_path, sample()).execute()
    with engine.begin() as c:
        c.execute(
            text("""ALTER TABLE raw.yahoo_series
            ADD COLUMN content_hash text NOT NULL DEFAULT 'old-digest';
            UPDATE raw.yahoo_series SET manifest = manifest ||
                '{"data_sha256":"old-unused-digest"}'::jsonb;""")
        )
    before = read(engine)
    migration = (
        Path(__file__).resolve().parents[1] / "migrations/003_yahoo_count_date.sql"
    )
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as c:
        c.exec_driver_sql(migration.read_text())
        c.exec_driver_sql(migration.read_text())
    after = read(engine)
    assert after["rows"] == before["rows"]
    assert after["instrument"] == before["instrument"]
    assert after["series"] == {
        k: v for k, v in before["series"].items() if k != "content_hash"
    }
    assert service(engine, tmp_path, sample()).execute().status == "unchanged"
