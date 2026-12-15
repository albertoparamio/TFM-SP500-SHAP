"""Persistencia FRED en PostgreSQL desechable; no usa red ni .env real."""

import json
from datetime import date, timedelta
from zipfile import BadZipFile

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_fred_schema import engine as isolated_engine
from test_fred_schema import migrate

from tfm_data_collector.infrastructure.fred_archive import FredHistoricalArchive
from tfm_data_collector.infrastructure.fred_repository import FredRepository

engine = isolated_engine


@pytest.fixture
def setup(engine, tmp_path):
    migrate(engine)
    return FredRepository(engine), FredHistoricalArchive(tmp_path / "history")


def payload(symbol="DGS10", count=3, value="1.234567890123456789"):
    return {
        "source": "FRED",
        "series_id": symbol,
        "downloaded_at": "2026-10-29T12:00:00+00:00",
        "metadata": {"seriess": [{"id": symbol, "title": "Original"}]},
        "request": {"series_id": symbol},
        "observation_count": count,
        "pages": [
            {
                "count": count,
                "offset": 0,
                "extra": "retained",
                "observations": [
                    {
                        "date": (date(2020, 1, 1) + timedelta(days=i)).isoformat(),
                        "value": value if i else ".",
                        "realtime_start": "2026-10-29",
                        "realtime_end": "2026-10-29",
                        "extra": "yes",
                    }
                    for i in range(count)
                ],
            }
        ],
    }


def file(tmp_path, data):
    path = tmp_path / "source.json"
    path.write_text(json.dumps(data))
    return path


def read(repo, symbol="DGS10"):
    with repo.engine.connect() as connection:
        return repo.read(connection, symbol)


def test_initial_identical_revision_and_daily_snapshot(setup, tmp_path):
    repo, archive = setup
    path = file(tmp_path, payload())
    assert repo.import_file(path, archive) == 3
    first = read(repo)
    assert not archive.directory.exists()
    assert repo.import_file(path, archive) == 3
    second = read(repo)
    assert second["download"]["download_id"] != first["download"]["download_id"]
    saved = next(archive.directory.rglob("*.zip"))
    assert archive.read(saved) == first
    assert saved.parent.name == "DGS10" and saved.name.startswith("DGS10_")
    original_bytes = saved.read_bytes()
    repo.import_file(file(tmp_path, payload(value="9.99")), archive)
    current = read(repo)
    assert current["observations"][1]["value_original"] == "9.99"
    assert current["observations"][0]["value_original"] == "."
    assert current["download"]["page_metadata"][0]["extra"] == "retained"
    assert saved.read_bytes() == original_bytes
    assert len(list(archive.directory.rglob("*.zip"))) == 1
    with repo.engine.connect() as c:
        assert (
            c.execute(text("SELECT count(*) FROM raw.fred_downloads")).scalar_one() == 1
        )


def test_other_series_and_restore_fewer_observations(setup, tmp_path):
    repo, archive = setup
    repo.import_file(file(tmp_path, payload()), archive)
    original = read(repo)
    repo.import_file(file(tmp_path, payload(count=4)), archive)
    backup = next(archive.directory.rglob("*.zip"))
    repo.import_file(file(tmp_path, payload("VIXCLS")), archive)
    other = read(repo, "VIXCLS")
    count, daily = repo.restore("DGS10", backup, archive)
    assert count == 3 and daily == backup
    result = read(repo)
    assert [r["original"] for r in result["observations"]] == [
        r["original"] for r in original["observations"]
    ]
    for key in ("metadata", "request", "page_metadata", "downloaded_at", "source_file"):
        assert result["download"][key] == original["download"][key]
    assert result["download"]["previous_backup"] == str(backup)
    assert read(repo, "VIXCLS") == other


