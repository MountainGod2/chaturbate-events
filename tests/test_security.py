import pytest
from chaturbate_events import ConfigurationError, EventClient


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
