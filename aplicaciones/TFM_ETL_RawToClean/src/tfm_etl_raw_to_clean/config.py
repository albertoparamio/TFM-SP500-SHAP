"""Configuración explícita; no descubre ni reutiliza credenciales de otras aplicaciones."""

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from dotenv import dotenv_values
from psycopg.conninfo import make_conninfo

CUTOFF = date(2026, 10, 21)
WIKI_CUTOFF = date(2018, 12, 31)
RULE_VERSION = "raw-clean-1.0"


@dataclass(frozen=True)
class Settings:
    """Parámetros inmutables; la representación oculta la conexión y su contraseña."""

    dsn: str = field(repr=False)

    @classmethod
    def from_env_file(cls, path: Path) -> "Settings":
        """Lee exclusivamente el fichero indicado y exige todas las claves de conexión."""
        path = path.expanduser()
        if not path.is_absolute():
            path = Path(__file__).resolve().parents[2] / path
        if not path.is_file():
            raise ValueError(f"No existe el archivo de configuración: {path}")
        values = dotenv_values(path, interpolate=False)
        names = {
            "host": "DB_HOST",
            "port": "DB_PORT",
            "dbname": "DB_NAME",
            "user": "DB_USER",
            "password": "DB_PASSWORD",
        }
        missing = [key for key in names.values() if key not in values or values[key] is None]
        if missing:
            raise ValueError("Faltan parámetros: " + ", ".join(missing))
        return cls(make_conninfo(**{key: str(values[name]) for key, name in names.items()}))
