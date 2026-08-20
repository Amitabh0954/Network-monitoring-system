import uuid
from datetime import datetime

from sqlalchemy import ARRAY, Boolean, DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String, nullable=False)
    ip_address: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    parent_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("devices.id"), nullable=True)
    device_type: Mapped[str] = mapped_column(String, nullable=False, default="host")
    check_types: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False, default=list)
    tcp_ports: Mapped[list[int]] = mapped_column(ARRAY(Integer), nullable=False, default=list)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    poll_interval_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    latency_threshold_ms: Mapped[float] = mapped_column(Float, nullable=False, default=150.0)
    snmp_community: Mapped[str] = mapped_column(String, nullable=False, default="public")
    snmp_port: Mapped[int] = mapped_column(Integer, nullable=False, default=161)
    link_capacity_bps: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), onupdate=func.now())
