import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class MetricRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    device_id: uuid.UUID
    timestamp: datetime
    check_type: str
    is_reachable: bool
    latency_ms: float | None
    packet_loss_pct: float | None
    tcp_port: int | None
    error_message: str | None
