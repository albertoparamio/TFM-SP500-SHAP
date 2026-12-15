"""Comprobaciones previas y ejecución transaccional del cálculo MODEL."""

import json
from pathlib import Path
from typing import Any

import psycopg
from psycopg import sql

from .config import Credentials
from .messages import announce


class ModelDatabase:
    """Utiliza exclusivamente la conexión compartida y la función ya instalada."""

    def __init__(self, credentials: Credentials, expected_database: str) -> None:
        """Exige un destino explícito y rechaza la base histórica antes de conectar."""
        self.credentials = credentials
        self.expected_database = expected_database
        if (
            credentials.values["DB_NAME"] != expected_database
            or expected_database == "tfm_sp500_shap"
        ):
            raise ValueError(
                "El destino debe ser una base de reproducción, distinta de tfm_sp500_shap."
            )

    def connect(self, readonly: bool = False) -> psycopg.Connection[tuple[Any, ...]]:
        """Abre una conexión independiente; la llamada debe cerrarla al terminar."""
        return psycopg.connect(
            self.credentials.dsn,
            connect_timeout=10,
            options="-c default_transaction_read_only=" + ("on" if readonly else "off"),
        )

    def check(self) -> None:
        """Comprueba identidad, estructura, entradas estáticas y destinos vacíos en lectura."""
        with self.connect(readonly=True) as conn:
            identity = conn.execute("SELECT current_database()").fetchone()
            if identity is None or identity[0] != self.expected_database:
                raise ValueError("La conexión no corresponde a la base esperada.")
            if conn.execute(
                "SELECT to_regprocedure('model.calculate_all_model_schema()')"
            ).fetchone() == (None,):
                raise ValueError("Falta instalar model.calculate_all_model_schema() en el destino.")
            model = [
                r[0]
                for r in conn.execute("""SELECT tablename FROM pg_tables
                WHERE schemaname='model' AND tablename NOT LIKE 'catalog\\_%' ESCAPE '\\'
                ORDER BY tablename""")
            ]
            if len(model) != 44:
                raise ValueError("Se esperan las 44 tablas de datos MODEL auditadas.")
            targets = [("raw", t) for t in ("daily_prices", "fred_observations", "wiki_prices")]
            targets += [
                ("clean", t)
                for t in ("etl_daily_prices", "etl_fred_observations", "etl_wiki_prices")
            ]
            targets += [("model", t) for t in model]
            for schema, table in targets:
                if conn.execute(
                    sql.SQL("SELECT EXISTS(SELECT 1 FROM {}.{})").format(
                        sql.Identifier(schema), sql.Identifier(table)
                    )
                ).fetchone() == (True,):
                    raise ValueError(f"El destino {schema}.{table} contiene datos; no se vaciará.")
            for table in (
                "catalog_instruments",
                "catalog_features",
                "catalog_feature_families",
                "catalog_feature_instruments",
            ):
                if conn.execute(
                    sql.SQL("SELECT EXISTS(SELECT 1 FROM model.{})").format(sql.Identifier(table))
                ).fetchone() != (True,):
                    raise ValueError(f"Falta cargar model.{table}.")
            calendar = conn.execute(
                "SELECT max(calendar_date) FROM control.market_calendar"
            ).fetchone()
            if calendar is None or str(calendar[0]) != "2026-10-21":
                raise ValueError("El calendario debe estar cargado hasta el 21/10/2026 inclusive.")

    def check_existing(
        self, from_level: int, to_level: int, resources_dir: Path | None = None
    ) -> None:
        """Valida entradas y destinos desde la fase inicial, sin borrar datos.

        Los destinos posteriores deben estar vacíos aunque queden fuera del intervalo.
        Los catálogos iniciales se conservan; cada fase mantiene sus controles internos.
        """
        raw = {
            "daily_prices",
            "fred_downloads",
            "fred_observations",
            "fred_series",
            "instruments",
            "wiki_downloads",
            "wiki_pages",
            "wiki_prices",
        }
        clean = {
            "audit_wiki_20171108",
            "catalog_instruments",
            "control_etl_audit",
            "control_etl_runs",
            "etl_daily_prices",
            "etl_fred_observations",
            "etl_manifests",
            "etl_rule_details",
            "etl_wiki_prices",
            "map_fred_series",
            "map_wiki_series",
        }
        catalogs = {
            "catalog_instruments",
            "catalog_features",
            "catalog_feature_families",
            "catalog_feature_instruments",
        }
        schemas = []
        if from_level <= 3:
            schemas.append("raw")
        if from_level <= 4:
            schemas.append("clean")
        schemas.append("model")
        with self.connect(readonly=True) as conn:
            if conn.execute("SELECT current_database()").fetchone() != (self.expected_database,):
                raise ValueError("La conexión no corresponde a la base esperada.")
            version = conn.execute(
                "SELECT current_setting('server_version_num')::integer"
            ).fetchone()
            if version is None or version[0] < 160000:
                raise ValueError("La estructura auditada requiere PostgreSQL 16 o posterior.")

            def occupied(schema: str, table: str) -> bool:
                return conn.execute(
                    sql.SQL("SELECT EXISTS(SELECT 1 FROM {}.{})").format(
                        sql.Identifier(schema), sql.Identifier(table)
                    )
                ).fetchone() == (True,)

            tables: dict[str, set[str]] = {}
            for schema in schemas:
                tables[schema] = {
                    row[0]
                    for row in conn.execute(
                        "SELECT tablename FROM pg_tables WHERE schemaname=%s", (schema,)
                    )
                }
                expected = raw if schema == "raw" else clean if schema == "clean" else catalogs
                if not expected <= tables[schema]:
                    raise ValueError(f"Faltan tablas requeridas en {schema}.")
                if schema == "model" and len(tables[schema] - catalogs) != 44:
                    raise ValueError("Se esperan las 44 tablas de datos MODEL auditadas.")
            if from_level <= 4:
                calendar = conn.execute(
                    "SELECT max(calendar_date) FROM control.market_calendar"
                ).fetchone()
                if calendar is None or str(calendar[0]) != "2026-10-21":
                    raise ValueError(
                        "El calendario debe estar cargado hasta el 21/10/2026 inclusive."
                    )
            if "model" in schemas:
                for table in sorted(catalogs):
                    if not occupied("model", table):
                        raise ValueError(f"Falta cargar model.{table}.")
            if from_level <= 4 <= to_level and conn.execute(
                "SELECT to_regprocedure('model.calculate_all_model_schema()')"
            ).fetchone() in (None, (None,)):
                raise ValueError("Falta instalar model.calculate_all_model_schema() en el destino.")
            for phase, schema in ((2, "raw"), (3, "clean"), (4, "model")):
                if from_level <= phase:
                    targets = tables[schema] - catalogs if schema == "model" else tables[schema]
                    for table in sorted(targets):
                        if occupied(schema, table):
                            raise ValueError(
                                f"El destino {schema}.{table} contiene datos; no se vaciará."
                            )
            if from_level == 3:
                for table in ("daily_prices", "fred_observations", "wiki_prices"):
                    if not occupied("raw", table):
                        raise ValueError(f"Faltan datos de entrada en raw.{table}.")
                self._check_raw_complete(
                    conn, resources_dir or Path(__file__).resolve().parents[2] / "resources"
                )
            elif from_level == 4:
                for table in ("etl_daily_prices", "etl_fred_observations", "etl_wiki_prices"):
                    if not occupied("clean", table):
                        raise ValueError(f"Faltan datos de entrada en clean.{table}.")
            elif from_level == 5 and not any(
                occupied("model", table) for table in sorted(tables["model"] - catalogs)
            ):
                raise ValueError("Faltan datos de entrada en MODEL para generar datasets.")

    def _check_raw_complete(
        self, conn: psycopg.Connection[tuple[Any, ...]], resources_dir: Path
    ) -> None:
        """Exige el universo RAW auditado y la descarga WIKI finalizada."""
        references = json.loads((resources_dir / "reference_ids.json").read_text())
        for source, query in (
            ("yahoo", "SELECT instrument_id,ticker FROM raw.instruments"),
            ("fred", "SELECT download_id,series_id FROM raw.fred_downloads"),
        ):
            actual = sorted(conn.execute(query).fetchall())
            expected = sorted((item["id"], item["symbol"]) for item in references[source])
            if actual != expected:
                raise ValueError(
                    f"RAW {source}: faltan unidades o difieren de la referencia auditada."
                )
        if (
            conn.execute("""SELECT EXISTS(
            SELECT 1 FROM raw.instruments i WHERE NOT EXISTS(
                SELECT 1 FROM raw.daily_prices p WHERE p.instrument_id=i.instrument_id))""").fetchone()
            != (False,)
        ):
            raise ValueError("RAW Yahoo contiene instrumentos sin precios.")
        if conn.execute("""SELECT EXISTS(
            SELECT 1 FROM raw.fred_downloads d WHERE d.observation_count <= 0
            OR d.observation_count <> (SELECT count(*) FROM raw.fred_observations o
                                      WHERE o.download_id=d.download_id))""").fetchone() != (
            False,
        ):
            raise ValueError("RAW FRED contiene descargas incompletas.")
        downloads = conn.execute(
            "SELECT download_id,complete,row_count FROM raw.wiki_downloads"
        ).fetchall()
        if len(downloads) != 1 or downloads[0][1] is not True or downloads[0][2] <= 0:
            raise ValueError("RAW WIKI requiere una única descarga completa y no vacía.")
        if conn.execute("SELECT count(*) FROM raw.wiki_prices").fetchone() != (downloads[0][2],):
            raise ValueError("RAW WIKI no coincide con el recuento de la descarga completa.")

    def calculate(self) -> None:
        """Invoca la función existente y confirma solamente si todos sus pasos terminan."""
        with self.connect() as conn:
            if conn.execute("SELECT current_database()").fetchone() != (self.expected_database,):
                raise ValueError("Identidad de base de datos inesperada.")
            announce(
                "MODEL | Iniciando calculate_all_model_schema(); se mostrarán sus pasos internos."
            )
            conn.add_notice_handler(
                lambda diag: announce(diag.message_primary or "Aviso PostgreSQL")
            )
            conn.execute("SELECT model.calculate_all_model_schema()")

    def prepare_identifier(self, source: str, symbol: str, identifier: int) -> None:
        """Prepara el ID auditado de la próxima unidad RAW, sin insertar metadatos ficticios."""
        table, key, symbol_column = self._raw_identity(source)
        with self.connect() as conn:
            if conn.execute("SELECT current_database()").fetchone() != (self.expected_database,):
                raise ValueError("Destino inesperado al preparar identificadores.")
            query = sql.SQL("SELECT 1 FROM {} WHERE {}=%s OR {}=%s LIMIT 1").format(
                sql.Identifier("raw", table), sql.Identifier(key), sql.Identifier(symbol_column)
            )
            if conn.execute(query, (identifier, symbol)).fetchone():
                raise ValueError(f"La unidad RAW {source}/{symbol} ya existe; no se sustituye.")
            sequence = conn.execute(
                "SELECT pg_get_serial_sequence(%s,%s)", (f"raw.{table}", key)
            ).fetchone()
            if not sequence or not sequence[0]:
                raise ValueError(f"Falta la secuencia de raw.{table}.{key}.")
            conn.execute("SELECT setval(%s::regclass,%s,false)", (sequence[0], identifier))

    def verify_identifier(self, source: str, symbol: str, identifier: int) -> None:
        """Verifica el ID generado por el cargador antes de continuar con la siguiente unidad."""
        table, key, symbol_column = self._raw_identity(source)
        with self.connect(readonly=True) as conn:
            rows = conn.execute(
                sql.SQL("SELECT {} FROM {} WHERE {}=%s").format(
                    sql.Identifier(key), sql.Identifier("raw", table), sql.Identifier(symbol_column)
                ),
                (symbol,),
            ).fetchall()
            if rows != [(identifier,)]:
                raise ValueError(f"Identificador incoherente tras cargar {source}/{symbol}.")

    def finish_identifiers(self) -> None:
        """Deja las secuencias por encima del máximo tras cargar los IDs históricos con huecos."""
        with self.connect() as conn:
            for source in ("yahoo", "fred"):
                table, key, _ = self._raw_identity(source)
                sequence = conn.execute(
                    "SELECT pg_get_serial_sequence(%s,%s)", (f"raw.{table}", key)
                ).fetchone()
                maximum = conn.execute(
                    sql.SQL("SELECT max({}) FROM {}").format(
                        sql.Identifier(key), sql.Identifier("raw", table)
                    )
                ).fetchone()
                if sequence and sequence[0] and maximum and maximum[0] is not None:
                    conn.execute("SELECT setval(%s::regclass,%s,true)", (sequence[0], maximum[0]))

    @staticmethod
    def _raw_identity(source: str) -> tuple[str, str, str]:
        """Selecciona exclusivamente nombres internos de tablas y columnas permitidas."""
        if source == "yahoo":
            return "instruments", "instrument_id", "ticker"
        if source == "fred":
            return "fred_downloads", "download_id", "series_id"
        raise ValueError("Fuente sin identificador numérico compatible.")
