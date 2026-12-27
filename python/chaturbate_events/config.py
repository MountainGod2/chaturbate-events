"""Configuration shared by client constructors."""

import math
from dataclasses import dataclass

from .exceptions import ConfigurationError


@dataclass(frozen=True, slots=True)
class RetryPolicy:
    """Control automatic retries of transient GET failures.

    Args:
        max_retries: Additional attempts after the first request (0-10).
        initial_delay: First retry delay in seconds before jitter.
        max_delay: Maximum computed delay in seconds.
        multiplier: Exponential growth factor, at least one.
        jitter: Randomize delays between half and all of the computed delay.
    """

    max_retries: int = 3
    initial_delay: float = 1.0
    max_delay: float = 60.0
    multiplier: float = 2.0
    jitter: bool = True

    def __post_init__(self) -> None:
        if type(self.max_retries) is not int or not 0 <= self.max_retries <= 10:
            raise ConfigurationError("max_retries must be an integer from 0 to 10")
        for value in (self.initial_delay, self.max_delay, self.multiplier):
            if (
                type(value) not in (int, float)
                or not 0 <= value <= 86400
                or not math.isfinite(value)
            ):
                raise ConfigurationError(
                    "Retry settings must be finite numbers between 0 and 86400"
                )
        if (
            self.initial_delay > self.max_delay
            or self.multiplier < 1
            or type(self.jitter) is not bool
        ):
            raise ConfigurationError("Invalid backoff settings")


@dataclass(frozen=True, slots=True)
class ResourceLimits:
    """Upper bounds per client. One page is buffered at a time.

    Args:
        max_response_bytes: Maximum HTTP response body before decoding.
        max_events: Maximum events per page and in the pending queue.
        max_url_bytes: Maximum initial or continuation URL length in UTF-8.
        max_retry_after: Longest server-directed cooldown in seconds.
    """

    max_response_bytes: int = 16 * 1024 * 1024
    max_events: int = 10_000
    max_url_bytes: int = 8192
    max_retry_after: int = 86_400

    def __post_init__(self) -> None:
        for name, value, lower, upper in (
            ("max_response_bytes", self.max_response_bytes, 1, 64 * 1024 * 1024),
            ("max_events", self.max_events, 1, 100_000),
            ("max_url_bytes", self.max_url_bytes, 1, 65_536),
            ("max_retry_after", self.max_retry_after, 0, 86_400),
        ):
            if type(value) is not int or not lower <= value <= upper:
                raise ConfigurationError(
                    f"{name} must be an integer from {lower} to {upper}"
                )
