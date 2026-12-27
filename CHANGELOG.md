# Changelog

## Unreleased

### Added

- Stream events asynchronously or poll a batch at a time using the complete
  account URL. The client detects production and testbed feeds automatically.
- Handle twelve known event types with typed Pydantic models. New methods
  retain their original payloads in `UnknownEvent`.
- Register sequential handlers by event class and optionally report failures
  through an asynchronous error callback.
- Use a pooled Rust HTTPS transport with request pacing, configurable retries,
  exponential backoff and server-directed cooldowns.
- Validate continuation URLs and bound response sizes, event counts, URL
  lengths and retry delays.
- Display anonymous tips safely and use `public_dump()` for event categories
  without identifiers or payloads.
