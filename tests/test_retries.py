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
