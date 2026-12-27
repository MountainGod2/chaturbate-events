"""Optional, sequential event routing."""

import logging
from collections.abc import AsyncIterable, Awaitable, Callable
from typing import TypeVar, cast

from .models import Event

_log = logging.getLogger(__name__)
_T = TypeVar("_T", bound=Event)
_Handler = Callable[[Event], Awaitable[None]]
_Subscription = tuple[type[object] | None, _Handler]


class EventRouter:
    """Register async handlers and dispatch in registration order."""

    def __init__(
        self, *, on_error: Callable[[int, Exception], Awaitable[None]] | None = None
    ) -> None:
        """Optionally report failures to an async callback receiving index and error."""
        self._on_error = on_error
        # Registrations are rare. Each dispatch keeps its original snapshot.
        self._handlers: tuple[_Subscription, ...] = ()

    def on(
        self, event_type: type[_T]
    ) -> Callable[[Callable[[_T], Awaitable[None]]], Callable[[_T], Awaitable[None]]]:
        """Subscribe a handler to an event class."""

        def register(
            handler: Callable[[_T], Awaitable[None]],
        ) -> Callable[[_T], Awaitable[None]]:
            self._handlers += ((event_type, cast(_Handler, handler)),)
            return handler

        return register

    def on_any(self) -> Callable[[_Handler], _Handler]:
        """Subscribe to all events, including unknown methods."""

        def register(handler: _Handler) -> _Handler:
            self._handlers += ((None, handler),)
            return handler

        return register

    async def dispatch(self, event: Event) -> None:
        """Await matching handlers, isolating ordinary failures and propagating cancellation."""
        for index, (kind, handler) in enumerate(self._handlers):
            if kind is None or isinstance(event, kind):
                try:
                    await handler(event)
                except Exception as exc:
                    if self._on_error is None:
                        _log.error(
                            "Event handler %d failed (%s)", index, type(exc).__name__
                        )
                    else:
                        try:
                            await self._on_error(index, exc)
                        except Exception as failure:
                            _log.error(
                                "Error callback failed for handler %d (%s)",
                                index,
                                type(failure).__name__,
                            )

    async def run(self, events: AsyncIterable[Event]) -> None:
        """Consume a stream until cancelled, exhausted or interrupted by a feed error."""
        async for event in events:
            await self.dispatch(event)
