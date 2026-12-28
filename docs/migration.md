# Migrating from cb-events

[cb-events 11.2.0](https://pypi.org/project/cb-events/11.2.0/) and
`chaturbate-events` are separate distributions. Installing one does not
upgrade the other. You can keep your existing dependency while you port
handlers. Check the original project's release notes for its support status.

| Task | cb-events 11.2.0 | chaturbate-events |
| --- | --- | --- |
| Import the client | `from cb_events import EventClient` | `from chaturbate_events import EventClient` |
| Create a router | `Router()` | `EventRouter()` |
| Match tips | `@router.on(EventType.TIP)` | `@router.on(TipEvent)` |
| Type a tip handler | `event: Event` | `event: TipEvent` |
| Dispatch events | Loop over the client and await `router.dispatch(event)` | Keep the explicit loop or use `await router.run(client)` |

## Port a handler

Use the same complete account URL. Store it in `CB_EVENTS_URL` and follow the
[quickstart](getting-started.md) to confirm the environment. A `TipEvent`
always has a tip. Its user may be missing or anonymous.

```python
import asyncio

from chaturbate_events import EventClient, EventRouter, TipEvent

router = EventRouter()


@router.on(TipEvent)
async def report_tip(event: TipEvent) -> None:
    print(f"{event.display_name} tipped {event.tip.tokens} tokens")


async def main() -> None:
    async with EventClient.from_env() as client:
        await router.run(client)


if __name__ == "__main__":
    asyncio.run(main())
```

## Before switching

- Test each ported handler with synthetic data, including anonymous tips.
  Use `@router.on_any()` to observe unknown methods.
- Review [retry settings](configuration.md). Replace redundant retry loops
  and import the new [exception classes](error-handling.md).
- Stop the old reader before starting the replacement. Routing is sequential,
  and the new client does not import checkpoints from another application.
- Once no code imports `cb_events`, remove the old dependency with
  `uv remove cb-events` if your application no longer needs it.
