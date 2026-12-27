"""Exercise the real extension over loopback TLS with an ephemeral trust root."""

import json
from pathlib import Path

from chaturbate_events import (
    EventClient,
)
from conftest import Feed

TIP = json.loads(Path(__file__).with_name("fixtures").joinpath("tip.json").read_text())


async def test_recovery(feed: Feed) -> None:
    feed.responses.append((408, b""))
    feed.page(TIP)
    async with EventClient(feed.url) as client:
        assert len(await client.poll()) == 1
    assert feed.requests[0] == feed.requests[1]


async def test_overflowing_retry_after_never_retries(feed: Feed) -> None:
    import pytest
    from chaturbate_events import RateLimitError, RetryPolicy

    feed.retry_after = 10**30
    feed.responses.append((429, b""))
    feed.page()
    policy = RetryPolicy(initial_delay=0)
    async with EventClient(feed.url, retry_policy=policy) as client:
        with pytest.raises(RateLimitError) as exc:
            await client.poll()
        assert exc.value.retry_after is not None
        assert exc.value.retry_after > 86400
    assert len(feed.requests) == 1
