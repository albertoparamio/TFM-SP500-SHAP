"""Regresión de portabilidad: archivos relativos y configuración fuera de cwd."""

from pathlib import Path

import pytest

from tfm_data_collector.application.download_fred_service import DownloadFredService
from tfm_data_collector.application.download_wiki_service import DownloadWikiService
from tfm_data_collector.download_catalog import load_catalog
from tfm_data_collector.infrastructure.database import Database
from tfm_data_collector.infrastructure.fred_archive import FredHistoricalArchive
from tfm_data_collector.infrastructure.yahoo_snapshot import YahooHistoricalArchive
from tfm_data_collector.infrastructure.yahoo_temporary_archive import (
    YahooTemporaryArchive,
)
from tfm_data_collector.paths import (
    application_path,
    application_root,
    configuration_path,
)


def test_default_root_ignores_working_directory(tmp_path, monkeypatch):
    monkeypatch.delenv("TFM_COLLECTOR_ROOT", raising=False)
    monkeypatch.delenv("TFM_COLLECTOR_ENV_FILE", raising=False)
    monkeypatch.chdir(tmp_path)
    root = Path(__file__).resolve().parents[1]
    assert application_root() == root
    assert configuration_path() == root / ".env"
    assert YahooTemporaryArchive().directory == root / "data/yahoo/temporales"
    assert FredHistoricalArchive().directory == root / "data/fred/historicos"
    assert YahooHistoricalArchive().directory == root / "data/yahoo/historicos"
    assert load_catalog()["schema_version"] == 2
    assert not list(tmp_path.iterdir())


def test_relative_paths_use_configured_root(tmp_path, monkeypatch):
    root = tmp_path / "raíz con espacios"
    root.mkdir()
    elsewhere = tmp_path / "otro"
    elsewhere.mkdir()
    monkeypatch.setenv("TFM_COLLECTOR_ROOT", str(root))
    monkeypatch.chdir(elsewhere)
    assert YahooTemporaryArchive(Path("temporales")).directory == root / "temporales"
    assert FredHistoricalArchive("fred").directory == root / "fred"
    assert YahooHistoricalArchive(Path("yahoo")).directory == root / "yahoo"
    assert DownloadWikiService(None, None, "wiki").output == root / "wiki"
    assert DownloadFredService(None, Path("descargas"))._directory == root / "descargas"
    assert application_path(tmp_path / "externo") == tmp_path / "externo"
    monkeypatch.setenv("TFM_COLLECTOR_ENV_FILE", "config/local.env")
    assert configuration_path() == root / "config/local.env"
    assert not list(elsewhere.iterdir())


def test_external_credentials_and_decoy_cwd(tmp_path, monkeypatch):
    root = tmp_path / "app"
    root.mkdir()
    elsewhere = tmp_path / "cwd"
    elsewhere.mkdir()
    (elsewhere / ".env").write_text("DB_HOST=wrong\n")
    env = tmp_path / "external.env"
    env.write_text(
        "DB_HOST=invalid.test\nDB_PORT=5432\nDB_NAME=test\nDB_USER=test\nDB_PASSWORD=test\n"
    )
    monkeypatch.setenv("TFM_COLLECTOR_ROOT", str(root))
    monkeypatch.setenv("TFM_COLLECTOR_ENV_FILE", str(env))
    monkeypatch.chdir(elsewhere)
    assert configuration_path() == env
    # Construction is lazy: no database connection is opened.
    db = Database(configuration_path())
    assert db.engine.url.host == "invalid.test"
    db.close()
    monkeypatch.delenv("TFM_COLLECTOR_ENV_FILE")
    with pytest.raises(FileNotFoundError):
        Database(configuration_path())


def test_relative_root_is_rejected(monkeypatch):
    monkeypatch.setenv("TFM_COLLECTOR_ROOT", "relative")
    with pytest.raises(ValueError, match="absoluta"):
        application_root()


def test_relative_archive_read_after_chdir(tmp_path, monkeypatch):
    from test_fred_archive import snapshot

    root = tmp_path / "app"
    root.mkdir()
    elsewhere = tmp_path / "otro"
    elsewhere.mkdir()
    monkeypatch.setenv("TFM_COLLECTOR_ROOT", str(root))
    archive = FredHistoricalArchive("history")
    state = snapshot()
    saved = archive.save(state)
    monkeypatch.chdir(elsewhere)
    assert archive.read(saved.relative_to(root)) == state
