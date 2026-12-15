"""Archivo verificado de datasets; nunca elimina el origen antes de verificar la copia."""

import os
import hashlib
import shutil
from pathlib import Path

from .messages import announce


def inventory(root: Path) -> dict[str, str]:
    """Incluye archivos ocultos y directorios vacíos; rechaza enlaces y archivos especiales."""
    if root.is_symlink() or not root.is_dir():
        raise ValueError(f"No existe un directorio de datasets regular: {root}")
    result = {}
    for path in sorted(root.rglob("*")):
        name = path.relative_to(root).as_posix()
        if path.is_symlink():
            raise ValueError(f"No se archivarán enlaces simbólicos: {path}")
        if path.is_dir():
            result[name] = "directory"
        elif path.is_file():
            with path.open("rb") as stream:
                result[name] = hashlib.file_digest(stream, "sha256").hexdigest()
        else:
            raise ValueError(f"No se archivarán archivos especiales: {path}")
    return result


def archive_datasets(source: Path, destination: Path, record: dict[str, str]) -> None:
    """Copia sin sobrescribir, verifica SHA-256 y vacía únicamente el contenido copiado."""
    record.update(
        source=Path(os.path.relpath(source.resolve(), Path(__file__).resolve().parents[2])).as_posix(),
        destination=Path(os.path.relpath(destination.resolve(), Path(__file__).resolve().parents[2])).as_posix(),
        status="COPYING",
        cleanup_status="NOT_STARTED",
    )
    try:
        if source.is_symlink():
            raise ValueError("El origen no puede ser un enlace simbólico.")
        if destination.exists() or destination.is_symlink():
            raise FileExistsError(f"El destino ya existe: {destination}")
        source = source.resolve()
        destination = destination.resolve()
        if destination.is_relative_to(source) or source.is_relative_to(destination):
            raise ValueError("Origen y destino de datasets deben ser independientes.")
        expected = inventory(source)
        if not any(value != "directory" for value in expected.values()):
            raise ValueError("No hay archivos de datasets para guardar.")
        destination.parent.mkdir(parents=True, exist_ok=True)
        # copytree exige que el destino no exista: nunca mezcla ni sobrescribe copias.
        shutil.copytree(source, destination, symlinks=True)
        if inventory(destination) != expected or inventory(source) != expected:
            raise RuntimeError("La verificación de datasets ha fallado; se conserva el origen.")
        record["status"] = "VERIFIED"
        announce(f"DATASETS | Copia verificada: {destination}")
    except BaseException:
        record["status"] = "FAILED"
        raise

    record["cleanup_status"] = "RUNNING"
    try:
        # Se elimina solo el inventario verificado, no la carpeta raíz ni nuevas entradas.
        for name in sorted(expected, key=lambda name: len(Path(name).parts), reverse=True):
            path = source / name
            if expected[name] == "directory":
                path.rmdir()
            else:
                if path.is_symlink() or not path.is_file():
                    raise RuntimeError(f"El origen cambió durante la limpieza: {path}")
                with path.open("rb") as stream:
                    digest = hashlib.file_digest(stream, "sha256").hexdigest()
                if digest != expected[name]:
                    raise RuntimeError(f"El origen cambió durante la limpieza: {path}")
                path.unlink()
        record["cleanup_status"] = "COMPLETED"
        announce(f"DATASETS | Contenido original eliminado: {source}")
    except BaseException:
        record["cleanup_status"] = "FAILED"
        raise
