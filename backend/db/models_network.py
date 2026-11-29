"""Network monitoring models: live capture state, packet records, traffic statistics."""

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from db.base import Base
from db.models import utcnow


class CaptureSession(Base):
    """A live packet capture session on a selected interface."""

    __tablename__ = "capture_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    interface: Mapped[str] = mapped_column(String(120), nullable=False)
    mode: Mapped[str] = mapped_column(String(20), nullable=False, default="live")  # live | dataset
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="running")  # running | stopped | error
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    stopped_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_by: Mapped[str | None] = mapped_column(String(120), nullable=True)

    # live counters (updated by capture thread)
    packet_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    byte_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duration_seconds: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)


class PacketRecord(Base):
    """A single observed packet / flow record (live or dataset-derived)."""

    __tablename__ = "packet_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    capture_session_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    source: Mapped[str] = mapped_column(String(20), nullable=False, default="live")  # live | dataset

    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    protocol: Mapped[str] = mapped_column(String(20), nullable=False, default="OTHER")
    src_ip: Mapped[str] = mapped_column(String(64), nullable=False, default="-")
    dst_ip: Mapped[str] = mapped_column(String(64), nullable=False, default="-")
    src_port: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    dst_port: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    length: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    flags: Mapped[str | None] = mapped_column(String(32), nullable=True)
    info: Mapped[str | None] = mapped_column(Text, nullable=True)


class TrafficStat(Base):
    """Aggregated traffic counters bucketed by time window."""

    __tablename__ = "traffic_stats"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bucket_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    protocol: Mapped[str] = mapped_column(String(20), nullable=False, default="OTHER")
    direction: Mapped[str] = mapped_column(String(10), nullable=False, default="in")  # in | out
    packet_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    byte_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unique_dst_ports: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    meta: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class DatasetRun(Base):
    """A dataset ingestion/monitoring run (CSV previously collected traffic)."""

    __tablename__ = "dataset_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    dataset_name: Mapped[str] = mapped_column(String(200), nullable=False)
    file_path: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="completed")
    row_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    imported_packets: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    skipped_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    stats: Mapped[dict | None] = mapped_column(JSON, nullable=True)
