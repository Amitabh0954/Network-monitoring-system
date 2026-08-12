import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.schemas.metric import MetricRead
from app.services import device_service, metric_service

router = APIRouter(prefix="/devices", tags=["metrics"])


@router.get("/{device_id}/metrics", response_model=list[MetricRead])
async def list_device_metrics(
    device_id: uuid.UUID,
    since: datetime | None = None,
    limit: int = 200,
    db: AsyncSession = Depends(get_db),
):
    device = await device_service.get_device(db, device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    return await metric_service.list_metrics(db, device_id, since=since, limit=limit)
