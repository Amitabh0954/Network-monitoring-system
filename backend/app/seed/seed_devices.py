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
        "check_types": ["snmp", "icmp"],
        "snmp_community": "public",
        "snmp_port": 161,
        "link_capacity_bps": 1_000_000_000.0,
    },
]

# Demo topology for the correlation engine (PLAN.md Phase 6): two "leaf"
# devices seeded as children of the SNMP Test Device above. They point at
# extra hostnames aliased to the SAME snmpsim container (see
# docker-compose.yml), so stopping that one container fails all three
# devices at once — a real, inducible cascade to prove correlation against,
# without needing extra infrastructure.
LEAF_DEVICES = [
    {"name": "Leaf A (behind sim switch)", "ip_address": "sim-leaf-a", "device_type": "server", "check_types": ["icmp"]},
    {"name": "Leaf B (behind sim switch)", "ip_address": "sim-leaf-b", "device_type": "server", "check_types": ["icmp"]},
]


def _gateway_device() -> dict | None:
    if not settings.gateway_ip:
        return None
    return {"name": "Default Gateway", "ip_address": settings.gateway_ip, "device_type": "router", "check_types": ["icmp"]}


async def _upsert(db, data: dict) -> Device:
    existing = await db.execute(select(Device).where(Device.ip_address == data["ip_address"]))
    device = existing.scalar_one_or_none()
    if device is not None:
        print(f"Skipping {data['name']} ({data['ip_address']}) — already seeded.")
        return device
    device = Device(**data)
    db.add(device)
    await db.flush()
    print(f"Seeding {data['name']} ({data['ip_address']}).")
    return device


async def seed_devices() -> None:
    devices = list(SEED_DEVICES)
    gateway = _gateway_device()
    if gateway is not None:
        devices.append(gateway)
    else:
        print("GATEWAY_IP not set — skipping gateway device seed.")

    async with async_session_maker() as db:
        switch_device = None
        for data in devices:
            device = await _upsert(db, data)
            if data["ip_address"] == "snmpsim":
                switch_device = device

        if switch_device is not None:
            for leaf_data in LEAF_DEVICES:
                await _upsert(db, {**leaf_data, "parent_id": switch_device.id})

        await db.commit()


if __name__ == "__main__":
    asyncio.run(seed_devices())
