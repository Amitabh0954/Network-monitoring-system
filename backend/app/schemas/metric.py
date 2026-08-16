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
    if_oper_status: str | None = None
    if_in_octets: int | None = None
    if_out_octets: int | None = None
    bandwidth_in_bps: float | None = None
    bandwidth_out_bps: float | None = None
    if_in_errors: int | None = None
    if_out_errors: int | None = None
    if_in_discards: int | None = None
    cpu_pct: float | None = None
