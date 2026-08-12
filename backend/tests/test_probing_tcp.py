import asyncio
import uuid

import pytest

from app.probing.tcp import probe_tcp

DEVICE_ID = uuid.uuid4()


@pytest.mark.asyncio
async def test_probe_tcp_success():
    async def handle(reader, writer):
        writer.close()
        await writer.wait_closed()

    server = await asyncio.start_server(handle, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]

    try:
        result = await probe_tcp(DEVICE_ID, "127.0.0.1", port)
    finally:
        server.close()
        await server.wait_closed()

    assert result.is_reachable is True
    assert result.tcp_port == port
    assert result.latency_ms is not None
    assert result.latency_ms >= 0


@pytest.mark.asyncio
async def test_probe_tcp_connection_refused():
    server = await asyncio.start_server(lambda r, w: None, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    server.close()
    await server.wait_closed()

    result = await probe_tcp(DEVICE_ID, "127.0.0.1", port, timeout=1.0)

    assert result.is_reachable is False
    assert result.latency_ms is None
    assert result.error_message is not None
