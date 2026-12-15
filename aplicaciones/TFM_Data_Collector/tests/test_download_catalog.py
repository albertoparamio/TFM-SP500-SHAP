"""Configuración errónea debe rechazarse antes de descargar o escribir."""

import json

import pytest

from tfm_data_collector.download_catalog import (
    CatalogError,
    load_catalog,
    validate_catalog,
)


def test_default_catalog():
    catalog = load_catalog()
    assert len(catalog["sources"]["yahoo"]["instruments"]) == 22
    assert [x["symbol"] for x in catalog["sources"]["fred"]["series"]] == [
        "DGS10",
        "DGS2",
        "T10Y2Y",
        "VIXCLS",
        "VXVCLS",
    ]
    assert catalog["sources"]["wiki"]["dataset"] == "WIKI/PRICES"


@pytest.mark.parametrize(
    "change",
    [
        lambda c: c.update(password="secret"),
        lambda c: c.update(schema_version=True),
        lambda c: c.update(timezone="not/a/timezone"),
        lambda c: c["sources"]["yahoo"].update(enabled="false"),
        lambda c: c["sources"]["yahoo"]["instruments"].append(
            dict(c["sources"]["yahoo"]["instruments"][0])
        ),
        lambda c: c["sources"]["yahoo"]["instruments"][0].update(calendar="nyse"),
        lambda c: c.update(calendar_registry="another.json"),
        lambda c: c["sources"]["fred"]["series"][0].update(symbol=" dgs10 "),
        lambda c: c["sources"]["fred"].update(series=[]),
        lambda c: c["sources"]["fred"].update(sync={"review_period": "max"}),
        lambda c: c["sources"]["wiki"].update(sync={"mode": "ensure_complete"}),
    ],
)
def test_invalid_config_rejected(change):
    catalog = load_catalog()
    change(catalog)
    with pytest.raises(CatalogError):
        validate_catalog(catalog)


def test_external_catalog_replaces_default(tmp_path):
    catalog = load_catalog()
    catalog["sources"]["fred"]["series"] = [{"symbol": "CUSTOM", "enabled": True}]
    path = tmp_path / "catalog.json"
    path.write_text(json.dumps(catalog))
    assert load_catalog(path)["sources"]["fred"]["series"] == [
        {"symbol": "CUSTOM", "enabled": True}
    ]
    assert len(load_catalog()["sources"]["fred"]["series"]) == 5


def test_duplicate_json_keys(tmp_path):
    path = tmp_path / "catalog.json"
    path.write_text('{"sources": {}, "sources": {}}')
    with pytest.raises(CatalogError, match="duplicada"):
        load_catalog(path)


def test_disabled_source_may_have_no_entries():
    catalog = load_catalog()
    catalog["sources"]["fred"].update(enabled=False, series=[])
    validate_catalog(catalog)


def test_old_schema_rejected():
    """No interpretar un catálogo anterior bajo el contrato simplificado."""
    catalog = load_catalog()
    catalog["schema_version"] = 1
    with pytest.raises(CatalogError, match="schema_version"):
        validate_catalog(catalog)
