import uuid

from icmplib import async_ping

from app.probing.models import ProbeResult


async def probe_icmp(device_id: uuid.UUID, ip: str, count: int = 4, timeout: float = 1.0, interval: float = 0.2) -> ProbeResult:
    try:
        host = await async_ping(ip, count=count, interval=interval, timeout=timeout, privileged=False)
        return ProbeResult(
            device_id=device_id,
            check_type="icmp",
            is_reachable=host.is_alive,
            latency_ms=host.avg_rtt if host.is_alive else None,
            packet_loss_pct=host.packet_loss * 100,
        )
    except Exception as exc:
        return ProbeResult(
            device_id=device_id,
            check_type="icmp",
            is_reachable=False,
            latency_ms=None,
            packet_loss_pct=100.0,
            error_message=str(exc),
        )
