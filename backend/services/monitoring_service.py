"""Monitoring orchestration: capture lifecycle, persistence, statistics, broadcast."""

from __future__ import annotations

import asyncio
import json
import threading
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db.base import SessionLocal
from db.models_network import CaptureSession, PacketRecord, TrafficStat
from services.packet_capture import PacketCapture, SCAPY_AVAILABLE, list_interfaces


class MonitoringError(Exception):
    pass


class CaptureManager:
    """Singleton owning at most one live capture at a time."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._capture: PacketCapture | None = None
        self._session_id: int | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._subscribers: set[asyncio.Queue] = set()
        self._recent_packets: deque[dict] = deque(maxlen=500)
        self._persist_buffer: list[dict] = []
        self._persist_lock = threading.Lock()

    # ---------------------------------------------------------------- wiring
    def bind_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=1000)
        self._subscribers.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        self._subscribers.discard(q)

    def _broadcast(self, message: dict) -> None:
        if not self._loop or not self._subscribers:
            return
        for q in list(self._subscribers):
            def _put(queue=q, msg=message):
                try:
                    queue.put_nowait(msg)
                except asyncio.QueueFull:
                    pass
            self._loop.call_soon_threadsafe(_put)

    # ------------------------------------------------------------- lifecycle
    @property
    def active_session_id(self) -> int | None:
        return self._session_id

    @property
    def capture(self) -> PacketCapture | None:
        return self._capture

    def is_running(self) -> bool:
        return self._capture is not None and self._capture.running

    def start_capture(
        self,
        db: Session,
        interface: str,
        started_by: str | None = None,
        persist: bool = True,
    ) -> CaptureSession:
        with self._lock:
            if self.is_running():
                raise MonitoringError("A capture is already running")
            if not SCAPY_AVAILABLE:
                raise MonitoringError(
                    "Scapy is not available in this environment. "
                    "Install scapy and Npcap (Windows) / libpcap (Linux) to capture."
                )

            available = {i["name"] for i in list_interfaces()}
            if interface not in available:
                raise MonitoringError(f"Interface '{interface}' not found")

            session = CaptureSession(
                interface=interface,
                mode="live",
                status="running",
                started_by=started_by,
            )
            db.add(session)
            db.commit()
            db.refresh(session)
            self._session_id = session.id

            def on_packet(record: dict) -> None:
                record["capture_session_id"] = session.id
                record["source"] = "live"
                with self._persist_lock:
                    self._persist_buffer.append(record)
                self._recent_packets.appendleft(record)
                self._broadcast({"type": "packet", "data": record})
                self._broadcast({"type": "stats", "data": self._capture.snapshot_stats() if self._capture else {}})

            def on_error(message: str) -> None:
                self._broadcast({"type": "capture_error", "data": {"message": message}})

            self._capture = PacketCapture(interface, on_packet, on_error=on_error)
            try:
                self._capture.start()
            except Exception as exc:
                session.status = "error"
                session.error_message = str(exc)
                db.commit()
                self._capture = None
                self._session_id = None
                raise MonitoringError(str(exc)) from exc

            # persistence pump
            t = threading.Thread(target=self._pump, args=(persist,), daemon=True)
            t.start()

            return session

    def _pump(self, persist: bool) -> None:
        import time as _time

        while True:
            _time.sleep(1.0)
            with self._persist_lock:
                batch, self._persist_buffer = self._persist_buffer, []
            if not batch:
                if not self.is_running():
                    # capture stopped: flush any late arrivals once, then exit
                    with self._persist_lock:
                        leftover, self._persist_buffer = self._persist_buffer, []
                    if leftover and persist:
                        self._persist_packets(leftover)
                    return
                continue
            if persist:
                self._persist_packets(batch)

    @staticmethod
    def _persist_packets(batch: list[dict]) -> None:
        db = SessionLocal()
        try:
            for r in batch:
                db.add(
                    PacketRecord(
                        capture_session_id=r.get("capture_session_id"),
                        source=r.get("source", "live"),
                        timestamp=datetime.fromisoformat(r["timestamp"]),
                        protocol=r["protocol"],
                        src_ip=r["src_ip"],
                        dst_ip=r["dst_ip"],
                        src_port=r["src_port"],
                        dst_port=r["dst_port"],
                        length=r["length"],
                        flags=r.get("flags"),
                        info=r.get("info"),
                    )
                )
            db.commit()
        except Exception:
            db.rollback()
        finally:
            db.close()

    def stop_capture(self, db: Session) -> CaptureSession | None:
        with self._lock:
            if self._capture is None or self._session_id is None:
                return None
            capture = self._capture
            session_id = self._session_id
            capture.stop()
            stats = capture.snapshot_stats()
            session = db.get(CaptureSession, session_id)
            if session:
                session.status = "error" if capture.error else "stopped"
                session.error_message = capture.error
                session.stopped_at = datetime.now(timezone.utc)
                session.packet_count = capture.packet_count
                session.byte_count = capture.byte_count
                session.duration_seconds = stats["duration_seconds"]
                db.commit()
                db.refresh(session)
            self._capture = None
            self._session_id = None
            self._broadcast({"type": "capture_stopped", "data": stats})
            return session

    def current_stats(self) -> dict:
        if self._capture:
            return self._capture.snapshot_stats()
        return {"running": False, "packet_count": 0, "byte_count": 0, "protocol_counts": {}}

    def recent_packets(self, limit: int = 100) -> list[dict]:
        return list(self._recent_packets)[:limit]


# ----------------------------------------------------------------- statistics
def compute_traffic_overview(db: Session, hours: int = 24) -> dict:
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    total_packets = db.scalar(
        select(func.count(PacketRecord.id)).where(PacketRecord.timestamp >= since)
    ) or 0
    total_bytes = db.scalar(
        select(func.coalesce(func.sum(PacketRecord.length), 0)).where(PacketRecord.timestamp >= since)
    ) or 0

    proto_rows = db.execute(
        select(PacketRecord.protocol, func.count(PacketRecord.id))
        .where(PacketRecord.timestamp >= since)
        .group_by(PacketRecord.protocol)
        .order_by(func.count(PacketRecord.id).desc())
    ).all()
    port_rows = db.execute(
        select(PacketRecord.dst_port, func.count(PacketRecord.id))
        .where(PacketRecord.timestamp >= since, PacketRecord.dst_port > 0)
        .group_by(PacketRecord.dst_port)
        .order_by(func.count(PacketRecord.id).desc())
        .limit(10)
    ).all()
    talker_rows = db.execute(
        select(PacketRecord.src_ip, func.count(PacketRecord.id))
        .where(PacketRecord.timestamp >= since, PacketRecord.src_ip != "-")
        .group_by(PacketRecord.src_ip)
        .order_by(func.count(PacketRecord.id).desc())
        .limit(10)
    ).all()

    return {
        "window_hours": hours,
        "total_packets": total_packets,
        "total_bytes": total_bytes,
        "protocols": {p: c for p, c in proto_rows},
        "top_dst_ports": {str(p): c for p, c in port_rows},
        "top_talkers": {ip: c for ip, c in talker_rows},
    }


def compute_timeline(db: Session, hours: int = 6, bucket_minutes: int = 5) -> list[dict]:
    """Packet counts per fixed bucket over the window (from stored records)."""
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    rows = db.execute(
        select(PacketRecord.timestamp, PacketRecord.length)
        .where(PacketRecord.timestamp >= since)
        .order_by(PacketRecord.timestamp)
    ).all()
    bucket = timedelta(minutes=bucket_minutes)
    buckets: dict[datetime, dict] = {}

    for ts, length in rows:
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        idx = int((ts - since).total_seconds() // bucket.total_seconds())
        start = since + idx * bucket
        start = start.replace(second=0, microsecond=0)
        entry = buckets.setdefault(start, {"time": start.isoformat(), "packets": 0, "bytes": 0})
        entry["packets"] += 1
        entry["bytes"] += int(length or 0)

    if not buckets:
        # produce empty buckets so charts have a continuous axis
        total = int((hours * 60) / bucket_minutes)
        for i in range(total + 1):
            start = since + i * bucket
            buckets[start] = {"time": start.isoformat(), "packets": 0, "bytes": 0}

    return [buckets[k] for k in sorted(buckets)]


monitoring_manager = CaptureManager()
