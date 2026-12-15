import io
from http.client import IncompleteRead
from unittest.mock import patch

import pytest

from tfm_data_collector.infrastructure.wiki_provider import WikiProvider


class Interrupted(io.BytesIO):
    def read(self, *args, **kwargs):
        raise IncompleteRead(b"partial", 123)


def test_incomplete_read_retries_same_cursor():
    with (
        patch(
            "tfm_data_collector.infrastructure.wiki_provider.urlopen",
            side_effect=[Interrupted(), io.BytesIO(b'{"ok": true}')],
        ) as request,
        patch("tfm_data_collector.infrastructure.wiki_provider.time.sleep") as sleep,
    ):
        assert WikiProvider("private").fetch_page("cursor106") == {"ok": True}
        assert request.call_count == 2
        assert request.call_args_list[0] == request.call_args_list[1]
        sleep.assert_called_once_with(2)


def test_incomplete_read_exhaustion_is_safe():
    with (
        patch(
            "tfm_data_collector.infrastructure.wiki_provider.urlopen",
            side_effect=[Interrupted(), Interrupted(), Interrupted()],
        ) as request,
        patch("tfm_data_collector.infrastructure.wiki_provider.time.sleep"),
        pytest.raises(RuntimeError, match="3 intentos") as error,
    ):
        WikiProvider("private").fetch_page("cursor106")
    assert request.call_count == 3
    assert "private" not in str(error.value)
