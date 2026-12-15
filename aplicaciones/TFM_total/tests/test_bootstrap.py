"""Pruebas previas a la creación; no requieren PostgreSQL."""

import hashlib
import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from tfm_total.bootstrap import DatabaseBootstrap
from tfm_total.config import Credentials


def bootstrap(tmp_path: Path, name: str = "test_new") -> DatabaseBootstrap:
    """Construye una preparación con credenciales ficticias y recursos temporales."""
    return DatabaseBootstrap(Credentials({"DB_NAME": name}), name, tmp_path)


@pytest.mark.parametrize(
    "name", ["postgres", "template0", "template1", "tfm_sp500_shap", "", "x" * 64]
)
def test_reserved_database_rejected(tmp_path: Path, name: str) -> None:
    """Nombres peligrosos se rechazan sin llegar a abrir una conexión."""
    with pytest.raises(ValueError):
        bootstrap(tmp_path, name)


def test_modified_asset_rejected(tmp_path: Path) -> None:
    """Un SQL alterado impide crear la base, antes de enviar cualquier consulta."""
    (tmp_path / "schema.sql").write_text("select 1")
    (tmp_path / "bootstrap_manifest.json").write_text(
        json.dumps({"sha256": {"schema.sql": hashlib.sha256(b"select 2").hexdigest()}})
    )
    admin = Mock()
    with pytest.raises(ValueError, match="auditada"):
        bootstrap(tmp_path).create(admin)
    admin.execute.assert_not_called()


def test_existing_database_never_recreated(tmp_path: Path) -> None:
    """El control de existencia se realiza antes del CREATE y no hay DROP automático."""
    (tmp_path / "bootstrap_manifest.json").write_text(json.dumps({"sha256": {}}))
    admin = Mock()
    admin.execute.side_effect = [
        Mock(fetchone=lambda: ("postgres",)),
        Mock(fetchone=lambda: (160000,)),
        Mock(fetchone=lambda: (True,)),
        Mock(fetchone=lambda: (1,)),
    ]
    with pytest.raises(ValueError, match="ya existe"):
        bootstrap(tmp_path).create(admin)
    assert admin.execute.call_count == 4


@pytest.mark.parametrize("fail", [False, True])
def test_cli_prepares_before_loading(tmp_path: Path, fail: bool) -> None:
    """La preparación es la primera etapa; si falla no empieza ninguna descarga."""
    from unittest.mock import patch

    from tfm_total.cli import main
    from tfm_total.pipeline import Stage

    settings = Mock(reports_dir=tmp_path, resources_dir=tmp_path, maintenance_database="postgres")
    events: list[str] = []

    def prepare(admin: Mock) -> None:
        """Simula la preparación y permite inyectar un fallo antes de las cargas."""
        events.append("prepare")
        if fail:
            raise ValueError("fallo de preparación")

    with (
        patch("tfm_total.cli.Settings.load", return_value=settings),
        patch("tfm_total.cli.Credentials.load", return_value=Credentials({"DB_NAME": "test"})),
        patch("tfm_total.cli.DatabaseBootstrap") as boot,
        patch("tfm_total.cli.ApplicationRunner") as runner,
    ):
        boot.return_value.connect_admin.return_value.__enter__.return_value.execute.return_value.fetchone.return_value = (
            True,
        )
        boot.return_value.create.side_effect = prepare
        runner.return_value.stages.return_value = [Stage("raw", lambda: events.append("raw"))]
        code = main(["run", "--expect-database", "test"])
    assert events == (["prepare"] if fail else ["prepare", "raw"])
    assert code == (1 if fail else 0)
