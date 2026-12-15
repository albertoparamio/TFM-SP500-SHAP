"""Coordina la carga inicial de las tres fuentes sin ETL ni acceso a otras capas."""

import json
import time
from datetime import UTC, date, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from tfm_data_collector.infrastructure.wiki_provider import validate_page
from tfm_data_collector.infrastructure.yahoo_temporary_archive import (
    YahooTemporaryArchive,
)
from tfm_data_collector.load_policy import MAX_OBSERVATION_DATE, validate_dates


class InitialLoadService:
    """Descarga primero y carga después; los temporales nunca son respaldos de raw."""

    def __init__(self, repository):
        """Asocia el repositorio sin abrir conexiones ni descargar."""
        self.repository = repository

    def yahoo(self, provider):
        """Solicita hasta el corte inclusivo y carga un instrumento vacío.

        El proveedor acota la solicitud y el DataFrame; el repositorio vuelve a
        comprobar fechas antes de insertar. El temporal se elimina al salir.
        """
        self.repository.assert_empty("yahoo", provider.symbol)
        with TemporaryDirectory(prefix="tfm-yahoo-initial-") as directory:
            path = provider.download_to_temporary(
                YahooTemporaryArchive(Path(directory)), cutoff=MAX_OBSERVATION_DATE
            )
            manifest, frame = YahooTemporaryArchive.read(path)
            if manifest["symbol"] != provider.symbol:
                raise ValueError("El temporal Yahoo corresponde a otro símbolo.")
            return self.repository.load_yahoo(
                provider.symbol,
                frame,
                provider.fetch_metadata(),
                datetime.fromisoformat(manifest["received_at"]),
            )

    def fred(self, provider, symbol):
        """Carga todas las observaciones de una serie hasta el corte, sin revisiones as_of."""
        self.repository.assert_empty("fred", symbol)
        payload = provider.fetch_initial(symbol, MAX_OBSERVATION_DATE)
        if payload["series_id"] != symbol:
            raise ValueError("La respuesta FRED corresponde a otra serie.")
        payload["downloaded_at"] = datetime.now(UTC).isoformat()
        return self.repository.load_fred(payload)

    def wiki(self, provider):
        """Descarga WIKI completo a temporales y carga todas sus páginas atómicamente.

        No filtra por ticker ni recorta fechas. Una fecha posterior a 2018 indica
        una respuesta fuera del contrato y cancela la carga entera. Se mantiene
        una página en memoria y se eliminan los temporales al terminar o fallar.
        """
        self.repository.assert_empty("wiki")
        manifest = {
            "download_id": str(uuid4()),
            "started_at": datetime.now(UTC).isoformat(),
            "row_count": 0,
        }
        with TemporaryDirectory(prefix="tfm-wiki-initial-") as directory:
            folder = Path(directory)
            cursor, columns_before, seen, number = None, None, set(), 0
            while True:
                if number:
                    time.sleep(0.7)
                response = provider.fetch_page(cursor)
                columns, rows, following = validate_page(response)
                if columns_before is not None and columns != columns_before:
                    raise ValueError("Columnas WIKI diferentes entre páginas.")
                validate_dates(
                    (date.fromisoformat(row[columns.index("date")]) for row in rows),
                    wiki=True,
                )
                if following is not None and following in seen:
                    raise ValueError("Cursor WIKI repetido.")
                if following is not None:
                    seen.add(following)
                envelope = {
                    "received_at": datetime.now(UTC).isoformat(),
                    "request_cursor": cursor,
                    "response": response,
                }
                (folder / f"{number:08d}.json").write_text(
                    json.dumps(envelope, ensure_ascii=False, allow_nan=False),
                    encoding="utf-8",
                )
                manifest["row_count"] += len(rows)
                number += 1
                columns_before, cursor = columns, following
                if cursor is None:
                    break
            pages = (
                json.loads((folder / f"{i:08d}.json").read_text(encoding="utf-8"))
                for i in range(number)
            )
            return self.repository.load_wiki(manifest, pages)
