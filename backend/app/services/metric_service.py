import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.metric import Metric
from app.probing.models import ProbeResult
from app.probing.snmp import SnmpProbeResult


async def record_probe_results(db: AsyncSession, results: list[ProbeResult]) -> list[Metric]:
    metrics = [
        Metric(
            device_id=r.device_id,
            timestamp=r.timestamp,
            check_type=r.check_type,
            is_reachable=r.is_reachable,
            latency_ms=r.latency_ms,
            packet_loss_pct=r.packet_loss_pct,
            tcp_port=r.tcp_port,
            error_message=r.error_message,
        )
        for r in results
    ]
    db.add_all(metrics)
    await db.commit()
    for m in metrics:
        await db.refresh(m)
    return metrics


async def get_latest_snmp_metric(db: AsyncSession, device_id: uuid.UUID) -> Metric | None:
    result = await db.execute(
        select(Metric)
        .where(Metric.device_id == device_id, Metric.check_type == "snmp")
        .order_by(Metric.timestamp.desc())
        .limit(1)
    )
    return result.scalars().first()


async def record_snmp_metric(
    db: AsyncSession,
    device_id: uuid.UUID,
    result: SnmpProbeResult,
    bandwidth_in_bps: float | None,
    bandwidth_out_bps: float | None,
) -> Metric:
    metric = Metric(
        device_id=device_id,
        timestamp=result.timestamp,
        check_type="snmp",
        is_reachable=result.is_reachable,
        error_message=result.error_message,
        if_oper_status=result.if_oper_status,
        if_in_octets=result.if_in_octets,
        if_out_octets=result.if_out_octets,
        if_in_errors=result.if_in_errors,
        if_out_errors=result.if_out_errors,
        if_in_discards=result.if_in_discards,
        bandwidth_in_bps=bandwidth_in_bps,
        bandwidth_out_bps=bandwidth_out_bps,
        cpu_pct=result.cpu_pct,
    )
    db.add(metric)
    await db.commit()
    await db.refresh(metric)
    return metric


async def list_metrics(
    db: AsyncSession, device_id: uuid.UUID, since: datetime | None = None, limit: int = 200
) -> list[Metric]:
    query = select(Metric).where(Metric.device_id == device_id)
    if since is not None:
        query = query.where(Metric.timestamp >= since)
    query = query.order_by(Metric.timestamp.desc()).limit(limit)
    result = await db.execute(query)
    return list(reversed(result.scalars().all()))
