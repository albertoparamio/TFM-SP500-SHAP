"""Selección de destino sin conexiones ni procesos reales."""

from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import pytest
from dotenv import dotenv_values
from test_pipeline import credentials, settings

from tfm_total.cli import main
from tfm_total.config import Credentials
from tfm_total.pipeline import ApplicationRunner


@pytest.fixture(autouse=True)
def no_external_operations():
    with (
        patch("psycopg.connect", side_effect=AssertionError("Conexión prohibida")),
        patch("subprocess.Popen", side_effect=AssertionError("Proceso prohibido")),
    ):
        yield


def write_env(path, include_name=True):
    values = credentials().values | {"FRED_API_KEY": "fake", "NASDAQ_DATA_LINK_API_KEY": "fake"}
    if not include_name:
        values.pop("DB_NAME")
    path.write_text("\n".join(f"{key}={value}" for key, value in values.items()))


@pytest.mark.parametrize("include_name", [False, True])
def test_override_credentials(tmp_path, include_name):
    env = tmp_path / ".env"
    write_env(env, include_name)
    before = env.read_bytes()
    assert Credentials.load(env, database="new_db").values["DB_NAME"] == "new_db"
    assert env.read_bytes() == before


@pytest.mark.parametrize("command", ["plan", "check", "run"])
@pytest.mark.parametrize(
    "args",
    [
        ["--database", ""],
        ["--database", "new", "--expect-database", "other"],
    ],
)
def test_invalid_arguments(command, args):
    with patch("tfm_total.cli.Settings.load") as load, pytest.raises(SystemExit) as error:
        main([command, *args])
    assert error.value.code == 2
    load.assert_not_called()


@pytest.mark.parametrize("name", ["postgres", "template0", "tfm_sp500_shap", "x" * 64])
@pytest.mark.parametrize("command", ["plan", "check", "run"])
def test_reserved_database(command, name, tmp_path):
    config = settings(tmp_path)
    write_env(config.env_file)
    with patch("tfm_total.cli.Settings.load", return_value=config):
        assert main([command, "--database", name]) == 1


def test_plan_without_credentials(tmp_path, capsys):
    with patch("tfm_total.cli.Settings.load", return_value=settings(tmp_path)):
        assert main(["plan", "--database", "new_db"]) == 0
    assert "Base nueva: new_db" in capsys.readouterr().out


@pytest.mark.parametrize("failure", [None, RuntimeError, KeyboardInterrupt])
def test_all_adapters_share_override_and_cleanup(tmp_path, failure):
    config = replace(settings(tmp_path), resources_dir=tmp_path)
    write_env(config.env_file)
    original = config.env_file.read_bytes()
    (tmp_path / "reference_ids.json").write_text('{"yahoo": [], "fred": []}')
    paths = []
    modules = []

    def execute(runner, app, args, cwd=None, console=False):
        modules.append(app.module)
        assert runner.credentials.values["DB_NAME"] == "new_db"
        assert runner.environment(app)["PGDATABASE"] == "new_db"
        env = Path(cwd) / ".env" if cwd else runner.settings.env_file
        paths.append(env)
        assert dotenv_values(env)["DB_NAME"] == "new_db"
        assert env.stat().st_mode & 0o777 == 0o600
        if app.module == "tfm_etl_raw_to_clean":
            assert args == ["run", "--env-file", str(env), "--expect-database", "new_db"]
            if failure:
                raise failure()

    with (
        patch("tfm_total.cli.Settings.load", return_value=config),
        patch("tfm_total.cli.DatabaseBootstrap") as boot,
        patch("tfm_total.cli.ModelDatabase") as model,
        patch("tfm_total.pipeline.ModelDatabase"),
        patch.object(ApplicationRunner, "check"),
        patch.object(ApplicationRunner, "execute", autospec=True, side_effect=execute),
    ):
        admin = boot.return_value.connect_admin.return_value.__enter__.return_value
        admin.execute.return_value.fetchone.return_value = (True,)
        code = main(["run", "--database", "new_db", "--expect-database", "new_db"])
        assert code == (0 if failure is None else 130 if failure is KeyboardInterrupt else 1)
        assert boot.call_args.args[0].values["DB_NAME"] == "new_db"
        assert model.call_args.args[0].values["DB_NAME"] == "new_db"
        assert admin.execute.call_args.args[1] == ("new_db",)
    assert modules == ["tfm_data_collector", "tfm_etl_raw_to_clean"] + (
        ["tfm_datasets"] if failure is None else []
    )
    assert all(not path.exists() for path in paths)
    assert config.env_file.read_bytes() == original


def test_check_override_is_readonly(tmp_path):
    config = settings(tmp_path)
    write_env(config.env_file, include_name=False)
    with (
        patch("tfm_total.cli.Settings.load", return_value=config),
        patch("tfm_total.cli.DatabaseBootstrap") as boot,
    ):
        assert main(["check", "--database", "new_db", "--level", "1"]) == 0
        boot.return_value.connect_admin.assert_called_once_with(readonly=True)
        boot.return_value.create.assert_not_called()
