import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.db import async_session_maker
from app.detection.flap_damping import evaluate
from app.detection.rules import rule_device_down, rule_high_latency, rule_packet_loss
from app.models.device import Device
from app.probing import run_all_checks
from app.probing.models import ProbeResult
from app.schemas.incident import IncidentRead
from app.schemas.metric import MetricRead
from app.services import device_service, flap_state_service, incident_service, metric_service
from app.services.broadcast import manager


async def poll_device(device_id: uuid.UUID) -> None:
    async with async_session_maker() as db:
        device = await device_service.get_device(db, device_id)
        if device is None or not device.is_active:
            return

        results = await run_all_checks(device)
        if not results:
            return

        metrics = await metric_service.record_probe_results(db, results)
        for metric in metrics:
            await manager.broadcast({"type": "metric", "payload": MetricRead.model_validate(metric).model_dump(mode="json")})

        for result in results:
            await _evaluate_detection(db, device, result)


async def _evaluate_detection(db: AsyncSession, device: Device, result: ProbeResult) -> None:
    flap_state = await flap_state_service.get_flap_state(device.id, result.check_type)
    flap_state = evaluate(flap_state, result.is_reachable)
    await flap_state_service.save_flap_state(device.id, result.check_type, flap_state)

    outcomes = [rule_high_latency(result, device.latency_threshold_ms), rule_packet_loss(result)]
    if result.check_type == "icmp":
        outcomes.append(rule_device_down(flap_state))

    for outcome in outcomes:
        changed = await incident_service.apply_rule_outcome(db, device.id, outcome)
        if changed is not None:
            await manager.broadcast(
                {"type": "incident", "payload": IncidentRead.model_validate(changed).model_dump(mode="json")}
            )
