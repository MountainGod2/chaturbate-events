"""Handle failures after automatic retries."""

import asyncio

from chaturbate_events import (
    AuthenticationError,
    ChaturbateEventsError,
    EventClient,
    RateLimitError,
    RetryPolicy,
)


async def main() -> None:
    try:
        async with EventClient.from_env(
            retry_policy=RetryPolicy(max_retries=2)
        ) as client:
            async for event in client:
                print(event.public_dump())
    except AuthenticationError:
        print("Check the token in the account settings.")
    except RateLimitError as error:
        if error.retry_after is None:
            print("Rate limited. No retry delay was supplied.")
        else:
            print(f"Rate limited. Retry after {error.retry_after} seconds.")
    except ChaturbateEventsError as error:
        print(error)


if __name__ == "__main__":
    asyncio.run(main())
