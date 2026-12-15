"""Versión vigente FRED: sustitución y restitución transaccionales, sin ETL ni hash."""

import json
import re
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

from sqlalchemy import (
    BigInteger,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Identity,
    Integer,
    MetaData,
    Table,
    Text,
    func,
    inspect,
    select,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, insert

from tfm_data_collector.paths import application_path


class FredRepository:
    """Mantiene una versión por serie y conserva todos los valores originales."""

    def __init__(self, engine):
        """Define las tres tablas FRED en memoria usando engine.

        La definición SQLAlchemy no crea objetos. Usa el
        esquema raw y claves de instantánea descritas en docs/BASE_DE_DATOS.md."""
        self.engine = engine
        self.schema = MetaData(schema="raw")
        self.series = Table(
            "fred_series", self.schema, Column("series_id", Text, primary_key=True)
        )
        self.downloads = Table(
            "fred_downloads",
            self.schema,
            Column("download_id", BigInteger, Identity(), primary_key=True),
            Column(
                "series_id",
                Text,
                ForeignKey("raw.fred_series.series_id"),
                nullable=False,
                unique=True,
            ),
            Column("previous_backup", Text),
            Column("source_file", Text, nullable=False),
            Column("downloaded_at", DateTime(timezone=True), nullable=False),
            Column(
                "imported_at",
                DateTime(timezone=True),
                server_default=func.now(),
                nullable=False,
            ),
            Column("observation_count", Integer, nullable=False),
            Column("metadata", JSONB, nullable=False),
            Column("request", JSONB, nullable=False),
            Column("page_metadata", JSONB, nullable=False),
        )
        self.observations = Table(
            "fred_observations",
            self.schema,
            Column(
                "download_id",
                BigInteger,
                ForeignKey("raw.fred_downloads.download_id"),
                primary_key=True,
            ),
            Column("ordinal", Integer, primary_key=True),
            Column("observation_date", Date, nullable=False, index=True),
            Column("value_original", Text, nullable=False),
            Column("realtime_start", Date, nullable=False),
            Column("realtime_end", Date, nullable=False),
            Column("original", JSONB, nullable=False),
        )

    @staticmethod
    def symbol(value):
        """Normaliza una serie y evita nombres de archivo o identificadores inválidos."""
        value = value.strip().upper()
        if not re.fullmatch(r"[A-Z0-9_]+", value):
            raise ValueError("Identificador FRED inválido.")
        return value

    def require_schema(self):
        """Exige las tablas migradas y unicidad por serie; nunca aplica migraciones."""
        inspector = inspect(self.engine)
        for table in self.schema.sorted_tables:
            columns = {
                c["name"] for c in inspector.get_columns(table.name, schema="raw")
            }
            if set(table.c.keys()) != columns:
                raise RuntimeError(
                    "Falta aplicar migrations/004_fred_current_download.sql."
                )
        if not any(
            c["column_names"] == ["series_id"]
            for c in inspector.get_unique_constraints("fred_downloads", schema="raw")
        ):
            raise RuntimeError(
                "Falta unicidad de descarga vigente por serie FRED (004)."
            )

    @staticmethod
    def read_archive(path):
        """Valida el temporal completo y prepara fechas SQL, sin alterar valores.

        Devuelve payload, instante de recepción y filas. Conserva '.' y JSON
        original; rechaza archivos vacíos, otra serie o recuentos incoherentes.
        """
        payload = json.loads(application_path(path).read_text(encoding="utf-8"))
        return FredRepository.prepare_payload(payload)

    @staticmethod
    def prepare_payload(payload):
        """Comprueba identidad y completitud del transporte, no calidad financiera."""
        symbol = FredRepository.symbol(payload["series_id"])
        if payload.get("source") != "FRED" or payload["series_id"] != symbol:
            raise ValueError("El archivo no es una descarga FRED válida.")
        if payload["metadata"]["seriess"][0]["id"] != symbol:
            raise ValueError("La serie no coincide con sus metadatos.")
        if payload["request"].get("series_id", symbol) != symbol:
            raise ValueError("La petición corresponde a otra serie.")
        received = datetime.fromisoformat(payload["downloaded_at"])
        if received.utcoffset() is None:
            raise ValueError("La descarga debe tener zona horaria.")
        rows = [row for page in payload["pages"] for row in page["observations"]]
        count = payload["observation_count"]
        if type(count) is not int or count != len(rows):
            raise ValueError("El recuento de observaciones no coincide.")
        if not rows:
            raise ValueError("Descarga FRED vacía; raw no se sustituye.")
        offset = 0
        for page in payload["pages"]:
            if (
                page.get("count", count) != count
                or page.get("offset", offset) != offset
            ):
                raise ValueError("Paginación FRED incoherente.")
            offset += len(page["observations"])
        prepared = []
        for ordinal, row in enumerate(rows):
            if not isinstance(row["value"], str):
                raise TypeError("El valor original debe ser texto.")
            prepared.append(
                {
                    "ordinal": ordinal,
                    "observation_date": date.fromisoformat(row["date"]),
                    "value_original": row["value"],
                    "realtime_start": date.fromisoformat(row["realtime_start"]),
                    "realtime_end": date.fromisoformat(row["realtime_end"]),
                    "original": row,
                }
            )
        return payload, received, prepared

    @contextmanager
    def locked(self, symbol):
        """Bloqueo cooperativo FRED por serie durante respaldo y escritura."""
        with self.engine.connect() as connection:
            acquired = False
            try:
                acquired = connection.execute(
                    text("SELECT pg_try_advisory_lock(741903, hashtext(:symbol))"),
                    {"symbol": symbol},
                ).scalar_one()
                connection.commit()
                if not acquired:
                    raise RuntimeError(
                        f"Ya hay una operación FRED en curso para {symbol}."
                    )
                yield connection
            finally:
                if acquired:
                    try:
                        connection.rollback()
                        released = connection.execute(
                            text(
                                "SELECT pg_advisory_unlock(741903, hashtext(:symbol))"
                            ),
                            {"symbol": symbol},
                        ).scalar_one()
                        connection.commit()
                        if not released:
                            raise RuntimeError("Se perdió el bloqueo FRED.")
                    except BaseException:
                        connection.invalidate()
                        raise

    def read_current(self, connection, symbol):
        """Lee estado SQL normalizado para archivo y comparación exacta de concurrencia."""
        from tfm_data_collector.infrastructure.fred_archive import normalize

        series = (
            connection.execute(
                select(self.series).where(self.series.c.series_id == symbol)
            )
            .mappings()
            .one_or_none()
        )
        if series is None:
            return None
        download = (
            connection.execute(
                select(self.downloads).where(self.downloads.c.series_id == symbol)
            )
            .mappings()
            .one_or_none()
        )
        if download is None:
            return {"series": dict(series), "download": None, "observations": []}
        rows = (
            connection.execute(
                select(self.observations)
                .where(self.observations.c.download_id == download["download_id"])
                .order_by(self.observations.c.ordinal)
            )
            .mappings()
            .all()
        )
        return normalize(
            {
                "series": dict(series),
                "download": dict(download),
                "observations": [dict(row) for row in rows],
            }
        )

    def read(self, connection, symbol):
        """Obtiene una instantánea SQL consistente sin modificar tablas."""
        with connection.begin():
            connection.execute(
                text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            )
            return self.read_current(connection, symbol)

    @staticmethod
    def prepare_snapshot(snapshot, symbol):
        """Valida respaldo SQL y reconstruye observaciones tipadas para restituir."""
        download = snapshot["download"]
        if (
            snapshot["series"] != {"series_id": symbol}
            or not download
            or download["series_id"] != symbol
        ):
            raise ValueError("La copia no corresponde a la serie FRED solicitada.")
        rows = snapshot["observations"]
        if not rows or len(rows) != download["observation_count"]:
            raise ValueError("Recuento de copia FRED inválido.")
        # Reconstruye el transporte para aplicar las mismas validaciones de identidad.
        payload = {
            "source": "FRED",
            "series_id": symbol,
            "downloaded_at": download["downloaded_at"],
            "metadata": download["metadata"],
            "request": download["request"],
            "observation_count": len(rows),
            "pages": [{"observations": [r["original"] for r in rows]}],
        }
        _, received, prepared = FredRepository.prepare_payload(payload)
        from tfm_data_collector.infrastructure.fred_archive import normalize

        for expected, row in zip(prepared, rows, strict=True):
            if row != {**normalize(expected), "download_id": download["download_id"]}:
                raise ValueError("Observaciones de copia FRED incoherentes.")
        allowed = {
            "download_id",
            "series_id",
            "previous_backup",
            "source_file",
            "downloaded_at",
            "imported_at",
            "observation_count",
            "metadata",
            "request",
            "page_metadata",
        }
        if set(download) != allowed:
            raise ValueError("Estructura de copia FRED incompatible.")
        values = {
            key: download[key]
            for key in (
                "series_id",
                "source_file",
                "metadata",
                "request",
                "page_metadata",
                "observation_count",
            )
        }
        values["downloaded_at"] = received
        return values, prepared

    def import_file(self, path: Path, archives=None, expected_symbol=None) -> int:
        """Sustituye siempre una serie completa; rechaza menos filas y respalda el día.

        No borra el JSON de entrada. Devuelve total de observaciones guardadas,
        incluso si el archivo coincide con la versión anterior.
        """
        from tfm_data_collector.infrastructure.fred_archive import FredHistoricalArchive

        payload, received, rows = self.read_archive(path)
        symbol = payload["series_id"]
        if expected_symbol is not None and self.symbol(expected_symbol) != symbol:
            raise ValueError("El temporal corresponde a otra serie FRED.")
        self.require_schema()
        archives = archives or FredHistoricalArchive()
        with self.locked(symbol) as connection:
            previous = self.read(connection, symbol)
            if previous and len(rows) < len(previous["observations"]):
                raise ValueError("La descarga FRED tiene menos registros que raw.")
            backup = (
                archives.save(previous) if previous and previous["download"] else None
            )
            values = {
                "series_id": symbol,
                "source_file": str(application_path(path)),
                "downloaded_at": received,
                "observation_count": len(rows),
                "metadata": payload["metadata"],
                "request": payload["request"],
                "page_metadata": [
                    {k: v for k, v in p.items() if k != "observations"}
                    for p in payload["pages"]
                ],
            }
            return self.write(
                connection, symbol, values, rows, previous, backup, archives
            )

    def restore(self, symbol, path, archives=None):
        """Restituye una copia explícita, admite menos filas y devuelve filas/copia diaria."""
        from tfm_data_collector.infrastructure.fred_archive import FredHistoricalArchive

        symbol = self.symbol(symbol)
        archives = archives or FredHistoricalArchive()
        snapshot = archives.read(application_path(path))
        values, rows = self.prepare_snapshot(snapshot, symbol)
        self.require_schema()
        with self.locked(symbol) as connection:
            previous = self.read(connection, symbol)
            if not previous or not previous["download"]:
                raise ValueError("No existe versión vigente de la serie a restituir.")
            backup = archives.save(previous)
            count = self.write(
                connection, symbol, values, rows, previous, backup, archives
            )
        return count, backup

    def write(self, connection, symbol, values, rows, previous, backup, archives):
        """Revalida bajo bloqueo SQL y confirma filas/metadatos en una sola transacción."""
        from tfm_data_collector.infrastructure.fred_archive import normalize

        if previous and previous["download"]:
            if backup is None:
                raise ValueError("Falta copia diaria FRED.")
            archives.verify_daily(backup, symbol)
        with connection.begin():
            connection.execute(text("SET LOCAL lock_timeout='10s'"))
            connection.execute(
                text(
                    "LOCK TABLE raw.fred_series, raw.fred_downloads, raw.fred_observations IN SHARE ROW EXCLUSIVE MODE"
                )
            )
            if self.read_current(connection, symbol) != previous:
                raise RuntimeError(
                    "FRED cambió durante la operación; sustitución cancelada."
                )
            connection.execute(
                insert(self.series).values(series_id=symbol).on_conflict_do_nothing()
            )
            if previous and previous["download"]:
                identifier = previous["download"]["download_id"]
                connection.execute(
                    self.observations.delete().where(
                        self.observations.c.download_id == identifier
                    )
                )
                connection.execute(
                    self.downloads.delete().where(
                        self.downloads.c.download_id == identifier
                    )
                )
            identifier = connection.execute(
                self.downloads.insert()
                .values(**values, previous_backup=str(backup) if backup else None)
                .returning(self.downloads.c.download_id)
            ).scalar_one()
            for start in range(0, len(rows), 1000):
                connection.execute(
                    self.observations.insert(),
                    [
                        dict(row, download_id=identifier)
                        for row in rows[start : start + 1000]
                    ],
                )
            actual = self.read_current(connection, symbol)
            expected_rows = normalize(
                [dict(row, download_id=identifier) for row in rows]
            )
            if actual["observations"] != expected_rows or any(
                actual["download"][key] != normalize(value)
                for key, value in values.items()
            ):
                raise RuntimeError(
                    "La escritura FRED no coincide con los datos preparados."
                )
        return len(rows)
