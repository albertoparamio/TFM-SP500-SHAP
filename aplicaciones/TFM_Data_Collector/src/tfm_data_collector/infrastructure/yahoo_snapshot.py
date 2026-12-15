"""Comparación por cantidad y última fecha; copias de raw; no sustituye registros ni aplica ETL."""

import json
import os
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from urllib.parse import quote
from uuid import UUID, uuid4
from zipfile import ZIP_DEFLATED, ZipFile

from sqlalchemy import MetaData, Table, select, text

from tfm_data_collector.infrastructure.yahoo_temporary_archive import (
    YahooTemporaryArchive,
    _encode,
    _json,
)
from tfm_data_collector.paths import application_path


def pack(value):
    """Representación reversible de valores PostgreSQL, incluidos metadatos JSON."""
    if isinstance(value, dict):
        return ["dict", {k: pack(v) for k, v in value.items()}]
    if isinstance(value, (list, tuple)):
        return ["list", [pack(v) for v in value]]
    if isinstance(value, datetime):
        return ["datetime", value.isoformat()]
    if isinstance(value, date):
        return ["date", value.isoformat()]
    if isinstance(value, Decimal):
        return ["decimal", str(value)]
    if isinstance(value, UUID):
        return ["uuid", str(value)]
    return _encode(value)


def unpack(value):
    """Lee tipos explícitos del respaldo; no usa pickle ni ejecuta código."""
    from tfm_data_collector.infrastructure.yahoo_temporary_archive import _decode

    tag, *args = value
    if tag == "dict":
        return {k: unpack(v) for k, v in args[0].items()}
    if tag == "list":
        return [unpack(v) for v in args[0]]
    converters = {
        "datetime": datetime.fromisoformat,
        "date": date.fromisoformat,
        "decimal": Decimal,
        "uuid": UUID,
    }
    if tag in converters:
        return converters[tag](args[0])
    return _decode(value)


def sync_directory(directory: Path):
    """Hace durable la publicación del nombre del archivo en Linux."""
    descriptor = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


class YahooHistoricalArchive:
    """Primera copia diaria de raw por instrumento, sin sobrescritura."""

    def __init__(self, directory: Path | None = None):
        """Selecciona el directorio de copias; no lo crea hasta guardar."""
        self.directory = application_path(
            directory if directory is not None else "data/yahoo/historicos"
        )

    def save(self, snapshot: dict) -> Path:
        """Conserva la primera copia del día local: TICKER/TICKER_YYMMDD.zip.

        Si existe, verifica su integridad e identidad y la reutiliza. Puede no
        contener el estado inmediatamente anterior a esta operación.
        """
        data = _json(pack(snapshot))
        ticker = snapshot["instrument"]["ticker"]
        # Codifica separadores y caracteres de ruta, conservando símbolos Yahoo.
        component = quote(ticker, safe="^=.-_")
        if not component or component in (".", ".."):
            raise ValueError("Símbolo de instrumento inválido.")
        folder = self.directory / component
        folder.mkdir(parents=True, exist_ok=True)
        final = folder / f"{component}_{datetime.now():%y%m%d}.zip"
        if final.exists():
            self.verify_daily(final, snapshot)
            return final
        partial = folder / f"{uuid4().hex}.partial"
        manifest = {
            "format_version": 1,
            "kind": "yahoo_raw_snapshot",
            "row_count": len(snapshot["rows"]),
        }
        with partial.open("xb") as stream:
            with ZipFile(stream, "w", compression=ZIP_DEFLATED) as archive:
                archive.writestr("manifest.json", _json(manifest))
                archive.writestr("data.json", data)
            stream.flush()
            os.fsync(stream.fileno())
        if _json(pack(self.read(partial))) != data:
            raise ValueError("La copia histórica no coincide con raw.")
        # link no sobreescribe otra copia publicada por una operación concurrente.
        try:
            os.link(partial, final)
        except FileExistsError:
            self.verify_daily(final, snapshot)
        partial.unlink()
        sync_directory(folder)
        sync_directory(self.directory)
        return final

    def verify_daily(self, path: Path, snapshot: dict) -> None:
        """Comprueba integridad e identidad de la copia diaria, no igualdad de valores."""
        saved = self.read(path)
        for key in ("instrument_id", "ticker"):
            if saved["instrument"][key] != snapshot["instrument"][key]:
                raise ValueError("La copia diaria corresponde a otro instrumento.")

    @staticmethod
    def read(path: Path) -> dict:
        """Verifica CRC, formato y recuento y devuelve el estado recuperable."""
        with ZipFile(application_path(path)) as archive:
            if sorted(archive.namelist()) != ["data.json", "manifest.json"]:
                raise ValueError("Archivo histórico inesperado.")
            manifest = json.loads(archive.read("manifest.json"))
            data = archive.read("data.json")
        if (
            manifest.get("format_version") != 1
            or manifest.get("kind") != "yahoo_raw_snapshot"
        ):
            raise ValueError("Formato histórico no soportado.")
        snapshot = unpack(json.loads(data))
        if len(snapshot["rows"]) != manifest["row_count"]:
            raise ValueError("Recuento histórico incoherente.")
        return snapshot


