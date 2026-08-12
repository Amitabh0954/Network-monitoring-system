import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.metric import Metric
from app.probing.models import ProbeResult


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


async def list_metrics(
    db: AsyncSession, device_id: uuid.UUID, since: datetime | None = None, limit: int = 200
) -> list[Metric]:
    query = select(Metric).where(Metric.device_id == device_id)
    if since is not None:
        query = query.where(Metric.timestamp >= since)
    query = query.order_by(Metric.timestamp.desc()).limit(limit)
    result = await db.execute(query)
    return list(reversed(result.scalars().all()))
