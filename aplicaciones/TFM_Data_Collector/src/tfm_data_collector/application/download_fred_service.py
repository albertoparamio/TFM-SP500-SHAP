"""Descarga y archivo de instantáneas FRED completas.

Módulo conservado pendiente de integración CLI. Produce JSON; la importación
se realiza mediante FredRepository. El comando actual no invoca este servicio. Un archivo representa una consulta y todas sus páginas."""

import json
from datetime import UTC, date, datetime
from pathlib import Path
from uuid import uuid4

from tfm_data_collector.infrastructure.fred_provider import FredProvider
from tfm_data_collector.paths import application_path


class DownloadFredService:
    """Archiva una instantánea completa sin transformar valores ni fechas."""

    def __init__(self, provider: FredProvider, directory: Path) -> None:
        """Asocia el proveedor FRED y la carpeta directory de archivos JSON.

        No crea la carpeta ni hace peticiones hasta execute()."""
        self._provider = provider
        self._directory = application_path(directory)

    def execute(
        self, series_id: str, start: date, end: date, as_of: date | None = None
    ) -> Path:
        """Descarga una serie y devuelve la ruta de su instantánea JSON.

        Args:
            series_id: identificador FRED, normalizado por el proveedor.
            start: primera fecha de observación solicitada, inclusiva.
            end: última fecha de observación solicitada, inclusiva.
            as_of: fecha de versión FRED/ALFRED; None utiliza el valor del servidor.

        Returns:
            Path: JSON terminado con downloaded_at UTC; nombre con serie, fecha y UUID.

        Raises:
            ValueError: solicitud inválida.
            RuntimeError: fallo de FRED o paginación incoherente.
            OSError: fallo de escritura.

        Escribe primero un .part y lo renombra al terminar; limpia el .part en
        finally. No inserta en PostgreSQL ni reanuda páginas FRED interrumpidas."""
        payload = self._provider.fetch(series_id, start, end, as_of)
        received = datetime.now(UTC)
        payload["downloaded_at"] = received.isoformat()
        self._directory.mkdir(parents=True, exist_ok=True)
        filename = (
            f"{payload['series_id']}_{received:%Y%m%dT%H%M%S%fZ}_{uuid4().hex}.json"
        )
        path = self._directory / filename
        temporary = path.with_suffix(".part")
        try:
            with temporary.open("x", encoding="utf-8") as stream:
                json.dump(payload, stream, ensure_ascii=False, indent=2)
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)
        return path
