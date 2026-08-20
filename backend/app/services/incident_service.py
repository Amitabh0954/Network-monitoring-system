import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.detection.incident_lifecycle import (
    IncidentAction,
    acknowledge_incident,
    open_incident,
    resolve_incident,
)
from app.detection.rules import RuleOutcome
from app.models.incident import Incident, IncidentStatus


async def get_open_incident(db: AsyncSession, device_id: uuid.UUID, incident_type: str) -> Incident | None:
    result = await db.execute(
        select(Incident)
        .where(
            Incident.device_id == device_id,
            Incident.incident_type == incident_type,
            Incident.status.in_([IncidentStatus.OPEN, IncidentStatus.ACKNOWLEDGED]),
        )
        .order_by(Incident.opened_at.desc())
    )
    return result.scalars().first()


async def apply_rule_outcome(db: AsyncSession, device_id: uuid.UUID, outcome: RuleOutcome) -> Incident | None:
    """Opens or auto-resolves an incident based on a rule evaluation.
    Returns the incident if one was created or resolved, else None."""
    existing = await get_open_incident(db, device_id, outcome.incident_type)

    if outcome.condition_met:
        action = open_incident(existing.status if existing else None)
        if action == IncidentAction.CREATE_NEW:
            incident = Incident(
                device_id=device_id,
                incident_type=outcome.incident_type,
                status=IncidentStatus.OPEN,
                details=outcome.details,
            )
            db.add(incident)
            await db.commit()
            await db.refresh(incident)
            return incident
        return None

    action = resolve_incident(existing.status if existing else None)
    if action == IncidentAction.RESOLVE and existing is not None:
        existing.status = IncidentStatus.RESOLVED
        existing.resolved_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(existing)
        return existing
    return None


async def apply_device_down_outcome(
    db: AsyncSession, device_id: uuid.UUID, outcome: RuleOutcome, root_cause_incident_id: uuid.UUID | None
) -> Incident | None:
    """Like apply_rule_outcome, but for DEVICE_DOWN: when opening a new
    incident it can be linked to an ancestor device's incident as the root
    cause, so downstream failures are tracked but not raised as separate
    top-level alerts (correlation/suppression)."""
    existing = await get_open_incident(db, device_id, outcome.incident_type)

    if outcome.condition_met:
        action = open_incident(existing.status if existing else None)
        if action == IncidentAction.CREATE_NEW:
            incident = Incident(
                device_id=device_id,
                incident_type=outcome.incident_type,
                status=IncidentStatus.OPEN,
                details=outcome.details,
                root_cause_incident_id=root_cause_incident_id,
            )
            db.add(incident)
            await db.commit()
            await db.refresh(incident)
            return incident
        if existing is not None and existing.root_cause_incident_id != root_cause_incident_id:
            # root-cause determination can change after the grace window
            # resolves (e.g. the ancestor's own incident just opened) — keep
            # the child incident's linkage in sync
            existing.root_cause_incident_id = root_cause_incident_id
            await db.commit()
            await db.refresh(existing)
            return existing
        return None

    action = resolve_incident(existing.status if existing else None)
    if action == IncidentAction.RESOLVE and existing is not None:
        existing.status = IncidentStatus.RESOLVED
        existing.resolved_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(existing)
        return existing
    return None


async def get_correlation_stats(db: AsyncSession) -> dict:
    """Alert count before vs. after correlation: 'raw' is every active
    incident, 'root_cause' is the subset that would actually be surfaced as
    a top-level alert (the rest are suppressed children)."""
    result = await db.execute(select(Incident).where(Incident.status.in_([IncidentStatus.OPEN, IncidentStatus.ACKNOWLEDGED])))
    active = list(result.scalars().all())
    root_cause_count = sum(1 for i in active if i.root_cause_incident_id is None)
    return {
        "raw_alert_count": len(active),
        "root_cause_alert_count": root_cause_count,
        "suppressed_count": len(active) - root_cause_count,
    }


async def list_incidents(db: AsyncSession, status: str | None = None) -> list[Incident]:
    query = select(Incident).order_by(Incident.opened_at.desc())
    if status is not None:
        query = query.where(Incident.status == status)
    result = await db.execute(query)
    return list(result.scalars().all())


async def list_device_incidents(db: AsyncSession, device_id: uuid.UUID) -> list[Incident]:
    result = await db.execute(
        select(Incident).where(Incident.device_id == device_id).order_by(Incident.opened_at.desc())
    )
    return list(result.scalars().all())


async def get_incident(db: AsyncSession, incident_id: uuid.UUID) -> Incident | None:
    return await db.get(Incident, incident_id)


async def acknowledge(db: AsyncSession, incident: Incident) -> Incident:
    action = acknowledge_incident(incident.status)
    if action == IncidentAction.ACKNOWLEDGE:
        incident.status = IncidentStatus.ACKNOWLEDGED
        incident.acknowledged_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(incident)
    return incident


async def resolve(db: AsyncSession, incident: Incident) -> Incident:
    action = resolve_incident(incident.status)
    if action == IncidentAction.RESOLVE:
        incident.status = IncidentStatus.RESOLVED
        incident.resolved_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(incident)
    return incident
