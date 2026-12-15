"""Restitución explícita de una copia Yahoo, sin contactar con la fuente."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class YahooRestoreResult:
    """Filas restituidas y ruta de la primera copia diaria conservada."""

    rows: int
    backup: Path


class RestoreYahooService:
    """Asegura una copia diaria antes de recuperar el instrumento."""

    def __init__(self, repository, archives):
        """Asocia repositorio y archivo histórico sin abrir conexiones."""
        self.repository = repository
        self.archives = archives

    def execute(self, symbol: str, backup: Path) -> YahooRestoreResult:
        """Valida antes de escribir; no elimina el archivo seleccionado ni el respaldo."""
        symbol = symbol.strip().upper()
        if not symbol:
            raise ValueError("Símbolo vacío.")
        self.repository.require_schema()
        snapshot = self.archives.read(backup)
        with self.repository.locked(symbol) as connection:
            previous = self.repository.read(connection, symbol)
            desired = self.repository.prepare_restore(snapshot, previous, symbol)
            previous_backup = self.archives.save(previous)
            rows = self.repository.restore(
                connection, symbol, desired, previous, previous_backup, self.archives
            )
        return YahooRestoreResult(rows, previous_backup)
