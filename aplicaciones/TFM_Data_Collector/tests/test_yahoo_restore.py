"""Restitución en PostgreSQL desechable; nunca consulta Yahoo ni .env."""

from copy import deepcopy
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from test_yahoo_replacement import engine as database_fixture
from test_yahoo_replacement import read, sample, service
from tfm_data_collector.application.restore_yahoo_service import RestoreYahooService
from tfm_data_collector.download_arguments import parse_restore_args
from tfm_data_collector.infrastructure.yahoo_snapshot import YahooHistoricalArchive, pack
from tfm_data_collector.infrastructure.yahoo_temporary_archive import _json

engine = database_fixture


def setup_restore(engine, tmp_path):
    runner = service(engine, tmp_path, sample())
    runner.execute()
    original = read(engine)
    backup = runner.archives.save(original)
    service(engine, tmp_path, sample(4)).execute()
    return RestoreYahooService(runner.repository, runner.archives), backup, original


def test_restore_complete_preserves_first_daily_copy(engine, tmp_path):
    restorer, backup, original = setup_restore(engine, tmp_path)
    result = restorer.execute("SPY", backup)
    assert result.rows == 3
    restored = read(engine)
    assert _json(pack(restored["rows"])) == _json(pack(original["rows"]))
    assert restored["series"]["previous_backup"] == str(result.backup)
    assert restorer.archives.read(result.backup) == original
    undone = restorer.execute("SPY", result.backup)
    assert undone.rows == 3
    assert read(engine)["rows"] == original["rows"]
    assert backup.exists() and result.backup.exists()


def test_restore_legacy_preserves_first_daily_copy(engine, tmp_path):
    with engine.begin() as c:
        c.execute(
            text("""INSERT INTO raw.instruments(ticker) VALUES ('SPY');
        INSERT INTO raw.daily_prices(instrument_id,price_date,close,downloaded_at)
        VALUES (1,'2026-07-02',99,'2026-07-03T00:00:00Z');""")
        )
    runner = service(engine, tmp_path, sample())
    legacy = read(engine)
    for row in legacy["rows"]:
        row.pop("source_payload")
        row.pop("source_position")
    legacy.pop("series")
    backup = runner.archives.save(legacy)
    runner.execute()
    restorer = RestoreYahooService(runner.repository, runner.archives)
    result = restorer.execute("SPY", backup)
    restored = read(engine)
    assert len(restored["rows"]) == 1 and restored["rows"][0]["close"] == 99
    assert restored["series"] is None
    assert restorer.execute("SPY", result.backup).rows == 1


@pytest.mark.parametrize(
    "damage", ["symbol", "id", "row_id", "column", "duplicate", "empty", "version"]
)
def test_invalid_backup_leaves_raw_and_history_unchanged(engine, tmp_path, damage):
    restorer, _backup, original = setup_restore(engine, tmp_path)
    bad = deepcopy(original)
    if damage == "symbol":
        bad["instrument"]["ticker"] = "OTHER"
    elif damage == "id":
        bad["instrument"]["instrument_id"] = 999
    elif damage == "row_id":
        bad["rows"][0]["instrument_id"] = 999
    elif damage == "column":
        bad["rows"][0]["unknown"] = 1
    elif damage == "duplicate":
        bad["rows"][1]["price_date"] = bad["rows"][0]["price_date"]
    elif damage == "empty":
        bad["rows"] = []
    else:
        bad["series"]["row_count"] = 999
    path = YahooHistoricalArchive(tmp_path / "damaged_fixture").save(bad)
    before = read(engine)
    files = set(restorer.archives.directory.rglob("*.zip"))
    with pytest.raises(ValueError):
        restorer.execute("SPY", path)
    assert read(engine) == before
    assert set(restorer.archives.directory.rglob("*.zip")) == files


@pytest.mark.parametrize("failure", ["insert", "commit", "corrupt"])
def test_failure_rolls_back(engine, tmp_path, failure):
    restorer, backup, _ = setup_restore(engine, tmp_path)
    before = read(engine)
    with engine.begin() as c:
        if failure == "commit":
            c.execute(
                text("""CREATE FUNCTION raw.fail() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN RAISE EXCEPTION 'test failure'; END $$;
            CREATE CONSTRAINT TRIGGER fail AFTER INSERT ON raw.yahoo_series
            DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION raw.fail();""")
            )
        else:
            body = (
                "NEW.close := 123; RETURN NEW;"
                if failure == "corrupt"
                else "RAISE EXCEPTION 'test failure';"
            )
            c.execute(
                text(f"""CREATE FUNCTION raw.fail() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN {body} END $$;
            CREATE TRIGGER fail BEFORE INSERT ON raw.daily_prices FOR EACH ROW EXECUTE FUNCTION raw.fail();""")
            )
    with pytest.raises((SQLAlchemyError, ValueError)):
        restorer.execute("SPY", backup)
    assert read(engine) == before
    assert backup.exists()


def test_external_write_after_backup_cancels(engine, tmp_path, monkeypatch):
    restorer, backup, _ = setup_restore(engine, tmp_path)
    save = restorer.archives.save

    def alter(state):
        path = save(state)
        with engine.begin() as c:
            c.execute(
                text("UPDATE raw.instruments SET name='changed' WHERE ticker='SPY'")
            )
        return path

    monkeypatch.setattr(restorer.archives, "save", alter)
    with pytest.raises(RuntimeError, match="cambió"):
        restorer.execute("SPY", backup)
    assert len(read(engine)["rows"]) == 4


def test_backup_failure_and_other_symbol(engine, tmp_path, monkeypatch):
    restorer, backup, _ = setup_restore(engine, tmp_path)
    service(engine, tmp_path, sample(), "QQQ").execute()
    other = read(engine, "QQQ")
    restorer.execute("SPY", backup)
    assert read(engine, "QQQ") == other
    before = read(engine)

    def fail(state):
        raise OSError("disk full")

    monkeypatch.setattr(restorer.archives, "save", fail)
    with pytest.raises(OSError):
        restorer.execute("SPY", backup)
    assert read(engine) == before


def test_parser():
    args = parse_restore_args(
        ["--source", "yahoo", "--symbol", " spy ", "--backup", "a.zip"]
    )
    assert args.symbol == "SPY" and args.backup == Path("a.zip")
    with pytest.raises(SystemExit):
        parse_restore_args(["--source", "fred"])




def test_old_hash_copy_and_multiple_batches(engine, tmp_path):
    runner = service(engine, tmp_path, sample(1001))
    runner.execute()
    original = read(engine)
    original["series"]["content_hash"] = "ignored-old-field"
    original["series"]["manifest"]["data_sha256"] = "ignored-old-field"
    backup = runner.archives.save(original)
    service(engine, tmp_path, sample(1002)).execute()
    result = RestoreYahooService(runner.repository, runner.archives).execute(
        "SPY", backup
    )
    assert result.rows == 1001
    assert read(engine)["rows"] == original["rows"]


