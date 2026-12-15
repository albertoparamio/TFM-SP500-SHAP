import hashlib
import json
import os
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import func, select, text

from tfm_data_collector.application.download_wiki_service import DownloadWikiService
from tfm_data_collector.infrastructure.database import Database
from tfm_data_collector.infrastructure.wiki_provider import WikiProvider
from tfm_data_collector.infrastructure.wiki_repository import WikiRepository


def page(cursor=None):
    return {
        "datatable": {
            "columns": [{"name": "ticker"}, {"name": "date"}, {"name": "close"}],
            "data": [["TEST", "2018-03-27", None]],
        },
        "meta": {"next_cursor_id": cursor},
    }


class Provider:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.calls = []

    def fetch_page(self, cursor):
        self.calls.append(cursor)
        result = next(self.responses)
        if isinstance(result, Exception):
            raise result
        return result


class Repository:
    def __init__(self):
        self.pages = {}
        self.complete = False

    def start(self, manifest, directory):
        pass

    def import_page(self, run_id, number, envelope, digest):
        if number in self.pages:
            assert self.pages[number] == digest
            return 0
        self.pages[number] = digest
        return len(envelope["response"]["datatable"]["data"])

    def finish(self, run_id):
        self.complete = True


def test_resume_after_network_failure(tmp_path):
    repo = Repository()
    first = Provider([page("next"), RuntimeError("interrupción")])
    with pytest.raises(RuntimeError, match="interrupción"):
        DownloadWikiService(first, repo, tmp_path, 0).execute()
    directory = next(tmp_path.iterdir())
    assert not repo.complete
    second = Provider([page()])
    DownloadWikiService(second, repo, tmp_path, 0).execute(directory)
    assert second.calls == ["next"]
    assert len(repo.pages) == 2
    assert repo.complete
    offline = Provider([])
    DownloadWikiService(offline, repo, tmp_path, 0).execute(directory)
    assert offline.calls == []


def test_page_survives_database_failure(tmp_path):
    repo = Repository()

    def fail(*args):
        raise RuntimeError("db caída")

    repo.import_page = fail
    with pytest.raises(RuntimeError, match="db caída"):
        DownloadWikiService(Provider([page()]), repo, tmp_path, 0).execute()
    directory = next(tmp_path.iterdir())
    replacement = Repository()
    DownloadWikiService(Provider([]), replacement, tmp_path, 0).execute(directory)
    assert replacement.complete


def test_repeated_cursor_stops(tmp_path):
    repo = Repository()
    with pytest.raises(ValueError, match="repetido"):
        DownloadWikiService(
            Provider([page("same"), page("same")]), repo, tmp_path, 0
        ).execute()
    assert not repo.complete
    assert len(repo.pages) == 1


def test_http_error_does_not_leak_key(monkeypatch):
    from urllib.error import HTTPError

    def fail(url, **kwargs):
        raise HTTPError(url, 403, "secret", {}, None)

    monkeypatch.setattr("tfm_data_collector.infrastructure.wiki_provider.urlopen", fail)
    with pytest.raises(RuntimeError) as caught:
        WikiProvider("secret-key").fetch_page()
    assert "secret" not in str(caught.value)
    assert "403" in str(caught.value)


@pytest.mark.skipif(
    not os.environ.get("WIKI_TEST_ENV"), reason="Requiere PostgreSQL local"
)
def test_postgres_atomicity_and_resume(tmp_path):
    database = Database(Path(os.environ["WIKI_TEST_ENV"]))
    schema = "test_wiki_" + uuid4().hex
    try:
        with database.engine.begin() as connection:
            connection.execute(text(f'CREATE SCHEMA "{schema}"'))
        repo = WikiRepository(database.engine, schema)
        repo.create_tables()
        directory = DownloadWikiService(
            Provider([page("next"), page()]), repo, tmp_path, 0
        ).execute()
        DownloadWikiService(Provider([]), repo, tmp_path, 0).execute(directory)
        with database.engine.connect() as connection:
            assert connection.scalar(select(func.count()).select_from(repo.prices)) == 2
            run = connection.execute(select(repo.downloads)).mappings().one()
            assert run["complete"] and run["row_count"] == 2
            assert (
                connection.scalar(select(repo.prices.c.original).limit(1))["close"]
                is None
            )
        envelope = json.loads((directory / "page_000000.json").read_text())
        with pytest.raises(ValueError, match="difiere"):
            repo.import_page(run["download_id"], 0, envelope, "changed")
        # Error de inserción tras insertar cabecera de página: todo debe revertirse.
        envelope["response"]["datatable"]["data"][0][0] = "bad\x00ticker"
        from sqlalchemy.exc import SQLAlchemyError

        with pytest.raises(SQLAlchemyError):
            repo.import_page(
                run["download_id"], 2, envelope, hashlib.sha256(b"bad").hexdigest()
            )
        with database.engine.connect() as connection:
            assert connection.scalar(select(func.count()).select_from(repo.pages)) == 2
            assert connection.scalar(select(repo.downloads.c.row_count)) == 2
    finally:
        with database.engine.begin() as connection:
            connection.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        database.close()
