import uuid

from app.detection.flap_damping import FlapState
from app.detection.rules import rule_device_down, rule_high_latency, rule_packet_loss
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
