"""Integración entre entornos reales, con servicios y conexiones simulados."""

import json
import os
import subprocess
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import pytest
from dotenv import dotenv_values
from test_pipeline import credentials, settings
from tfm_total.cli import main
from tfm_total.config import Application
from tfm_total.pipeline import ApplicationRunner

COLLECTOR = Path(__file__).resolve().parents[2] / "TFM_Data_Collector"


def test_collector_configuration_overrides_inherited_environment(tmp_path, monkeypatch):
    config = settings(tmp_path)
    runner = ApplicationRunner(config, credentials())
    monkeypatch.setenv("TFM_COLLECTOR_ENV_FILE", "/invalid/inherited.env")
    monkeypatch.setenv("TFM_COLLECTOR_ROOT", "/invalid/inherited-root")
    env = runner.environment(config.collector)
    assert env["TFM_COLLECTOR_ENV_FILE"] == str(config.env_file.resolve())
    assert env["TFM_COLLECTOR_ROOT"] == str(config.collector.project.resolve())
    assert os.environ["TFM_COLLECTOR_ENV_FILE"] == "/invalid/inherited.env"
    assert os.environ["TFM_COLLECTOR_ROOT"] == "/invalid/inherited-root"


# The child executes the real Collector CLI and configuration loader. All providers,
# database connections, repository operations and load services are replaced.
CHILD = r'''
import os
import sys
from types import SimpleNamespace
from unittest.mock import patch
import psycopg

def forbidden(*args, **kwargs):
    raise AssertionError("Real connection forbidden")
psycopg.connect = forbidden
from tfm_data_collector import __main__ as cli
from tfm_data_collector.paths import configuration_path, application_root
from tfm_data_collector.infrastructure.database import Database
from dotenv import dotenv_values
from pathlib import Path

expected = os.environ["EXPECTED_TEST_DATABASE"]
assert configuration_path() == Path(os.environ["TFM_COLLECTOR_ENV_FILE"])
assert application_root() == Path(os.environ["TFM_COLLECTOR_ROOT"])
assert dotenv_values(configuration_path(), interpolate=False)["DB_NAME"] == expected
seen = []

def database(path):
    assert path == configuration_path()
    lazy = Database(path)
    assert lazy.engine.url.database == expected
    assert lazy.engine.url.password == "fake-password"
    lazy.close()
    return SimpleNamespace(engine=None, close=lambda: seen.append("closed"))

with patch.object(cli, "Database", side_effect=database), \
     patch.object(cli, "InitialLoadRepository", return_value=SimpleNamespace(assert_empty=lambda *a: None)), \
     patch.object(cli, "YFinanceInstrumentProvider", return_value=object()), \
     patch.object(cli, "FredProvider", return_value=object()), \
     patch.object(cli, "WikiProvider", return_value=object()), \
     patch.object(cli, "InitialLoadService", return_value=SimpleNamespace(
         yahoo=lambda *a: 1, fred=lambda *a: 1, wiki=lambda *a: 1)):
    sys.argv = ["collector", *sys.argv[1:]]
    cli.DownloadCommand().run()
assert seen == ["closed"]
print("CONFIGURATION_INTEGRATION_OK")
'''


@pytest.mark.parametrize("override", [False, True])
def test_cli_and_collector_share_effective_external_file(tmp_path, monkeypatch, override):
    config = replace(
        settings(tmp_path),
        collector=Application(COLLECTOR, COLLECTOR / ".venv/bin/python", "tfm_data_collector"),
        resources_dir=tmp_path,
    )
    values = credentials().values | {
        "DB_PASSWORD": "fake-password",
        "FRED_API_KEY": "fake-fred",
        "NASDAQ_DATA_LINK_API_KEY": "fake-nasdaq",
    }
    config.env_file.write_text("\n".join(f"{key}={value}" for key, value in values.items()))
    original = config.env_file.read_bytes()
    (tmp_path / "reference_ids.json").write_text(json.dumps({
        "yahoo": [{"symbol": "SPY", "id": 1}],
        "fred": [{"symbol": "DGS10", "id": 2}],
    }))
    monkeypatch.setenv("TFM_COLLECTOR_ENV_FILE", "/invalid/inherited.env")
    monkeypatch.setenv("TFM_COLLECTOR_ROOT", "/invalid/root")
    expected = "test_override" if override else "test"
    paths = []
    sources = []

    def execute(runner, app, args, cwd=None, console=False):
        env = runner.environment(app)
        env.update(EXPECTED_TEST_DATABASE=expected, PYTHONDONTWRITEBYTECODE="1")
        selected = Path(env["TFM_COLLECTOR_ENV_FILE"])
        assert selected == runner.settings.env_file.resolve()
        assert dotenv_values(selected, interpolate=False)["DB_NAME"] == expected
        paths.append(selected)
        # A conflicting cwd file must never control the Collector's destination.
        (Path(cwd) / ".env").write_text("DB_NAME=decoy\n")
        result = subprocess.run(
            [str(app.python), "-B", "-c", CHILD, *args],
            env=env, cwd=cwd, capture_output=True, text=True, timeout=30, check=False,
        )
        assert result.returncode == 0, result.stderr
        assert "CONFIGURATION_INTEGRATION_OK" in result.stdout
        sources.append(args[2])

    with (
        patch("psycopg.connect", side_effect=AssertionError("No connections")),
        patch("tfm_total.cli.Settings.load", return_value=config),
        patch("tfm_total.cli.DatabaseBootstrap") as boot,
        patch("tfm_total.cli.ModelDatabase"),
        patch("tfm_total.pipeline.ModelDatabase"),
        patch.object(ApplicationRunner, "check"),
        patch.object(ApplicationRunner, "execute", autospec=True, side_effect=execute),
    ):
        admin = boot.return_value.connect_admin.return_value.__enter__.return_value
        admin.execute.return_value.fetchone.return_value = (True,)
        selection = ["--database", expected] if override else ["--expect-database", expected]
        assert main(["run", "--from", "2", "--to", "2", *selection]) == 0
        boot.return_value.create.assert_not_called()
    assert sources == ["yahoo", "fred", "wiki"]
    assert config.env_file.read_bytes() == original
    if override:
        assert all(not path.exists() for path in paths)
    else:
        assert set(paths) == {config.env_file.resolve()}
