import uuid
from unittest.mock import AsyncMock, patch

import pytest

from app.probing.icmp import probe_icmp

DEVICE_ID = uuid.uuid4()


class FakeHost:
    def __init__(self, is_alive, avg_rtt=0.0, packet_loss=0.0):
        self.is_alive = is_alive
        self.avg_rtt = avg_rtt
        self.packet_loss = packet_loss


@pytest.mark.asyncio
async def test_probe_icmp_success():
    fake_host = FakeHost(is_alive=True, avg_rtt=12.5, packet_loss=0.0)
    with patch("app.probing.icmp.async_ping", new=AsyncMock(return_value=fake_host)):
        result = await probe_icmp(DEVICE_ID, "127.0.0.1")

    assert result.is_reachable is True
    assert result.latency_ms == 12.5
    assert result.packet_loss_pct == 0.0
    assert result.error_message is None


@pytest.mark.asyncio
async def test_probe_icmp_unreachable():
    fake_host = FakeHost(is_alive=False, avg_rtt=0.0, packet_loss=1.0)
    with patch("app.probing.icmp.async_ping", new=AsyncMock(return_value=fake_host)):
        result = await probe_icmp(DEVICE_ID, "10.255.255.1")

    assert result.is_reachable is False
    assert result.latency_ms is None
    assert result.packet_loss_pct == 100.0


@pytest.mark.asyncio
async def test_probe_icmp_partial_loss():
    fake_host = FakeHost(is_alive=True, avg_rtt=40.0, packet_loss=0.25)
    with patch("app.probing.icmp.async_ping", new=AsyncMock(return_value=fake_host)):
        result = await probe_icmp(DEVICE_ID, "127.0.0.1")

    assert result.is_reachable is True
    assert result.packet_loss_pct == 25.0


@pytest.mark.asyncio
async def test_probe_icmp_exception_becomes_unreachable():
    with patch("app.probing.icmp.async_ping", new=AsyncMock(side_effect=RuntimeError("boom"))):
        result = await probe_icmp(DEVICE_ID, "127.0.0.1")

    assert result.is_reachable is False
    assert result.error_message == "boom"
