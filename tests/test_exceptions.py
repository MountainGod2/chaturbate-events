"""Exercise the real extension over loopback TLS with an ephemeral trust root."""

import pytest
from chaturbate_events import (
    AuthenticationError,
    AuthorizationError,
    ChaturbateEventsError,
    EventClient,
    HTTPError,
    NetworkError,
    RateLimitError,
    RetryPolicy,
    ServerError,
)
from conftest import Feed


@pytest.mark.parametrize("status", [401, 403, 302, 429, 503])
async def test_http_status(feed: Feed, status: int) -> None:
    feed.responses.extend([(status, b"secret-key")] * 2)
    async with EventClient(feed.url, retry_policy=RetryPolicy(max_retries=1)) as client:
        with pytest.raises(HTTPError) as info:
            await client.poll()
    assert info.value.status_code == status
    assert isinstance(info.value, ChaturbateEventsError)
    assert type(info.value) is {
        401: AuthenticationError,
        403: AuthorizationError,
        429: RateLimitError,
        503: ServerError,
    }.get(status, HTTPError)
    assert info.value.retry_after == 0
    assert "secret-key" not in str(info.value)
    assert len(feed.requests) == (2 if status in (429, 503) else 1)


async def test_unavailable(feed: Feed) -> None:
    async with EventClient(
        "https://127.0.0.1:0/events/u/key/", retry_policy=RetryPolicy(max_retries=0)
    ) as client:
        with pytest.raises(NetworkError):
            await client.poll()
