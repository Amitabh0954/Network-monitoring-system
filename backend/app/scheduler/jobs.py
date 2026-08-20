import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.correlation.topology import build_topology_graph, find_root_cause
from app.db import async_session_maker
from app.detection.counters import compute_rate_bps
from app.detection.flap_damping import FlapState, evaluate
from app.detection.rules import (
    rule_congestion,
    rule_device_down,
    rule_high_latency,
    rule_interface_failure,
    rule_link_degradation,
    rule_packet_loss,
    rule_resource_exhaustion,
)
from app.models.device import Device
from app.models.incident import IncidentType
from app.probing import run_all_checks
from app.probing.models import ProbeResult
from app.probing.snmp import probe_snmp
from app.schemas.incident import IncidentRead
from app.schemas.metric import MetricRead
from app.services import correlation_state_service, device_service, flap_state_service, incident_service, metric_service
from app.services.broadcast import manager


async def poll_device(device_id: uuid.UUID) -> None:
    async with async_session_maker() as db:
        device = await device_service.get_device(db, device_id)
        if device is None or not device.is_active:
            return

        results = await run_all_checks(device)
        for result in results:
            metric = (await metric_service.record_probe_results(db, [result]))[0]
            await _broadcast_metric(metric)
            await _evaluate_detection(db, device, result)

        if "snmp" in device.check_types:
            await _poll_snmp(db, device)


def _delta(prev: int | None, curr: int | None) -> int | None:
    if prev is None or curr is None:
        return None
    delta = curr - prev
    return delta if delta >= 0 else None  # counter reset — skip this sample rather than report a bogus spike


async def _poll_snmp(db: AsyncSession, device: Device) -> None:
    result = await probe_snmp(device.id, device.ip_address, device.snmp_community, device.snmp_port)
    prev_metric = await metric_service.get_latest_snmp_metric(db, device.id)

    bandwidth_in_bps = bandwidth_out_bps = None
    delta_in_errors = delta_out_errors = delta_in_discards = None
    if prev_metric is not None:
        bandwidth_in_bps = compute_rate_bps(prev_metric.if_in_octets, prev_metric.timestamp, result.if_in_octets, result.timestamp)
        bandwidth_out_bps = compute_rate_bps(prev_metric.if_out_octets, prev_metric.timestamp, result.if_out_octets, result.timestamp)
        delta_in_errors = _delta(prev_metric.if_in_errors, result.if_in_errors)
        delta_out_errors = _delta(prev_metric.if_out_errors, result.if_out_errors)
        delta_in_discards = _delta(prev_metric.if_in_discards, result.if_in_discards)

    metric = await metric_service.record_snmp_metric(db, device.id, result, bandwidth_in_bps, bandwidth_out_bps)
    await _broadcast_metric(metric)

    if not result.is_reachable:
        return

    outcomes = [
        rule_interface_failure(result.if_oper_status),
        rule_link_degradation(delta_in_errors, delta_out_errors, delta_in_discards),
        rule_resource_exhaustion(result.cpu_pct),
    ]
    if device.link_capacity_bps:
        outcomes.append(rule_congestion(bandwidth_in_bps, bandwidth_out_bps, device.link_capacity_bps))

    for outcome in outcomes:
        await _broadcast_incident_if_changed(db, device.id, outcome)


async def _broadcast_metric(metric) -> None:
    await manager.broadcast({"type": "metric", "payload": MetricRead.model_validate(metric).model_dump(mode="json")})


async def _broadcast_incident_if_changed(db: AsyncSession, device_id: uuid.UUID, outcome) -> None:
    changed = await incident_service.apply_rule_outcome(db, device_id, outcome)
    if changed is not None:
        await manager.broadcast({"type": "incident", "payload": IncidentRead.model_validate(changed).model_dump(mode="json")})


async def _evaluate_detection(db: AsyncSession, device: Device, result: ProbeResult) -> None:
    flap_state = await flap_state_service.get_flap_state(device.id, result.check_type)
    flap_state = evaluate(flap_state, result.is_reachable)
    await flap_state_service.save_flap_state(device.id, result.check_type, flap_state)

    outcomes = [rule_high_latency(result, device.latency_threshold_ms), rule_packet_loss(result)]
    for outcome in outcomes:
        await _broadcast_incident_if_changed(db, device.id, outcome)

    if result.check_type == "icmp":
        await _evaluate_device_down_with_correlation(db, device, flap_state)


async def _evaluate_device_down_with_correlation(db: AsyncSession, device: Device, flap_state: FlapState) -> None:
    outcome = rule_device_down(flap_state)

    if not outcome.condition_met:
        await correlation_state_service.clear_down(device.id)
        changed = await incident_service.apply_device_down_outcome(db, device.id, outcome, root_cause_incident_id=None)
        if changed is not None:
            await manager.broadcast({"type": "incident", "payload": IncidentRead.model_validate(changed).model_dump(mode="json")})
        return

    await correlation_state_service.mark_down_since(device.id)
    if not await correlation_state_service.grace_period_elapsed(device.id):
        return  # hold — give any sibling failures a chance to surface before deciding root cause

    all_devices = await device_service.list_devices(db)
    graph = build_topology_graph([(d.id, d.parent_id) for d in all_devices])
    failing_ids = await correlation_state_service.get_failing_device_ids()

    root_id = find_root_cause(graph, device.id, failing_ids)
    root_cause_incident_id = None
    if root_id is not None:
        root_incident = await incident_service.get_open_incident(db, root_id, IncidentType.DEVICE_DOWN)
        if root_incident is None:
            return  # ancestor hasn't opened its own incident yet — retry next poll rather than guess
        root_cause_incident_id = root_incident.id

    changed = await incident_service.apply_device_down_outcome(db, device.id, outcome, root_cause_incident_id)
    if changed is not None:
        await manager.broadcast({"type": "incident", "payload": IncidentRead.model_validate(changed).model_dump(mode="json")})
