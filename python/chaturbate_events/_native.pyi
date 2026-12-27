from collections.abc import Awaitable

class Transport:
    def __init__(
        self,
        raw: str,
        timeout: int,
        policy: tuple[int, float, float, float, bool],
        root: bytes | None = None,
        *,
        limits: tuple[int, int],
    ) -> None: ...
    @property
    def is_testbed(self) -> bool: ...
    def advance(self, raw: str, /) -> bool: ...
    def fetch(self) -> Awaitable[tuple[int, float | None, bytes]]: ...
