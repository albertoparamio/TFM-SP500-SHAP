"""Paso 3: descargas simuladas y temporales reales, sin red ni PostgreSQL."""

import json
from types import SimpleNamespace
from zipfile import BadZipFile, ZipFile

import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from tfm_data_collector.infrastructure.yahoo_temporary_archive import (
    YahooTemporaryArchive,
)
from tfm_data_collector.infrastructure.yfinance_instrument_provider import (
    YFinanceInstrumentProvider,
)


def sample():
    """Incluye festivo, fecha repetida, orden original y columnas adicionales."""
    frame = pd.DataFrame(
        {
            "Close": [1.0000000000000002, float("nan"), -0.0],
            "Extra": ["texto", None, "á"],
            "Large": pd.array([2**63 + 1, 0, 1], dtype="uint64"),
            "Nullable": pd.array([True, pd.NA, False], dtype="boolean"),
            "Integer": pd.array([1, pd.NA, -5], dtype="Int64"),
        },
        index=pd.DatetimeIndex(
            ["2026-07-03", "2026-01-02", "2026-07-03"],
            tz="America/Chicago",
            name="Date",
        ),
    )
    return frame


def provider(monkeypatch, result):
    """Sustituye Yahoo sin crear sesiones ni consultar metadatos."""
    calls = []

    def fetch(**kwargs):
        calls.append(kwargs)
        if isinstance(result, BaseException):
            raise result
        return result

    monkeypatch.setattr(
        "tfm_data_collector.infrastructure.yfinance_instrument_provider.yf.Ticker",
        lambda symbol: SimpleNamespace(history=fetch),
    )
    return YFinanceInstrumentProvider("^NEW"), calls


def test_full_download_preserves_every_field_and_exact_values(tmp_path, monkeypatch):
    data = sample()
    original = data.copy(deep=True)
    p, calls = provider(monkeypatch, data)
    store = YahooTemporaryArchive(tmp_path)
    path = p.download_to_temporary(store)
    manifest, actual = store.read(path)
    assert_frame_equal(original, actual, check_exact=True, check_freq=False)
    assert_frame_equal(data, original)
    assert manifest["symbol"] == "^NEW"
    assert manifest["columns"] == list(data.columns)
    assert manifest["row_count"] == 3
    assert calls == [
        {
            "period": "max",
            "interval": "1d",
            "prepost": False,
            "auto_adjust": False,
            "back_adjust": False,
            "repair": False,
            "rounding": False,
            "actions": True,
            "keepna": True,
            "timeout": 30,
        }
    ]
    assert path.name == "download.zip"
    assert not list(tmp_path.rglob("*.partial"))
    assert not list(tmp_path.rglob("*.pkl"))


@pytest.mark.parametrize("result", [pd.DataFrame(), None, TimeoutError("interrupción")])
def test_failed_response_does_not_publish_file(tmp_path, monkeypatch, result):
    p, _ = provider(monkeypatch, result)
    with pytest.raises((ValueError, TypeError, TimeoutError)):
        p.download_to_temporary(YahooTemporaryArchive(tmp_path))
    assert list(tmp_path.iterdir()) == []


def test_repeated_downloads_use_distinct_operations(tmp_path):
    store = YahooTemporaryArchive(tmp_path)
    a = store.save("SPY", sample(), {})
    b = store.save("SPY", sample(), {})
    assert a != b
    assert_frame_equal(store.read(a)[1], store.read(b)[1])
    assert "data_sha256" not in store.read(a)[0]


@pytest.mark.parametrize("failure", ["truncated", "count", "version"])
def test_damaged_or_inconsistent_file_rejected(tmp_path, failure):
    store = YahooTemporaryArchive(tmp_path)
    path = store.save("SPY", sample(), {})
    if failure == "truncated":
        path.write_bytes(path.read_bytes()[:30])
    else:
        with ZipFile(path) as z:
            manifest = json.loads(z.read("manifest.json"))
            data = z.read("data.json")
        if failure == "count":
            manifest["row_count"] += 1
        else:
            manifest["format_version"] = 999
        with ZipFile(path, "w") as z:
            z.writestr("manifest.json", json.dumps(manifest))
            z.writestr("data.json", data)
    with pytest.raises((ValueError, BadZipFile)):
        store.read(path)


def test_readback_failure_leaves_only_partial(tmp_path, monkeypatch):
    store = YahooTemporaryArchive(tmp_path)

    def fail(path):
        raise OSError("lectura fallida")

    monkeypatch.setattr(store, "read", fail)
    with pytest.raises(OSError):
        store.save("SPY", sample(), {})
    assert not list(tmp_path.rglob("*.zip"))
    assert len(list(tmp_path.rglob("*.partial"))) == 1


def test_write_failure_never_publishes_success(tmp_path, monkeypatch):
    def fail(*args, **kwargs):
        raise OSError("disco lleno")

    monkeypatch.setattr(ZipFile, "writestr", fail)
    with pytest.raises(OSError):
        YahooTemporaryArchive(tmp_path).save("SPY", sample(), {})
    assert not list(tmp_path.rglob("*.zip"))


def test_unknown_type_is_not_silently_discarded(tmp_path):
    data = sample()
    data["New"] = [[1], [2], [3]]
    with pytest.raises(TypeError, match="sin pérdida"):
        YahooTemporaryArchive(tmp_path).save("SPY", data, {})
    assert not list(tmp_path.rglob("*.zip"))


@pytest.mark.parametrize("fails", [False, True])
def test_exception_setting_restored(tmp_path, monkeypatch, fails):
    from tfm_data_collector.infrastructure.yfinance_instrument_provider import yf

    monkeypatch.setattr(yf.config.debug, "hide_exceptions", True)
    p, _ = provider(monkeypatch, TimeoutError() if fails else sample())
    if fails:
        with pytest.raises(TimeoutError):
            p.download_to_temporary(YahooTemporaryArchive(tmp_path))
    else:
        p.download_to_temporary(YahooTemporaryArchive(tmp_path))
    assert yf.config.debug.hide_exceptions is True
