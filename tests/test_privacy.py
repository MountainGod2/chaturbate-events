"""Public projections contain no private or unknown payload fields."""

from chaturbate_events import PrivateMessageEvent, TipEvent
from chaturbate_events.models.response import _Page


def test_private_representations_and_full_fidelity_dump() -> None:
    events = [
        {
            "id": "1",
            "method": "tip",
            "object": {
                "tip": {"isAnon": True, "tokens": 99, "message": "private"},
                "user": {"username": "private"},
                "future": "private",
            },
        },
        {
            "id": "2",
            "method": "privateMessage",
            "object": {
                "message": {
                    "fromUser": "private",
                    "toUser": "private",
                    "message": "private",
                    "extra": "private",
                }
            },
        },
        {"id": "3", "method": "private-new", "object": {"value": "private"}},
    ]
    page = _Page.model_validate({"events": events, "nextUrl": "private"})
    tip, message, unknown = page.events
    assert isinstance(tip, TipEvent)
    assert isinstance(message, PrivateMessageEvent)
    assert tip.display_name == "Anonymous"
    assert tip.public_dump() == {"method": "tip"}
    assert message.public_dump() == {"method": "privateMessage"}
    assert unknown.public_dump() == {"method": "unknown"}
    for model in (page, tip, tip.tip, tip.user, message, message.message, unknown):
        assert "private" not in str(model)
        assert "private" not in repr(model)
    assert "private" in tip.model_dump_json()
    assert "private" in message.model_dump_json()
