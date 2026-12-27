"""Generated checks for protocol compatibility, credentials and client state."""

import json
from collections import deque
from unittest.mock import patch

import pytest
from chaturbate_events import ConfigurationError, EventClient, RetryPolicy, UnknownEvent
from chaturbate_events._native import Transport
from chaturbate_events.models.response import _Page
from hypothesis import given, settings
from hypothesis import strategies as st
from pydantic import ValidationError

FEED = "https://eventsapi.chaturbate.com/events/example/synthetic-token/"
TEXT = st.text(max_size=30)
SCALAR = st.none() | st.booleans() | st.integers(-(10**12), 10**12) | TEXT
PAYLOADS = st.dictionaries(TEXT, SCALAR | st.lists(SCALAR, max_size=5), max_size=6)


@given(suffix=TEXT, payload=PAYLOADS)
def test_future_methods_preserve_the_original_payload(
    suffix: str, payload: dict[str, object]
) -> None:
    raw = {"id": "opaque", "method": "future" + suffix, "object": payload}
    page = _Page.model_validate_json(json.dumps({"events": [raw], "nextUrl": FEED}))
    (event,) = page.events
    assert isinstance(event, UnknownEvent)
    assert event.method == raw["method"]
    assert event.payload == payload


@given(
    field=st.sampled_from(["id", "method", "object"]),
    bad=st.none() | st.integers() | st.booleans(),
)
def test_malformed_envelope_rejects_the_whole_page(field: str, bad: int | None) -> None:
    valid = {"id": "1", "method": "broadcastStart", "object": {}}
    broken = {**valid, field: bad}
    with pytest.raises(ValidationError):
        _Page.model_validate({"events": [valid, broken], "nextUrl": FEED})


@given(token=st.from_regex(r"secret-[a-z0-9]{8,32}", fullmatch=True))
def test_rejected_credentials_are_absent_from_exceptions(token: str) -> None:
    with pytest.raises(ConfigurationError) as failure:
        EventClient(f"https://eventsapi.chaturbate.com.invalid/events/user/{token}/")
    assert token not in repr(failure.value)


@given(value=st.floats(allow_nan=True, allow_infinity=True))
def test_backoff_requires_finite_delays_within_the_cap(value: float) -> None:
    if 0 <= value <= 60:
        assert RetryPolicy(initial_delay=value).initial_delay == value
    else:
        with pytest.raises(ConfigurationError):
            RetryPolicy(initial_delay=value)


def test_cursor_paths_are_bound_to_the_original_account() -> None:
    transport = Transport(FEED, 10, (0, 1.0, 60.0, 2.0, False), limits=(1024, 60))

    @given(segment=st.from_regex(r"[a-z0-9_-]{1,32}", fullmatch=True))
    def check(segment: str) -> None:
        assert transport.advance(FEED + "?i=" + segment)
        assert not transport.advance(FEED.replace("/example/", f"/other-{segment}/"))
        assert not transport.advance(FEED.replace("synthetic-token", f"new-{segment}"))

    check()


class ScriptedFeed:
    """Reject any skipped or repeated page request in a generated trace."""

    is_testbed = False

    def __init__(self, sizes: list[int]) -> None:
        self.sizes = deque(sizes)
        self.page = 0
        self.offset = 0
        self.committed = 0

    def advance(self, cursor: str) -> bool:
        assert cursor == f"{FEED}?i={self.page}"
        self.committed = self.page

        return True

    async def fetch(self) -> tuple[int, None, bytes]:
        assert self.committed == self.page
        size = self.sizes.popleft()
        events = [
            {"id": str(index), "method": "broadcastStart", "object": {}}
            for index in range(self.offset, self.offset + size)
        ]
        self.offset += size
        self.page += 1
        return (
            200,
            None,
            json.dumps({"events": events, "nextUrl": f"{FEED}?i={self.page}"}).encode(),
        )


@pytest.mark.asyncio
@settings(max_examples=75, deadline=None)
@given(sizes=st.lists(st.integers(0, 6), min_size=1, max_size=12), data=st.data())
async def test_switching_between_iteration_and_poll_never_loses_events(
    sizes: list[int], data: st.DataObject
) -> None:
    feed = ScriptedFeed(sizes)
    received: list[str] = []
    with patch("chaturbate_events.client.Transport", return_value=feed):
        async with EventClient(FEED) as client:
            while len(received) < sum(sizes):
                if data.draw(st.booleans()):
                    received.append((await anext(client)).id)
                else:
                    received.extend(event.id for event in await client.poll())
    assert feed.committed == feed.page
    assert received == [str(index) for index in range(sum(sizes))]
