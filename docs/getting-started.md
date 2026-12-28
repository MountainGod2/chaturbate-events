# Getting started

Follow [Installation](installation.md) to set up a checkout or a published
release. Run the examples below in the same environment.

## Listen for events

Create a token with the [Events API scope](https://chaturbate.com/statsapi/authtoken/)
and copy the complete feed URL from your account. The URL contains a secret.
In Bash, enter it without saving it in your command history.

```bash
read -rs -p "Full Events API URL: " CB_EVENTS_URL
echo
export CB_EVENTS_URL
```

Save this as `listen.py`. It prints only the event category and stops if the
client exhausts its retry budget or encounters a permanent error.

```python
import asyncio

from chaturbate_events import ChaturbateEventsError, EventClient


async def main() -> None:
    try:
        async with EventClient.from_env() as client:
            async for event in client:
                print(event.public_dump())
    except ChaturbateEventsError as error:
        raise SystemExit(f"Feed stopped ({type(error).__name__})") from None


if __name__ == "__main__":
    asyncio.run(main())
```

Run `uv run listen.py` or `python listen.py`. A quiet room may produce no
output. Press Ctrl+C to stop.

## Poll one batch

To check the connection without waiting indefinitely, save this as `poll.py`
and run `uv run poll.py` or `python poll.py` in the same environment.

```python
import asyncio
import os

from chaturbate_events import EventClient


async def main() -> None:
    async with EventClient(os.environ["CB_EVENTS_URL"], timeout=5) as client:
        events = await client.poll()
        print(f"Received {len(events)} events")


if __name__ == "__main__":
    asyncio.run(main())
```

A successful request may return zero events. If the request fails, see
[Error handling](error-handling.md). Use [routing](routing.md) to process
particular types and [configuration](configuration.md) to set limits.

## Handle tips

```python
import asyncio
import os

from chaturbate_events import EventClient, TipEvent


async def main() -> None:
    feed_url = os.environ["CB_EVENTS_URL"]
    async with EventClient(feed_url, timeout=30) as client:
        async for event in client:
            if isinstance(event, TipEvent):
                print(f"{event.display_name} tipped {event.tip.tokens} tokens")


if __name__ == "__main__":
    asyncio.run(main())
```
