import uuid

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.db import async_session_maker
from app.models.device import Device
from app.scheduler.jobs import poll_device
from app.services import device_service

scheduler = AsyncIOScheduler()


def _job_id(device_id: uuid.UUID) -> str:
    return f"poll-{device_id}"


def schedule_device(device: Device) -> None:
    scheduler.add_job(
        poll_device,
        "interval",
        seconds=device.poll_interval_seconds,
        args=[device.id],
        id=_job_id(device.id),
        replace_existing=True,
    )


def unschedule_device(device_id: uuid.UUID) -> None:
    if scheduler.get_job(_job_id(device_id)) is not None:
        scheduler.remove_job(_job_id(device_id))


async def start() -> None:
    async with async_session_maker() as db:
        devices = await device_service.list_devices(db)
    for device in devices:
        if device.is_active:
            schedule_device(device)
    scheduler.start()


async def stop() -> None:
    scheduler.shutdown(wait=False)
