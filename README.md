# chaturbate-events

An unofficial, typed asyncio client for the Chaturbate Events API. Stream
events or poll one batch at a time. Compatible wheels include the compiled
Rust transport. Standard CPython 3.11 or later is required.

## Install

For this unreleased version, install rustup and uv, then run
`uv sync --locked` from the checkout. To use the checkout in another project,
run `uv add /path/to/chaturbate-events` there. See the
[development guide](CONTRIBUTING.md) for build and test instructions.

## Quickstart

Create a token with the Events API scope. Copy the **complete URL** from
account settings. Both production and testbed URLs work automatically.
In Bash, enter the secret without putting it in command history.

```bash
read -rs -p "Full Events API URL: " CB_EVENTS_URL
echo
export CB_EVENTS_URL
```

Run `uv run --locked examples/streaming.py` from the checkout to start listening,
or use the client in your own program.

```python
import asyncio

from chaturbate_events import EventClient


async def main() -> None:
    async with EventClient.from_env() as client:
        async for event in client:
            print(event.public_dump())


if __name__ == "__main__":
    asyncio.run(main())
```

You can also pass the URL directly. This example respects anonymous tips.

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

Use `client.is_testbed` to inspect the inferred environment. A separate
username, token or environment switch is unnecessary. Set `CB_TIMEOUT` to
adjust the initial server wait with `from_env()`. The default is 10 seconds.

## Register handlers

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

## Documentation

- [Configuration and timeouts](docs/configuration.md)
- [Event classes and pagination](docs/events.md)
- [Routing](docs/routing.md)
- [Retry policy and exceptions](docs/error-handling.md)
- [Streaming](examples/streaming.py), [polling](examples/polling.py),
  [routing](examples/routing.py) and [error handling](examples/error_handling.py)
- [Development, API documentation and releases](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)
- [Security and privacy](docs/security.md)
- [Report a vulnerability](SECURITY.md)

The URL grants access to private messages and tip information. Keep it
server-side, out of logs and out of source control. MIT licensed.
