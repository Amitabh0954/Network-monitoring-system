import asyncio

from sqlalchemy import select

from app.config import settings
from app.db import async_session_maker
from app.models.device import Device

SEED_DEVICES = [
    {"name": "localhost", "ip_address": "127.0.0.1", "device_type": "host", "check_types": ["icmp"]},
    {
        "name": "Cloudflare DNS",
        "ip_address": "1.1.1.1",
        "device_type": "server",
        "check_types": ["icmp", "tcp"],
        "tcp_ports": [443],
    },
    {
        "name": "Google DNS",
        "ip_address": "8.8.8.8",
        "device_type": "server",
        "check_types": ["icmp", "tcp"],
        "tcp_ports": [443],
    },
    {
        "name": "SNMP Test Device",
        "ip_address": "snmpsim",
        "device_type": "router",
        "check_types": ["snmp"],
        "snmp_community": "public",
        "snmp_port": 161,
        "link_capacity_bps": 1_000_000_000.0,
    },
]


def _gateway_device() -> dict | None:
    if not settings.gateway_ip:
        return None
    return {"name": "Default Gateway", "ip_address": settings.gateway_ip, "device_type": "router", "check_types": ["icmp"]}


async def seed_devices() -> None:
    devices = list(SEED_DEVICES)
    gateway = _gateway_device()
    if gateway is not None:
        devices.append(gateway)
    else:
        print("GATEWAY_IP not set — skipping gateway device seed.")

    async with async_session_maker() as db:
        for data in devices:
            existing = await db.execute(select(Device).where(Device.ip_address == data["ip_address"]))
            if existing.scalar_one_or_none() is not None:
                print(f"Skipping {data['name']} ({data['ip_address']}) — already seeded.")
                continue
            db.add(Device(**data))
            print(f"Seeding {data['name']} ({data['ip_address']}).")
        await db.commit()


if __name__ == "__main__":
    asyncio.run(seed_devices())
