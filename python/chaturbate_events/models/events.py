"""Typed, flattened event payloads."""

from enum import StrEnum
from typing import Annotated, Any, Literal

from pydantic import Discriminator, Field, Tag

from .entities import Media, Message, PrivateMessage, Tip, User, _Model


class EventType(StrEnum):
    """Known wire method names."""

    BROADCAST_START = "broadcastStart"
    BROADCAST_STOP = "broadcastStop"
    CHAT_MESSAGE = "chatMessage"
    PRIVATE_MESSAGE = "privateMessage"
    TIP = "tip"
    FANCLUB_JOIN = "fanclubJoin"
    FOLLOW = "follow"
    UNFOLLOW = "unfollow"
    USER_ENTER = "userEnter"
    USER_LEAVE = "userLeave"
    MEDIA_PURCHASE = "mediaPurchase"
    ROOM_SUBJECT_CHANGE = "roomSubjectChange"


class _EventSummary(_Model):
    id: str

    def __repr_args__(self) -> tuple[tuple[str, object], ...]:
        return (("id", self.id),)

    def public_dump(self) -> dict[str, str]:
        """Return only the known event category, without identifiers or payloads."""
        kind = getattr(self, "method", None)
        return {"method": kind.value if isinstance(kind, EventType) else "unknown"}


class _BaseEvent(_EventSummary):
    broadcaster: str | None = None


class _UserEvent(_BaseEvent):
    user: User = Field(repr=False)


class BroadcastStartEvent(_BaseEvent):
    """The broadcastStart event."""

    method: Literal[EventType.BROADCAST_START]


class BroadcastStopEvent(_BaseEvent):
    """The broadcastStop event."""

    method: Literal[EventType.BROADCAST_STOP]


class ChatMessageEvent(_UserEvent):
    """The chatMessage event."""

    method: Literal[EventType.CHAT_MESSAGE]
    message: Message = Field(repr=False)


class PrivateMessageEvent(_BaseEvent):
    """The privateMessage event."""

    method: Literal[EventType.PRIVATE_MESSAGE]
    message: PrivateMessage = Field(repr=False)


class TipEvent(_BaseEvent):
    """The tip event."""

    method: Literal[EventType.TIP]

    tip: Tip = Field(repr=False)
    user: User | None = Field(default=None, repr=False)

    @property
    def display_name(self) -> str:
        """Return a label that respects tip anonymity."""
        if self.tip.is_anon:
            return "Anonymous"
        return self.user.username if self.user else "Unknown"


class FanclubJoinEvent(_UserEvent):
    """The fanclubJoin event."""

    method: Literal[EventType.FANCLUB_JOIN]


class FollowEvent(_UserEvent):
    """The follow event."""

    method: Literal[EventType.FOLLOW]


class UnfollowEvent(_UserEvent):
    """The unfollow event."""

    method: Literal[EventType.UNFOLLOW]


class UserEnterEvent(_UserEvent):
    """The userEnter event."""

    method: Literal[EventType.USER_ENTER]


class UserLeaveEvent(_UserEvent):
    """The userLeave event."""

    method: Literal[EventType.USER_LEAVE]


class MediaPurchaseEvent(_UserEvent):
    """The mediaPurchase event."""

    method: Literal[EventType.MEDIA_PURCHASE]
    media: Media


class RoomSubjectChangeEvent(_BaseEvent):
    """The roomSubjectChange event."""

    method: Literal[EventType.ROOM_SUBJECT_CHANGE]
    subject: str


class UnknownEvent(_EventSummary):
    """Preserve the payload for a method introduced by a newer API."""

    method: str
    payload: dict[str, Any] = Field(repr=False)


def _kind(value: Any) -> str:
    method = (
        value.get("method")
        if isinstance(value, dict)
        else getattr(value, "method", None)
    )
    return "known" if isinstance(method, str) and method in _METHODS else "unknown"


_METHODS = frozenset(EventType)
_Known = Annotated[
    BroadcastStartEvent
    | BroadcastStopEvent
    | ChatMessageEvent
    | PrivateMessageEvent
    | TipEvent
    | FanclubJoinEvent
    | FollowEvent
    | UnfollowEvent
    | UserEnterEvent
    | UserLeaveEvent
    | MediaPurchaseEvent
    | RoomSubjectChangeEvent,
    Field(discriminator="method"),
]
Event = Annotated[
    Annotated[_Known, Tag("known")] | Annotated[UnknownEvent, Tag("unknown")],
    Discriminator(_kind),
]
