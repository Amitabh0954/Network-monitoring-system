import uuid

from app.detection.flap_damping import FlapState
from app.detection.rules import (
    rule_congestion,
    rule_device_down,
    rule_high_latency,
    rule_interface_failure,
    rule_link_degradation,
    rule_packet_loss,
    rule_resource_exhaustion,
)
from app.models.incident import IncidentType
from app.probing.models import ProbeResult

DEVICE_ID = uuid.uuid4()


def make_result(**overrides) -> ProbeResult:
    defaults = dict(
        device_id=DEVICE_ID,
        check_type="icmp",
        is_reachable=True,
        latency_ms=10.0,
        packet_loss_pct=0.0,
    )
    defaults.update(overrides)
    return ProbeResult(**defaults)


def test_rule_device_down_fires_when_flap_state_down():
    outcome = rule_device_down(FlapState(status="down"))
    assert outcome.condition_met is True
    assert outcome.incident_type == IncidentType.DEVICE_DOWN


def test_rule_device_down_does_not_fire_when_up():
    outcome = rule_device_down(FlapState(status="up"))
    assert outcome.condition_met is False


def test_rule_high_latency_boundary_not_triggered_at_threshold():
    result = make_result(latency_ms=150.0)
    outcome = rule_high_latency(result, threshold_ms=150.0)
    assert outcome.condition_met is False


def test_rule_high_latency_triggered_above_threshold():
    result = make_result(latency_ms=150.1)
    outcome = rule_high_latency(result, threshold_ms=150.0)
    assert outcome.condition_met is True


def test_rule_high_latency_not_triggered_when_unreachable():
    result = make_result(is_reachable=False, latency_ms=None)
    outcome = rule_high_latency(result, threshold_ms=150.0)
    assert outcome.condition_met is False


def test_rule_packet_loss_boundary_not_triggered_at_exactly_ten_pct():
    result = make_result(packet_loss_pct=10.0)
    outcome = rule_packet_loss(result)
    assert outcome.condition_met is False


def test_rule_packet_loss_triggered_above_ten_pct():
    result = make_result(packet_loss_pct=10.1)
    outcome = rule_packet_loss(result)
    assert outcome.condition_met is True


def test_rule_interface_failure_fires_when_down():
    outcome = rule_interface_failure("down")
    assert outcome.condition_met is True
    assert outcome.incident_type == IncidentType.INTERFACE_FAILURE


def test_rule_interface_failure_does_not_fire_when_up():
    assert rule_interface_failure("up").condition_met is False


def test_rule_interface_failure_does_not_fire_when_unknown_status():
    # no reading yet (e.g. OID unsupported) shouldn't be treated as a failure
    assert rule_interface_failure(None).condition_met is False


def test_rule_congestion_fires_above_threshold():
    outcome = rule_congestion(bandwidth_in_bps=950_000_000, bandwidth_out_bps=100, link_capacity_bps=1_000_000_000)
    assert outcome.condition_met is True
    assert outcome.incident_type == IncidentType.CONGESTION


def test_rule_congestion_boundary_not_triggered_at_exactly_90pct():
    outcome = rule_congestion(bandwidth_in_bps=900_000_000, bandwidth_out_bps=0, link_capacity_bps=1_000_000_000)
    assert outcome.condition_met is False


def test_rule_congestion_no_rate_yet_does_not_fire():
    outcome = rule_congestion(bandwidth_in_bps=None, bandwidth_out_bps=None, link_capacity_bps=1_000_000_000)
    assert outcome.condition_met is False


def test_rule_congestion_out_direction_also_checked():
    outcome = rule_congestion(bandwidth_in_bps=0, bandwidth_out_bps=950_000_000, link_capacity_bps=1_000_000_000)
    assert outcome.condition_met is True


def test_rule_link_degradation_fires_above_threshold():
    outcome = rule_link_degradation(delta_in_errors=10, delta_out_errors=0, delta_in_discards=0)
    assert outcome.condition_met is True
    assert outcome.incident_type == IncidentType.LINK_DEGRADATION


def test_rule_link_degradation_boundary_not_triggered_at_exactly_threshold():
    outcome = rule_link_degradation(delta_in_errors=5, delta_out_errors=5, delta_in_discards=5)
    assert outcome.condition_met is False


def test_rule_link_degradation_no_deltas_yet_does_not_fire():
    outcome = rule_link_degradation(None, None, None)
    assert outcome.condition_met is False


def test_rule_resource_exhaustion_fires_above_threshold():
    outcome = rule_resource_exhaustion(cpu_pct=95.0)
    assert outcome.condition_met is True
    assert outcome.incident_type == IncidentType.RESOURCE_EXHAUSTION


def test_rule_resource_exhaustion_boundary_not_triggered_at_exactly_90pct():
    assert rule_resource_exhaustion(cpu_pct=90.0).condition_met is False


def test_rule_resource_exhaustion_no_reading_does_not_fire():
    assert rule_resource_exhaustion(cpu_pct=None).condition_met is False
