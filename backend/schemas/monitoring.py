from datetime import datetime

from pydantic import BaseModel, Field


class InterfaceInfo(BaseModel):
    name: str
    is_up: bool
    speed_mbps: int | None = None
    mtu: int | None = None
    ipv4: list[str] = []
    ipv6: list[str] = []


class InterfaceListResponse(BaseModel):
    interfaces: list[InterfaceInfo]
    scapy_available: bool
    capture_supported: bool


class StartCaptureRequest(BaseModel):
    interface: str = Field(min_length=1, max_length=120)


class CaptureSessionOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    interface: str
    mode: str
    status: str
    started_at: datetime
    stopped_at: datetime | None = None
    error_message: str | None = None
    started_by: str | None = None
    packet_count: int
    byte_count: int
    duration_seconds: float


class DatasetRunOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    dataset_name: str
    status: str
    row_count: int
    imported_packets: int
    skipped_rows: int
    error_message: str | None = None
    created_by: str | None = None
    created_at: datetime
    finished_at: datetime | None = None
    stats: dict | None = None


class PacketOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    capture_session_id: int | None = None
    source: str
    timestamp: datetime
    protocol: str
    src_ip: str
    dst_ip: str
    src_port: int
    dst_port: int
    length: int
    flags: str | None = None
    info: str | None = None


class PacketListResponse(BaseModel):
    packets: list[PacketOut]
    total: int


class TrafficOverview(BaseModel):
    window_hours: int
    total_packets: int
    total_bytes: int
    protocols: dict[str, int]
    top_dst_ports: dict[str, int]
    top_talkers: dict[str, int]
    live: bool = False
