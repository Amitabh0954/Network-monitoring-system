import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.device import Device
from app.schemas.device import DeviceCreate, DeviceUpdate


async def list_devices(db: AsyncSession) -> list[Device]:
    result = await db.execute(select(Device).order_by(Device.name))
    return list(result.scalars().all())


async def get_device(db: AsyncSession, device_id: uuid.UUID) -> Device | None:
    return await db.get(Device, device_id)


async def create_device(db: AsyncSession, data: DeviceCreate) -> Device:
    from app.scheduler import runner

    device = Device(**data.model_dump())
    db.add(device)
    await db.commit()
    await db.refresh(device)
    if device.is_active:
        runner.schedule_device(device)
    return device


async def update_device(db: AsyncSession, device: Device, data: DeviceUpdate) -> Device:
    from app.scheduler import runner

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(device, field, value)
    await db.commit()
    await db.refresh(device)
    if device.is_active:
        runner.schedule_device(device)
    else:
        runner.unschedule_device(device.id)
    return device


async def delete_device(db: AsyncSession, device: Device) -> None:
    from app.scheduler import runner

    device_id = device.id
    await db.delete(device)
    await db.commit()
    runner.unschedule_device(device_id)
