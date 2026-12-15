import json
from datetime import date
from urllib.error import HTTPError

import pytest

from tfm_data_collector.application.download_fred_service import DownloadFredService
from tfm_data_collector.infrastructure.fred_provider import FredProvider


def test_pagination_archive_and_missing_values(tmp_path, monkeypatch):
    provider = FredProvider("secret-key")
    calls = []

    def request(endpoint, params):
        calls.append((endpoint, params))
        if endpoint == "series":
            return {"seriess": [{"id": "DGS10", "units": "Percent"}]}
        offset = params["offset"]
        return {
            "count": 2,
            "observations": [
                {
                    "date": f"2020-01-0{offset + 1}",
                    "value": "." if offset == 0 else "1.25",
                }
            ],
        }

    monkeypatch.setattr(provider, "_request", request)
    path = DownloadFredService(provider, tmp_path).execute(
        "DGS10", date(2020, 1, 1), date(2020, 1, 2), date(2020, 2, 1)
    )
    text = path.read_text()
    payload = json.loads(text)
    assert payload["observation_count"] == 2
    assert payload["pages"][0]["observations"][0]["value"] == "."
    assert [p["offset"] for e, p in calls if e != "series"] == [0, 1]
    assert all(p["realtime_end"] == "2020-02-01" for _, p in calls)
    assert "secret-key" not in text
    assert not list(tmp_path.glob("*.part"))


def test_key_required():
    with pytest.raises(ValueError, match="FRED_API_KEY"):
        FredProvider("")


def test_http_error_hides_key(monkeypatch):
    def fail(*args, **kwargs):
        raise HTTPError(
            "https://example.com/?api_key=secret-key", 400, "secret-key", {}, None
        )

    monkeypatch.setattr("tfm_data_collector.infrastructure.fred_provider.urlopen", fail)
    with pytest.raises(RuntimeError) as error:
        FredProvider("secret-key")._request("series", {})
    assert "secret-key" not in str(error.value)
    assert "400" in str(error.value)


def test_incomplete_page_does_not_archive(tmp_path, monkeypatch):
    provider = FredProvider("key")
    monkeypatch.setattr(
        provider,
        "_request",
        lambda endpoint, params: (
            {"seriess": [{}]}
            if endpoint == "series"
            else {"count": 1, "observations": []}
        ),
    )
    with pytest.raises(RuntimeError, match="Paginación"):
        DownloadFredService(provider, tmp_path).execute(
            "DGS10", date(2020, 1, 1), date(2020, 1, 2), date(2020, 2, 1)
        )
    assert not list(tmp_path.iterdir())


def test_invalid_dates_do_not_request(monkeypatch):
    provider = FredProvider("key")

    def forbidden(*args):
        pytest.fail("No debe consultar la red")

    monkeypatch.setattr(provider, "_request", forbidden)
    with pytest.raises(ValueError):
        provider.fetch("DGS10", date(2020, 2, 1), date(2020, 1, 1), date(2020, 2, 1))


def test_http_error_detail_is_redacted(monkeypatch):
    from io import BytesIO

    def fail(*args, **kwargs):
        body = json.dumps(
            {
                "error_message": "Invalid api_key=secret-key https://example.com/?api_key=secret-key"
            }
        ).encode()
        raise HTTPError("https://example.com", 400, "Bad request", {}, BytesIO(body))

    monkeypatch.setattr("tfm_data_collector.infrastructure.fred_provider.urlopen", fail)
    with pytest.raises(RuntimeError) as error:
        FredProvider("secret-key")._request("series", {"series_id": "DGS10"})
    message = str(error.value)
    assert "secret-key" not in message
    assert "https://" not in message
    assert "DGS10" in message
    assert "Invalid" in message


def test_default_uses_server_realtime_date(monkeypatch):
    provider = FredProvider("key")
    calls = []

    def request(endpoint, params):
        calls.append(params)
        if endpoint == "series":
            return {"seriess": [{"id": "DGS10"}]}
        return {"count": 0, "observations": [], "realtime_start": "2020-01-01"}

    monkeypatch.setattr(provider, "_request", request)
    result = provider.fetch("DGS10", date(2000, 1, 1), date(2020, 1, 2))
    assert all("realtime_start" not in p and "realtime_end" not in p for p in calls)
    assert result["pages"][0]["realtime_start"] == "2020-01-01"
