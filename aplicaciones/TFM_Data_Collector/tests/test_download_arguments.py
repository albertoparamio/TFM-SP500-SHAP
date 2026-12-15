"""Contrato público del parser; no ejecuta servicios ni accede a datos.

Cubre las seis selecciones válidas, restricciones de fuente/símbolos, opciones
retiradas, normalización y ayuda. No demuestra que la CLI ya esté conectada.
"""

import pytest

from tfm_data_collector.download_arguments import parse_download_args


@pytest.mark.parametrize(
    "argv,source,symbols",
    [
        ([], None, None),
        (["--source", "yahoo"], "yahoo", None),
        (["--source", "fred"], "fred", None),
        (["--source", "wiki"], "wiki", None),
        (
            ["--source", "yahoo", "--symbols", "SPY", "^SP500TR"],
            "yahoo",
            ["SPY", "^SP500TR"],
        ),
        (
            ["--source", "fred", "--symbols", "DGS10", "T10Y2Y"],
            "fred",
            ["DGS10", "T10Y2Y"],
        ),
    ],
)
def test_supported_selection(argv, source, symbols):
    assert vars(parse_download_args(argv)) == {"source": source, "symbols": symbols}


@pytest.mark.parametrize(
    "argv",
    [
        ["--symbols", "SPY"],
        ["--source", "wiki", "--symbols", "AAPL"],
        ["--source", "other"],
        ["--source"],
        ["--source", "yahoo", "--symbols"],
        ["--source", "fred", "--symbols", " "],
        ["--source", "fred", "--symbols", "DGS 10"],
        ["--sou", "yahoo"],
    ],
)
def test_invalid_selection(argv):
    with pytest.raises(SystemExit) as error:
        parse_download_args(argv)
    assert error.value.code == 2


@pytest.mark.parametrize(
    "option",
    [
        "--tickers",
        "--symbol",
        "--period",
        "--start",
        "--end",
        "--interval",
        "--as-of",
        "--env",
        "--output",
        "--resume",
        "--update",
        "--refresh",
        "--sync",
        "--dry-run",
        "--fred-series",
        "--wiki",
        "--import-fred",
    ],
)
def test_removed_options_rejected(option):
    with pytest.raises(SystemExit) as error:
        parse_download_args(["--source", "yahoo", option])
    assert error.value.code == 2


def test_symbols_normalized_and_deduplicated():
    args = parse_download_args(
        ["--source", "yahoo", "--symbols", " spy ", "SPY", "^vix"]
    )
    assert args.symbols == ["SPY", "^VIX"]


def test_help(capsys):
    with pytest.raises(SystemExit) as error:
        parse_download_args(["--help"])
    assert error.value.code == 0
    text = capsys.readouterr().out
    assert "--source" in text and "--symbols" in text
    assert "--period" not in text
