"""Exercise the public failure boundary with synthetic credentials."""

import json
import traceback

import pytest
from chaturbate_events import (
    ConfigurationError,
    EventClient,
    PaginationError,
    ResponseValidationError,
)
from conftest import Feed


@pytest.mark.parametrize("invalid_cursor", [True, False])
async def test_response_errors_discard_private_data(
    feed: Feed, invalid_cursor: bool
) -> None:
    marker = "sensitive-marker"
    raw = {
        "events": []
        if invalid_cursor
        else [{"method": "tip", "id": "x", "object": {"tip": marker}}],
        "nextUrl": feed.url.replace("/test/", "/other/") + marker,
    }
    feed.responses.append((200, json.dumps(raw).encode()))
    async with EventClient(feed.url) as client:
        with pytest.raises(
            PaginationError if invalid_cursor else ResponseValidationError
        ) as exc:
            await client.poll()
        assert exc.value.__context__ is None
        assert exc.value.__cause__ is None
        assert marker not in "".join(traceback.format_exception(exc.value))
        for frame, _ in traceback.walk_tb(exc.value.__traceback__):
            if frame.f_globals.get("__name__") == "chaturbate_events.client":
                assert marker not in repr(frame.f_locals)
                assert "secret-key" not in repr(frame.f_locals)


def test_invalid_env_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(
        "CB_EVENTS_URL", "https://invalid.example/events/person/synthetic-only/"
    )
    with pytest.raises(ConfigurationError) as exc:
        EventClient.from_env(timeout=10)
    assert exc.value.__context__ is None
    for frame, _ in traceback.walk_tb(exc.value.__traceback__):
        if frame.f_globals.get("__name__") == "chaturbate_events.client":
            assert "synthetic-only" not in repr(frame.f_locals)
