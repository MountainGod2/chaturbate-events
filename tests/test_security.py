from functools import partial

import pytest
import trustme
from chaturbate_events import ConfigurationError, EventClient, NetworkError, RetryPolicy
from chaturbate_events._native import Transport
from conftest import Feed


async def test_untrusted_certificate_blocks_request(
    feed: Feed, monkeypatch: pytest.MonkeyPatch
) -> None:
    feed.page()
    unrelated_root = trustme.CA().cert_pem.bytes()
    with monkeypatch.context() as patch:
        patch.setattr(
            "chaturbate_events.client.Transport",
            partial(Transport, root=unrelated_root),
        )
        async with EventClient(
            feed.url, retry_policy=RetryPolicy(max_retries=0)
        ) as client:
            with pytest.raises(NetworkError, match="Unable to read event feed"):
                await client.poll()
    assert not feed.requests

    # The same server and queued response work with the fixture's trusted root.
    async with EventClient(feed.url) as client:
        assert await client.poll() == []
    assert len(feed.requests) == 1


@pytest.mark.parametrize(
    "url",
    [
        "https://eventsapi.chaturbate.com/events/",
        "https://eventsapi.chaturbate.com/events/secret-key/",
        "http://eventsapi.chaturbate.com/events/u/secret-key/",
        "https://eventsapi.chaturbate.com.evil.test/events/u/secret-key/",
        "https://events.testbed.cb.dev/events/u/secret-key/#private",
        "https://name@eventsapi.chaturbate.com/events/u/secret-key/",
        "https://eventsapi.chaturbate.com/events/evil/../u/secret-key/",
        "https://127.0.0.1/events/u/secret-key/",
    ],
)
def test_invalid_url(url: str) -> None:
    with pytest.raises(ConfigurationError) as info:
        EventClient(url)
    assert "secret-key" not in repr(info.value)


def test_repr() -> None:
    client = EventClient("https://eventsapi.chaturbate.com/events/u/secret-key/")
    assert "secret-key" not in repr(client)


@pytest.mark.parametrize("segment", ["a%2Fb", "a%2fb", "a%5Cb", "a%5cb"])
def test_encoded_path_separators(segment: str) -> None:
    with pytest.raises(ConfigurationError):
        EventClient(f"https://eventsapi.chaturbate.com/events/{segment}/t/")


def test_empty_userinfo() -> None:
    with pytest.raises(ConfigurationError):
        EventClient("https://@eventsapi.chaturbate.com/events/u/t/")
