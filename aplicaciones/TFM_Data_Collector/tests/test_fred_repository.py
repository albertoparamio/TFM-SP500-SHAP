import json

import pytest

from tfm_data_collector.infrastructure.fred_repository import FredRepository


def test_archive_preserves_original_and_revised_values(tmp_path):
    payload = {
        "source": "FRED",
        "series_id": "TEST",
        "metadata": {"seriess": [{"id": "TEST"}]},
        "downloaded_at": "2026-10-23T04:00:00+00:00",
        "request": {},
        "observation_count": 1,
        "pages": [
            {
                "observations": [
                    {
                        "date": "2020-01-01",
                        "value": ".",
                        "realtime_start": "2026-10-22",
                        "realtime_end": "2026-10-22",
                    }
                ]
            }
        ],
    }
    path = tmp_path / "test.json"
    path.write_text(json.dumps(payload))
    _, _, rows = FredRepository.read_archive(path)
    assert rows[0]["value_original"] == "."
    assert rows[0]["original"] == payload["pages"][0]["observations"][0]
    path.write_text(json.dumps(payload, indent=4))
    assert FredRepository.read_archive(path)[2] == rows
    payload["pages"][0]["observations"][0]["value"] = "1.25"
    path.write_text(json.dumps(payload))
    assert FredRepository.read_archive(path)[2][0]["value_original"] == "1.25"
    payload["observation_count"] = 2
    path.write_text(json.dumps(payload))
    with pytest.raises(ValueError, match="recuento"):
        FredRepository(None).import_file(path)