class YahooSnapshotRepository:
    """Bloqueo cooperativo por símbolo y lectura consistente de la tabla vigente.

    No realiza migraciones. YahooReplacementRepository amplía la lectura al
    almacenamiento completo. La conexión de bloqueo debe permanecer abierta durante la operación.
    """

    def __init__(self, engine):
        """Conserva el motor; la conexión se abre al leer o bloquear."""
        self.engine = engine

    @contextmanager
    def locked(self, symbol: str):
        """Falla inmediatamente si otra operación usa el símbolo; libera al salir.

        El bloqueo de sesión no evita escrituras de administradores ni del CLI
        externo que no participe en este protocolo. Una conexión cuya
        liberación falla se invalida para no devolver bloqueos al pool.
        """
        # Solo identifica el bloqueo por símbolo; nunca compara datos descargados.
        symbol = symbol.strip().upper()
        with self.engine.connect() as connection:
            acquired = False
            try:
                acquired = connection.execute(
                    text("SELECT pg_try_advisory_lock(741902, hashtext(:symbol))"),
                    {"symbol": symbol},
                ).scalar_one()
                connection.commit()
                if not acquired:
                    raise RuntimeError(
                        f"Ya hay una operación Yahoo en curso para {symbol}."
                    )
                yield connection
            finally:
                if acquired:
                    try:
                        connection.rollback()
                        released = connection.execute(
                            text(
                                "SELECT pg_advisory_unlock(741902, hashtext(:symbol))"
                            ),
                            {"symbol": symbol},
                        ).scalar_one()
                        connection.commit()
                        if not released:
                            raise RuntimeError("Se perdió el bloqueo Yahoo.")
                    except BaseException:
                        connection.invalidate()
                        raise

    def read(self, connection, symbol: str) -> dict | None:
        """Lee instrumento, esquema y todas sus filas en una sola instantánea SQL.

        Conserva todas las columnas existentes, incluso downloaded_at. No inventa
        campos, tipos pandas o zonas del índice que el esquema antiguo no guarda.
        Devuelve None si el instrumento no existe. No altera ninguna tabla.
        """
        with connection.begin():
            connection.execute(
                text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            )
            return self.read_current(connection, symbol)

    def read_current(self, connection, symbol: str) -> dict | None:
        """Lee dentro de la transacción ya controlada por el llamador."""
        metadata = MetaData()
        instruments = Table(
            "instruments", metadata, schema="raw", autoload_with=connection
        )
        prices = Table("daily_prices", metadata, schema="raw", autoload_with=connection)
        instrument = (
            connection.execute(
                select(instruments).where(instruments.c.ticker == symbol)
            )
            .mappings()
            .one_or_none()
        )
        if instrument is None:
            return None
        rows = (
            connection.execute(
                select(prices)
                .where(prices.c.instrument_id == instrument["instrument_id"])
                .order_by(prices.c.price_date)
            )
            .mappings()
            .all()
        )
        return {
            "storage": "legacy_daily_prices",
            "instrument": dict(instrument),
            "schema": {
                table.name: [
                    {
                        "name": col.name,
                        "type": str(col.type),
                        "nullable": col.nullable,
                    }
                    for col in table.columns
                ]
                for table in (instruments, prices)
            },
            "rows": [dict(row) for row in rows],
        }


@dataclass(frozen=True)
class YahooPreparation:
    """Resultado bajo bloqueo; no significa que se haya escrito en raw."""

    status: str
    temporary: Path
    backup: Path | None
    reason: str


def compare_and_backup(symbol, temporary, snapshot, archives):
    """Decide exclusivamente por cantidad de filas y última fecha local.

    Igual cantidad y última fecha se consideran sin cambios aunque difieran
    precios u otros campos. Menos filas se rechaza. No redondea ni filtra datos.
    El llamador mantiene el bloqueo durante toda la operación.
    """
    manifest, incoming = YahooTemporaryArchive.read(temporary)
    if manifest["symbol"] != symbol:
        raise ValueError("El temporal corresponde a otro instrumento.")
    if incoming.empty:
        raise ValueError("Descarga vacía; raw no se sustituye.")
    rows = [] if snapshot is None else snapshot["rows"]
    if snapshot is not None and snapshot["instrument"]["ticker"] != symbol:
        raise ValueError("La instantánea corresponde a otro instrumento.")
    if len(incoming) < len(rows):
        raise ValueError("La descarga tiene menos filas que raw; no se sustituye.")
    if not rows:
        return YahooPreparation("initial", temporary, None, "Carga inicial preparada.")
    if len(incoming) == len(rows) and max(incoming.index.date) == max(
        row["price_date"] for row in rows
    ):
        return YahooPreparation(
            "unchanged",
            temporary,
            None,
            "Coinciden cantidad de registros y última fecha; se consideran sin cambios.",
        )
    return YahooPreparation(
        "changed",
        temporary,
        archives.save(snapshot),
        "Copia diaria verificada; sustitución pendiente.",
    )
