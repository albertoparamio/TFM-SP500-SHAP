"""Archivo diario FRED: nombres, integridad y publicación sin sobrescritura."""

from copy import deepcopy
from datetime import datetime
from zipfile import ZIP_DEFLATED, ZipFile

import pytest

from tfm_data_collector.infrastructure.fred_archive import (
    FredHistoricalArchive,
    canonical,
)


def snapshot():
    original = {
        "date": "2026-10-28",
        "value": ".",
        "realtime_start": "2026-10-29",
        "realtime_end": "2026-10-29",
    }
    return {
        "series": {"series_id": "DGS10"},
        "download": {
            "download_id": 1,
            "series_id": "DGS10",
            "previous_backup": None,
            "source_file": "original.json",
            "downloaded_at": "2026-10-29T12:00:00+00:00",
            "imported_at": "2026-10-29T12:00:01+00:00",
            "observation_count": 1,
            "metadata": {"seriess": [{"id": "DGS10"}]},
            "request": {"series_id": "DGS10"},
            "page_metadata": [{"count": 1, "offset": 0}],
        },
        "observations": [
            {
                "download_id": 1,
                "ordinal": 0,
                "observation_date": "2026-10-28",
                "value_original": ".",
                "realtime_start": "2026-10-29",
                "realtime_end": "2026-10-29",
                "original": original,
            }
        ],
    }


def test_first_daily_copy_and_next_day(tmp_path, monkeypatch):
    import tfm_data_collector.infrastructure.fred_archive as module

    class Clock(datetime):
        day = 29

        @classmethod
        def now(cls):
            return cls(2026, 10, cls.day, 14)

    monkeypatch.setattr(module, "datetime", Clock)
    archive = FredHistoricalArchive(tmp_path)
    first = snapshot()
    path = archive.save(first)
    assert path == tmp_path / "DGS10" / "DGS10_261029.zip"
    assert archive.read(path) == first
    second = deepcopy(first)
    second["download"]["metadata"]["seriess"][0]["title"] = "Revised title"
    original = path.read_bytes()
    assert archive.save(second) == path
    assert path.read_bytes() == original
    Clock.day = 30
    next_path = archive.save(second)
    assert next_path.name == "DGS10_261030.zip"
    assert archive.read(next_path) == second
    assert not list(tmp_path.rglob("*.partial"))


@pytest.mark.parametrize("damage", ["count", "series", "ordinal", "original", "schema"])
def test_invalid_snapshot_rejected(tmp_path, damage):
    state = snapshot()
    if damage == "count":
        state["download"]["observation_count"] = 2
    elif damage == "series":
        state["download"]["series_id"] = "OTHER"
    elif damage == "ordinal":
        state["observations"][0]["ordinal"] = 8
    elif damage == "original":
        state["observations"][0]["original"]["value"] = "99"
    else:
        state["download"]["unknown"] = "value"
    with pytest.raises(ValueError):
        FredHistoricalArchive(tmp_path).save(state)
    assert not list(tmp_path.rglob("*.zip"))


def test_failed_readback_not_published(tmp_path, monkeypatch):
    archive = FredHistoricalArchive(tmp_path)

    def fail(path):
        raise OSError("read failed")

    monkeypatch.setattr(archive, "read", fail)
    with pytest.raises(OSError):
        archive.save(snapshot())
    assert not list(tmp_path.rglob("*.zip"))
    assert len(list(tmp_path.rglob("*.partial"))) == 1


def test_wrong_archive_kind_rejected(tmp_path):
    path = tmp_path / "wrong.zip"
    with ZipFile(path, "w", compression=ZIP_DEFLATED) as z:
        z.writestr(
            "manifest.json",
            canonical({"kind": "yahoo_raw_snapshot", "format_version": 1}),
        )
        z.writestr("data.json", canonical(snapshot()))
    with pytest.raises(ValueError, match="Formato"):
        FredHistoricalArchive.read(path)
