import json
import uuid

from app.detection.flap_damping import FlapState
from app.redis_client import redis

FLAP_STATE_TTL_SECONDS = 3600


def _key(device_id: uuid.UUID, check_type: str) -> str:
    return f"flap:{device_id}:{check_type}"


async def get_flap_state(device_id: uuid.UUID, check_type: str) -> FlapState:
    raw = await redis.get(_key(device_id, check_type))
    if raw is None:
        return FlapState()
    data = json.loads(raw)
    return FlapState(**data)


async def save_flap_state(device_id: uuid.UUID, check_type: str, state: FlapState) -> None:
    payload = json.dumps(
        {
            "status": state.status,
            "consecutive_fail": state.consecutive_fail,
            "consecutive_success": state.consecutive_success,
        }
    )
    await redis.set(_key(device_id, check_type), payload, ex=FLAP_STATE_TTL_SECONDS)
