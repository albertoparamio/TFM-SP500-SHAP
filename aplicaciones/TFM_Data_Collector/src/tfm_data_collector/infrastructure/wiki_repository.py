"""Persistencia de instantáneas WIKI en tres tablas PostgreSQL.

Identifica filas por descarga/página/posición, no por ticker/fecha.
La idempotencia evita reimportar una página, pero no deduplica registros
repetidos por el proveedor ni instantáneas independientes."""

from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    MetaData,
    Table,
    Text,
    select,
)
from sqlalchemy.dialects.postgresql import JSONB, insert

from tfm_data_collector.infrastructure.wiki_provider import validate_page


class WikiRepository:
    """Instantáneas separadas; cada página se importa en una transacción."""

    def __init__(self, engine, schema="raw"):
        """Define las tablas WIKI para engine en schema (raw por defecto).

        schema puede ser un esquema aislado de pruebas. No crea el esquema ni las
        tablas durante la construcción. Los JSONB conservan los campos originales."""
        self.engine = engine
        self.metadata = MetaData(schema=schema)
        self.downloads = Table(
            "wiki_downloads",
            self.metadata,
            Column("download_id", Text, primary_key=True),
            Column("started_at", DateTime(timezone=True), nullable=False),
            Column("archive_directory", Text, nullable=False),
            Column("complete", Boolean, nullable=False),
            Column("row_count", BigInteger, nullable=False),
        )
        self.pages = Table(
            "wiki_pages",
            self.metadata,
            Column(
                "download_id",
                Text,
                ForeignKey(f"{schema}.wiki_downloads.download_id"),
                primary_key=True,
            ),
            Column("page_number", Integer, primary_key=True),
            Column("sha256", Text, nullable=False),
            Column("received_at", DateTime(timezone=True), nullable=False),
            Column("metadata", JSONB, nullable=False),
        )
        self.prices = Table(
            "wiki_prices",
            self.metadata,
            Column("download_id", Text, primary_key=True),
            Column("page_number", Integer, primary_key=True),
            Column("ordinal", Integer, primary_key=True),
            Column("ticker", Text, nullable=False, index=True),
            Column("price_date", Date, nullable=False),
            Column("original", JSONB, nullable=False),
            ForeignKeyConstraint(
                ["download_id", "page_number"],
                [
                    f"{schema}.wiki_pages.download_id",
                    f"{schema}.wiki_pages.page_number",
                ],
            ),
        )

    def create_tables(self):
        """Crea las tablas WIKI ausentes; el esquema debe existir previamente.

        No migra tablas existentes. Propaga errores SQLAlchemy de DDL o permisos."""
        self.metadata.create_all(self.engine)

    def start(self, manifest, directory):
        """Registra manifest y directory si la descarga no estaba registrada.

        manifest aporta download_id y started_at; directory es la ruta del archivo.
        Inicializa complete=False y row_count=0. Conflictos de clave no actualizan
        el registro existente. Confirma una transacción independiente."""
        with self.engine.begin() as connection:
            connection.execute(
                insert(self.downloads)
                .values(
                    download_id=manifest["download_id"],
                    started_at=datetime.fromisoformat(manifest["started_at"]),
                    archive_directory=str(directory),
                    complete=False,
                    row_count=0,
                )
                .on_conflict_do_nothing()
            )

    def import_page(self, run_id, number, envelope, digest):
        """Importa una página de forma atómica y devuelve el número de filas nuevas.

        Args:
            run_id: descarga previamente registrada.
            number: número de página desde cero.
            envelope: received_at con zona, request_cursor y response original.
            digest: SHA-256 de los bytes archivados, calculado por el servicio.

        Comprueba estructura y recepción, inserta cabecera y filas en bloques de
        1.000 y aumenta row_count en una sola transacción. Si ya existe la página,
        exige la misma huella y devuelve 0; una huella distinta genera ValueError.
        SQLAlchemyError revierte cabecera, filas y recuento conjuntamente.
        No recalcula digest ni deduplica ticker/fecha entre páginas."""
        columns, rows, _ = validate_page(envelope["response"])
        received = datetime.fromisoformat(envelope["received_at"])
        if received.utcoffset() is None:
            raise ValueError("Fecha de recepción sin zona horaria.")
        with self.engine.begin() as connection:
            added = connection.execute(
                insert(self.pages)
                .values(
                    download_id=run_id,
                    page_number=number,
                    sha256=digest,
                    received_at=received,
                    metadata={
                        "columns": envelope["response"]["datatable"]["columns"],
                        "meta": envelope["response"]["meta"],
                        "request_cursor": envelope["request_cursor"],
                    },
                )
                .on_conflict_do_nothing()
                .returning(self.pages.c.page_number)
            ).scalar_one_or_none()
            if added is None:
                stored = connection.execute(
                    select(self.pages.c.sha256).where(
                        self.pages.c.download_id == run_id,
                        self.pages.c.page_number == number,
                    )
                ).scalar_one()
                if stored != digest:
                    raise ValueError("La página archivada difiere de la ya importada.")
                return 0
            records = []
            for ordinal, row in enumerate(rows):
                original = dict(zip(columns, row, strict=True))
                records.append(
                    {
                        "download_id": run_id,
                        "page_number": number,
                        "ordinal": ordinal,
                        "ticker": original["ticker"],
                        "price_date": date.fromisoformat(original["date"]),
                        "original": original,
                    }
                )
            for offset in range(0, len(records), 1000):
                connection.execute(
                    self.prices.insert(), records[offset : offset + 1000]
                )
            connection.execute(
                self.downloads.update()
                .where(self.downloads.c.download_id == run_id)
                .values(row_count=self.downloads.c.row_count + len(rows))
            )
        return len(rows)

    def finish(self, run_id):
        """Marca complete=True para run_id en una transacción independiente.

        El servicio debe haber comprobado el fin de paginación. Este método no
        verifica por sí solo la integridad del archivo ni la cobertura del mercado."""
        with self.engine.begin() as connection:
            connection.execute(
                self.downloads.update()
                .where(self.downloads.c.download_id == run_id)
                .values(complete=True)
            )
