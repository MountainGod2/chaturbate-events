# Configuration

## Defaults

| Setting | Default | Purpose |
| --- | --- | --- |
| `CB_EVENTS_URL` | Required by `from_env()` | Full feed URL |
| `timeout` or `CB_TIMEOUT` | 10 seconds | Initial long poll, 0–90 seconds |
| `RetryPolicy.max_retries` | 3 | Extra attempts per request, 0–10 |
| `RetryPolicy.initial_delay` | 1 second | First computed backoff |
| `RetryPolicy.multiplier` | 2 | Growth per retry |
| `RetryPolicy.max_delay` | 60 seconds | Cap on computed backoff |
| `RetryPolicy.jitter` | `True` | Randomize the delay between 50% and 100% |
| `ResourceLimits.max_response_bytes` | 16 MiB | Response body per page |
| `ResourceLimits.max_events` | 10,000 | Events per page |
| `ResourceLimits.max_url_bytes` | 8,192 | Incoming URL size in UTF-8 |
| `ResourceLimits.max_retry_after` | 86,400 seconds | Maximum automatic server cooldown |

Pass `retry_policy=RetryPolicy(...)` and `limits=ResourceLimits(...)` to
either constructor. See the [client reference](api/client.md).

## Feed URL

Copy the full URL from account settings, including both path segments after
`/events/`. Use the Events API token scope. The service root alone is incomplete.

| Host | client.is_testbed |
| --- | --- |
| eventsapi.chaturbate.com | False |
| events.testbed.cb.dev | True |

Only HTTPS on the default port is accepted. Environment proxies and redirects
are disabled. User information before the host (including an empty `@`)
and encoded slashes or backslashes in either credential segment are rejected.
Use the original account URL without editing or re-encoding it.
The next URL must retain the feed origin and path. The supplied
URL is a secret, including when it contains a cursor.

Pass the full URL directly to `EventClient(url)`.
`EventClient.from_env()` reads `CB_EVENTS_URL` and optional `CB_TIMEOUT` from
the process environment. Explicit arguments win. The library does not load
files automatically. uv can load a private .env file with
`uv run --env-file /path/to/private.env listen.py` using the [quickstart](getting-started.md).

## Timeouts and pacing

The timeout argument sets the initial server wait, replacing a timeout in
the initial URL. All initial `timeout` keys, including percent-encoded spellings,
are replaced together. Opaque cursor values keep their original encoding.
The default is 10 seconds and the range is 0 to 90 inclusive.
Subsequent pages use the server's continuation. Each request has a 10-second
connection limit and a total deadline 15 seconds beyond the configured
server wait. A continuation with a timeout from 0 to 90 uses that wait plus
15 seconds instead. Other values fall back to the initial deadline.
Use asyncio.timeout around a poll to limit the entire retry cycle.

Requests start at least 31 ms apart per client, including retries.
Coordinate the 2,000 requests/minute limit across separate clients yourself.
