"""Rutas internas relativas a la raíz estable de la aplicación."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def resolve_path(value: str | Path) -> Path:
    path = Path(value).expanduser()
    return (path if path.is_absolute() else ROOT / path).resolve()

def relative_path(value: str | Path) -> str:
    return Path(os.path.relpath(resolve_path(value), ROOT)).as_posix()
