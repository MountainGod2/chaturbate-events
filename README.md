# chaturbate-events

[![PyPI](https://img.shields.io/pypi/v/chaturbate-events)](https://pypi.org/project/chaturbate-events/)
[![Python](https://img.shields.io/pypi/pyversions/chaturbate-events)](https://pypi.org/project/chaturbate-events/)
[![CI](https://github.com/MountainGod2/chaturbate-events/actions/workflows/ci.yml/badge.svg)](https://github.com/MountainGod2/chaturbate-events/actions/workflows/ci.yml)
[![Documentation](https://img.shields.io/badge/docs-GitHub%20Pages-blue)](https://mountaingod2.github.io/chaturbate-events/)
[![License](https://img.shields.io/badge/license-MIT-green)](https://github.com/MountainGod2/chaturbate-events/blob/main/LICENSE)

An unofficial asyncio client for the Chaturbate Events API. Read typed events
one at a time, poll a batch or route events to async functions. A Rust HTTP
transport handles connection pooling, pagination, request pacing and retries.

## Installation

Install [`chaturbate-events` from PyPI](https://pypi.org/project/chaturbate-events/)
with standard CPython 3.11 or later. In a uv project, run

```bash
uv add chaturbate-events
```

In an activated virtual environment, you can use pip instead.

```bash
python -m pip install chaturbate-events
```

Compatible wheels include the native extension. Building from source requires
Rust 1.91.1 or later. See the [installation guide](https://mountaingod2.github.io/chaturbate-events/installation/)
for supported platforms, local checkout instructions and troubleshooting.

## Quickstart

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

## Configuration

`EventClient.from_env()` reads `CB_EVENTS_URL` and optional `CB_TIMEOUT`
(default 10 seconds, range 0–90). You can also pass the full URL directly
to `EventClient(url, timeout=30)`. The hostname determines the environment.
Check `client.is_testbed` to confirm it.

Use one reader per client. To read a single batch, call `await client.poll()`.
An empty list means the wait ended without events.

## Handle tips

Each known event has its own class. The router calls matching handlers in
registration order. Use `display_name` to respect anonymous tips.

```python
import asyncio

from chaturbate_events import EventClient, EventRouter, TipEvent

router = EventRouter()


@router.on(TipEvent)
async def handle_tip(event: TipEvent) -> None:
    print(f"{event.display_name} tipped {event.tip.tokens} tokens")


async def main() -> None:
    async with EventClient.from_env() as client:
        await router.run(client)


if __name__ == "__main__":
    asyncio.run(main())
```

## Error handling

Catch `AuthenticationError` to replace a rejected credential or
`AuthorizationError` to check token permissions. For `RateLimitError`,
check `retry_after` before trying again. The client already retries transient
GET failures. Avoid wrapping it in an immediate retry loop.

## Documentation and examples

- [Getting started](https://mountaingod2.github.io/chaturbate-events/getting-started/) and [API reference](https://mountaingod2.github.io/chaturbate-events/api/client/)
- [Configuration](https://mountaingod2.github.io/chaturbate-events/configuration/), [events](https://mountaingod2.github.io/chaturbate-events/events/) and [routing](https://mountaingod2.github.io/chaturbate-events/routing/)
- [Exceptions and recovery](https://mountaingod2.github.io/chaturbate-events/error-handling/)
- [Examples](https://github.com/MountainGod2/chaturbate-events/tree/main/examples), [release notes](https://github.com/MountainGod2/chaturbate-events/releases) and [changelog](https://github.com/MountainGod2/chaturbate-events/blob/main/CHANGELOG.md)

Already using [cb-events](https://pypi.org/project/cb-events/)? This is a separate
package with class-based routing. See the [migration guide](https://mountaingod2.github.io/chaturbate-events/migration/)
before switching.

## Contributing

See the [contributor guide](https://github.com/MountainGod2/chaturbate-events/blob/main/CONTRIBUTING.md)
for local setup, testing and releases.

## Security and license

Keep feed and continuation URLs private. Never paste them into logs, issues
or screenshots. Read the [privacy guide](https://mountaingod2.github.io/chaturbate-events/security/)
and [report vulnerabilities privately](https://github.com/MountainGod2/chaturbate-events/security/policy).

Released under the [MIT license](https://github.com/MountainGod2/chaturbate-events/blob/main/LICENSE).
