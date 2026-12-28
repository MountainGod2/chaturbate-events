# Changelog

## Unreleased

### Added

- Asynchronous Python client for the Chaturbate Events API, supporting
  Python 3.11 and later.
- Rust-backed HTTP transport with connection pooling and non-blocking I/O.
- Automatic production and testbed detection from the complete Events API URL.
- Configuration through constructor arguments or environment variables.
- Continuous event streaming through asynchronous iteration and individual
  batch retrieval through `EventClient.poll()`.
- Automatic pagination using server-provided continuation URLs.
- Typed Pydantic models for all twelve known event types, with forward-compatible
  handling of unknown events.
- Optional event routing with type-specific and catch-all asynchronous handlers.
- Configurable timeouts, exponential backoff, jitter and automatic retries
  for transient request failures.
- Server-directed cooldowns through `Retry-After` support.
- Configurable resource limits for response sizes, event counts, URL lengths
  and retry delays.
- Dedicated exception hierarchy for configuration, authentication,
  authorization, rate limiting, network, server and validation errors.
- Credential-safe error messages and privacy-conscious event representations.
- Automatic validation of continuation URLs against the original feed.
- Asynchronous context manager support and cancellation-safe resource cleanup.
- Inline type annotations, native extension stubs and `py.typed` support.
- Prebuilt ABI3 wheels for supported Linux, macOS and Windows platforms.
- API reference documentation and runnable usage examples.