@pytest.mark.parametrize(
    "case",
    ["empty", "short", "count", "page", "metadata", "symbol", "value", "timezone"],
)
def test_invalid_download_leaves_current_and_backups_untouched(setup, tmp_path, case):
    repo, archive = setup
    repo.import_file(file(tmp_path, payload()), archive)
    before = read(repo)
    data = payload()
    if case == "empty":
        data = payload(count=0)
    elif case == "short":
        data = payload(count=2)
    elif case == "count":
        data["observation_count"] = 4
    elif case == "page":
        data["pages"][0]["offset"] = 8
    elif case == "metadata":
        data["metadata"]["seriess"][0]["id"] = "OTHER"
    elif case == "value":
        data["pages"][0]["observations"][0]["value"] = 1.2
    elif case == "timezone":
        data["downloaded_at"] = "2026-10-29T12:00:00"
    with pytest.raises((ValueError, TypeError)):
        repo.import_file(
            file(tmp_path, data),
            archive,
            expected_symbol="OTHER" if case == "symbol" else "DGS10",
        )
    assert read(repo) == before
    assert not list(archive.directory.rglob("*.zip"))


def failing_trigger(engine, failure):
    with engine.begin() as c:
        if failure == "commit":
            c.exec_driver_sql("""CREATE FUNCTION raw.fail_fred() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'commit failed'; END $$;
            CREATE CONSTRAINT TRIGGER fail_fred AFTER INSERT ON raw.fred_downloads DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION raw.fail_fred();""")
        elif failure == "insert":
            c.exec_driver_sql("""CREATE FUNCTION raw.fail_fred() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'insert failed'; END $$;
            CREATE TRIGGER fail_fred BEFORE INSERT ON raw.fred_observations FOR EACH ROW EXECUTE FUNCTION raw.fail_fred();""")
        else:
            c.exec_driver_sql("""CREATE FUNCTION raw.fail_fred() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN NEW.value_original='bad'; RETURN NEW; END $$;
            CREATE TRIGGER fail_fred BEFORE INSERT ON raw.fred_observations FOR EACH ROW EXECUTE FUNCTION raw.fail_fred();""")


@pytest.mark.parametrize("failure", ["insert", "commit", "corrupt"])
@pytest.mark.parametrize("restoring", [False, True])
def test_write_failure_rolls_back_and_retains_backup(
    setup, tmp_path, failure, restoring
):
    repo, archive = setup
    repo.import_file(file(tmp_path, payload()), archive)
    if restoring:
        repo.import_file(file(tmp_path, payload(count=4)), archive)
    before = read(repo)
    failing_trigger(repo.engine, failure)
    with pytest.raises((DBAPIError, RuntimeError)):
        if restoring:
            repo.restore("DGS10", next(archive.directory.rglob("*.zip")), archive)
        else:
            repo.import_file(file(tmp_path, payload(value="2")), archive)
    assert read(repo) == before
    assert (
        archive.read(next(archive.directory.rglob("*.zip")))["series"]
        == before["series"]
    )
    with repo.locked("DGS10"):
        pass  # Un fallo no deja el bloqueo de sesión retenido.


def test_external_change_not_overwritten(setup, tmp_path, monkeypatch):
    repo, archive = setup
    repo.import_file(file(tmp_path, payload()), archive)
    save = archive.save

    def change(snapshot):
        result = save(snapshot)
        with repo.engine.begin() as c:
            c.execute(text("UPDATE raw.fred_downloads SET source_file='external'"))
        return result

    monkeypatch.setattr(archive, "save", change)
    with pytest.raises(RuntimeError, match="cambió"):
        repo.import_file(file(tmp_path, payload(value="2")), archive)
    assert read(repo)["download"]["source_file"] == "external"
    assert (
        read(repo)["observations"][1]["value_original"]
        == payload()["pages"][0]["observations"][1]["value"]
    )


def test_daily_corruption_blocks_replacement_and_restore(setup, tmp_path):
    repo, archive = setup
    repo.import_file(file(tmp_path, payload()), archive)
    repo.import_file(file(tmp_path, payload(count=4)), archive)
    saved = next(archive.directory.rglob("*.zip"))
    saved.write_bytes(b"broken")
    before = read(repo)
    with pytest.raises(BadZipFile):
        repo.import_file(file(tmp_path, payload(count=4)), archive)
    with pytest.raises(BadZipFile):
        repo.restore("DGS10", saved, archive)
    assert read(repo) == before


