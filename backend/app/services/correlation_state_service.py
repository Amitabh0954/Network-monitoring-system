import uuid
from datetime import datetime, timezone

from app.redis_client import redis

GRACE_WINDOW_SECONDS = 30
DOWN_SINCE_TTL_SECONDS = 3600
FAILING_SET_KEY = "failing_devices"


def _down_since_key(device_id: uuid.UUID) -> str:
    return f"down_since:{device_id}"


async def mark_down_since(device_id: uuid.UUID) -> None:
    """Record the first time this device was observed down. NX so a
    already-down device doesn't get its clock reset on every poll."""
    await redis.set(_down_since_key(device_id), datetime.now(timezone.utc).isoformat(), ex=DOWN_SINCE_TTL_SECONDS, nx=True)
    await redis.sadd(FAILING_SET_KEY, str(device_id))


async def clear_down(device_id: uuid.UUID) -> None:
    await redis.delete(_down_since_key(device_id))
    await redis.srem(FAILING_SET_KEY, str(device_id))


async def grace_period_elapsed(device_id: uuid.UUID) -> bool:
    raw = await redis.get(_down_since_key(device_id))
    if raw is None:
        return False
    down_since = datetime.fromisoformat(raw)
    elapsed = (datetime.now(timezone.utc) - down_since).total_seconds()
    return elapsed >= GRACE_WINDOW_SECONDS


async def get_failing_device_ids() -> set[uuid.UUID]:
    members = await redis.smembers(FAILING_SET_KEY)
    return {uuid.UUID(m) for m in members}
