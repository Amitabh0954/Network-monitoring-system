import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Literal


@dataclass
class ProbeResult:
    device_id: uuid.UUID
    check_type: Literal["icmp", "tcp"]
    is_reachable: bool
    latency_ms: float | None
    packet_loss_pct: float | None
    tcp_port: int | None = None
    error_message: str | None = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
