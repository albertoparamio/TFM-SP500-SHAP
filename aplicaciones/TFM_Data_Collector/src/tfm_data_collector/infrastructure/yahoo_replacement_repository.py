"""Persistencia completa Yahoo: copia comprobada y sustitución atómica por símbolo."""

from datetime import UTC, datetime
from typing import ClassVar

import pandas as pd
from sqlalchemy import MetaData, Table, delete, inspect, select, text, update
from sqlalchemy.dialects.postgresql import insert

from tfm_data_collector.infrastructure.yahoo_snapshot import (
    YahooSnapshotRepository,
    pack,
)
from tfm_data_collector.infrastructure.yahoo_temporary_archive import (
    YahooTemporaryArchive,
    _encode,
    _json,
)


class YahooReplacementRepository(YahooSnapshotRepository):
    """Usa la conexión del bloqueo durante lectura, sustitución y commit.

    Requiere migraciones 002 y 003. Las columnas antiguas son una proyección compatible;
    source_payload conserva todos los campos originales. Nunca migra por sí solo.
    """

    FIELD_MAPPING: ClassVar[dict[str, str]] = {
        "Open": "open",
        "High": "high",
        "Low": "low",
        "Close": "close",
        "Adj Close": "adjusted_close",
        "Volume": "volume",
        "Dividends": "dividends",
        "Stock Splits": "stock_splits",
        "Capital Gains": "capital_gains",
    }

    @staticmethod
    def _normalize_value(value: object, is_volume: bool) -> int | float | None:
        """Convierte value al tipo SQL esperado según is_volume.

        Returns:
            None si pandas lo considera ausente; int para volumen integral;
            float para el resto. Conserva ceros.

        Raises:
            ValueError: volumen fraccionario o conversión numérica imposible.
            TypeError: valor incompatible con la conversión.

        No verifica rangos OHLC, volumen negativo ni todas las formas de infinito."""
        if pd.isna(value):
            return None

        if is_volume:
            integer_value = int(value)

            if integer_value != value:
                raise ValueError("El volumen contiene un valor no entero.")

            return integer_value

        return float(value)

    def require_schema(self):
        """Comprueba el contrato mínimo antes de contactar con Yahoo."""
        with self.engine.connect() as connection:
            inspector = inspect(connection)
            expected = {
                "daily_prices": {
                    "source_payload": "JSONB",
                    "source_position": "INTEGER",
                },
                "yahoo_series": {
                    "manifest": "JSONB",
                    "version_id": "TEXT",
                    "row_count": "BIGINT",
                    "previous_backup": "TEXT",
                    "committed_at": "TIMESTAMP",
                },
            }
            for name, fields in expected.items():
                if not inspector.has_table(name, schema="raw"):
                    raise RuntimeError(
                        "Falta aplicar migrations/002_yahoo_complete_history.sql."
                    )
                columns = {
                    c["name"]: str(c["type"])
                    for c in inspector.get_columns(name, schema="raw")
                }
                if name == "yahoo_series" and "content_hash" in columns:
                    raise RuntimeError(
                        "Falta aplicar migrations/003_yahoo_count_date.sql."
                    )
                if any(
                    c not in columns or not columns[c].startswith(kind)
                    for c, kind in fields.items()
                ):
                    raise RuntimeError(
                        "El esquema Yahoo no corresponde a la migración 002."
                    )

    def read_current(self, connection, symbol):
        """Incluye la versión activa en la copia y valida las filas completas."""
        state = super().read_current(connection, symbol)
        if state is None:
            return None
        series = Table(
            "yahoo_series", MetaData(), schema="raw", autoload_with=connection
        )
        active = (
            connection.execute(
                select(series).where(
                    series.c.instrument_id == state["instrument"]["instrument_id"]
                )
            )
            .mappings()
            .one_or_none()
        )
        state["series"] = dict(active) if active is not None else None
        state["schema"]["yahoo_series"] = [
            {"name": c.name, "type": str(c.type), "nullable": c.nullable}
            for c in series.columns
        ]
        if active is not None:
            state["storage"] = "complete_daily_prices_v1"
            self.frame_from_snapshot(state)
        elif any(
            row["source_payload"] is not None or row["source_position"] is not None
            for row in state["rows"]
        ):
            raise ValueError(
                "Hay contenido completo sin versión activa; no se sustituye."
            )
        return state

    @staticmethod
    def projected_values(record):
        """Representación SQL compatible; el payload conserva además tipos y extras."""
        return {
            target: YahooReplacementRepository._normalize_value(
                record.get(source), source == "Volume"
            )
            for source, target in YahooReplacementRepository.FIELD_MAPPING.items()
        }

    @classmethod
    def frame_from_snapshot(cls, state):
        """Reconstruye todas las filas y verifica manifiesto y proyección SQL."""
        if state is None or state.get("series") is None:
            return None
        active, rows = state["series"], state["rows"]
        positions = [row["source_position"] for row in rows]
        if any(type(p) is not int for p in positions) or sorted(positions) != list(
            range(len(rows))
        ):
            raise ValueError("Posiciones del histórico incompletas o duplicadas.")
        ordered = sorted(rows, key=lambda r: r["source_position"])
        if any(row["source_payload"] is None for row in ordered):
            raise ValueError("Falta contenido íntegro en raw.")
        payloads, manifest = [r["source_payload"] for r in ordered], active["manifest"]
        if manifest["symbol"] != state["instrument"]["ticker"]:
            raise ValueError("Manifiesto de otro instrumento.")
        width = len(manifest["columns"])
        if any(len(p["values"]) != width for p in payloads):
            raise ValueError("Número de columnas del payload incoherente.")
        data = _json(
            {
                "index": [p["index"] for p in payloads],
                "columns": [[p["values"][i] for p in payloads] for i in range(width)],
            }
        )
        frame = YahooTemporaryArchive.decode(manifest, data)
        if len(frame) != active["row_count"]:
            raise ValueError("La versión activa no coincide con sus observaciones.")
        for i, row in enumerate(ordered):
            if row["price_date"] != frame.index[i].date():
                raise ValueError("Fecha SQL distinta de la fecha original.")
            expected = cls.projected_values(
                {c: frame[c].iloc[i] for c in frame.columns}
            )
            if _json(pack(expected)) != _json(pack({c: row[c] for c in expected})):
                raise ValueError(
                    "Columnas SQL modificadas respecto del contenido original."
                )
        return frame

    @classmethod
    def build_rows(cls, instrument_id, frame, received_at):
        """Codifica sin filtrar; rechaza fechas incompatibles con la clave SQL diaria."""
        dates = frame.index.date
        if len(set(dates)) != len(dates):
            raise ValueError(
                "raw.daily_prices exige una observación por fecha; no se deduplica."
            )
        rows = []
        for i, stamp in enumerate(frame.index):
            record = {c: frame[c].iloc[i] for c in frame.columns}
            rows.append(
                {
                    "instrument_id": instrument_id,
                    "price_date": stamp.date(),
                    "downloaded_at": received_at,
                    "source_position": i,
                    "source_payload": {
                        "index": stamp.isoformat(),
                        "values": [_encode(record[c]) for c in frame.columns],
                    },
                    **cls.projected_values(record),
                }
            )
        return rows

    def replace(
        self, connection, symbol, temporary, previous, backup, archives, metadata
    ):
        """Relee y verifica antes del commit; cualquier error revierte todas las filas.

        El llamador mantiene el advisory lock. Se bloquean escrituras SQL durante
        esta transacción y se compara nuevamente raw con la lectura previa. No
        borra archivos si ocurre un fallo, incluido un resultado de commit incierto.
        """
        manifest, frame = YahooTemporaryArchive.read(temporary)
        if manifest["symbol"] != symbol or frame.empty:
            raise ValueError("Temporal vacío o de otro símbolo.")
        old_rows = [] if previous is None else previous["rows"]
        if len(frame) < len(old_rows):
            raise ValueError("El temporal tiene menos filas que raw.")
        if old_rows:
            if backup is None:
                raise ValueError("No existe respaldo diario verificado.")
            archives.verify_daily(backup, previous)
        supplied_symbol = metadata.get("symbol") if isinstance(metadata, dict) else None
        if (
            not isinstance(supplied_symbol, str)
            or supplied_symbol.strip().upper() != symbol
        ):
            raise ValueError("Metadatos del instrumento incorrectos.")
        rows = self.build_rows(
            0, frame, datetime.fromisoformat(manifest["received_at"])
        )
        with connection.begin():
            connection.execute(text("SET LOCAL lock_timeout = '10s'"))
            connection.execute(
                text(
                    "LOCK TABLE raw.instruments, raw.daily_prices, raw.yahoo_series "
                    "IN SHARE ROW EXCLUSIVE MODE"
                )
            )
            current = self.read_current(connection, symbol)
            if _json(pack(current)) != _json(pack(previous)):
                raise RuntimeError(
                    "raw cambió después de la copia; operación cancelada."
                )
            tables = MetaData()
            instruments = Table(
                "instruments", tables, schema="raw", autoload_with=connection
            )
            prices = Table(
                "daily_prices", tables, schema="raw", autoload_with=connection
            )
            series = Table(
                "yahoo_series", tables, schema="raw", autoload_with=connection
            )
            values = {
                "name": metadata.get("longName") or metadata.get("shortName"),
                "instrument_type": metadata.get("quoteType"),
                "currency": metadata.get("currency"),
                "exchange": metadata.get("exchange"),
                "timezone": metadata.get("exchangeTimezoneName"),
                "metadata": metadata,
            }
            if current is None:
                identifier = connection.execute(
                    insert(instruments)
                    .values(ticker=symbol, **values)
                    .returning(instruments.c.instrument_id)
                ).scalar_one()
            else:
                identifier = current["instrument"]["instrument_id"]
                connection.execute(
                    update(instruments)
                    .where(instruments.c.instrument_id == identifier)
                    .values(**values)
                )
            connection.execute(
                delete(prices).where(prices.c.instrument_id == identifier)
            )
            for row in rows:
                row["instrument_id"] = identifier
            for offset in range(0, len(rows), 1000):
                connection.execute(insert(prices), rows[offset : offset + 1000])
            active = {
                "instrument_id": identifier,
                "version_id": manifest["operation_id"],
                "manifest": manifest,
                "row_count": len(frame),
                "previous_backup": str(backup) if backup is not None else None,
                "committed_at": datetime.now(UTC),
            }
            connection.execute(
                insert(series)
                .values(**active)
                .on_conflict_do_update(
                    index_elements=["instrument_id"],
                    set_={k: v for k, v in active.items() if k != "instrument_id"},
                )
            )
            recovered = self.read_current(connection, symbol)
            verified = self.frame_from_snapshot(recovered)
            if not verified.equals(frame):
                raise ValueError("La relectura SQL difiere del temporal; rollback.")
        return len(frame)

    @classmethod
    def prepare_restore(cls, snapshot, current, symbol):
        """Valida una copia para el mismo instrumento y adapta solo campos añadidos.

        Requiere el instrumento existente con el mismo identificador. No remapea
        claves ni inventa campos ausentes de copias antiguas salvo los dos campos
        nullable añadidos por 002. Ignora content_hash retirado por 003.
        """
        from copy import deepcopy

        if current is None:
            raise ValueError(
                "El instrumento no existe en raw; no se restituyen identidades."
            )
        if not isinstance(snapshot, dict) or not isinstance(
            snapshot.get("instrument"), dict
        ):
            raise TypeError("Copia histórica sin instrumento válido.")
        instrument = snapshot["instrument"]
        if (
            instrument.get("ticker") != symbol
            or instrument.get("instrument_id") != current["instrument"]["instrument_id"]
        ):
            raise ValueError(
                "La copia no corresponde al símbolo e identificador actuales."
            )
        if set(instrument) != set(current["instrument"]):
            raise ValueError("Esquema del instrumento incompatible con la copia.")
        rows = snapshot.get("rows")
        if not isinstance(rows, list) or not rows:
            raise ValueError("La copia no contiene registros recuperables.")
        desired = deepcopy(snapshot)
        columns = {c["name"] for c in current["schema"]["daily_prices"]}
        for row in desired["rows"]:
            if not isinstance(row, dict):
                raise TypeError("Registro histórico inválido.")
            for field in ("source_payload", "source_position"):
                row.setdefault(field, None)
            if (
                set(row) != columns
                or row.get("instrument_id") != instrument["instrument_id"]
            ):
                raise ValueError("Columnas o identificador del registro incompatibles.")
        dates = [r["price_date"] for r in desired["rows"]]
        from datetime import date

        if any(type(d) is not date for d in dates) or len(set(dates)) != len(dates):
            raise ValueError("Fechas incompatibles con la clave diaria de raw.")
        desired["rows"].sort(key=lambda r: r["price_date"])
        active = desired.get("series")
        if active is not None:
            if not isinstance(active, dict):
                raise TypeError("Versión histórica inválida.")
            active.pop("content_hash", None)
            fields = {c["name"] for c in current["schema"]["yahoo_series"]}
            if (
                set(active) != fields
                or active.get("instrument_id") != instrument["instrument_id"]
            ):
                raise ValueError("Versión histórica incompatible con raw.")
            cls.frame_from_snapshot(desired)
        elif any(
            r["source_payload"] is not None or r["source_position"] is not None
            for r in desired["rows"]
        ):
            raise ValueError("Copia con contenido completo pero sin versión activa.")
        return desired

    def restore(self, connection, symbol, desired, previous, backup, archives):
        """Restituye filas y metadatos bajo bloqueo; verifica antes del commit.

        Puede recuperar menos filas. La copia diaria y la copia elegida se
        conservan tanto en éxito como en fallo. No realiza descargas ni ETL.
        """
        from uuid import uuid4

        desired = self.prepare_restore(desired, previous, symbol)
        if backup is None:
            raise ValueError("Falta una copia diaria verificada.")
        archives.verify_daily(backup, previous)
        identifier = previous["instrument"]["instrument_id"]
        with connection.begin():
            connection.execute(text("SET LOCAL lock_timeout = '10s'"))
            connection.execute(
                text(
                    "LOCK TABLE raw.instruments, raw.daily_prices, raw.yahoo_series "
                    "IN SHARE ROW EXCLUSIVE MODE"
                )
            )
            if _json(pack(self.read_current(connection, symbol))) != _json(
                pack(previous)
            ):
                raise RuntimeError(
                    "raw cambió después de la copia; restitución cancelada."
                )
            tables = MetaData()
            instruments = Table(
                "instruments", tables, schema="raw", autoload_with=connection
            )
            prices = Table(
                "daily_prices", tables, schema="raw", autoload_with=connection
            )
            series = Table(
                "yahoo_series", tables, schema="raw", autoload_with=connection
            )
            connection.execute(
                update(instruments)
                .where(instruments.c.instrument_id == identifier)
                .values(
                    **{
                        k: v
                        for k, v in desired["instrument"].items()
                        if k not in {"instrument_id", "ticker"}
                    }
                )
            )
            connection.execute(
                delete(prices).where(prices.c.instrument_id == identifier)
            )
            for offset in range(0, len(desired["rows"]), 1000):
                connection.execute(
                    insert(prices), desired["rows"][offset : offset + 1000]
                )
            connection.execute(
                delete(series).where(series.c.instrument_id == identifier)
            )
            active = desired.get("series")
            if active is not None:
                active = dict(
                    active,
                    version_id=uuid4().hex,
                    previous_backup=str(backup),
                    committed_at=connection.execute(
                        text("SELECT CURRENT_TIMESTAMP")
                    ).scalar_one(),
                )
                connection.execute(insert(series).values(**active))
            recovered = self.read_current(connection, symbol)
            for key, expected in (
                ("instrument", desired["instrument"]),
                ("rows", desired["rows"]),
                ("series", active),
            ):
                if _json(pack(recovered[key])) != _json(pack(expected)):
                    raise ValueError("La relectura SQL difiere de la copia; rollback.")
        return len(desired["rows"])
