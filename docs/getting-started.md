# chaturbate-events

An unofficial, typed asyncio client for the Chaturbate Events API. Stream
events or poll one batch at a time. Compatible wheels include the compiled
Rust transport. Standard CPython 3.11 or later is required.

## Install

For this unreleased version, install Rust and uv, then run the following
from the repository root.

```bash
uv sync --locked
```

To use the checkout in another project, run `uv add /path/to/chaturbate-events`
from that project. Once published, use `uv add chaturbate-events` or
`python -m pip install chaturbate-events`.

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
            print(event.method, event.id)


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
