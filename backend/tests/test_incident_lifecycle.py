from app.detection.incident_lifecycle import (
    IncidentAction,
    acknowledge_incident,
    open_incident,
    resolve_incident,
)
from app.models.incident import IncidentStatus


def test_open_incident_creates_new_when_none_exists():
    assert open_incident(None) == IncidentAction.CREATE_NEW


def test_open_incident_creates_new_when_previous_resolved():
    assert open_incident(IncidentStatus.RESOLVED) == IncidentAction.CREATE_NEW


def test_open_incident_no_op_when_already_open():
    assert open_incident(IncidentStatus.OPEN) == IncidentAction.NO_OP


def test_open_incident_no_op_when_acknowledged():
    assert open_incident(IncidentStatus.ACKNOWLEDGED) == IncidentAction.NO_OP


def test_resolve_incident_resolves_open():
    assert resolve_incident(IncidentStatus.OPEN) == IncidentAction.RESOLVE


def test_resolve_incident_resolves_acknowledged():
    assert resolve_incident(IncidentStatus.ACKNOWLEDGED) == IncidentAction.RESOLVE


def test_resolve_incident_no_op_when_none_open():
    assert resolve_incident(None) == IncidentAction.NO_OP


def test_resolve_incident_no_op_when_already_resolved():
    assert resolve_incident(IncidentStatus.RESOLVED) == IncidentAction.NO_OP


def test_acknowledge_incident_valid_from_open():
    assert acknowledge_incident(IncidentStatus.OPEN) == IncidentAction.ACKNOWLEDGE


def test_acknowledge_incident_no_op_from_acknowledged():
    assert acknowledge_incident(IncidentStatus.ACKNOWLEDGED) == IncidentAction.NO_OP


def test_acknowledge_incident_no_op_when_none_open():
    assert acknowledge_incident(None) == IncidentAction.NO_OP
