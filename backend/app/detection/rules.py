from dataclasses import dataclass

from app.detection.flap_damping import FlapState
from app.models.incident import IncidentType
from app.probing.models import ProbeResult


@dataclass(frozen=True)
class RuleOutcome:
    incident_type: str
    condition_met: bool
    details: dict


def rule_device_down(flap_state: FlapState) -> RuleOutcome:
    return RuleOutcome(
        incident_type=IncidentType.DEVICE_DOWN,
        condition_met=flap_state.status == "down",
        details={"consecutive_fail": flap_state.consecutive_fail},
    )


def rule_high_latency(latest: ProbeResult, threshold_ms: float) -> RuleOutcome:
    condition_met = latest.is_reachable and latest.latency_ms is not None and latest.latency_ms > threshold_ms
    return RuleOutcome(
        incident_type=IncidentType.HIGH_LATENCY,
        condition_met=condition_met,
        details={"latency_ms": latest.latency_ms, "threshold_ms": threshold_ms},
    )


def rule_packet_loss(latest: ProbeResult, threshold_pct: float = 10.0) -> RuleOutcome:
    condition_met = latest.packet_loss_pct is not None and latest.packet_loss_pct > threshold_pct
    return RuleOutcome(
        incident_type=IncidentType.PACKET_LOSS,
        condition_met=condition_met,
        details={"packet_loss_pct": latest.packet_loss_pct, "threshold_pct": threshold_pct},
    )