def test_wrong_restore_series_rejected(setup, tmp_path):
    repo, archive = setup
    repo.import_file(file(tmp_path, payload()), archive)
    repo.import_file(file(tmp_path, payload()), archive)
    before = read(repo)
    with pytest.raises(ValueError):
        repo.restore("VIXCLS", next(archive.directory.rglob("*.zip")), archive)
    assert read(repo) == before


def test_lock_exclusion_and_release(setup):
    repo, _ = setup
    with repo.locked("DGS10"):
        with pytest.raises(RuntimeError, match="en curso"), repo.locked("DGS10"):
            pass
        with repo.locked("VIXCLS"):
            pass
    with repo.locked("DGS10"):
        pass


def test_missing_migration_prevents_write(engine, tmp_path):
    repo = FredRepository(engine)
    with pytest.raises(RuntimeError, match="004"):
        repo.import_file(
            file(tmp_path, payload()), FredHistoricalArchive(tmp_path / "history")
        )
    with engine.connect() as c:
        assert (
            c.execute(text("SELECT count(*) FROM raw.fred_downloads")).scalar_one() == 0
        )


def test_multibatch_import_and_restore(setup, tmp_path):
    repo, archive = setup
    data = payload(count=1005)
    repo.import_file(file(tmp_path, data), archive)
    repo.import_file(file(tmp_path, payload(count=1006)), archive)
    count, _ = repo.restore("DGS10", next(archive.directory.rglob("*.zip")), archive)
    assert count == 1005
    assert [r["original"] for r in read(repo)["observations"]] == data["pages"][0][
        "observations"
    ]


def test_backup_failure_blocks_write(setup, tmp_path, monkeypatch):
    repo, archive = setup
    repo.import_file(file(tmp_path, payload()), archive)
    before = read(repo)

    def fail(snapshot):
        raise OSError("disk full")

    monkeypatch.setattr(archive, "save", fail)
    with pytest.raises(OSError, match="disk full"):
        repo.import_file(file(tmp_path, payload(value="2")), archive)
    assert read(repo) == before


def test_initial_failure_leaves_no_series(setup, tmp_path):
    repo, archive = setup
    failing_trigger(repo.engine, "insert")
    with pytest.raises(DBAPIError):
        repo.import_file(file(tmp_path, payload()), archive)
    assert read(repo) is None
    assert not archive.directory.exists()


def test_interruption_rolls_back_unlocks_and_allows_retry(setup, tmp_path, monkeypatch):
    repo, archive = setup
    repo.import_file(file(tmp_path, payload()), archive)
    before = read(repo)
    original = repo.read_current
    calls = 0

    def interrupted(connection, symbol):
        nonlocal calls
        calls += 1
        if calls == 3:
            raise KeyboardInterrupt()
        return original(connection, symbol)

    monkeypatch.setattr(repo, "read_current", interrupted)
    path = file(tmp_path, payload(value="new"))
    with pytest.raises(KeyboardInterrupt):
        repo.import_file(path, archive)
    monkeypatch.setattr(repo, "read_current", original)
    assert read(repo) == before
    assert repo.import_file(path, archive) == 3
    assert read(repo)["observations"][1]["value_original"] == "new"


def test_timestamp_offset_and_pagination_metadata(setup, tmp_path):
    repo, archive = setup
    data = payload()
    data["downloaded_at"] = "2026-10-29T13:00:00+01:00"
    rows = data["pages"][0]["observations"]
    data["pages"] = [
        {"count": 3, "offset": 0, "observations": rows[:2]},
        {"count": 3, "offset": 2, "observations": rows[2:]},
    ]
    repo.import_file(file(tmp_path, data), archive)
    saved = read(repo)
    assert saved["download"]["downloaded_at"] == "2026-10-29T12:00:00+00:00"
    assert saved["download"]["page_metadata"] == [
        {"count": 3, "offset": 0},
        {"count": 3, "offset": 2},
    ]
    assert [r["original"] for r in saved["observations"]] == rows
