"""Dataset monitoring: ingest previously collected traffic CSVs (CICIDS2017/UNSW-NB15 style).

Two supported layouts:
1. Generic packet CSV with columns like: timestamp/Time, protocol/Protocol,
   src_ip/Src IP/saddr, dst_ip/Dst IP/daddr, src_port/Sport/sport,
   dst_port/Dport/dport, length/Length/pkt_len
2. Flow CSVs (CICIDS/UNSW-NB15): one row per flow — mapped to a packet-like
   record using flow endpoints and protocol; label columns preserved in `info`.

The loader is defensive: unknown columns are ignored, missing values skipped,
and every import reports exactly what was read.
"""

from __future__ import annotations

import csv
import os
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.config import settings
from db.models_network import DatasetRun, PacketRecord


class DatasetError(Exception):
    pass


PROTOCOL_HINTS = {
    "tcp": "TCP", "udp": "UDP", "icmp": "ICMP", "igmp": "IGMP",
    "ipv6-icmp": "ICMP", "ip": "IP", "arp": "ARP", "ospf": "OSPF",
}

SRC_IP_ALIASES = ["src_ip", "source ip", "srcip", "saddr", "source_ip", "ip src", "src"]
DST_IP_ALIASES = ["dst_ip", "destination ip", "dstip", "daddr", "destination_ip", "ip dst", "dst"]
SRC_PORT_ALIASES = ["src_port", "sport", "source port", "srcport"]
DST_PORT_ALIASES = ["dst_port", "dport", "destination port", "dstport"]
PROTO_ALIASES = ["protocol", "proto", "protocol type", "l4_proto"]
TIME_ALIASES = ["timestamp", "time", "datetime", "date", "start time"]
LEN_ALIASES = ["length", "pkt_len", "packet length", "total length", "bytes", "size", "sbytes", "dbytes"]
LABEL_ALIASES = ["attack_cat", "attack type", "attack category", "category", "label", "attack", "class", "threat", "y"]


def _norm(columns) -> dict[str, str]:
    return {str(c).strip().lower(): c for c in columns}


def _pick(norm_map: dict[str, str], aliases) -> str | None:
    for a in aliases:
        if a in norm_map:
            return norm_map[a]
    return None


def _to_int(value, default: int = 0) -> int:
    try:
        if value is None or (isinstance(value, float) and pd.isna(value)):
            return default
        return int(float(str(value).strip()))
    except (ValueError, TypeError):
        return default


def _to_str(value, default: str = "-") -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return default
    s = str(value).strip()
    return s if s else default


def _to_ts(value) -> datetime:
    ts = pd.to_datetime(value, errors="coerce", utc=True)
    if pd.isna(ts):
        return datetime.now(timezone.utc)
    return ts.to_pydatetime()


def _map_protocol(value) -> str:
    s = _to_str(value, "").lower()
    for hint, name in PROTOCOL_HINTS.items():
        if hint in s:
            return name
    if s:
        return s.upper()[:20]
    return "OTHER"


def ingest_dataset(
    db: Session,
    file_path: str | Path,
    dataset_name: str | None = None,
    created_by: str | None = None,
    max_rows: int | None = None,
) -> DatasetRun:
    path = Path(file_path)
    if not path.exists():
        raise DatasetError(f"Dataset file not found: {path}")
    if path.suffix.lower() not in {".csv", ".txt"}:
        raise DatasetError("Only CSV datasets are supported")

    run = DatasetRun(
        dataset_name=dataset_name or path.name,
        file_path=str(path),
        status="running",
        created_by=created_by,
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    try:
        # sniff delimiter
        with open(path, "r", encoding="utf-8", errors="replace", newline="") as fh:
            sample = fh.read(8192)
            fh.seek(0)
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
                delimiter = dialect.delimiter
            except csv.Error:
                delimiter = ","
            reader = csv.reader(fh, delimiter=delimiter)
            header = next(reader, None)
            if not header:
                raise DatasetError("Dataset has no header row")
            total_rows = sum(1 for _ in reader)

        df = pd.read_csv(path, sep=delimiter, low_memory=False)
        if max_rows is not None:
            df = df.head(max_rows)

        norm = _norm(df.columns)
        col_src = _pick(norm, SRC_IP_ALIASES)
        col_dst = _pick(norm, DST_IP_ALIASES)
        col_sport = _pick(norm, SRC_PORT_ALIASES)
        col_dport = _pick(norm, DST_PORT_ALIASES)
        col_proto = _pick(norm, PROTO_ALIASES)
        col_time = _pick(norm, TIME_ALIASES)
        col_len = _pick(norm, LEN_ALIASES)
        col_label = _pick(norm, LABEL_ALIASES)

        imported = 0
        skipped = 0
        proto_counts: dict[str, int] = {}
        label_counts: dict[str, int] = {}

        batch: list[PacketRecord] = []
        for _, row in df.iterrows():
            try:
                src = _to_str(row[col_src]) if col_src else "-"
                dst = _to_str(row[col_dst]) if col_dst else "-"
                if src == "-" and dst == "-":
                    skipped += 1
                    continue
                proto = _map_protocol(row[col_proto]) if col_proto else "OTHER"
                info = None
                if col_label is not None:
                    label = _to_str(row[col_label], "")
                    if label and label.lower() not in {"0", "normal", "-", "benign", "nan"}:
                        info = f"label={label}"
                        label_counts[label] = label_counts.get(label, 0) + 1
                batch.append(
                    PacketRecord(
                        capture_session_id=None,
                        source="dataset",
                        timestamp=_to_ts(row[col_time]) if col_time else datetime.now(timezone.utc),
                        protocol=proto,
                        src_ip=src,
                        dst_ip=dst,
                        src_port=_to_int(row[col_sport]) if col_sport else 0,
                        dst_port=_to_int(row[col_dport]) if col_dport else 0,
                        length=_to_int(row[col_len], default=0) if col_len else 0,
                        info=info,
                    )
                )
                proto_counts[proto] = proto_counts.get(proto, 0) + 1
                imported += 1
                if len(batch) >= 1000:
                    db.add_all(batch)
                    db.commit()
                    batch = []
            except Exception:
                skipped += 1

        if batch:
            db.add_all(batch)
            db.commit()

        run.row_count = total_rows
        run.imported_packets = imported
        run.skipped_rows = skipped
        run.status = "completed"
        run.finished_at = datetime.now(timezone.utc)
        run.stats = {
            "protocol_counts": proto_counts,
            "label_counts": label_counts,
            "columns": list(df.columns),
            "delimiter": delimiter,
        }
        db.commit()
        db.refresh(run)
        return run
    except Exception as exc:
        run.status = "error"
        run.error_message = str(exc)
        db.commit()
        raise DatasetError(str(exc)) from exc


def list_dataset_files() -> list[dict]:
    directory = settings.datasets_dir
    directory.mkdir(parents=True, exist_ok=True)
    files = []
    for p in sorted(directory.glob("*.csv")):
        files.append({"name": p.name, "path": str(p), "size_bytes": p.stat().st_size})
    return files


def get_dataset_runs(db: Session, limit: int = 20) -> list[DatasetRun]:
    return list(
        db.scalars(select(DatasetRun).order_by(DatasetRun.id.desc()).limit(limit)).all()
    )
