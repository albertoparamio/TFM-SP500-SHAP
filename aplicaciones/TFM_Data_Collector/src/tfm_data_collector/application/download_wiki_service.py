"""Descarga paginada WIKI con archivo previo e importación reanudable.

Cada carpeta identifica una instantánea. El bloqueo fcntl requiere Unix.
La página archivada es el punto de recuperación; el commit PostgreSQL
confirma conjuntamente su cabecera, filas y recuento."""

import fcntl
import hashlib
import json
import os
import time
from datetime import UTC, datetime
from uuid import uuid4

from tfm_data_collector.infrastructure.wiki_provider import validate_page
from tfm_data_collector.paths import application_path


def write_archive(path, payload):
    """Serializa payload a JSON UTF-8 y devuelve los bytes archivados.

    Args:
        path: Path destino, cuya carpeta debe existir.
        payload: contenido serializable; NaN e infinitos no están permitidos.

    Escribe un .tmp, hace flush/fsync del archivo y lo renombra a path.
    El renombrado puede sustituir un destino existente; el llamante protege
    la carpeta con bloqueo. No hace fsync del directorio. Propaga errores de
    serialización y de E/S; un fallo puede dejar el temporal para diagnóstico."""
    path = application_path(path)
    data = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode()
    temporary = path.with_suffix(".tmp")
    with temporary.open("wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)
    return data


class DownloadWikiService:
    """Archiva e importa páginas. Reanuda sin repetir filas confirmadas."""

    def __init__(self, provider, repository, output, delay=0.7):
        """Asocia provider, repository, output y la pausa delay entre páginas.

        provider expone fetch_page(cursor); repository expone start, import_page
        y finish. output se convierte a Path. delay se expresa en segundos
        (por defecto 0.7); no es un limitador global de peticiones."""
        self.provider = provider
        self.repository = repository
        self.output = application_path(output)
        self.delay = delay

    def execute(self, resume=None):
        """Inicia una instantánea o continúa la carpeta indicada en resume.

        Args:
            resume: ruta con manifest.json y páginas guardadas; None crea un UUID.

        Returns:
            Path: carpeta absoluta de la descarga completada.

        Raises:
            ValueError: falta el manifiesto o estructura archivada inválida.
            RuntimeError: carpeta bloqueada por otro proceso o fallo de proveedor.
            OSError: fallo de archivos; SQLAlchemyError si falla persistencia.

        Imprime la ruta para reanudar. Usa flock exclusivo no bloqueante durante
        _run; se libera al salir incluso si hay error. No borra archivos fallidos."""
        if resume is None:
            run_id = str(uuid4())
            directory = self.output.resolve() / run_id
            directory.mkdir(parents=True)
            write_archive(
                directory / "manifest.json",
                {
                    "source": "WIKI/PRICES",
                    "download_id": run_id,
                    "started_at": datetime.now(UTC).isoformat(),
                },
            )
        else:
            directory = application_path(resume)
            if not (directory / "manifest.json").is_file():
                raise ValueError("La carpeta no contiene manifest.json.")
        print(f"Archivo WIKI: {directory}", flush=True)
        print(f'Para reanudar: --wiki-resume "{directory}"', flush=True)
        with (directory / ".lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise RuntimeError("Otra descarga está usando esta carpeta.") from None
            return self._run(directory)

    def _run(self, directory):
        """Recorre páginas archivadas y continúa desde el último cursor disponible.

        Args:
            directory: carpeta bloqueada que contiene el manifiesto WIKI/PRICES.

        Returns:
            Path: la misma carpeta cuando next_cursor_id es None.

        Comprueba numeración consecutiva desde cero, cursores encadenados,
        columnas estables y ausencia de ciclos. Archiva cada respuesta JSON antes
        de validarla; importa con SHA-256 de los bytes. Reproduce las páginas ya
        importadas sin duplicarlas y marca complete al alcanzar el final.
        Los errores estructurales, de red o base de datos se propagan. No valida
        la continuidad temporal, unicidad ticker/fecha ni cobertura económica."""
        manifest = json.loads((directory / "manifest.json").read_text())
        if manifest["source"] != "WIKI/PRICES":
            raise ValueError("Origen del archivo incorrecto.")
        self.repository.start(manifest, directory)
        run_id = manifest["download_id"]
        cursor = None
        seen = set()
        expected_columns = None
        files = sorted(directory.glob("page_*.json"))
        for number, path in enumerate(files):
            if path.name != f"page_{number:06d}.json":
                raise ValueError("Faltan páginas en el archivo WIKI.")
        number = 0
        total = 0
        while True:
            path = directory / f"page_{number:06d}.json"
            if number < len(files):
                data = path.read_bytes()
                envelope = json.loads(data)
            else:
                if number:
                    time.sleep(self.delay)
                response = self.provider.fetch_page(cursor)
                envelope = {
                    "received_at": datetime.now(UTC).isoformat(),
                    "request_cursor": cursor,
                    "response": response,
                }
                # Conservar la respuesta incluso si falla la validación posterior.
                data = write_archive(path, envelope)
            if envelope["request_cursor"] != cursor:
                raise ValueError("La secuencia de cursores del archivo es incorrecta.")
            columns, rows, next_cursor = validate_page(envelope["response"])
            if expected_columns is not None and columns != expected_columns:
                raise ValueError("Las columnas cambiaron entre páginas.")
            expected_columns = columns
            if next_cursor is not None and next_cursor in seen:
                raise ValueError("Nasdaq devolvió un cursor repetido.")
            if next_cursor is not None:
                seen.add(next_cursor)
            if next_cursor is None and number + 1 < len(files):
                raise ValueError("Hay páginas después del final de la descarga.")
            inserted = self.repository.import_page(
                run_id, number, envelope, hashlib.sha256(data).hexdigest()
            )
            total += len(rows)
            print(
                f"Página {number + 1}: {len(rows)} filas; nuevas: {inserted}. Total: {total}",
                flush=True,
            )
            if next_cursor is None:
                self.repository.finish(run_id)
                print(f"WIKI completado: {total} filas. Descarga: {run_id}")
                return directory
            cursor = next_cursor
            number += 1
