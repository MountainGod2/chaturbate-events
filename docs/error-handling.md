# Error handling

Catch ChaturbateEventsError for library failures. ConfigurationError identifies invalid
settings. HTTPError exposes status_code and retry_after in seconds when present.
AuthenticationError (401), AuthorizationError (403), RateLimitError (429)
and ServerError (5xx) specialize it. NetworkError includes RequestTimeoutError.
ResponseValidationError covers invalid pages and the default 16 MiB response limit.
PaginationError identifies a rejected continuation. Closed clients and overlapping
reads raise ClientClosedError and ConcurrentReadError respectively.

Only GET requests are issued. Network errors, timeouts and HTTP 408, 429, 500,
502, 503 and 504 permit retries. The default allows three additional attempts
with delays of 1, 2 and 4 seconds, each randomized between half and full delay.
The computed cap is 60 seconds. Retry-After in seconds or HTTP-date format
takes precedence. Delays beyond the configured limit (default 24 hours)
surface the error immediately. Numeric delays exceeding the unsigned 64-bit
range are reported at its upper bound, converted to floating-point seconds.
Respect the service cooldown before retrying manually.
Set `RetryPolicy(max_retries=0)` to disable automatic retries. When the retry
budget is spent, the next manual poll still respects request pacing and server
cooldowns within that limit. It incurs no additional client backoff.

Validation and authorization errors are immediate. Cancellation propagates.
Cancel and await a background reader before closing the client.


```python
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
        print(f"Rate limited. Retry delay in seconds = {error.retry_after}")
    except ChaturbateEventsError as error:
        print(error)


if __name__ == "__main__":
    asyncio.run(main())
```
