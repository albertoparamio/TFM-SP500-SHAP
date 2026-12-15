"""Acceso transaccional, referencias congeladas y auditoría de cada regla del ETL."""

import json
from importlib.resources import files
from typing import Any
from uuid import uuid4

import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb

from .config import RULE_VERSION

Row = dict[str, Any]


def resource(name: str) -> str:
    """Obtiene un recurso distribuido con el paquete, independiente del directorio actual."""
    return files("tfm_etl_raw_to_clean").joinpath(name).read_text(encoding="utf-8")


class Repository:
    """Encapsula SQL y trazabilidad sobre una única conexión y transacción del servicio."""

    def __init__(self, connection: psycopg.Connection[Row]) -> None:
        """Recibe una conexión cuya transacción pertenece al coordinador."""
        self.connection = connection
        self._proposal_tables: set[str] = set()

    def execute(self, query: str, params: dict[str, Any] | None = None) -> None:
        """Ejecuta SQL interno parametrizado, sin confirmar parcialmente la transacción."""
        self.connection.execute(query, params)

    def rows(self, query: str, params: dict[str, Any] | None = None) -> list[Row]:
        """Devuelve las filas de consultas acotadas o metadatos de control."""
        return self.connection.execute(query, params).fetchall()

    def script(self, name: str) -> None:
        """Ejecuta un recurso SQL versionado del paquete."""
        self.execute(resource("sql/" + name + ".sql"))

    def check_empty(self) -> None:
        """Impide alterar cualquier tabla CLEAN con datos, incluidas tablas desconocidas."""
        for row in self.rows("SELECT tablename FROM pg_tables WHERE schemaname='clean'"):
            query = sql.SQL("SELECT EXISTS(SELECT 1 FROM clean.{}) AS occupied").format(
                sql.Identifier(row["tablename"])
            )
            found = self.connection.execute(query).fetchone()
            if found and found["occupied"]:
                raise ValueError("CLEAN contiene datos: se cancela sin modificarlo.")

    def references(self) -> None:
        """Carga mapas estables y verifica que el calendario coincide con la referencia."""
        data = json.loads(resource("references.json"))
        actual = self.rows(
            "SELECT calendar_date::text,status FROM control.market_calendar ORDER BY calendar_date"
        )
        expected = [
            {"calendar_date": r["calendar_date"], "status": r["status"]}
            for r in data["calendar_snapshot"]
        ]
        if actual != expected:
            raise ValueError("El calendario difiere de la referencia auditada; revisión necesaria.")
        with self.connection.cursor() as cursor:
            cursor.executemany(
                "INSERT INTO clean.map_fred_series VALUES (%s,%s)",
                [(r["series_id"], r["instrument_id"]) for r in data["fred_map_snapshot"]],
            )
            cursor.executemany(
                "INSERT INTO clean.map_wiki_series VALUES (%s,%s)",
                [(r["ticker"], r["instrument_id"]) for r in data["wiki_map_snapshot"]],
            )
        self.execute("""INSERT INTO clean.catalog_instruments
            SELECT 'WIKI',instrument_id,ticker,'EQUITY','volume','ETL_CLEAN','SHARES','1.0'
            FROM clean.map_wiki_series""")
        for table, field, mapping, map_field in [
            ("wiki_prices", "ticker", "map_wiki_series", "ticker"),
            ("fred_downloads", "series_id", "map_fred_series", "series_id"),
        ]:
            if self.rows(
                f"SELECT 1 FROM raw.{table} r LEFT JOIN clean.{mapping} m "
                f"ON r.{field}=m.{map_field} WHERE m.instrument_id IS NULL LIMIT 1"
            ):
                raise ValueError("Universo desconocido: falta una correspondencia auditada.")

    def apply(
        self,
        source: str,
        rule: str,
        table: str,
        changes_sql: str,
        value_field: str,
        params: Row | None = None,
    ) -> int:
        """Audita y aplica una propuesta de cambios calculada sobre el estado anterior.

        La propuesta debe devolver claves, instrument_id, price_date, old_row,
        new_value y details. Su materialización evita reutilizar valores recién imputados.
        """
        run_id = str(uuid4())
        proposal = "proposed_" + table
        # Se reutiliza una tabla por fuente: crear miles de tablas en una transacción
        # agotaría los bloqueos del servidor aunque se eliminasen inmediatamente.
        if proposal not in self._proposal_tables:
            self.execute(f"CREATE TEMP TABLE {proposal} ON COMMIT DROP AS " + changes_sql, params)
            self._proposal_tables.add(proposal)
        else:
            self.execute(f"TRUNCATE {proposal}")
            self.execute(f"INSERT INTO {proposal} " + changes_sql, params)
        count = self.rows(f"SELECT count(*) AS n FROM {proposal}")[0]["n"]
        if count == 0:
            return 0
        # Las propuestas suelen ser pequeñas: estadísticas evitan escanear CLEAN entero.
        self.execute(f"ANALYZE {proposal}")

        self.execute(
            "INSERT INTO clean.control_etl_runs VALUES "
            "(%(run)s,%(source)s,clock_timestamp(),%(version)s,%(n)s,%(n)s,0,0)",
            {"run": run_id, "source": source, "version": RULE_VERSION, "n": count},
        )

        self.execute(
            f"""INSERT INTO clean.control_etl_audit
            SELECT %(run)s,instrument_id,price_date,'UPDATE',%(rule)s,old_row,
            old_row,old_row || jsonb_build_object(%(field)s::text,new_value) FROM {proposal}""",
            {"run": run_id, "rule": rule, "field": value_field},
        )
        self.execute(
            "INSERT INTO clean.etl_rule_details "
            f"SELECT %(run)s,instrument_id,price_date,details FROM {proposal}",
            {"run": run_id},
        )
        # Los nombres proceden exclusivamente de clases internas, nunca de entrada del usuario.
        keys = {
            "etl_daily_prices": ["instrument_id", "price_date"],
            "etl_fred_observations": ["download_id", "ordinal"],
            "etl_wiki_prices": ["download_id", "page_number", "ordinal"],
        }[table]
        join = " AND ".join(f"c.{key}=p.{key}" for key in keys)
        self.execute(
            f"UPDATE clean.{table} c SET {value_field}=p.new_value FROM {proposal} p WHERE {join}"
        )

        return int(count)

    def record_counts(
        self, source: str, input_count: int, accepted: int, excluded: int, details: Row
    ) -> None:
        """Registra el balance de cada fuente y los parámetros que determinaron la carga."""
        run_id = str(uuid4())
        self.execute(
            "INSERT INTO clean.control_etl_runs VALUES "
            "(%(run)s,%(source)s,clock_timestamp(),%(version)s,%(i)s,%(a)s,%(e)s,0)",
            {
                "run": run_id,
                "source": source,
                "version": RULE_VERSION,
                "i": input_count,
                "a": accepted,
                "e": excluded,
            },
        )
        # El manifiesto permite identificar los parámetros sin alterar el contrato RAW.
        self.connection.execute(
            "INSERT INTO clean.etl_manifests VALUES (%s,%s)", (run_id, Jsonb(details))
        )
