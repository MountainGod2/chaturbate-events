"""Resource budgets preserve the cursor on failure."""

import pytest
from chaturbate_events import (
    ConfigurationError,
    EventClient,
    PaginationError,
    ResourceLimits,
    ResponseValidationError,
)
from conftest import Feed


@pytest.mark.parametrize("value", [0, -1, True, 100001])
def test_bad_limit(value: int) -> None:
    with pytest.raises(ConfigurationError):
        ResourceLimits(max_events=value)


async def test_event_limit(feed: Feed) -> None:
    item = {"id": "a", "method": "broadcastStart", "object": {}}
    feed.page(item, item)
    feed.page(item)
    async with EventClient(feed.url, limits=ResourceLimits(max_events=1)) as client:
        with pytest.raises(ResponseValidationError):
            await client.poll()
        assert len(await client.poll()) == 1
    assert feed.requests[0] == feed.requests[1]


async def test_byte_limit(feed: Feed) -> None:
    feed.page()
    async with EventClient(
        feed.url, limits=ResourceLimits(max_response_bytes=8)
    ) as client:
        with pytest.raises(ResponseValidationError):
            await client.poll()


async def test_cursor_limit(feed: Feed) -> None:
    feed.page(cursor="x" * 256)
    async with EventClient(
        feed.url, limits=ResourceLimits(max_url_bytes=128)
    ) as client:
        with pytest.raises(PaginationError):
            await client.poll()
    assert len(feed.requests) == 1


async def test_long_server_wait_surfaces_instead_of_retrying(feed: Feed) -> None:
    from chaturbate_events import RateLimitError

    feed.retry_after = 2
    feed.responses.append((429, b""))
    feed.page()
    async with EventClient(
        feed.url, limits=ResourceLimits(max_retry_after=1)
    ) as client:
        with pytest.raises(RateLimitError) as exc:
            await client.poll()
        assert exc.value.retry_after == 2
    assert len(feed.requests) == 1


async def test_chunk_exceeds_limit_before_end_of_stream(feed: Feed) -> None:
    feed.chunk = b"x" * 257
    async with EventClient(
        feed.url, limits=ResourceLimits(max_response_bytes=256)
    ) as client:
        with pytest.raises(ResponseValidationError):
            await client.poll()
        feed.page()
        assert await client.poll() == []
    assert feed.requests[0] == feed.requests[1]


async def test_exact_response_limit_is_inclusive(feed: Feed) -> None:
    feed.page()
    limit = len(feed.responses[0][1])
    async with EventClient(
        feed.url, limits=ResourceLimits(max_response_bytes=limit)
    ) as client:
        assert await client.poll() == []


async def test_initial_url_limit_counts_utf8_bytes(feed: Feed) -> None:
    url = feed.url + "?i=é"
    with pytest.raises(ConfigurationError):
        EventClient(url, limits=ResourceLimits(max_url_bytes=len(url)))
    EventClient(url, limits=ResourceLimits(max_url_bytes=len(url.encode())))


async def test_continuation_limit_counts_utf8_bytes(feed: Feed) -> None:
    feed.page(cursor="é")
    feed.page()
    limit = len(feed.url + "?i=é&timeout=0")
    async with EventClient(
        feed.url, limits=ResourceLimits(max_url_bytes=limit)
    ) as client:
        with pytest.raises(PaginationError):
            await client.poll()
        assert await client.poll() == []
    assert feed.requests[0] == feed.requests[1]
