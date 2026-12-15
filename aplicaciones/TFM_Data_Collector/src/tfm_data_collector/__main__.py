"""CLI de carga inicial en raw: Yahoo/FRED hasta 21/10/2026, WIKI completo hasta 2018.

No aplica migraciones, sustituye datos ni ofrece restitución. Las credenciales se
leen solo al ejecutar, nunca al importar. La validación aislada inyecta sus dobles.
"""

import argparse
import logging
import sys

from dotenv import dotenv_values
from sqlalchemy.exc import SQLAlchemyError

from tfm_data_collector.application.initial_load_service import InitialLoadService
from tfm_data_collector.download_arguments import parse_download_args
from tfm_data_collector.download_catalog import load_catalog
from tfm_data_collector.infrastructure.database import Database
from tfm_data_collector.infrastructure.fred_provider import FredProvider
from tfm_data_collector.infrastructure.initial_load_repository import (
    InitialLoadRepository,
)
from tfm_data_collector.infrastructure.wiki_provider import WikiProvider
from tfm_data_collector.infrastructure.yfinance_instrument_provider import (
    YFinanceInstrumentProvider,
)
from tfm_data_collector.paths import configuration_path


class DownloadCommand:
    """Carga fuentes seleccionadas; detiene el lote ante el primer fallo.

    Cada símbolo/serie se confirma por separado; WIKI completo es una transacción.
    Repetir un destino ya cargado se rechaza sin modificarlo. Los destinos aún
    vacíos pueden seleccionarse explícitamente tras un fallo de lote.
    """

    def run(self) -> None:
        """Valida argumentos, prepara dependencias y cierra siempre el motor.

        Sin --source selecciona las fuentes activas del catálogo. No hay fechas
        configurables ni restore. Salidas: 0 éxito, 2 argumentos, 1 carga fallida.
        """
        parser = argparse.ArgumentParser(
            description="Carga inicial en raw: Yahoo/FRED hasta 21/10/2026 y WIKI hasta 2018.",
            allow_abbrev=False,
        )
        parser.add_argument("command", choices=["download"])
        argv = sys.argv[1:]
        if not argv or argv[0] != "download":
            parser.parse_args(argv)
            return
        args = parse_download_args(argv[1:])
        try:
            catalog = load_catalog()["sources"]
            names = (
                [args.source]
                if args.source
                else [n for n, s in catalog.items() if s["enabled"]]
            )
            selection = []
            for name in names:
                source = catalog[name]
                if not source["enabled"]:
                    parser.error(f"La fuente {name} está desactivada en el catálogo.")
                key = "instruments" if name == "yahoo" else "series"
                symbols = (
                    [None]
                    if name == "wiki"
                    else args.symbols
                    or [x["symbol"] for x in source[key] if x["enabled"]]
                )
                selection.extend((name, symbol) for symbol in symbols)
            env_path = configuration_path()
            config = dotenv_values(env_path, interpolate=False)
            # Valida claves antes de iniciar cualquier carga de un lote multifuente.
            fred = (
                FredProvider(config.get("FRED_API_KEY") or "")
                if "fred" in names
                else None
            )
            wiki = (
                WikiProvider(config.get("NASDAQ_DATA_LINK_API_KEY") or "")
                if "wiki" in names
                else None
            )
            database = Database(env_path)
            try:
                repository = InitialLoadRepository(database.engine)
                for name, symbol in selection:
                    repository.assert_empty(name, symbol)
                service = InitialLoadService(repository)
                for name, symbol in selection:
                    if name == "yahoo":
                        rows = service.yahoo(YFinanceInstrumentProvider(symbol))
                    elif name == "fred":
                        rows = service.fred(fred, symbol)
                    else:
                        rows = service.wiki(wiki)
                    print(
                        f"Carga inicial {name} {symbol or 'WIKI/PRICES'}: {rows} filas.",
                        flush=True,
                    )
            finally:
                database.close()
        except SQLAlchemyError:
            parser.exit(
                1,
                "Error de PostgreSQL durante la carga inicial; unidad actual revertida.\n",
            )
        except (ValueError, TypeError, RuntimeError, OSError, KeyError) as error:
            parser.exit(
                1, f"Error de carga inicial ({type(error).__name__}): {error}\n"
            )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    DownloadCommand().run()
