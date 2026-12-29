# Changelog

## Unreleased

### Changed

- The HTTPS transport now uses reqwest 0.13 with Rustls and platform
  certificate verification. Source builds require a C/C++ toolchain for AWS-LC.

## 0.1.0 - 2026-12-29

### Added

- Connect to the Chaturbate Events API from Python 3.11 or later with an
  asynchronous client and a Rust HTTP transport.
- Pass a complete feed URL directly or load it from the environment. The
  client selects production or testbed automatically.
- Stream individual events with `async for` or fetch a batch with
  `EventClient.poll()`. The client follows validated continuation URLs.
- Work with typed Pydantic models for all twelve known event types.
  `UnknownEvent` preserves the payload of new methods.
- Register asynchronous handlers by event class or handle every event with
  a single callback. Handlers run sequentially in registration order.
- Configure timeouts, request retries, exponential backoff and jitter.
  The client observes server cooldowns within the configured limit.
- Limit response size, events per page, URL length and server retry delays.
- Catch specific exceptions for configuration, authentication, authorization,
  rate limits, network failures, server errors and invalid responses.
- Keep feed credentials out of error messages. Use `TipEvent.display_name`
  for anonymous tips and `public_dump()` for category-only output.
- Manage connections with an asynchronous context manager and cancel
  pending reads with asyncio.
- Use inline annotations, native type stubs and a `py.typed` marker.
- Install prebuilt ABI3 wheels on supported Linux, macOS and Windows targets.
- Explore the API reference, migration guide and runnable examples.
