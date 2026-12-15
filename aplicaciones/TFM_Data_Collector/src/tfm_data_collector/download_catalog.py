"""Carga estricta del catálogo del estudio, sin red ni acceso a PostgreSQL.

El catálogo empaquetado es el predeterminado. Una ruta explícita lo sustituye
por completo; no se mezclan entradas silenciosamente. No almacena credenciales.
La CLI usa las entradas activas de las tres fuentes para la carga inicial.
"""

import json
from importlib.resources import files
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from tfm_data_collector.paths import application_path


class CatalogError(ValueError):
    """El catálogo no satisface el contrato de configuración."""


def _object(value: object, keys: set[str], location: str) -> dict:
    """Exige claves exactas para detectar erratas y opciones no implementadas."""
    if not isinstance(value, dict) or set(value) != keys:
        raise CatalogError(f"{location}: claves requeridas: {', '.join(sorted(keys))}.")
    return value


def _enabled(value: object, location: str) -> None:
    """Exige una bandera booleana explícita, sin convertir números o textos."""
    if type(value) is not bool:
        raise CatalogError(f"{location}: enabled debe ser booleano.")


def _unique_pairs(pairs: list[tuple[str, object]]) -> dict:
    """Evita que JSON oculte claves duplicadas mediante su último valor."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise CatalogError(f"Clave JSON duplicada: {key}.")
        result[key] = value
    return result


def validate_catalog(catalog: object) -> dict:
    """Valida fuentes, símbolos, activación y zona de la fecha corriente.

    No consulta calendarios ni el ETL. La versión 2 no contiene modalidades:
    Yahoo/FRED usan el corte fijo; WIKI conserva su universo completo. Las versiones antiguas
    se rechazan para evitar interpretar silenciosamente políticas obsoletas.
    """
    root = _object(
        catalog,
        {"schema_version", "timezone", "sources"},
        "catálogo",
    )
    if type(root["schema_version"]) is not int or root["schema_version"] != 2:
        raise CatalogError("schema_version debe ser 2.")
    if not isinstance(root["timezone"], str) or not root["timezone"]:
        raise CatalogError("timezone debe ser una zona IANA.")
    try:
        ZoneInfo(root["timezone"])
    except (ZoneInfoNotFoundError, ValueError) as error:
        raise CatalogError("timezone no reconocida.") from error
    sources = _object(root["sources"], {"yahoo", "fred", "wiki"}, "sources")
    for name, list_key in [("yahoo", "instruments"), ("fred", "series")]:
        source = _object(sources[name], {"enabled", list_key}, name)
        _enabled(source["enabled"], name)
        entries = source[list_key]
        if not isinstance(entries, list):
            raise CatalogError(f"{name}.{list_key} debe ser una lista.")
        seen = set()
        active = 0
        for entry in entries:
            keys = {"symbol", "enabled"}
            _object(entry, keys, f"{name}.{list_key}")
            _enabled(entry["enabled"], name)
            symbol = entry["symbol"]
            if (
                not isinstance(symbol, str)
                or not symbol
                or symbol != symbol.strip().upper()
                or any(char.isspace() for char in symbol)
            ):
                raise CatalogError(f"{name}: símbolo vacío o no canónico.")
            if symbol in seen:
                raise CatalogError(f"{name}: símbolo duplicado: {symbol}.")
            seen.add(symbol)
            active += int(entry["enabled"])
        if source["enabled"] and not active:
            raise CatalogError(f"{name}: fuente activa sin series activas.")
    wiki = _object(sources["wiki"], {"enabled", "dataset"}, "wiki")
    _enabled(wiki["enabled"], "wiki")
    if wiki["dataset"] != "WIKI/PRICES":
        raise CatalogError("WIKI solo admite WIKI/PRICES.")
    if not any(source["enabled"] for source in sources.values()):
        raise CatalogError("El catálogo debe activar al menos una fuente.")
    return root


def load_catalog(path: Path | None = None) -> dict:
    """Lee JSON UTF-8 empaquetado o una sustitución completa por ruta explícita.

    Raises:
        CatalogError: estructura o JSON inválidos.
        OSError: archivo externo ausente o no legible.
    """
    resource = (
        application_path(path)
        if path is not None
        else files("tfm_data_collector").joinpath("download_catalog.json")
    )
    try:
        value = json.loads(
            resource.read_text(encoding="utf-8"), object_pairs_hook=_unique_pairs
        )
    except (json.JSONDecodeError, UnicodeError) as error:
        raise CatalogError("El catálogo no es JSON UTF-8 válido.") from error
    return validate_catalog(value)
