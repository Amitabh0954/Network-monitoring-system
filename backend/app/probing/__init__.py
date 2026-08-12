import asyncio
import uuid

from app.models.device import Device
from app.probing.icmp import probe_icmp
from app.probing.models import ProbeResult
from app.probing.tcp import probe_tcp

__all__ = ["ProbeResult", "probe_icmp", "probe_tcp", "run_all_checks"]


async def run_all_checks(device: Device) -> list[ProbeResult]:
    checks = []
    if "icmp" in device.check_types:
        checks.append(probe_icmp(device.id, device.ip_address))
    if "tcp" in device.check_types:
        for port in device.tcp_ports:
            checks.append(probe_tcp(device.id, device.ip_address, port))
    if not checks:
        return []
    return list(await asyncio.gather(*checks))
