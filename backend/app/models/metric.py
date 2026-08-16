import uuid
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, Float, ForeignKey, Index, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Metric(Base):
    __tablename__ = "metrics"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    device_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("devices.id"), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    check_type: Mapped[str] = mapped_column(String, nullable=False)
    is_reachable: Mapped[bool] = mapped_column(Boolean, nullable=False)
    latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    packet_loss_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    tcp_port: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_message: Mapped[str | None] = mapped_column(String, nullable=True)

    # SNMP fields (check_type == "snmp")
    if_oper_status: Mapped[str | None] = mapped_column(String, nullable=True)
    if_in_octets: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    if_out_octets: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    bandwidth_in_bps: Mapped[float | None] = mapped_column(Float, nullable=True)
    bandwidth_out_bps: Mapped[float | None] = mapped_column(Float, nullable=True)
    if_in_errors: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    if_out_errors: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    if_in_discards: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    cpu_pct: Mapped[float | None] = mapped_column(Float, nullable=True)

    __table_args__ = (Index("ix_metrics_device_ts", "device_id", "timestamp"),)
