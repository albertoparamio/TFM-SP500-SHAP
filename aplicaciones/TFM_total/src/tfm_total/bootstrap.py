"""Creación exclusiva de una base nueva e instalación transaccional de referencias."""

import hashlib
import json
from pathlib import Path
from typing import Any

import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo

from .config import Credentials
from .messages import announce


class DatabaseBootstrap:
    """Instala recursos versionados sin consultar ni modificar la base histórica."""

    LOAD_ORDER = (
        "control.market_calendar",
        "model.catalog_feature_families",
        "model.catalog_instruments",
        "model.catalog_features",
        "model.catalog_feature_instruments",
    )

    def __init__(
        self,
        credentials: Credentials,
        expected_database: str,
        resources: Path,
        maintenance_database: str = "postgres",
    ) -> None:
        """Valida el nombre nuevo y conserva la conexión de mantenimiento separada."""
        self.credentials = credentials
        self.name = credentials.values["DB_NAME"]
        self.resources = resources
        self.maintenance_database = maintenance_database
        if (
            self.name != expected_database
            or not self.name
            or len(self.name.encode("utf-8")) > 63
            or self.name
            in {"tfm_sp500_shap", "postgres", "template0", "template1", maintenance_database}
            or "\x00" in self.name
        ):
            raise ValueError("Nombre de base nueva no permitido o distinto del esperado.")

    def assets(self) -> dict[str, Any]:
        """Verifica las huellas de todos los archivos antes de crear la base."""
        manifest: dict[str, Any] = json.loads(
            (self.resources / "bootstrap_manifest.json").read_text()
        )
        for name, digest in manifest["sha256"].items():
            path = (self.resources / name).resolve()
            if not path.is_relative_to(self.resources.resolve()):
                raise ValueError("Ruta de recurso fuera del directorio de referencias.")
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError(f"El recurso {name} no coincide con la versión auditada.")
        return manifest

    def connect_admin(self, readonly: bool = False) -> psycopg.Connection[tuple[Any, ...]]:
        """Conecta a mantenimiento, nunca al destino antes de crearlo."""
        return psycopg.connect(
            make_conninfo(self.credentials.dsn, dbname=self.maintenance_database),
            autocommit=True,
            connect_timeout=10,
            options="-c default_transaction_read_only=" + ("on" if readonly else "off"),
        )

    def check(self, conn: psycopg.Connection[tuple[Any, ...]]) -> None:
        """Comprueba archivos, servidor, permiso CREATEDB y ausencia del destino; no escribe."""
        self.assets()
        if conn.execute("SELECT current_database()").fetchone() != (self.maintenance_database,):
            raise ValueError("Conexión de mantenimiento inesperada.")
        version = conn.execute("SELECT current_setting('server_version_num')::integer").fetchone()
        if version is None or version[0] < 160000:
            raise ValueError("La estructura auditada requiere PostgreSQL 16 o posterior.")
        if conn.execute(
            "SELECT rolcreatedb OR rolsuper FROM pg_roles WHERE rolname=current_user"
        ).fetchone() != (True,):
            raise ValueError("La cuenta necesita permiso CREATEDB para crear una base nueva.")
        if conn.execute("SELECT 1 FROM pg_database WHERE datname=%s", (self.name,)).fetchone():
            raise ValueError(f"La base {self.name} ya existe; no se borra ni se reutiliza.")

    def create(self, admin: psycopg.Connection[tuple[Any, ...]]) -> None:
        """Crea una base nueva; si falla la instalación, la deja sin reutilizar ni borrar."""
        announce(f"PREPARACIÓN | Verificando recursos y disponibilidad de la base {self.name}")
        self.check(admin)
        announce(f"PREPARACIÓN | Creando base {self.name}")
        # CREATE DATABASE no admite transacción; únicamente la instalación posterior es atómica.
        admin.execute(
            sql.SQL("CREATE DATABASE {} TEMPLATE template0 ENCODING 'UTF8'").format(
                sql.Identifier(self.name)
            )
        )
        manifest = self.assets()
        refs = json.loads((self.resources / "reference_data/manifest.json").read_text())
        tables = {f"{t['schema']}.{t['table']}": t for t in refs["tables"]}
        with psycopg.connect(self.credentials.dsn, connect_timeout=10) as conn:
            if conn.execute("SELECT current_database()").fetchone() != (self.name,):
                raise ValueError("La conexión de instalación no corresponde al destino nuevo.")
            announce(
                "PREPARACIÓN | Instalando esquemas, tablas, funciones, índices y restricciones..."
            )
            conn.execute((self.resources / "schema.sql").read_text(), prepare=False)
            for position, name in enumerate(self.LOAD_ORDER, start=1):
                announce(f"REFERENCIAS {position}/{len(self.LOAD_ORDER)} | Cargando {name}")
                table = tables[name]
                identifier = sql.Identifier(table["schema"], table["table"])
                columns = sql.SQL(",").join(sql.Identifier(c["name"]) for c in table["columns"])
                statement = sql.SQL(
                    "COPY {} ({}) FROM STDIN WITH (FORMAT CSV, HEADER TRUE, ENCODING 'UTF8')"
                ).format(identifier, columns)
                with (
                    conn.cursor().copy(statement) as writer,
                    (self.resources / "reference_data" / table["file"]).open("rb") as stream,
                ):
                    while block := stream.read(1024 * 1024):
                        writer.write(block)
                if conn.execute(
                    sql.SQL("SELECT count(*) FROM {}").format(identifier)
                ).fetchone() != (table["rows"],):
                    raise ValueError(f"Recuento inesperado en {name}.")
                announce(
                    f"REFERENCIAS | {name}: {table['rows']:,} filas verificadas (pendientes de confirmar)."
                )
                # COPY conserva los identificadores, pero no adelanta automáticamente sus secuencias.
                for column in table["columns"]:
                    sequence = conn.execute(
                        "SELECT pg_get_serial_sequence(%s,%s)", (name, column["name"])
                    ).fetchone()
                    if sequence and sequence[0]:
                        maximum = conn.execute(
                            sql.SQL("SELECT max({}) FROM {}").format(
                                sql.Identifier(column["name"]), identifier
                            )
                        ).fetchone()
                        if maximum and maximum[0] is not None:
                            conn.execute(
                                "SELECT setval(%s::regclass,%s,true)", (sequence[0], maximum[0])
                            )
            announce("PREPARACIÓN | Comprobando que las tablas de datos siguen vacías...")
            for table in manifest["tables"]:
                name = f"{table['schema']}.{table['table']}"
                if name not in self.LOAD_ORDER and conn.execute(
                    sql.SQL("SELECT EXISTS(SELECT 1 FROM {})").format(
                        sql.Identifier(table["schema"], table["table"])
                    )
                ).fetchone() != (False,):
                    raise ValueError(f"La tabla {name} debe quedar vacía tras preparar la base.")
        announce(
            f"PREPARACIÓN | Base {self.name} lista: estructura y cinco CSV confirmados; RAW y CLEAN vacíos."
        )
