# Configuration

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
`uv run --env-file .env examples/streaming.py`.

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
