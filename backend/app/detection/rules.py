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


def rule_interface_failure(if_oper_status: str | None) -> RuleOutcome:
    condition_met = if_oper_status is not None and if_oper_status != "up"
    return RuleOutcome(
        incident_type=IncidentType.INTERFACE_FAILURE,
        condition_met=condition_met,
        details={"if_oper_status": if_oper_status},
    )


def rule_congestion(
    bandwidth_in_bps: float | None, bandwidth_out_bps: float | None, link_capacity_bps: float, threshold_pct: float = 90.0
) -> RuleOutcome:
    in_pct = (bandwidth_in_bps / link_capacity_bps * 100) if bandwidth_in_bps is not None else None
    out_pct = (bandwidth_out_bps / link_capacity_bps * 100) if bandwidth_out_bps is not None else None
    condition_met = (in_pct is not None and in_pct > threshold_pct) or (out_pct is not None and out_pct > threshold_pct)
    return RuleOutcome(
        incident_type=IncidentType.CONGESTION,
        condition_met=condition_met,
        details={"in_pct": in_pct, "out_pct": out_pct, "threshold_pct": threshold_pct},
    )


def rule_link_degradation(
    delta_in_errors: int | None, delta_out_errors: int | None, delta_in_discards: int | None, threshold: int = 5
) -> RuleOutcome:
    deltas = [d for d in (delta_in_errors, delta_out_errors, delta_in_discards) if d is not None]
    condition_met = any(d > threshold for d in deltas)
    return RuleOutcome(
        incident_type=IncidentType.LINK_DEGRADATION,
        condition_met=condition_met,
        details={
            "delta_in_errors": delta_in_errors,
            "delta_out_errors": delta_out_errors,
            "delta_in_discards": delta_in_discards,
            "threshold": threshold,
        },
    )


def rule_resource_exhaustion(cpu_pct: float | None, threshold_pct: float = 90.0) -> RuleOutcome:
    condition_met = cpu_pct is not None and cpu_pct > threshold_pct
    return RuleOutcome(
        incident_type=IncidentType.RESOURCE_EXHAUSTION,
        condition_met=condition_met,
        details={"cpu_pct": cpu_pct, "threshold_pct": threshold_pct},
    )
