from enum import StrEnum

from app.models.incident import IncidentStatus


class IncidentAction(StrEnum):
    CREATE_NEW = "CREATE_NEW"
    RESOLVE = "RESOLVE"
    ACKNOWLEDGE = "ACKNOWLEDGE"
    NO_OP = "NO_OP"


def open_incident(existing_status: str | None) -> IncidentAction:
    """Decide whether a new incident should be opened, given the status of
    any currently-open incident of this type for this device (None if there
    isn't one)."""
    if existing_status is None or existing_status == IncidentStatus.RESOLVED:
        return IncidentAction.CREATE_NEW
    return IncidentAction.NO_OP


def resolve_incident(existing_status: str | None) -> IncidentAction:
    if existing_status in (IncidentStatus.OPEN, IncidentStatus.ACKNOWLEDGED):
        return IncidentAction.RESOLVE
    return IncidentAction.NO_OP


def acknowledge_incident(existing_status: str | None) -> IncidentAction:
    if existing_status == IncidentStatus.OPEN:
        return IncidentAction.ACKNOWLEDGE
    return IncidentAction.NO_OP
