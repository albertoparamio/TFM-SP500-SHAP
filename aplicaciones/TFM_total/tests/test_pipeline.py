"""Pruebas de coordinación sin proveedores externos ni conexiones PostgreSQL."""

import json
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from tfm_total.cli import main
from tfm_total.config import Application, Credentials, Settings
from tfm_total.database import ModelDatabase
from tfm_total.pipeline import ApplicationRunner, Pipeline, Stage


def settings(tmp_path: Path) -> Settings:
    """Construye rutas locales sin dependencias de las aplicaciones instaladas."""

    def app(module: str) -> Application:
        """Devuelve un descriptor inerte para la prueba."""
        return Application(tmp_path / module, tmp_path / module / ".venv/bin/python", module)

    return Settings(
        tmp_path / ".env",
        tmp_path / "reports",
        app("tfm_data_collector"),
        app("tfm_etl_raw_to_clean"),
        app("tfm_datasets"),
        "batch",
        tmp_path / "lote.csv",
    )


def credentials() -> Credentials:
    """Proporciona valores ficticios que nunca se usan para conectar."""
    return Credentials(
        {
            "DB_NAME": "test",
            "DB_HOST": "testhost",
            "DB_PORT": "5432",
            "DB_USER": "testuser",
            "DB_PASSWORD": "secret",
        }
    )


def test_order_and_report(tmp_path: Path) -> None:
    """Las cuatro operaciones se ejecutan exactamente en orden y registran tiempos."""
    events: list[str] = []
    stages = [
        Stage(name, lambda n=name: events.append(n)) for name in ["raw", "clean", "model", "motor"]
    ]
    result = json.loads(Pipeline(stages, tmp_path).run().read_text())
    assert events == ["raw", "clean", "model", "motor"]
    assert result["status"] == "COMPLETED"
    assert all(s["seconds"] >= 0 for s in result["stages"])


@pytest.mark.parametrize("position", range(4))
def test_stop_on_failure(tmp_path: Path, position: int) -> None:
    """Un fallo en cualquier posición impide iniciar las etapas posteriores."""
    actions = [Mock() for _ in range(4)]
    actions[position].side_effect = RuntimeError("contraseña no debe guardarse")
    with pytest.raises(RuntimeError):
        Pipeline([Stage(str(i), a) for i, a in enumerate(actions)], tmp_path).run()
    assert [a.call_count for a in actions] == [int(i <= position) for i in range(4)]
    report = next(tmp_path.glob("*.json")).read_text()
    assert json.loads(report)["status"] == "FAILED"
    assert "contraseña" not in report


def test_cancel_report(tmp_path: Path) -> None:
    """La interrupción queda diferenciada del éxito y de un error ordinario."""
    action = Mock(side_effect=KeyboardInterrupt)
    with pytest.raises(KeyboardInterrupt):
        Pipeline([Stage("raw", action)], tmp_path).run()
    assert json.loads(next(tmp_path.glob("*.json")).read_text())["status"] == "INTERRUPTED"


def test_shared_database_and_real_guard(tmp_path: Path) -> None:
    """Todas las variables PG se sustituyen y la base histórica se rechaza sin conectar."""
    runner = ApplicationRunner(settings(tmp_path), credentials())
    with patch.dict("os.environ", {"PGDATABASE": "real", "PGSERVICE": "otra"}):
        env = runner.environment(runner.settings.motor)
    assert env["PGDATABASE"] == "test"
    assert "PGSERVICE" not in env
    with pytest.raises(ValueError):
        ModelDatabase(credentials(), "tfm_sp500_shap")
    with pytest.raises(ValueError):
        ModelDatabase(credentials(), "otro_destino")


def test_adapters_use_same_target_and_batch(tmp_path: Path) -> None:
    """Los adaptadores respetan entorno común, destino explícito y lote solicitado."""
    config = replace(settings(tmp_path), resources_dir=tmp_path)
    (tmp_path / "reference_ids.json").write_text(
        json.dumps({"yahoo": [{"symbol": "SPY", "id": 1}], "fred": [{"symbol": "T10Y2Y", "id": 3}]})
    )
    config.env_file.write_text("DB_NAME=test\nDB_PASSWORD=secret\n")
    runner = ApplicationRunner(config, credentials())
    seen: list[Path] = []

    def collect(app: Application, args: list[str], cwd: Path) -> None:
        """Comprueba la copia privada durante la vida del directorio temporal."""
        assert args[0] == "download"
        assert args[1] == "--source"
        assert (cwd / ".env").read_bytes() == config.env_file.read_bytes()
        assert (cwd / ".env").stat().st_mode & 0o777 == 0o600
        seen.append(cwd)

    with (
        patch.object(runner, "execute", side_effect=collect),
        patch("tfm_total.pipeline.ModelDatabase") as database,
    ):
        runner.collector()
        assert database.return_value.prepare_identifier.call_count == 2
        assert database.return_value.verify_identifier.call_count == 2
        database.return_value.finish_identifiers.assert_called_once()
    assert not seen[0].exists()
    with patch.object(runner, "execute") as execute:
        runner.etl()
        assert execute.call_args.args[1][-2:] == ["--expect-database", "test"]
        runner.motor()
        assert execute.call_args.args[1] == ["batch", str(config.motor_csv)]
        assert execute.call_args.kwargs["console"] is True


def test_default_plan_does_not_connect() -> None:
    """La entrada predeterminada funciona sin secretos y no abre conexiones."""
    with patch("tfm_total.cli.Credentials.load") as load, patch("psycopg.connect") as connect:
        assert main([]) == 0
    load.assert_not_called()
    connect.assert_not_called()


def test_child_failure_propagates(tmp_path: Path) -> None:
    """Un código de salida no cero del proceso hijo nunca se considera éxito."""
    runner = ApplicationRunner(settings(tmp_path), credentials())
    with patch("subprocess.Popen") as popen:
        popen.return_value.wait.return_value = 7
        with pytest.raises(RuntimeError, match="código 7"):
            runner.motor()
