# Routing

Register async functions with `on(EventClass)` or `on_any()`. Matching handlers
run sequentially in registration order. An ordinary failure logs its handler
index and exception type and the next handler runs. Cancellation propagates.
Use `dispatch()` to route one event or `run()` to consume an async iterable.
A handler registered during dispatch starts receiving matching events on
the next dispatch. The current event keeps its original handler list.
See the [router reference](api/router.md).

```python
import asyncio

from chaturbate_events import EventClient, EventRouter, FollowEvent, TipEvent

router = EventRouter()


@router.on(TipEvent)
async def handle_tip(event: TipEvent) -> None:
    print(f"{event.display_name} tipped {event.tip.tokens} tokens")


@router.on(FollowEvent)
async def handle_follow(event: FollowEvent) -> None:
    print(f"{event.user.username} followed")


async def main() -> None:
    async with EventClient.from_env() as client:
        await router.run(client)


if __name__ == "__main__":
    asyncio.run(main())
```

## Reporting failures

Pass an async callback as `EventRouter(on_error=report)` to replace the default
error log. It receives the zero-based registration index and the original
exception. Exception messages and tracebacks may include credentials or
private messages. This example records only the handler index and error type.

```python
import logging

from chaturbate_events import EventRouter

logger = logging.getLogger(__name__)


async def report(index: int, error: Exception) -> None:
    logger.warning("Handler %d failed (%s)", index, type(error).__name__)


router = EventRouter(on_error=report)
```

The router awaits the callback before continuing. If it raises an ordinary
exception, the router logs its type and proceeds. Cancellation still propagates.
