"""Exercise the real extension over loopback TLS with an ephemeral trust root."""

import asyncio
import json
from pathlib import Path

import pytest
from chaturbate_events import (
    ClientClosedError,
    ConcurrentReadError,
    EventClient,
    TipEvent,
    UnknownEvent,
)
from conftest import Feed

TIP = json.loads(Path(__file__).with_name("fixtures").joinpath("tip.json").read_text())


async def test_iteration_tracks_empty_pages_and_buffers(feed: Feed) -> None:
    feed.page(cursor="1")
    feed.page(TIP, {"id": "b", "method": "new", "object": {"ok": True}})
    feed.page()
    async with EventClient(feed.url, timeout=0) as client:
        event = await anext(client)
        assert isinstance(event, TipEvent)
        assert event.display_name == "viewer1"
        assert event.user and event.user.recent_tips == "few"
        assert event.model_dump(by_alias=True, exclude_unset=True) == {
            "method": "tip",
            "id": TIP["id"],
            **TIP["object"],
        }
        (other,) = await client.poll()
        assert isinstance(other, UnknownEvent) and other.payload["ok"]
        assert await client.poll() == []
    assert [req.split("?")[1] for req in feed.requests] == [
        "timeout=0",
        "i=1&timeout=0",
        "i=2&timeout=0",
    ]
    with pytest.raises(ClientClosedError):
        await client.poll()


async def test_cancel(feed: Feed) -> None:
    async with EventClient(feed.url) as client:
        task = asyncio.create_task(client.poll())
        await asyncio.wait_for(feed.received.wait(), 3)
        with pytest.raises(ConcurrentReadError):
            await client.poll()
        with pytest.raises(ConcurrentReadError):
            await client.aclose()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        feed.page()
        assert await client.poll() == []


async def test_empty_pages_and_new_timeout(feed: Feed) -> None:
    feed.page(cursor="1", timeout=45)
    feed.page(cursor="2", timeout=7)
    feed.page(TIP)
    async with EventClient(feed.url, timeout=3) as client:
        assert isinstance(await anext(client), TipEvent)
    assert [request.split("?")[1] for request in feed.requests] == [
        "timeout=3",
        "i=1&timeout=45",
        "i=2&timeout=7",
    ]


async def test_cancel_mid_body(feed: Feed) -> None:
    feed.chunk = b'{"events":['
    async with EventClient(feed.url) as client:
        task = asyncio.create_task(client.poll())
        await feed.chunk_sent.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        feed.page(TIP)
        assert len(await client.poll()) == 1
    assert feed.requests[0] == feed.requests[1]


async def test_cancel_during_retry(feed: Feed) -> None:
    feed.responses.append((503, b""))
    feed.retry_after = 1
    async with EventClient(feed.url) as client:
        task = asyncio.create_task(client.poll())
        await feed.sent.wait()
        await asyncio.sleep(0.1)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        await asyncio.sleep(1.1)
        assert len(feed.requests) == 1
        feed.page()
        assert await client.poll() == []
    assert feed.requests[0] == feed.requests[1]


async def test_poll_returns_independent_batches(feed: Feed) -> None:
    feed.page(TIP)
    feed.page(TIP)
    async with EventClient(feed.url) as client:
        first = await client.poll()
        second = await client.poll()
        second.clear()
    assert len(first) == 1
    assert isinstance(first[0], TipEvent)


async def test_initial_timeout_preserves_opaque_query(feed: Feed) -> None:
    query = "timeout=3&i=a%2Fb+c%26d&flag&timeout=4"
    feed.page()
    async with EventClient(feed.url + "?" + query, timeout=10) as client:
        assert await client.poll() == []
    assert feed.requests[0].split("?")[1] == "i=a%2Fb+c%26d&flag&timeout=10"
