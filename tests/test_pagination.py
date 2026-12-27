"""Exercise the real extension over loopback TLS with an ephemeral trust root."""

import json
import traceback

import pytest
from chaturbate_events import (
    EventClient,
    ResponseValidationError,
)
from conftest import Feed


@pytest.mark.parametrize(
    "body",
    [
        b"invalid",
        b'{"events":[],"nextUrl":"https://other.example/events/u/secret-key/"}',
        b'{"events":[{"method":"tip","object":{},"id":"t"}],"nextUrl":"secret-key"}',
    ],
)
async def test_invalid_page_retains_cursor(feed: Feed, body: bytes) -> None:
    feed.responses.append((200, body))
    feed.page()
    async with EventClient(feed.url) as client:
        with pytest.raises(ResponseValidationError) as info:
            await client.poll()
        assert "secret-key" not in "".join(traceback.format_exception(info.value))
        assert await client.poll() == []
    assert feed.requests[0] == feed.requests[1]


async def test_changed_account(feed: Feed) -> None:
    from chaturbate_events import PaginationError

    feed.responses.append(
        (
            200,
            json.dumps(
                {"events": [], "nextUrl": feed.url.replace("/test/", "/other/")}
            ).encode(),
        )
    )
    async with EventClient(feed.url) as client:
        with pytest.raises(PaginationError):
            await client.poll()
    assert len(feed.requests) == 1


async def test_invalid_second_page_keeps_committed_cursor(feed: Feed) -> None:
    feed.page(cursor="first")
    feed.page({"method": "tip", "id": "x", "object": {}}, cursor="invalid")
    feed.page({"method": "broadcastStart", "id": "recovered", "object": {}})
    async with EventClient(feed.url) as client:
        assert await client.poll() == []
        with pytest.raises(ResponseValidationError):
            await client.poll()
        (event,) = await client.poll()
        assert event.id == "recovered"
    assert "i=first" in feed.requests[1]
    assert feed.requests[1] == feed.requests[2]
