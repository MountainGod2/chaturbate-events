"""Public exceptions with credential-free messages."""


class ChaturbateEventsError(Exception):
    """Base exception for the library."""


class ConfigurationError(ChaturbateEventsError, ValueError):
    """Invalid feed URL, timeout or retry policy."""


class ClientClosedError(ChaturbateEventsError):
    """The client has already been closed."""


class ConcurrentReadError(ChaturbateEventsError):
    """Another consumer is currently reading from this client."""


class NetworkError(ChaturbateEventsError):
    """Could not connect or read a response."""


class RequestTimeoutError(NetworkError, TimeoutError):
    """The transport timed out."""


class ResponseValidationError(ChaturbateEventsError):
    """The response did not match the expected schema or size limit."""


class PaginationError(ResponseValidationError):
    """The next URL failed validation."""


class HTTPError(ChaturbateEventsError):
    """Unsuccessful HTTP response with optional Retry-After in seconds."""

    def __init__(self, status_code: int, retry_after: float | None = None) -> None:
        self.status_code = status_code
        self.retry_after = retry_after
        super().__init__(f"Events API returned HTTP {status_code}")


class AuthenticationError(HTTPError):
    """The API rejected the supplied credential (401)."""


class AuthorizationError(HTTPError):
    """The token lacks access (403)."""


class RateLimitError(HTTPError):
    """The API rate limit was reached (429)."""


class ServerError(HTTPError):
    """The remote server returned a 5xx status."""


def _http_error(status: int, delay: float | None) -> HTTPError:
    classes: dict[int, type[HTTPError]] = {
        401: AuthenticationError,
        403: AuthorizationError,
        429: RateLimitError,
    }
    return classes.get(status, ServerError if 500 <= status < 600 else HTTPError)(
        status, delay
    )
