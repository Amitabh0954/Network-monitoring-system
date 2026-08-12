import uuid

from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.probing import run_all_checks
from app.schemas.device import DeviceCreate, DeviceRead, DeviceUpdate
from app.services import device_service, metric_service

router = APIRouter(prefix="/devices", tags=["devices"])


@router.get("", response_model=list[DeviceRead])
async def list_devices(db: AsyncSession = Depends(get_db)):
    return await device_service.list_devices(db)


@router.post("", response_model=DeviceRead, status_code=201)
async def create_device(data: DeviceCreate, db: AsyncSession = Depends(get_db)):
    return await device_service.create_device(db, data)


@router.get("/{device_id}", response_model=DeviceRead)
async def get_device(device_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    device = await device_service.get_device(db, device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    return device


@router.patch("/{device_id}", response_model=DeviceRead)
async def update_device(device_id: uuid.UUID, data: DeviceUpdate, db: AsyncSession = Depends(get_db)):
    device = await device_service.get_device(db, device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    return await device_service.update_device(db, device, data)


@router.delete("/{device_id}", status_code=204)
async def delete_device(device_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    device = await device_service.get_device(db, device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    await device_service.delete_device(db, device)


@router.post("/{device_id}/probe-now")
async def probe_now(device_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    device = await device_service.get_device(db, device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    results = await run_all_checks(device)
    await metric_service.record_probe_results(db, results)
    return [asdict(r) for r in results]
