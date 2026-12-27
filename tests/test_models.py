"""Minimal documented payloads and forward compatibility."""

import json
from pathlib import Path
from typing import Any

import pytest
from chaturbate_events import (
    BroadcastStartEvent,
    BroadcastStopEvent,
    ChatMessageEvent,
    Event,
    FanclubJoinEvent,
    FollowEvent,
    MediaPurchaseEvent,
    PrivateMessageEvent,
    RoomSubjectChangeEvent,
    TipEvent,
    UnfollowEvent,
    UnknownEvent,
    UserEnterEvent,
    UserLeaveEvent,
)
from chaturbate_events.models.response import _Page
from pydantic import TypeAdapter

USER = {"username": "viewer"}
ADAPTER: TypeAdapter[Event] = TypeAdapter(Event)


@pytest.mark.parametrize(
    ("method", "data", "expected"),
    [
        ("broadcastStart", {}, BroadcastStartEvent),
        ("broadcastStop", {}, BroadcastStopEvent),
        ("userEnter", {"user": USER}, UserEnterEvent),
        ("userLeave", {"user": USER}, UserLeaveEvent),
        ("follow", {"user": USER}, FollowEvent),
        ("unfollow", {"user": USER}, UnfollowEvent),
        ("fanclubJoin", {"user": USER}, FanclubJoinEvent),
        (
            "chatMessage",
            {"user": USER, "message": {"message": "hello", "bgColor": None}},
            ChatMessageEvent,
        ),
        (
            "privateMessage",
            {"message": {"fromUser": "x", "toUser": "y", "message": "private text"}},
            PrivateMessageEvent,
        ),
        (
            "tip",
            {"user": USER, "tip": {"tokens": 20, "isAnon": True, "message": ""}},
            TipEvent,
        ),
        (
            "mediaPurchase",
            {"media": {"name": "set", "type": "photos"}, "user": USER},
            MediaPurchaseEvent,
        ),
        ("roomSubjectChange", {"subject": "hi"}, RoomSubjectChangeEvent),
    ],
)
def test_event(method: str, data: dict[str, Any], expected: type[Any]) -> None:
    raw: dict[str, Any] = {
        "method": method,
        "object": {**data, "future": 42},
        "id": "opaque",
    }
    event = _Page.model_validate({"events": [raw], "nextUrl": "next"}).events[0]
    assert isinstance(event, expected)
    assert ADAPTER.dump_python(event, by_alias=True, exclude_unset=True) == {
        **raw["object"],
        "id": "opaque",
        "method": method,
    }
    assert "private text" not in repr(event)
    if isinstance(event, TipEvent):
        assert event.display_name == "Anonymous"


@pytest.mark.parametrize(
    "path",
    sorted(Path(__file__).with_name("fixtures").glob("*.json")),
    ids=lambda path: path.stem,
)
def test_fixture_round_trip(path: Path) -> None:
    raw = json.loads(path.read_bytes())
    body = json.dumps({"events": [raw], "nextUrl": "unused"}).encode()
    (event,) = _Page.model_validate_json(body).events
    assert event.id == raw["id"]
    assert event.method == raw["method"]
    if path.stem == "unknown_event":
        assert isinstance(event, UnknownEvent)
        assert event.payload == raw["object"]
        return
    assert not isinstance(event, UnknownEvent)
    assert event.model_dump(by_alias=True, exclude_unset=True) == {
        **raw["object"],
        "method": raw["method"],
        "id": raw["id"],
    }
    if isinstance(event, TipEvent):
        assert event.display_name == ("Anonymous" if event.tip.is_anon else "viewer1")


def test_flatten_preserves_input_and_envelope_identity() -> None:
    payload = {"id": "inner", "method": "future", "extra": True}
    raw = {"id": "outer", "method": "broadcastStart", "object": payload.copy()}
    page = {"events": [raw], "nextUrl": "unused"}
    before = json.dumps(page)
    for decoded in (_Page.model_validate(page), _Page.model_validate_json(before)):
        (event,) = decoded.events
        assert isinstance(event, BroadcastStartEvent)
        assert event.id == "outer"
        assert event.model_extra == {"extra": True}
    assert json.dumps(page) == before
