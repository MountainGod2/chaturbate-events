"""Exercise the real extension over loopback TLS with an ephemeral trust root."""

import asyncio
import json
import ssl
from collections.abc import AsyncIterator
from contextlib import suppress
from dataclasses import dataclass, field
from functools import partial
from pathlib import Path
from typing import Any

import pytest
import trustme
from chaturbate_events._native import Transport


@dataclass
class Feed:
    url: str = ""
    retry_after: int = 0
    requests: list[str] = field(default_factory=list)
    responses: list[tuple[int, bytes]] = field(default_factory=list)
    received: asyncio.Event = field(default_factory=asyncio.Event)

    chunk: bytes | None = None
    chunk_sent: asyncio.Event = field(default_factory=asyncio.Event)
    sent: asyncio.Event = field(default_factory=asyncio.Event)

    def page(
        self, *events: dict[str, Any], cursor: str = "2", timeout: int = 0
    ) -> None:
        body = {
            "events": events,
            "nextUrl": self.url + "?i=" + cursor + f"&timeout={timeout}",
        }
        self.responses.append((200, json.dumps(body).encode()))

    async def serve(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        try:
            headers = await reader.readuntil(b"\r\n\r\n")
            self.requests.append(headers.split()[1].decode())
            self.received.set()
            chunk, self.chunk = self.chunk, None
            if chunk is not None:
                writer.write(b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n")
                writer.write(f"{len(chunk):x}\r\n".encode() + chunk + b"\r\n")
                await writer.drain()
                self.chunk_sent.set()
            if chunk is not None or not self.responses:
                # Cancellation and size-limit tests may reset an unfinished response.
                with suppress(ConnectionError):
                    await reader.read()
                return
            status, data = self.responses.pop(0)
            header = (
                f"HTTP/1.1 {status} Response\r\nContent-Length: {len(data)}\r\n"
                f"Retry-After: {self.retry_after}\r\nLocation: /redirect\r\nConnection: close\r\n\r\n"
            )
            writer.write(header.encode() + data)
            await writer.drain()
            self.sent.set()
        finally:
            writer.close()
            with suppress(ConnectionError, TimeoutError):
                await writer.wait_closed()


@pytest.fixture
async def feed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[Feed]:
    ca = trustme.CA()
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ca.issue_cert("127.0.0.1").configure_cert(context)
    root = tmp_path / "root.pem"
    ca.cert_pem.write_to_path(root)
    monkeypatch.setattr(
        "chaturbate_events.client.Transport", partial(Transport, root=root.read_bytes())
    )
    service = Feed()
    # Own the handlers so their failures reach pytest and teardown can await
    # each connection directly, even when Windows Server.wait_closed() stalls.
    handlers: list[asyncio.Task[None]] = []

    def connected(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        handlers.append(asyncio.create_task(service.serve(reader, writer)))

    # A peer may omit TLS close_notify. The default 30s shutdown window
    # would consume the entire pytest deadline during fixture teardown.
    server = await asyncio.start_server(
        connected, "127.0.0.1", 0, ssl=context, ssl_shutdown_timeout=1
    )
    try:
        port = server.sockets[0].getsockname()[1]
        service.url = f"https://127.0.0.1:{port}/events/test/secret-key/"
        yield service
    finally:
        server.close()
        await asyncio.gather(*handlers)
