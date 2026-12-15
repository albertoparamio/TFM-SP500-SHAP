"""Niveles acumulativos sin conexiones, descargas ni creación real de bases."""

import json
from dataclasses import replace
from unittest.mock import Mock, patch

import pytest
from test_pipeline import credentials, settings

from tfm_total.cli import main
from tfm_total.config import Credentials, Settings
from tfm_total.pipeline import ApplicationRunner


@pytest.fixture(autouse=True)
def forbid_external_operations():
    with (
        patch("psycopg.connect", side_effect=AssertionError("Conexión real prohibida")),
        patch("subprocess.Popen", side_effect=AssertionError("Proceso real prohibido")),
    ):
        yield


@pytest.mark.parametrize("command", ["plan", "check", "run"])
@pytest.mark.parametrize("value", ["0", "7", "-1", "3.5", "abc", None])
def test_invalid_level_before_config(command, value):
    args = [command, "--level"] + ([] if value is None else [value])
    with patch("tfm_total.cli.Settings.load") as load, pytest.raises(SystemExit) as error:
        main(args)
    assert error.value.code == 2
    load.assert_not_called()


@pytest.mark.parametrize("level", range(1, 6))
def test_plan(level, tmp_path, capsys):
    with patch("tfm_total.cli.Settings.load", return_value=settings(tmp_path)):
        assert main(["plan", "--level", str(level)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert f"Fases solicitadas: 1–{level}" in lines
    assert len([line for line in lines if line[:1].isdigit()]) == level


@pytest.mark.parametrize("level", [None, 1, 2, 3, 4, 5])
@pytest.mark.parametrize("command", ["check", "run"])
def test_cli_levels(command, level, tmp_path):
    requested = level or 5
    events = []
    config = settings(tmp_path)
    with (
        patch("tfm_total.cli.Settings.load", return_value=config),
        patch("tfm_total.cli.Credentials.load", return_value=credentials()),
        patch("tfm_total.cli.DatabaseBootstrap") as boot,
        patch.object(ApplicationRunner, "check") as check,
        patch.object(ApplicationRunner, "collector", side_effect=lambda: events.append("RAW")),
        patch.object(ApplicationRunner, "etl", side_effect=lambda: events.append("CLEAN")),
        patch.object(ApplicationRunner, "motor", side_effect=lambda: events.append("datasets")),
        patch("tfm_total.cli.ModelDatabase") as database,
    ):
        database.return_value.calculate.side_effect = lambda: events.append("MODEL")
        boot.return_value.create.side_effect = lambda _: events.append("BD")
        admin = boot.return_value.connect_admin.return_value.__enter__.return_value
        admin.execute.return_value.fetchone.return_value = (True,)
        args = [command, "--expect-database", "test"]
        if level is not None:
            args += ["--level", str(level)]
        assert main(args) == 0
        check.assert_called_once_with(level=requested, from_level=1)
        if command == "check":
            boot.return_value.connect_admin.assert_called_once_with(readonly=True)
            boot.return_value.check.assert_called_once_with(admin)
            boot.return_value.create.assert_not_called()
            assert events == []
            assert not config.reports_dir.exists()
        else:
            assert events == ["BD", "RAW", "CLEAN", "MODEL", "datasets"][:requested]
            report = json.loads(next(config.reports_dir.glob("*.json")).read_text())
            assert report["level"] == requested
            assert report["status"] == "COMPLETED"
            assert len(report["stages"]) == requested
            assert report["requested_stages"] == [s["name"] for s in report["stages"]]
            assert all(s["status"] == "COMPLETED" for s in report["stages"])


@pytest.mark.parametrize("level", range(1, 6))
def test_required_environments(level, tmp_path):
    config = settings(tmp_path)
    config = replace(config, resources_dir=tmp_path)
    for app in [config.collector, config.etl, config.motor]:
        (app.project / "src" / app.module).mkdir(parents=True)
        app.python.parent.mkdir(parents=True)
        app.python.touch()
    catalog = config.collector.project / "src/tfm_data_collector/download_catalog.json"
    catalog.write_text(
        json.dumps(
            {
                "sources": {
                    "yahoo": {"enabled": True, "instruments": []},
                    "fred": {"enabled": True, "series": []},
                    "wiki": {"enabled": True},
                }
            }
        )
    )
    (tmp_path / "reference_ids.json").write_text('{"yahoo": [], "fred": []}')
    runner = ApplicationRunner(config, credentials())
    with patch(
        "subprocess.run",
        side_effect=lambda cmd, **kw: Mock(
            returncode=0, stdout="3.13" if cmd[0] == str(config.collector.python) else "3.12"
        ),
    ) as probe:
        if level == 5:
            with pytest.raises(ValueError, match="tfm-datasets"):
                runner.check(level)
            (config.motor.python.parent / "tfm-datasets").touch()
            with pytest.raises(ValueError, match="CSV"):
                runner.check(level)
            config.motor_csv.touch()
            probe.reset_mock()
        runner.check(level)
        assert probe.call_count == {1: 0, 2: 1, 3: 2, 4: 2, 5: 3}[level]
    if level == 1:
        catalog.unlink()
        runner.check(level)
    else:
        catalog.write_text('{"sources": {"yahoo": {"enabled": false, "instruments": []}}}')
        with (
            patch("subprocess.run", return_value=Mock(returncode=0, stdout="3.13")),
            pytest.raises(ValueError, match="catálogo"),
        ):
            runner.check(2)


def test_level_one_configuration_and_keys(tmp_path):
    config = tmp_path / "minimal.toml"
    config.write_text('env_file=".env"\nreports_dir="reports"\n')
    assert Settings.load(config, level=1).env_file == tmp_path / ".env"
    env = tmp_path / ".env"
    env.write_text("\n".join(f"{key}={value}" for key, value in credentials().values.items()))
    assert Credentials.load(env, level=1).values["DB_NAME"] == "test"
    for level in range(2, 6):
        with pytest.raises(ValueError, match="FRED_API_KEY"):
            Credentials.load(env, level=level)
    with pytest.raises(KeyError):
        Settings.load(config)


@pytest.mark.parametrize("level", range(1, 6))
def test_lock_still_required(level, tmp_path):
    with (
        patch("tfm_total.cli.Settings.load", return_value=settings(tmp_path)),
        patch("tfm_total.cli.Credentials.load", return_value=credentials()),
        patch.object(ApplicationRunner, "check"),
        patch("tfm_total.cli.DatabaseBootstrap") as boot,
    ):
        admin = boot.return_value.connect_admin.return_value.__enter__.return_value
        admin.execute.return_value.fetchone.return_value = (False,)
        assert main(["run", "--expect-database", "test", "--level", str(level)]) == 1
        boot.return_value.create.assert_not_called()
