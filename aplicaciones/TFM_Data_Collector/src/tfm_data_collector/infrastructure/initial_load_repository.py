"""Inserción inicial en raw; sin UPDATE, DELETE, migraciones ni restituciones."""

import hashlib
import json
from contextlib import contextmanager
from datetime import date, datetime
from typing import ClassVar

from sqlalchemy import MetaData, Table, func, inspect, select, text

from tfm_data_collector.infrastructure.fred_repository import FredRepository
from tfm_data_collector.infrastructure.wiki_provider import validate_page
from tfm_data_collector.infrastructure.yahoo_replacement_repository import (
    YahooReplacementRepository,
)
from tfm_data_collector.load_policy import validate_dates


class InitialLoadRepository:
    """Carga un instrumento, una serie o WIKI completo en una transacción.

    Refleja tablas existentes. Admite las columnas opcionales de las migraciones
    anteriores, pero no las necesita ni aplica. Los bloqueos de tablas cierran
    la carrera entre comprobar ausencia e insertar, incluso entre procesos.
    """

    TABLES: ClassVar[dict[str, tuple[str, ...]]] = {
        "yahoo": ("instruments", "daily_prices"),
        "fred": ("fred_series", "fred_downloads", "fred_observations"),
        "wiki": ("wiki_downloads", "wiki_pages", "wiki_prices"),
    }

    def __init__(self, engine):
        """Asocia el motor sin conectar ni crear objetos SQL."""
        self.engine = engine

    def require_schema(self, source):
        """Exige las tablas de la fuente; el instalador vacío es explícito."""
        inspector = inspect(self.engine)
        for name in self.TABLES[source]:
            if not inspector.has_table(name, schema="raw"):
                raise RuntimeError(
                    f"Falta raw.{name}. Preparar una base vacía con sql/001_initial_raw.sql."
                )

    def _tables(self, connection, source):
        """Refleja únicamente las tablas de la fuente con sus tipos reales."""
        metadata = MetaData(schema="raw")
        return {
            name: Table(name, metadata, autoload_with=connection)
            for name in self.TABLES[source]
        }

    @staticmethod
    def _assert_empty(connection, tables, source, symbol=None):
        """Rechaza un destino existente sin actualizarlo ni borrarlo."""
        if source == "yahoo":
            table = tables["instruments"]
            queries = [select(table.c.instrument_id).where(table.c.ticker == symbol)]
        elif source == "fred":
            table = tables["fred_series"]
            queries = [select(table.c.series_id).where(table.c.series_id == symbol)]
        else:
            queries = [select(table).limit(1) for table in tables.values()]
        if any(connection.execute(query.limit(1)).first() for query in queries):
            raise ValueError(
                f"El destino {source} {symbol or ''} ya contiene datos; carga rechazada."
            )

    def assert_empty(self, source, symbol=None):
        """Comprueba el destino antes de descargar; se repite bajo bloqueo al cargar."""
        self.require_schema(source)
        with self.engine.connect() as connection:
            self._assert_empty(
                connection, self._tables(connection, source), source, symbol
            )

    @contextmanager
    def _transaction(self, source, symbol=None):
        """Bloquea escritura y confirma solo al terminar todas las comprobaciones."""
        with self.engine.begin() as connection:
            connection.execute(text("SET LOCAL lock_timeout = '10s'"))
            # Nombres internos constantes; ningún identificador procede del usuario.
            names = ", ".join(f"raw.{name}" for name in self.TABLES[source])
            connection.execute(text(f"LOCK TABLE {names} IN SHARE ROW EXCLUSIVE MODE"))
            tables = self._tables(connection, source)
            self._assert_empty(connection, tables, source, symbol)
            yield connection, tables

    @staticmethod
    def _insert(connection, table, rows):
        """Inserta por bloques acotados, sin confirmar parcialmente."""
        for offset in range(0, len(rows), 1000):
            connection.execute(table.insert(), rows[offset : offset + 1000])

    @staticmethod
    def _verify(connection, table, field, predicate, expected, *, wiki=False):
        """Comprueba recuento y fecha máxima persistidos antes del commit."""
        count, maximum = connection.execute(
            select(func.count(), func.max(field)).select_from(table).where(predicate)
        ).one()
        if count != expected or not count:
            raise ValueError("Recuento SQL distinto de la carga recibida.")
        validate_dates([maximum], wiki=wiki)

    def load_yahoo(self, symbol, frame, metadata, received):
        """Inserta precios y metadatos de un símbolo nuevo; rechaza fechas posteriores."""
        if frame.empty or metadata.get("symbol", "").strip().upper() != symbol:
            raise ValueError("Histórico Yahoo vacío o metadatos de otro símbolo.")
        validate_dates(frame.index.date)
        rows = YahooReplacementRepository.build_rows(0, frame, received)
        with self._transaction("yahoo", symbol) as (connection, tables):
            instruments, prices = tables["instruments"], tables["daily_prices"]
            identifier = connection.execute(
                instruments.insert()
                .values(
                    ticker=symbol,
                    name=metadata.get("longName") or metadata.get("shortName"),
                    instrument_type=metadata.get("quoteType"),
                    currency=metadata.get("currency"),
                    exchange=metadata.get("exchange"),
                    timezone=metadata.get("exchangeTimezoneName"),
                    metadata=metadata,
                )
                .returning(instruments.c.instrument_id)
            ).scalar_one()
            rows = [
                {
                    key: (identifier if key == "instrument_id" else value)
                    for key, value in row.items()
                    if key in prices.c
                }
                for row in rows
            ]
            self._insert(connection, prices, rows)
            self._verify(
                connection,
                prices,
                prices.c.price_date,
                prices.c.instrument_id == identifier,
                len(rows),
            )
        return len(rows)

    def load_fred(self, payload):
        """Inserta una serie completa hasta el corte; conserva texto, '.' y JSON."""
        payload, received, rows = FredRepository.prepare_payload(payload)
        validate_dates(row["observation_date"] for row in rows)
        symbol = payload["series_id"]
        with self._transaction("fred", symbol) as (connection, tables):
            series, downloads, observations = (
                tables[name] for name in self.TABLES["fred"]
            )
            connection.execute(series.insert().values(series_id=symbol))
            values = {
                "series_id": symbol,
                "source_file": "initial-load:memory",
                "downloaded_at": received,
                "observation_count": len(rows),
                "metadata": payload["metadata"],
                "request": payload["request"],
                "page_metadata": [
                    {key: value for key, value in page.items() if key != "observations"}
                    for page in payload["pages"]
                ],
            }
            if "content_sha256" in downloads.c:
                values["content_sha256"] = hashlib.sha256(
                    json.dumps(
                        payload, sort_keys=True, ensure_ascii=False, allow_nan=False
                    ).encode()
                ).hexdigest()
            identifier = connection.execute(
                downloads.insert().values(**values).returning(downloads.c.download_id)
            ).scalar_one()
            self._insert(
                connection,
                observations,
                [dict(row, download_id=identifier) for row in rows],
            )
            self._verify(
                connection,
                observations,
                observations.c.observation_date,
                observations.c.download_id == identifier,
                len(rows),
            )
        return len(rows)

    def load_wiki(self, manifest, pages):
        """Inserta todas las páginas como una única carga; cualquier fallo revierte todo.

        pages es un iterable de sobres JSON ya descargados. Se verifica la cadena
        completa de cursores, columnas estables y fechas hasta 2018 sin recortar.
        No exige una fecha final exacta ni altera valores originales.
        """
        run_id = manifest["download_id"]
        cursor, columns_before, total, page_count = None, None, 0, 0
        seen = set()
        with self._transaction("wiki") as (connection, tables):
            downloads, page_table, prices = (tables[n] for n in self.TABLES["wiki"])
            connection.execute(
                downloads.insert().values(
                    download_id=run_id,
                    started_at=datetime.fromisoformat(manifest["started_at"]),
                    archive_directory="initial-load:no-local-archive",
                    complete=True,
                    row_count=manifest["row_count"],
                )
            )
            for number, envelope in enumerate(pages):
                if number and cursor is None:
                    raise ValueError("Hay páginas después del final WIKI.")
                if envelope["request_cursor"] != cursor:
                    raise ValueError("Cadena de cursores WIKI incoherente.")
                columns, rows, following = validate_page(envelope["response"])
                if columns_before is not None and columns != columns_before:
                    raise ValueError("Columnas WIKI diferentes entre páginas.")
                if following is not None and following in seen:
                    raise ValueError("Cursor WIKI repetido.")
                if following is not None:
                    seen.add(following)
                columns_before, cursor = columns, following
                received = datetime.fromisoformat(envelope["received_at"])
                if received.utcoffset() is None:
                    raise ValueError("Recepción WIKI sin zona horaria.")
                records = []
                for ordinal, row in enumerate(rows):
                    original = dict(zip(columns, row, strict=True))
                    stamp = date.fromisoformat(original["date"])
                    validate_dates([stamp], wiki=True)
                    records.append(
                        {
                            "download_id": run_id,
                            "page_number": number,
                            "ordinal": ordinal,
                            "ticker": original["ticker"],
                            "price_date": stamp,
                            "original": original,
                        }
                    )
                connection.execute(
                    page_table.insert().values(
                        download_id=run_id,
                        page_number=number,
                        received_at=received,
                        sha256=hashlib.sha256(
                            json.dumps(
                                envelope, sort_keys=True, allow_nan=False
                            ).encode()
                        ).hexdigest(),
                        metadata={
                            "columns": envelope["response"]["datatable"]["columns"],
                            "meta": envelope["response"]["meta"],
                            "request_cursor": envelope["request_cursor"],
                        },
                    )
                )
                self._insert(connection, prices, records)
                total += len(rows)
                page_count += 1
            if not page_count or cursor is not None or not total:
                raise ValueError("Descarga WIKI vacía o incompleta.")
            # Solo se inserta: el recuento final se conoce antes de registrar la cabecera
            # mediante el manifiesto calculado por el servicio.
            if manifest["row_count"] != total:
                raise ValueError("Recuento del manifiesto WIKI incoherente.")
            self._verify(
                connection,
                prices,
                prices.c.price_date,
                prices.c.download_id == run_id,
                total,
                wiki=True,
            )
        return total
