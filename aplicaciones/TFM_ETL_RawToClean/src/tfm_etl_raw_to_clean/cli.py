"""Interfaz de consola y PyCharm; la operación predeterminada es exclusivamente de lectura."""

import argparse
import json
import logging
from pathlib import Path

import psycopg

from .config import Settings
from .service import ETLService

LOGGER = logging.getLogger(__name__)


def main() -> int:
    """Interpreta la orden, ejecuta el servicio y comunica errores sin exponer credenciales."""
    parser = argparse.ArgumentParser(description="ETL reproducible RAW → CLEAN del TFM")
    parser.add_argument(
        "command",
        choices=["inspect", "simulate", "run", "init-calendar"],
        nargs="?",
        default="inspect",
    )
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    parser.add_argument("--expect-database", help="Nombre exacto de la base de reproducción")
    args = parser.parse_args()
    if args.command != "inspect" and not args.expect_database:
        parser.error("Esta operación requiere --expect-database.")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        service = ETLService(Settings.from_env_file(args.env_file))
        if args.command == "inspect":
            result = service.inspect()
        elif args.command == "init-calendar":
            service.initialize_calendar(args.expect_database)
            result = {"calendar_initialized": True}
        else:
            result = service.run(args.expect_database, commit=args.command == "run")
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except ValueError as error:
        LOGGER.error("%s", error)
        return 2
    except psycopg.Error as error:
        LOGGER.error(
            "Error de PostgreSQL (%s, SQLSTATE %s). Transacción cancelada.",
            type(error).__name__,
            error.sqlstate,
        )
        LOGGER.error("Mensaje: %s", error.diag.message_primary)
        LOGGER.error("Detalle: %s", error.diag.message_detail)
        LOGGER.error("Tabla: %s", error.diag.table_name)
        LOGGER.error("Columna: %s", error.diag.column_name)
        LOGGER.error("Restricción: %s", error.diag.constraint_name)
        return 3
    return 0