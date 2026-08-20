import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.schemas.incident import IncidentRead
from app.services import device_service, incident_service
from app.services.broadcast import manager

router = APIRouter(tags=["incidents"])


@router.get("/incidents", response_model=list[IncidentRead])
async def list_incidents(status: str | None = None, db: AsyncSession = Depends(get_db)):
    return await incident_service.list_incidents(db, status=status)


@router.get("/incidents/correlation-stats")
async def correlation_stats(db: AsyncSession = Depends(get_db)):
    """Alert count before vs. after correlation — see PLAN.md Phase 6."""
    return await incident_service.get_correlation_stats(db)


@router.get("/devices/{device_id}/incidents", response_model=list[IncidentRead])
async def list_device_incidents(device_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    device = await device_service.get_device(db, device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    return await incident_service.list_device_incidents(db, device_id)


@router.post("/incidents/{incident_id}/acknowledge", response_model=IncidentRead)
async def acknowledge_incident(incident_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    incident = await incident_service.get_incident(db, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    incident = await incident_service.acknowledge(db, incident)
    await manager.broadcast({"type": "incident", "payload": IncidentRead.model_validate(incident).model_dump(mode="json")})
    return incident


@router.post("/incidents/{incident_id}/resolve", response_model=IncidentRead)
async def resolve_incident(incident_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    incident = await incident_service.get_incident(db, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    incident = await incident_service.resolve(db, incident)
    await manager.broadcast({"type": "incident", "payload": IncidentRead.model_validate(incident).model_dump(mode="json")})
    return incident
