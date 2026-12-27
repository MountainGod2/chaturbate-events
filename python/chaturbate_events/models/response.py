"""Decode the wire envelope before exposing events."""

from typing import Any

from pydantic import Field, ValidationInfo, field_validator

from .entities import _Model
from .events import _METHODS, Event


class _Page(_Model):
    events: list[Event] = Field(repr=False)
    next_url: str = Field(repr=False)

    @field_validator("events", mode="before")
    @classmethod
    def _flatten(cls, raw: Any, info: ValidationInfo) -> list[dict[str, Any]]:
        if not isinstance(raw, list):
            raise ValueError("Expected an event list")
        if info.context and len(raw) > info.context.max_events:
            raise ValueError("Page exceeds configured event limit")
        result = []
        for item in raw:
            if not isinstance(item, dict) or not isinstance(item.get("object"), dict):
                raise ValueError("Expected an event object")
            method = item.get("method")
            if not isinstance(method, str) or not method:
                raise ValueError("Missing method")
            payload = (
                item["object"] if method in _METHODS else {"payload": item["object"]}
            )
            result.append({**payload, "id": item.get("id"), "method": method})
        return result
