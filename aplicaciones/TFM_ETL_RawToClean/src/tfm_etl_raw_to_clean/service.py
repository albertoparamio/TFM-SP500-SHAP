"""Coordinación atómica del ETL y comprobaciones del contrato de reproducción."""

import hashlib
import json
import logging

import psycopg
from psycopg.rows import dict_row

from .config import CUTOFF, RULE_VERSION, WIKI_CUTOFF, Settings
from .repository import Repository, Row, resource
from .sources import FredETL, WikiETL, YahooETL

LOGGER = logging.getLogger(__name__)


class ETLService:
    """Punto de entrada reutilizable por el futuro orquestador general del experimento."""

    def __init__(self, settings: Settings) -> None:
        """Conserva la configuración sin abrir conexiones ni realizar trabajo implícito."""
        self.settings = settings

    def inspect(self) -> Row:
        """Consulta únicamente metadatos; PostgreSQL impide cualquier escritura."""
        with psycopg.connect(
            self.settings.dsn,
            row_factory=dict_row,
            options="-c default_transaction_read_only=on",
            connect_timeout=10,
        ) as connection:
            repo = Repository(connection)
            identity = repo.rows(
                "SELECT current_database() database,"
                "current_setting('transaction_read_only') readonly"
            )[0]
            identity["tables"] = repo.rows(
                "SELECT schemaname,tablename FROM pg_tables "
                "WHERE schemaname IN ('raw','clean','control') "
                "ORDER BY 1,2"
            )
            return identity

    def run(self, expected_database: str, *, commit: bool = False) -> Row:
        """Ejecuta todo en una transacción; por defecto revierte incluso si tiene éxito.

        Solo admite una base identificada explícitamente y distinta de la base histórica.
        RAW y el calendario se consultan; no se actualizan ni se recrean.
        """
        with psycopg.connect(
            self.settings.dsn, row_factory=dict_row, connect_timeout=10
        ) as connection:
            repo = Repository(connection)
            repo.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
            # Miles de consultas breves no amortizan la compilación JIT de PostgreSQL.
            repo.execute("SET LOCAL jit=off")
            identity = repo.rows("SELECT current_database() name")[0]["name"]
            if identity != expected_database or identity == "tfm_sp500_shap":
                raise ValueError("La base de destino no es la base de reproducción autorizada.")
            repo.execute("SELECT pg_advisory_xact_lock(7260212026)")
            repo.check_empty()
            repo.script("schema")
            repo.references()
            self.preflight(repo)
            result: Row = {
                "database": identity,
                "cutoff": str(CUTOFF),
                "rule_version": RULE_VERSION,
                "committed": commit,
                "sources": {},
            }
            for name, transformer in [("YAHOO", YahooETL), ("FRED", FredETL), ("WIKI", WikiETL)]:
                LOGGER.info("Iniciando %s", name)
                counts = transformer(repo).run()
                result["sources"][name] = counts
                repo.record_counts(
                    name,
                    counts["input"],
                    counts["accepted"],
                    counts["excluded"],
                    {
                        "cutoff": str(CUTOFF),
                        "counts": counts,
                        "references_sha256": hashlib.sha256(
                            resource("references.json").encode()
                        ).hexdigest(),
                    },
                )
            self.validate(repo)
            # Fuerza las restricciones diferidas también en una simulación con rollback.
            repo.execute("SET CONSTRAINTS ALL IMMEDIATE")
            if not commit:
                connection.rollback()
            return result

    def preflight(self, repo: Repository) -> None:
        """Exige calendario para las fechas admitidas y rechaza descargas ambiguas.

        Las fechas fuera del intervalo se excluyen al cargar cada fuente; no necesitan
        sesiones en el calendario limitado al experimento.
        """
        for table, field, cutoff in [
            ("daily_prices", "price_date", CUTOFF),
            ("fred_observations", "observation_date", CUTOFF),
            ("wiki_prices", "price_date", WIKI_CUTOFF),
        ]:
            if repo.rows(
                f"SELECT 1 FROM raw.{table} r LEFT JOIN control.market_calendar c "
                f"ON c.calendar_date=r.{field} "
                f"WHERE r.{field}<=%(cutoff)s AND c.calendar_date IS NULL LIMIT 1",
                {"cutoff": cutoff},
            ):
                raise ValueError(f"Hay fechas sin calendario en RAW.{table}.")
        if repo.rows(
            "SELECT series_id FROM raw.fred_downloads GROUP BY series_id HAVING count(*)>1"
        ):
            raise ValueError(
                "FRED contiene varias descargas por serie; debe seleccionarse una versión."
            )
        if repo.rows("SELECT ticker FROM raw.instruments GROUP BY ticker HAVING count(*)>1"):
            raise ValueError("Hay instrumentos Yahoo ambiguos.")
        if repo.rows("SELECT 1 FROM raw.wiki_prices WHERE ordinal<0 LIMIT 1"):
            raise ValueError("RAW WIKI contiene ordinales reservados para filas sintéticas.")

    def validate(self, repo: Repository) -> None:
        """Comprueba los invariantes mínimos de salida antes de confirmar la transacción."""
        checks = {
            "precios Yahoo posteriores al límite": "SELECT 1 FROM clean.etl_daily_prices WHERE price_date>'2026-10-21' LIMIT 1",
            "datos FRED posteriores al límite": "SELECT 1 FROM clean.etl_fred_observations WHERE observation_date>'2026-10-21' LIMIT 1",
            "datos WIKI posteriores a 2018": "SELECT 1 FROM clean.etl_wiki_prices WHERE price_date>'2018-12-31' LIMIT 1",
            "volúmenes WIKI sin resolver": "SELECT 1 FROM clean.etl_wiki_prices WHERE "
            "coalesce((original->>'volume')::numeric,0)<=0 OR "
            "coalesce((original->>'adj_volume')::numeric,0)<=0 LIMIT 1",
            "aperturas WIKI sin resolver": "SELECT 1 FROM clean.etl_wiki_prices WHERE "
            "original->>'open' IS NULL OR original->>'adj_open' IS NULL LIMIT 1",
        }
        for name, query in checks.items():
            if repo.rows(query):
                raise ValueError("Validación fallida: " + name)

    def initialize_calendar(self, expected_database: str) -> None:
        """Instala explícitamente el calendario congelado solo si CONTROL está vacío.

        Este paso de preparación no forma parte del ETL. Nunca reemplaza un calendario.
        """
        with psycopg.connect(self.settings.dsn, row_factory=dict_row) as connection:
            repo = Repository(connection)
            name = repo.rows("SELECT current_database() name")[0]["name"]
            if name != expected_database or name == "tfm_sp500_shap":
                raise ValueError("Destino de calendario no permitido.")
            repo.execute("SELECT pg_advisory_xact_lock(7260212026)")
            repo.execute("CREATE SCHEMA IF NOT EXISTS control")
            repo.execute("""CREATE TABLE IF NOT EXISTS control.market_calendar (
                calendar_date date PRIMARY KEY,status varchar NOT NULL,session_type varchar,
                holiday_name text,closure_type varchar,source text,verified boolean,notes text)""")
            if repo.rows("SELECT 1 FROM control.market_calendar LIMIT 1"):
                raise ValueError("El calendario ya contiene datos; no se sobrescribe.")
            data = json.loads(resource("references.json"))["calendar_snapshot"]
            with connection.cursor() as cursor:
                cursor.executemany(
                    "INSERT INTO control.market_calendar VALUES "
                    "(%(calendar_date)s,%(status)s,%(session_type)s,%(holiday_name)s,"
                    "%(closure_type)s,%(source)s,%(verified)s,%(notes)s)",
                    data,
                )
