"""Read one batch."""

import asyncio
import os

from chaturbate_events import EventClient


async def main() -> None:
    async with EventClient(os.environ["CB_EVENTS_URL"], timeout=5) as client:
        events = await client.poll()
        print(f"Received {len(events)} events")


if __name__ == "__main__":
    asyncio.run(main())
