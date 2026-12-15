"""Matriz de configuración; sin red, base de datos ni efectos de descarga."""

from itertools import product

import pytest

from tfm_data_collector.download_catalog import (
    CatalogError,
    load_catalog,
    validate_catalog,
)


@pytest.mark.parametrize("enabled", list(product([False, True], repeat=3)))
def test_all_source_activation_combinations(enabled):
    c = load_catalog()
    for name, value in zip(("yahoo", "fred", "wiki"), enabled, strict=True):
        c["sources"][name]["enabled"] = value
    if any(enabled):
        validate_catalog(c)
    else:
        with pytest.raises(CatalogError):
            validate_catalog(c)


@pytest.mark.parametrize("source,field", [("yahoo", "instruments"), ("fred", "series")])
@pytest.mark.parametrize(
    "source_enabled,entry_enabled", list(product([False, True], repeat=2))
)
def test_activation_at_both_levels(source, field, source_enabled, entry_enabled):
    c = load_catalog()
    c["sources"][source]["enabled"] = source_enabled
    for e in c["sources"][source][field]:
        e["enabled"] = entry_enabled
    if source_enabled and not entry_enabled:
        with pytest.raises(CatalogError):
            validate_catalog(c)
    else:
        validate_catalog(c)


@pytest.mark.parametrize("source,field", [("yahoo", "instruments"), ("fred", "series")])
@pytest.mark.parametrize("value", ["", "spy", " SPY", "SP Y", None, 123, [], {}])
def test_invalid_symbol_types(source, field, value):
    c = load_catalog()
    c["sources"][source][field][0]["symbol"] = value
    with pytest.raises(CatalogError):
        validate_catalog(c)


@pytest.mark.parametrize(
    "payload", [b"{", b"[]", b"null", b"\xff", b'{"sources":{},"sources":{}}']
)
def test_invalid_file(tmp_path, payload):
    p = tmp_path / "c.json"
    p.write_bytes(payload)
    with pytest.raises(CatalogError):
        load_catalog(p)


def test_absent_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_catalog(tmp_path / "absent.json")


@pytest.mark.parametrize("source,field", [("yahoo", "instruments"), ("fred", "series")])
def test_disabled_duplicate_still_rejected(source, field):
    c = load_catalog()
    e = dict(c["sources"][source][field][0])
    e["enabled"] = False
    c["sources"][source][field].append(e)
    with pytest.raises(CatalogError):
        validate_catalog(c)
