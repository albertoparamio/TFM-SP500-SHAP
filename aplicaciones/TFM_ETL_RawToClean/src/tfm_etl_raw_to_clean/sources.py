"""Transformadores por fuente; cada clase preserva el contrato de datos RAW."""

import logging
from abc import ABC, abstractmethod
from uuid import uuid4

from .config import CUTOFF, WIKI_CUTOFF
from .repository import Repository, Row, resource

LOGGER = logging.getLogger(__name__)


class SourceETL(ABC):
    """Contrato común para cargar, transformar y comprobar una fuente."""

    def __init__(self, repository: Repository) -> None:
        """Comparte el repositorio y la transacción con las restantes fuentes."""
        self.repo = repository

    @abstractmethod
    def run(self) -> Row:
        """Ejecuta la fuente y devuelve su balance de registros."""

    def load(
        self,
        source: str,
        raw_table: str,
        clean_table: str,
        date_field: str,
        accepted: str,
        mapping: str,
        id_expr: str,
        cutoff: object,
    ) -> Row:
        """Copia las filas admitidas y registra individualmente todas las exclusiones."""
        self.repo.execute(
            f"""INSERT INTO clean.{clean_table}
            SELECT r.* FROM raw.{raw_table} r {mapping}
            LEFT JOIN control.market_calendar cal ON cal.calendar_date=r.{date_field}
            WHERE {accepted}""",
            {"cutoff": cutoff},
        )
        self.repo.execute(f"ANALYZE clean.{clean_table}")
        run = str(uuid4())

        result = self.repo.rows(
            f"SELECT (SELECT count(*) FROM raw.{raw_table}) input,"
            f"(SELECT count(*) FROM clean.{clean_table}) accepted"
        )[0]

        result["excluded"] = result["input"] - result["accepted"]

        self.repo.execute(
            "INSERT INTO clean.control_etl_runs VALUES "
            "(%(run)s,%(source)s,clock_timestamp(),'raw-clean-1.0',"
            "%(input)s,%(accepted)s,%(excluded)s,0)",
            {**result, "run": run, "source": source},
        )

        self.repo.execute(
            f"""INSERT INTO clean.control_etl_audit
            SELECT %(run)s,{id_expr},r.{date_field},'EXCLUDE',
            CASE WHEN r.{date_field}>%(cutoff)s THEN 'limite_temporal'
                 WHEN cal.status='CLOSED' THEN 'sesion_cerrada'
                 ELSE 'regla_universo_{source}' END,
            to_jsonb(r),NULL,NULL
            FROM raw.{raw_table} r {mapping}
            LEFT JOIN control.market_calendar cal ON cal.calendar_date=r.{date_field}
            WHERE NOT ({accepted})""",
            {"cutoff": cutoff, "run": run},
        )

        return result


class YahooETL(SourceETL):
    """Reproduce las exclusiones y la reparación de volúmenes de Yahoo."""

    def run(self) -> Row:
        """Carga hasta el límite, imputa tres huecos y alinea el volumen de SP500TR."""
        accepted = """r.price_date<=%(cutoff)s
          AND NOT(i.ticker='^GSPC' AND r.price_date<DATE '1950-01-01' AND r.volume=0)
          AND NOT(i.ticker='^VIX' AND cal.status='CLOSED')
          AND (i.ticker<>'^SP500TR' OR EXISTS(SELECT 1 FROM raw.daily_prices g
               JOIN raw.instruments gi USING(instrument_id) WHERE gi.ticker='^GSPC'
               AND g.price_date=r.price_date AND g.price_date>=DATE '1950-01-01'))"""
        counts = self.load(
            "YAHOO",
            "daily_prices",
            "etl_daily_prices",
            "price_date",
            accepted,
            "JOIN raw.instruments i USING(instrument_id)",
            "r.instrument_id",
            CUTOFF,
        )
        self.repo.apply(
            "YAHOO", "media_5_5", "etl_daily_prices", resource("sql/yahoo_volume.sql"), "volume"
        )
        self.repo.apply(
            "YAHOO",
            "volumen_sp500tr_desde_gspc",
            "etl_daily_prices",
            """
            SELECT c.instrument_id,c.price_date,to_jsonb(c) old_row,g.volume new_value,
                   jsonb_build_object('ticker_origen','^GSPC') details
            FROM clean.etl_daily_prices c JOIN raw.instruments i USING(instrument_id)
            JOIN (clean.etl_daily_prices g JOIN raw.instruments gi ON
              gi.instrument_id=g.instrument_id AND gi.ticker='^GSPC')
              ON g.price_date=c.price_date
            WHERE i.ticker='^SP500TR' AND c.volume IS DISTINCT FROM g.volume""",
            "volume",
        )
        return counts


