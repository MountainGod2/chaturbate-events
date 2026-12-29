import pytest
from chaturbate_events import ConfigurationError, EventClient, RetryPolicy

URL = "https://eventsapi.chaturbate.com/events/name/secret-key/"


@pytest.mark.parametrize("timeout", [-1, 91, True])
def test_timeout(timeout: int) -> None:
    with pytest.raises(ConfigurationError):
        EventClient(URL, timeout=timeout)


def test_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CB_EVENTS_URL", raising=False)
    with pytest.raises(ConfigurationError):
        EventClient.from_env()
    monkeypatch.setenv("CB_EVENTS_URL", URL)
    monkeypatch.setenv("CB_TIMEOUT", "invalid")
    with pytest.raises(ConfigurationError):
        EventClient.from_env()
    assert not EventClient.from_env(timeout=10).is_testbed
    monkeypatch.setenv("CB_TIMEOUT", "0")
    monkeypatch.setenv(
        "CB_EVENTS_URL", "https://events.testbed.cb.dev/events/example/secret-key/"
    )
    assert EventClient.from_env().is_testbed
    assert not EventClient(URL).is_testbed


def test_policy() -> None:
    with pytest.raises(ConfigurationError):
        RetryPolicy(max_retries=-1)
    with pytest.raises(ConfigurationError):
        RetryPolicy(initial_delay=float("nan"))
    with pytest.raises(ConfigurationError):
        RetryPolicy(max_delay=0.1)


def test_rejects_untyped_options() -> None:
    from typing import Any

    invalid: Any = {}
    with pytest.raises(ConfigurationError, match="ResourceLimits"):
        EventClient(URL, limits=invalid)
    with pytest.raises(ConfigurationError, match="RetryPolicy"):
        EventClient(URL, retry_policy=invalid)
