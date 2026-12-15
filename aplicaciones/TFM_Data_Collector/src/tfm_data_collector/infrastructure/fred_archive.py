"""Primera copia diaria FRED en ZIP, verificada y sin sobrescritura."""

import json
import os
from datetime import UTC, date, datetime
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile

from tfm_data_collector.paths import application_path


def normalize(value):
    """Convierte fechas SQL a ISO reversible; conserva valores originales y JSON."""

    def encode(item):
        """Representa fechas SQL en ISO sin alterar valores originales."""
        if isinstance(item, datetime) and item.utcoffset() is not None:
            return item.astimezone(UTC).isoformat()
        if isinstance(item, (date, datetime)):
            return item.isoformat()
        raise TypeError(f"Tipo de respaldo FRED no soportado: {type(item).__name__}")

    return json.loads(
        json.dumps(value, default=encode, ensure_ascii=False, allow_nan=False)
    )


def canonical(value):
    """Serializa para verificar la copia íntegra, sin calcular hashes."""
    return json.dumps(
        normalize(value),
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def sync_directory(path):
    """Confirma la publicación del nombre de archivo en el directorio Linux."""
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


class FredHistoricalArchive:
    """Conserva SERIE/SERIE_YYMMDD.zip, fecha local; reutiliza la primera del día."""

    def __init__(self, directory=None):
        """Selecciona el directorio sin crear archivos ni abrir conexiones."""
        self.directory = application_path(
            directory if directory is not None else "data/fred/historicos"
        )

    def save(self, snapshot):
        """Valida raw, escribe/relee un parcial y publica sin sobrescribir otra copia."""
        from tfm_data_collector.infrastructure.fred_repository import FredRepository

        snapshot = normalize(snapshot)
        symbol = FredRepository.symbol(snapshot["series"]["series_id"])
        FredRepository.prepare_snapshot(snapshot, symbol)
        folder = self.directory / symbol
        folder.mkdir(parents=True, exist_ok=True)
        final = folder / f"{symbol}_{datetime.now():%y%m%d}.zip"
        if final.exists():
            self.verify_daily(final, symbol)
            return final
        partial = folder / f"{uuid4().hex}.partial"
        manifest = {
            "format_version": 1,
            "kind": "fred_raw_snapshot",
            "series_id": symbol,
            "row_count": len(snapshot["observations"]),
        }
        with partial.open("xb") as stream:
            with ZipFile(stream, "w", compression=ZIP_DEFLATED) as archive:
                archive.writestr("manifest.json", canonical(manifest))
                archive.writestr("data.json", canonical(snapshot))
            stream.flush()
            os.fsync(stream.fileno())
        if self.read(partial) != snapshot:
            raise ValueError("La copia FRED no coincide con raw.")
        try:
            os.link(partial, final)
        except FileExistsError:
            self.verify_daily(final, symbol)
        partial.unlink()
        sync_directory(folder)
        sync_directory(self.directory)
        return final

    @staticmethod
    def read(path):
        """Verifica formato, CRC, identidad, filas y coherencia del ZIP; no extrae archivos."""
        from tfm_data_collector.infrastructure.fred_repository import FredRepository

        with ZipFile(application_path(path)) as archive:
            if sorted(archive.namelist()) != ["data.json", "manifest.json"]:
                raise ValueError("Archivo histórico FRED inesperado.")
            manifest = json.loads(archive.read("manifest.json"))
            snapshot = json.loads(archive.read("data.json"))
        if (
            manifest.get("format_version") != 1
            or manifest.get("kind") != "fred_raw_snapshot"
        ):
            raise ValueError("Formato histórico FRED no soportado.")
        symbol = manifest["series_id"]
        if manifest["row_count"] != len(snapshot["observations"]):
            raise ValueError("Recuento histórico FRED incoherente.")
        FredRepository.prepare_snapshot(snapshot, symbol)
        return snapshot

    def verify_daily(self, path, symbol):
        """Verifica que la primera copia diaria sea legible y de la serie solicitada."""
        snapshot = self.read(path)
        if snapshot["series"]["series_id"] != symbol:
            raise ValueError("La copia diaria corresponde a otra serie FRED.")
