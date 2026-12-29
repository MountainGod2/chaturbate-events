# Security and privacy

## Keep credentials out of diagnostics

The complete feed URL and every continuation URL are credentials. Supply only
the URL copied from your own account. Use the Events API scope and a separate
token per integration. Keep credentials on a trusted server. Never embed a
feed in a browser application, a container image, a command-line argument,
a test fixture or a support ticket.

Use a secret manager or a private environment file outside the repository.
Restrict access to the account running the application. For example, load a
private file for the [quickstart](getting-started.md) with
`uv run --env-file /path/to/private.env listen.py`.
Never enable logging of environment variables, request URLs, captured stack
locals, serialized models or HTTP bodies in error reporting.

The client checks production and testbed HTTPS hosts, disables redirects
and proxy discovery, and binds continuation URLs to the original origin
and account path. Configuration and validation errors omit the failing input.
Python and native libraries can still hold copies in memory. Rotate an
exposed token in account settings immediately. Removing a commit alone
does not revoke it.

## Choose the right representation

| Operation | Output |
| --- | --- |
| `repr(event)` or `str(event)` | Class and event ID, which can correlate activity |
| `event.public_dump()` | Known method name or the literal `unknown` |
| `event.model_dump()` or `model_dump_json()` | Full data, including extra fields and any supplied anonymous viewer identity |

Use the narrow public projection for aggregate metrics. Even event categories
and times can disclose activity. Never forward private messages to a public
channel. For a tip, use `display_name` for the anonymity-aware label and
respect room policy before sharing any information. Tip messages and extra
fields can contain identifying details. Do not use raw user fields to label
anonymous tips.

## Handle untrusted content

Treat chat messages, usernames, tip notes, subjects, media names, private
messages, IDs and unknown fields as untrusted input. Preserve them as data.
Use automatic template escaping or DOM textContent for web output, parameterized
database queries and structured logging without raw message text. Disable
mentions when relaying content to chat. Never evaluate event data as code,
a shell command, a template or an unrestricted automation target.

## Bound resource use

`ResourceLimits` applies per client. These defaults are library choices.
The API reference does not specify maximum batch sizes.

| Setting | Default | Accepted range |
| --- | ---: | ---: |
| max_response_bytes | 16 MiB | 1 byte to 64 MiB |
| max_events | 10,000 | 1 to 100,000 |
| max_url_bytes | 8,192 | 1 to 65,536 |
| max_retry_after | 86,400 s | 0 to 86,400 s |

```python
import asyncio

from chaturbate_events import EventClient, ResourceLimits


async def main() -> None:
    limits = ResourceLimits(
        max_response_bytes=4 * 1024 * 1024,
        max_events=2_000,
        max_url_bytes=4_096,
        max_retry_after=120,
    )
    async with EventClient.from_env(limits=limits) as client:
        async for event in client:
            print(event.public_dump())


if __name__ == "__main__":
    asyncio.run(main())
```

Rust checks the declared and streamed body size. Python checks the length
of the decoded list before constructing event models. This bounds the
pending queue to one page. JSON decoding still uses memory before the
event count check. The URL budget covers the supplied URL before the first
timeout parameter is applied and each incoming continuation. A rejected
page does not advance the cursor. Avoid an immediate retry loop on malformed
or oversized pages. Retry-After above the configured budget surfaces the
HTTP error immediately. Respect the server's delay before polling again.
