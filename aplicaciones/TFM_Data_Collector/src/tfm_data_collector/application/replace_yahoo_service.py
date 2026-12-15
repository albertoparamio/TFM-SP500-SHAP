"""Descarga completa, comparación, respaldo y sustitución Yahoo."""

from dataclasses import dataclass
from pathlib import Path
from zipfile import BadZipFile

from tfm_data_collector.infrastructure.yahoo_snapshot import compare_and_backup
from tfm_data_collector.infrastructure.yahoo_temporary_archive import (
    YahooTemporaryArchive,
)


@dataclass(frozen=True)
class YahooDownloadResult:
    """Resultado confirmado; diferencia igualdad de sustitución de filas."""

    status: str
    rows: int
    backup: Path | None
    cleanup_warning: str | None = None


class ReplaceYahooService:
    """Mantiene el bloqueo durante toda la operación; no aplica calendarios ni ETL."""

    def __init__(self, provider, repository, archives, temporary_archive=None):
        """Asocia proveedor, persistencia y archivos; no descarga hasta execute()."""
        self.provider = provider
        self.repository = repository
        self.archives = archives
        self.temporary_archive = temporary_archive

    def execute(self):
        """Confirma o descarta bajo bloqueo; conserva evidencia ante cualquier fallo."""
        self.repository.require_schema()
        symbol = self.provider.symbol
        with self.repository.locked(symbol) as connection:
            temporary = self.provider.download_to_temporary(self.temporary_archive)
            previous = self.repository.read(connection, symbol)
            prepared = compare_and_backup(symbol, temporary, previous, self.archives)
            if prepared.status == "unchanged":
                rows = 0
            else:
                metadata = self.provider.fetch_metadata()
                rows = self.repository.replace(
                    connection,
                    symbol,
                    temporary,
                    previous,
                    prepared.backup,
                    self.archives,
                    metadata,
                )
            warning = self._cleanup(temporary)
            return YahooDownloadResult(prepared.status, rows, prepared.backup, warning)

    @staticmethod
    def _cleanup(temporary):
        """Un fallo de limpieza posterior al éxito no se presenta como fallo SQL."""
        try:
            manifest, _ = YahooTemporaryArchive.read(temporary)
            if (
                temporary.name != "download.zip"
                or temporary.parent.name != manifest["operation_id"]
            ):
                return "Temporal conservado: ruta distinta de la operación."
            temporary.unlink()
            temporary.parent.rmdir()
        except (OSError, ValueError, KeyError, TypeError, BadZipFile, EOFError):
            return "Operación completada; no se pudo limpiar el temporal."
        return None
