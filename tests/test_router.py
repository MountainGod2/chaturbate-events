import asyncio
from collections.abc import AsyncIterator

import pytest
from chaturbate_events import Event, EventRouter, EventType, TipEvent, UserEnterEvent
from chaturbate_events.models.response import _Page


async def test_dispatch(caplog: pytest.LogCaptureFixture) -> None:
    router = EventRouter()
    calls: list[str] = []
    event = _Page.model_validate(
        {
            "events": [
                {
                    "id": "1",
                    "method": "tip",
                    "object": {"tip": {"tokens": 9, "message": "", "isAnon": True}},
                }
            ],
            "nextUrl": "unused",
        }
    ).events[0]

    @router.on_any()
    async def first(event: Event) -> None:
        calls.append("first")
        raise ValueError("secret-key")

    @router.on(UserEnterEvent)
    async def skip(event: UserEnterEvent) -> None:
        calls.append("wrong")

    @router.on(TipEvent)
    async def second(event: TipEvent) -> None:
        assert event.method is EventType.TIP
        calls.append(event.display_name)

    async def source() -> AsyncIterator[Event]:
        yield event

    await router.run(source())
    assert calls == ["first", "Anonymous"]
    assert "secret-key" not in caplog.text
    assert "ValueError" in caplog.text

    @router.on_any()
    async def cancel(event: Event) -> None:
        raise asyncio.CancelledError

    with pytest.raises(asyncio.CancelledError):
        await router.dispatch(event)


async def test_error_callback_is_isolated(caplog: pytest.LogCaptureFixture) -> None:
    calls: list[str] = []

    async def report(index: int, error: Exception) -> None:
        calls.append(f"{index} {type(error).__name__}")
        raise RuntimeError("private data")

    router = EventRouter(on_error=report)

    @router.on_any()
    async def fail(event: Event) -> None:
        raise ValueError("private data")

    @router.on_any()
    async def last(event: Event) -> None:
        calls.append("last")

    await router.dispatch(
        UserEnterEvent.model_validate(
            {"method": "userEnter", "user": {"username": "viewer"}, "id": "one"}
        )
    )
    assert calls == ["0 ValueError", "last"]
    assert "private data" not in caplog.text
    assert "RuntimeError" in caplog.text


async def test_registration_during_dispatch_applies_to_next_event() -> None:
    router = EventRouter()
    calls: list[str] = []

    async def late(event: Event) -> None:
        calls.append("late")

    @router.on_any()
    async def first(event: Event) -> None:
        if not calls:
            router.on_any()(late)
        calls.append("first")

    event = UserEnterEvent.model_validate(
        {"method": "userEnter", "user": {"username": "viewer"}, "id": "one"}
    )
    await router.dispatch(event)
    assert calls == ["first"]
    await router.dispatch(event)
    assert calls == ["first", "first", "late"]
