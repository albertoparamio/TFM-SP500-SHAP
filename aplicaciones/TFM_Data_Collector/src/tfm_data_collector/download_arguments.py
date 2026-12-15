"""Argumentos de download y restore; sin red ni PostgreSQL.

Las tres fuentes están integradas en la carga inicial. Yahoo y FRED sin símbolos
utilizan su catálogo activo; WIKI siempre se carga completo.
"""

import argparse


def _symbol(value: str) -> str:
    """Normaliza identificadores; rechaza entradas vacías o con espacios internos."""
    symbol = value.strip().upper()
    if not symbol or any(char.isspace() for char in symbol):
        raise argparse.ArgumentTypeError(
            "El símbolo no puede estar vacío ni contener espacios."
        )
    return symbol


def parse_download_args(argv: list[str]) -> argparse.Namespace:
    """Acepta únicamente --source y --symbols, además de la ayuda estándar.

    source=None significa todas las fuentes; symbols=None, todo el catálogo
    de la fuente. Los símbolos repetidos se solicitan una sola vez, en orden.
    WIKI siempre se descarga completo. No decide fechas ni consulta el catálogo.
    """
    parser = argparse.ArgumentParser(
        prog="python -m tfm_data_collector download",
        description="Carga inicial: Yahoo/FRED hasta 21/10/2026 incluido; WIKI completo hasta 2018.",
        allow_abbrev=False,
    )
    parser.add_argument(
        "--source",
        choices=["yahoo", "fred", "wiki"],
        help="Fuente; si se omite se cargan todas las fuentes activas.",
    )
    parser.add_argument(
        "--symbols",
        nargs="+",
        type=_symbol,
        help="Instrumentos Yahoo o series FRED; requiere --source. Por defecto, su catálogo.",
    )
    args = parser.parse_args(argv)
    if args.symbols is not None:
        if args.source is None:
            parser.error("--symbols requiere --source yahoo o fred.")
        if args.source == "wiki":
            parser.error("WIKI se descarga completo y no admite --symbols.")
        args.symbols = list(dict.fromkeys(args.symbols))
    return args


def parse_restore_args(argv: list[str]) -> argparse.Namespace:
    """Exige una copia concreta y un símbolo Yahoo; no permite restituciones masivas."""
    from pathlib import Path

    parser = argparse.ArgumentParser(
        prog="python -m tfm_data_collector restore",
        description="Restituye una copia histórica Yahoo y respalda el estado actual.",
        allow_abbrev=False,
    )
    parser.add_argument("--source", choices=["yahoo"], required=True)
    parser.add_argument("--symbol", type=_symbol, required=True)
    parser.add_argument(
        "--backup",
        type=Path,
        required=True,
        help="Archivo ZIP histórico que se desea recuperar.",
    )
    return parser.parse_args(argv)
