import asyncio
import time
import uuid

from app.probing.models import ProbeResult


async def probe_tcp(device_id: uuid.UUID, ip: str, port: int, timeout: float = 2.0) -> ProbeResult:
    start = time.monotonic()
    try:
        reader, writer = await asyncio.wait_for(asyncio.open_connection(ip, port), timeout=timeout)
        latency_ms = (time.monotonic() - start) * 1000
        writer.close()
        await writer.wait_closed()
        return ProbeResult(
            device_id=device_id,
            check_type="tcp",
            is_reachable=True,
            latency_ms=latency_ms,
            packet_loss_pct=0.0,
            tcp_port=port,
        )
    except Exception as exc:
        return ProbeResult(
            device_id=device_id,
            check_type="tcp",
            is_reachable=False,
            latency_ms=None,
            packet_loss_pct=100.0,
            tcp_port=port,
            error_message=str(exc),
        )
