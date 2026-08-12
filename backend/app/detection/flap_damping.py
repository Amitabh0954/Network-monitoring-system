from dataclasses import dataclass
from typing import Literal

FAIL_THRESHOLD = 3
RECOVER_THRESHOLD = 5


@dataclass(frozen=True)
class FlapState:
    status: Literal["up", "down"] = "up"
    consecutive_fail: int = 0
    consecutive_success: int = 0


def evaluate(state: FlapState, probe_success: bool) -> FlapState:
    """Pure state transition. Fail fast (3 consecutive failures -> down),
    recover slow (5 consecutive successes -> up)."""
    if probe_success:
        if state.status == "up":
            return FlapState("up", 0, 0)
        success = state.consecutive_success + 1
        if success >= RECOVER_THRESHOLD:
            return FlapState("up", 0, 0)
        return FlapState("down", 0, success)
    else:
        if state.status == "down":
            return FlapState("down", 0, 0)
        fail = state.consecutive_fail + 1
        if fail >= FAIL_THRESHOLD:
            return FlapState("down", 0, 0)
        return FlapState("up", fail, 0)