class FredETL(SourceETL):
    """Conserva las sesiones OPEN y reproduce las imputaciones de tipos y volatilidad."""

    def run(self) -> Row:
        """Interpola tipos antes de derivar el diferencial, preservando el JSON de origen."""
        counts = self.load(
            "FRED",
            "fred_observations",
            "etl_fred_observations",
            "observation_date",
            "r.observation_date<=%(cutoff)s AND cal.status='OPEN'",
            "JOIN raw.fred_downloads d USING(download_id) "
            "JOIN clean.map_fred_series m USING(series_id)",
            "m.instrument_id",
            CUTOFF,
        )
        for rule, script in [
            ("lineal_sesiones_2dp", "fred_interpolate"),
            ("diferencial_tipos_2dp", "fred_spread"),
        ]:
            self.repo.apply(
                "FRED",
                rule,
                "etl_fred_observations",
                resource("sql/" + script + ".sql"),
                "value_original",
            )
        if self.repo.rows(
            "SELECT 1 FROM clean.etl_fred_observations WHERE value_original='.' LIMIT 1"
        ):
            raise ValueError("Quedan huecos FRED sin una regla aplicable; se revierte la carga.")
        return counts


class WikiETL(SourceETL):
    """Reproduce volúmenes, OHLC y la reconstrucción documentada del 8 de noviembre."""

    def run(self) -> Row:
        """Procesa por ticker para limitar memoria, sin redondear globalmente los volúmenes."""
        counts = self.load(
            "WIKI",
            "wiki_prices",
            "etl_wiki_prices",
            "price_date",
            "r.price_date<=%(cutoff)s AND cal.status='OPEN'",
            "JOIN clean.map_wiki_series m USING(ticker)",
            "m.instrument_id",
            WIKI_CUTOFF,
        )
        tickers = self.repo.rows(
            "SELECT DISTINCT ticker FROM clean.etl_wiki_prices ORDER BY ticker"
        )
        for index, row in enumerate(tickers):
            if index % 100 == 0:
                LOGGER.info("WIKI: %s de %s símbolos", index, len(tickers))
            for rule in ["wiki_volume", "wiki_ohlc"]:
                self.repo.apply(
                    "WIKI",
                    rule,
                    "etl_wiki_prices",
                    resource("sql/" + rule + ".sql"),
                    "original",
                    row,
                )
        self.patch_missing_session()
        counts["inserted"] = self.repo.rows("SELECT count(*) n FROM clean.audit_wiki_20171108")[0][
            "n"
        ]
        counts["accepted"] += counts["inserted"]
        return counts

    def patch_missing_session(self) -> None:
        """Crea la sesión ausente, audita la propuesta y redondea únicamente su volumen."""
        if self.repo.rows(
            "SELECT 1 FROM clean.etl_wiki_prices WHERE price_date='2017-11-08' LIMIT 1"
        ):
            raise ValueError("WIKI ya contiene 2017-11-08: el parche histórico requiere revisión.")
        self.repo.execute(
            "CREATE TEMP TABLE wiki_patch ON COMMIT DROP AS "
            + resource("sql/wiki_patch_proposal.sql")
        )
        if self.repo.rows("SELECT 1 FROM wiki_patch WHERE invalid LIMIT 1"):
            raise ValueError("El parche WIKI tiene entradas no válidas.")
        self.repo.execute("""INSERT INTO clean.etl_wiki_prices
            SELECT download_id,page_number,ordinal,ticker,price_date,original FROM wiki_patch""")
        self.repo.execute("""INSERT INTO clean.audit_wiki_20171108
          SELECT ticker,'wiki-20171108-v1',NULL,
          jsonb_build_object('download_id',download_id,'page_number',page_number,'ordinal',ordinal,
            'ticker',ticker,'price_date',price_date,'original',original),
          previous_row,samples,n_before,n_after,factor,
          'OHLC=cierre previo; volumen=media hasta 5+5; ajuste=factor previo',
          md5(original::text),clock_timestamp(),current_user,txid_current(),NULL,NULL FROM wiki_patch""")
        self.repo.apply(
            "WIKI",
            "redondeo_volumen_sesion_reconstruida",
            "etl_wiki_prices",
            """
          SELECT c.download_id,c.page_number,c.ordinal,c.price_date,m.instrument_id,
          to_jsonb(c) old_row,jsonb_set(c.original,'{volume}',
            to_jsonb(round((c.original->>'volume')::numeric))) new_value,
          jsonb_build_object('precision',0) details
          FROM clean.etl_wiki_prices c JOIN clean.map_wiki_series m USING(ticker)
          WHERE c.price_date=DATE '2017-11-08' AND
            (c.original->>'volume')::numeric<>round((c.original->>'volume')::numeric)""",
            "original",
        )
        self.repo.execute("DROP TABLE wiki_patch")
