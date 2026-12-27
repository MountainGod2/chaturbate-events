"""Single-reader asyncio client."""

import os
from collections import deque
from types import TracebackType
from typing import Self

from pydantic import ValidationError

from ._native import Transport
from .config import ResourceLimits, RetryPolicy
from .exceptions import (
    ClientClosedError,
    ConcurrentReadError,
    ConfigurationError,
    NetworkError,
    PaginationError,
    RequestTimeoutError,
    ResponseValidationError,
    _http_error,
)
from .models import Event
from .models.response import _Page


class EventClient:
    """Consume the full HTTPS feed URL from account settings.

    Args:
        url: Production or testbed URL including both credential path segments.
        timeout: Server wait in seconds, 0 through 90.
        retry_policy: Retry configuration for transient GET failures.
        limits: Bounds on response size, event count, URL length and server delays.
    """

    def __init__(
        self,
        url: str,
        *,
        timeout: int = 10,
        retry_policy: RetryPolicy | None = None,
        limits: ResourceLimits | None = None,
    ) -> None:
        try:
            self._limits = ResourceLimits() if limits is None else limits
            policy = RetryPolicy() if retry_policy is None else retry_policy
            _validate_options(timeout, policy, self._limits)
            transport = _create_transport(url, timeout, policy, self._limits)
        finally:
            del url
        self._transport: Transport | None = transport
        self._is_testbed = transport.is_testbed
        self._pending: deque[Event] = deque()
        self._busy = False

    @property
    def is_testbed(self) -> bool:
        """Whether the feed belongs to the testbed."""
        return self._is_testbed

    @classmethod
    def from_env(
        cls,
        *,
        timeout: int | None = None,
        retry_policy: RetryPolicy | None = None,
        limits: ResourceLimits | None = None,
    ) -> Self:
        """Read CB_EVENTS_URL and optionally CB_TIMEOUT from the process environment."""
        if timeout is None:
            timeout = _timeout_from_env()
        url = os.getenv("CB_EVENTS_URL")
        if not url:
            raise ConfigurationError("CB_EVENTS_URL is required")
        try:
            return cls(url, timeout=timeout, retry_policy=retry_policy, limits=limits)
        finally:
            del url

    async def __aenter__(self) -> Self:
        self._check_open()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        """Release the pool and clear buffered events. Safe to repeat."""
        if self._busy:
            raise ConcurrentReadError(
                "Cancel and await the active reader before closing"
            )
        self._transport = None
        self._pending.clear()

    def _check_open(self) -> Transport:
        if self._transport is None:
            raise ClientClosedError("Client is closed")
        return self._transport

    def __aiter__(self) -> Self:
        return self

    async def __anext__(self) -> Event:
        while not self._pending:
            self._pending.extend(await self._read())
        return self._pending.popleft()

    async def poll(self) -> list[Event]:
        """Return the buffered remainder or fetch one page, possibly empty."""
        if not self._pending:
            return await self._read()
        events = list(self._pending)
        self._pending.clear()
        return events

    async def _read(self) -> list[Event]:
        transport = self._check_open()
        if self._busy:
            raise ConcurrentReadError("Only one reader is allowed per client")
        self._busy = True
        try:
            try:
                status, delay, body = await transport.fetch()
            except TimeoutError:
                raise RequestTimeoutError("Feed request timed out") from None
            except OSError:
                raise NetworkError("Unable to read event feed") from None
            except ValueError:
                raise ResponseValidationError(
                    "Invalid request or oversized response"
                ) from None
            if status != 200:
                raise _http_error(status, delay)
            page = _decode(body, self._limits)
            del body
            if page is None:
                raise ResponseValidationError(
                    "Invalid feed response or event count limit exceeded"
                )
            if not _fits_url_budget(
                page.next_url, self._limits
            ) or not transport.advance(page.next_url):
                del page
                raise PaginationError("Unexpected continuation URL")
            return page.events
        finally:
            self._busy = False


def _decode(body: bytes, limits: ResourceLimits) -> _Page | None:
    # Discard the original ValidationError and its inputs before raising publicly.
    try:
        return _Page.model_validate_json(body, context=limits)
    except ValidationError:
        return None


def _timeout_from_env() -> int:
    try:
        return int(os.getenv("CB_TIMEOUT", "10"))
    except ValueError:
        pass
    raise ConfigurationError("CB_TIMEOUT must be an integer")


def _validate_options(
    timeout: int, policy: RetryPolicy, limits: ResourceLimits
) -> None:
    if type(timeout) is not int or not 0 <= timeout <= 90:
        raise ConfigurationError("timeout must be an integer from 0 to 90")
    if not isinstance(limits, ResourceLimits):
        raise ConfigurationError("Expected ResourceLimits")
    if not isinstance(policy, RetryPolicy):
        raise ConfigurationError("Expected a RetryPolicy")


def _fits_url_budget(url: str, limits: ResourceLimits) -> bool:
    # Bound the temporary encoding even for an oversized continuation.
    limit = limits.max_url_bytes
    return len(url) <= limit and (
        url.isascii() or len(url.encode("utf-8", "surrogatepass")) <= limit
    )


def _create_transport(
    url: str, timeout: int, policy: RetryPolicy, limits: ResourceLimits
) -> Transport:
    try:
        if not isinstance(url, str) or not _fits_url_budget(url, limits):
            raise ConfigurationError("Expected a complete Events API URL")
        try:
            return Transport(
                url,
                timeout,
                (
                    policy.max_retries,
                    policy.initial_delay,
                    policy.max_delay,
                    policy.multiplier,
                    policy.jitter,
                ),
                limits=(limits.max_response_bytes, limits.max_retry_after),
            )
        except ValueError:
            pass
        except OSError:
            raise NetworkError("HTTPS initialization failed") from None
    finally:
        del url
    # Raise outside the handler to discard the native error and its inputs.
    raise ConfigurationError(
        "Expected a complete production or testbed HTTPS Events API URL"
    )
