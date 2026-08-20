import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DeviceBase(BaseModel):
    name: str
    ip_address: str
    device_type: str = "host"
    check_types: list[str] = ["icmp"]
    tcp_ports: list[int] = []
    is_active: bool = True
    poll_interval_seconds: int = 10
    latency_threshold_ms: float = 150.0
    snmp_community: str = "public"
    snmp_port: int = 161
    link_capacity_bps: float | None = None
    parent_id: uuid.UUID | None = None


class DeviceCreate(DeviceBase):
    pass


class DeviceUpdate(BaseModel):
    name: str | None = None
    ip_address: str | None = None
    device_type: str | None = None
    check_types: list[str] | None = None
    tcp_ports: list[int] | None = None
    is_active: bool | None = None
    poll_interval_seconds: int | None = None
    latency_threshold_ms: float | None = None
    snmp_community: str | None = None
    snmp_port: int | None = None
    link_capacity_bps: float | None = None
    parent_id: uuid.UUID | None = None


class DeviceRead(DeviceBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime | None = None
