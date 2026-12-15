"""Compara CLEAN con una referencia previamente copiada, en una conexión de solo lectura."""

import argparse
import json
from pathlib import Path
from typing import Any

import psycopg
from psycopg.rows import dict_row

from tfm_etl_raw_to_clean import Settings


class ReferenceComparator:
    """Contrasta todas las filas y columnas de las tres tablas de datos CLEAN."""

    def __init__(self, settings: Settings) -> None:
        """Recibe la conexión de pruebas sin acceder a configuraciones externas."""
        self.settings = settings

    def compare(self) -> dict[str, Any]:
        """Devuelve ausencias, filas adicionales y diferencias, sin escribir en PostgreSQL."""
        result: dict[str, Any] = {}
        tables = {
            "etl_daily_prices": ["instrument_id", "price_date"],
            "etl_fred_observations": ["download_id", "ordinal"],
            "etl_wiki_prices": ["download_id", "page_number", "ordinal"],
        }
        with psycopg.connect(
            self.settings.dsn, row_factory=dict_row, options="-c default_transaction_read_only=on"
        ) as connection:
            connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            for table, keys in tables.items():
                first = keys[0]
                result[table] = connection.execute(f"""
                    SELECT count(*) FILTER(WHERE c.{first} IS NOT NULL AND r.{first} IS NOT NULL) paired,
                    count(*) FILTER(WHERE c.{first} IS NULL) missing,
                    count(*) FILTER(WHERE r.{first} IS NULL) extra,
                    count(*) FILTER(WHERE c.{first} IS NOT NULL AND r.{first} IS NOT NULL
                        AND to_jsonb(c) IS DISTINCT FROM to_jsonb(r)) different
                    FROM clean.{table} c FULL JOIN reference.{table} r USING({",".join(keys)})
                """).fetchone()
        return result


def main() -> int:
    """Guarda un informe local y devuelve error si alguna tabla difiere de la referencia."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    result = ReferenceComparator(Settings.from_env_file(args.env_file)).compare()
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return int(any(row["missing"] or row["extra"] or row["different"] for row in result.values()))


if __name__ == "__main__":
    raise SystemExit(main())
