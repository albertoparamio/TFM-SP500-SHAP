"""Temporales Yahoo verificables, sin pickle ni acceso a PostgreSQL.

Formato v1: ZIP con manifest.json y data.json. Los valores llevan etiquetas
de tipo: enteros decimales y flotantes hexadecimales evitan redondeos. No es
un archivo de restitución histórica: este ZIP representa la descarga temporal.
"""

import json
import os
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
import pandas as pd
from pandas.testing import assert_frame_equal

from tfm_data_collector.paths import application_path


def _encode(value):
    """Codifica escalares sin descartar nulos, infinitos ni precisión."""
    if value is None:
        return ["none"]
    if value is pd.NA:
        return ["na"]
    if value is pd.NaT:
        return ["nat"]
    if isinstance(value, (bool, np.bool_)):
        return ["bool", bool(value)]
    if isinstance(value, (int, np.integer)):
        return ["int", str(value)]
    if isinstance(value, (float, np.floating)):
        return ["float", float(value).hex()]
    if isinstance(value, str):
        return ["str", value]
    raise TypeError(f"Tipo no representable sin pérdida: {type(value).__name__}")


def _decode(value):
    """Recupera únicamente tipos explícitos; nunca ejecuta código del archivo."""
    tag, *args = value
    if tag in {"none", "na", "nat"} and not args:
        return {"none": None, "na": pd.NA, "nat": pd.NaT}[tag]
    if len(args) != 1:
        raise ValueError("Valor temporal inválido.")
    if tag == "int":
        return int(args[0])
    if tag == "float":
        return float.fromhex(args[0])
    if tag == "str" and isinstance(args[0], str):
        return args[0]
    if tag == "bool" and type(args[0]) is bool:
        return args[0]
    raise ValueError("Etiqueta de valor temporal inválida.")


def _json(value):
    """Serializa UTF-8 determinista, sin números JSON no estándar."""
    return json.dumps(
        value,
        ensure_ascii=False,
        allow_nan=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")


class YahooTemporaryArchive:
    """Escribe y relee cada descarga en un directorio de operación exclusivo."""

    def __init__(self, directory: Path | None = None):
        """Selecciona data/yahoo/temporales o una ruta explícita para pruebas."""
        self.directory = application_path(
            directory if directory is not None else "data/yahoo/temporales"
        )

    def save(self, symbol: str, history: pd.DataFrame, request: dict) -> Path:
        """Publica download.zip solo después de verificar su lectura exacta.

        Las filas no se ordenan, eliminan ni filtran. Se requieren etiquetas de
        columna únicas de texto y un índice temporal válido con zona. Tipos no
        soportados provocan error explícito. Un fallo de E/S puede dejar .partial;
        no se borra evidencia ni se anuncia como una descarga verificada.
        """
        if not isinstance(history.index, pd.DatetimeIndex):
            raise TypeError("El histórico debe tener un índice temporal.")
        if history.index.tz is None or history.index.hasnans:
            raise ValueError("El índice debe tener zona horaria y fechas válidas.")
        if not history.columns.is_unique or not all(
            isinstance(c, str) for c in history.columns
        ):
            raise ValueError("Se requieren nombres de columna únicos de texto.")
        columns = list(history.columns)
        data = _json(
            {
                "index": [v.isoformat() for v in history.index],
                "columns": [[_encode(v) for v in history[c].array] for c in columns],
            }
        )
        operation = uuid4().hex
        manifest = {
            "format_version": 1,
            "kind": "yahoo_temporary",
            "operation_id": operation,
            "symbol": symbol,
            "received_at": datetime.now(UTC).isoformat(),
            "request": request,
            "row_count": len(history),
            "columns": columns,
            "dtypes": [str(history[c].dtype) for c in columns],
            "index_name": history.index.name,
            "columns_name": history.columns.name,
            "timezone": str(history.index.tz),
            "index_unit": history.index.unit,
        }
        folder = self.directory / operation
        folder.mkdir(parents=True, exist_ok=False)
        partial = folder / "download.zip.partial"
        with partial.open("xb") as stream:
            with ZipFile(stream, "w", compression=ZIP_DEFLATED) as archive:
                archive.writestr("manifest.json", _json(manifest))
                archive.writestr("data.json", data)
            stream.flush()
            os.fsync(stream.fileno())
        recovered_manifest, recovered = self.read(partial)
        if recovered_manifest != manifest:
            raise ValueError("El manifiesto escrito no coincide con el original.")
        assert_frame_equal(history, recovered, check_exact=True, check_freq=False)
        final = folder / "download.zip"
        partial.rename(final)
        return final

    @staticmethod
    def read(path: Path) -> tuple[dict, pd.DataFrame]:
        """Comprueba CRC, estructura y recuento y reconstruye los datos.

        Los manifiestos antiguos siguen siendo legibles; su hash ya no se usa.
        """
        with ZipFile(application_path(path)) as archive:
            if sorted(archive.namelist()) != ["data.json", "manifest.json"]:
                raise ValueError("Contenido ZIP inesperado.")
            manifest = json.loads(archive.read("manifest.json"))
            data = archive.read("data.json")
        return manifest, YahooTemporaryArchive.decode(manifest, data)

    @staticmethod
    def decode(manifest: dict, data: bytes) -> pd.DataFrame:
        """Reconstruye y verifica el mismo contenido desde archivo o PostgreSQL."""
        if manifest["format_version"] != 1 or manifest["kind"] != "yahoo_temporary":
            raise ValueError("Formato temporal no soportado.")
        payload = json.loads(data)
        names, types = manifest["columns"], manifest["dtypes"]
        if len(set(names)) != len(names) or not all(isinstance(n, str) for n in names):
            raise ValueError("Columnas inválidas.")
        if not len(names) == len(types) == len(payload["columns"]):
            raise ValueError("Estructura de columnas incoherente.")
        count = manifest["row_count"]
        if len(payload["index"]) != count or any(
            len(c) != count for c in payload["columns"]
        ):
            raise ValueError("Recuento de filas incoherente.")
        index = (
            pd.DatetimeIndex(pd.to_datetime(payload["index"], utc=True))
            .tz_convert(manifest["timezone"])
            .rename(manifest["index_name"])
        )
        if "index_unit" in manifest:
            index = index.as_unit(manifest["index_unit"])
        frame = pd.DataFrame(index=index)
        for name, dtype, values in zip(names, types, payload["columns"], strict=True):
            # Dtypes escalares explícitos; ninguna conversión silenciosa de extras.
            if dtype not in {
                "object",
                "bool",
                "boolean",
                "string",
                "str",
                "float64",
                "float32",
                "Float64",
                "Float32",
                "int64",
                "int32",
                "int16",
                "int8",
                "uint64",
                "uint32",
                "uint16",
                "uint8",
                "Int64",
                "Int32",
                "Int16",
                "Int8",
                "UInt64",
                "UInt32",
                "UInt16",
                "UInt8",
            }:
                raise TypeError(f"Tipo de columna no soportado: {dtype}")
            frame[name] = pd.array([_decode(v) for v in values], dtype=dtype)
        frame.columns.name = manifest["columns_name"]
        return frame
