# Error handling

Catch specific subclasses before `ChaturbateEventsError`, the common base
for library errors. See the [exception reference](api/exceptions.md).

| Catch | More specific cases | Response |
| --- | --- | --- |
| `ConfigurationError` | Also a `ValueError` | Check the full URL, options and environment without printing credentials. |
| `HTTPError` | `AuthenticationError` (401), `AuthorizationError` (403) | Check token validity and scope before reconnecting. |
| `HTTPError` | `RateLimitError` (429), `ServerError` (5xx) | Check `status_code` and `retry_after`. Allow time for recovery. |
| `NetworkError` | `RequestTimeoutError` (also a `TimeoutError`) | Check connectivity and server wait settings. |
| `ResponseValidationError` | `PaginationError` for invalid continuations | Stop and investigate the response or limits. The cursor has not advanced. |
| `ConcurrentReadError` | Overlapping operations | Use a single reader. Cancel and await it before closing. |
| `ClientClosedError` | Client already closed | Create a new client. |

## Automatic retries

Only GET requests are issued. Network errors, timeouts and HTTP 408, 429, 500,
502, 503 and 504 permit retries. The default allows three additional attempts
with delays of 1, 2 and 4 seconds, each randomized between half and full delay.
The computed cap is 60 seconds. `Retry-After` in seconds or HTTP-date format
takes precedence. Delays beyond the configured limit (default 24 hours)
surface the error immediately. Numeric delays exceeding the unsigned 64-bit
range are reported at its upper bound, converted to floating-point seconds.
Respect the service cooldown before retrying manually.
Set `RetryPolicy(max_retries=0)` to disable automatic retries. When the retry
budget is spent, the next manual poll still respects request pacing and server
cooldowns within that limit. It incurs no additional client backoff.

Validation and authorization errors are immediate. Cancellation propagates.
Cancel and await a background reader before closing the client.

## Handle a failed stream

`HTTPError.retry_after` is a delay in seconds or `None` if the server
omitted the header or sent an invalid value.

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
        if error.retry_after is None:
            print("Rate limited. No retry delay was supplied.")
        else:
            print(f"Rate limited. Retry after {error.retry_after} seconds.")
    except ChaturbateEventsError as error:
        print(error)


if __name__ == "__main__":
    asyncio.run(main())
```
