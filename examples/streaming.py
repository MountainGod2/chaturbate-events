"""Stream event identifiers using the account URL in CB_EVENTS_URL."""

import asyncio

from chaturbate_events import EventClient


async def main() -> None:
    async with EventClient.from_env() as client:
        async for event in client:
            print(event.method, event.id)


if __name__ == "__main__":
    asyncio.run(main())
