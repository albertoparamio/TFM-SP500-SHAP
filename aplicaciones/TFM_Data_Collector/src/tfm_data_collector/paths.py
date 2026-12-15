"""Rutas locales de la aplicación, independientes del directorio de trabajo."""

import os
from pathlib import Path


def application_root() -> Path:
    """Raíz del checkout o TFM_COLLECTOR_ROOT absoluto para otra instalación."""
    configured = os.environ.get("TFM_COLLECTOR_ROOT")
    if configured:
        root = Path(configured).expanduser()
        if not root.is_absolute():
            raise ValueError("TFM_COLLECTOR_ROOT debe ser una ruta absoluta.")
        return root.resolve()
    root = Path(__file__).resolve().parents[2]
    if not (root / "pyproject.toml").is_file():
        raise ValueError("Configure TFM_COLLECTOR_ROOT para esta instalación.")
    return root


def application_path(value: str | Path) -> Path:
    """Resuelve rutas relativas respecto a la raíz; conserva destinos absolutos."""
    path = Path(value).expanduser()
    return (path if path.is_absolute() else application_root() / path).resolve()


def configuration_path() -> Path:
    """Archivo externo explícito o .env en la raíz; nunca busca en cwd."""
    return application_path(os.environ.get("TFM_COLLECTOR_ENV_FILE") or ".env")
