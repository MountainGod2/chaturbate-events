"""Subscribe to selected event classes."""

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
