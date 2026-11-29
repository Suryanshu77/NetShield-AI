"""Generate a small synthetic flow CSV resembling CICIDS2017/UNSW-NB15 columns.

Used for development/demo when the real datasets are unavailable.
Run: python scripts/generate_sample_dataset.py
"""

from __future__ import annotations

import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.config import settings  # noqa: E402

ATTACKS = [
    ("BENIGN", 0.70),
    ("DoS Hulk", 0.08),
    ("PortScan", 0.07),
    ("DDoS", 0.05),
    ("Bot", 0.04),
    ("Infiltration", 0.03),
    ("Web Attack – Brute Force", 0.03),
]


def weighted_label() -> str:
    r = random.random()
    acc = 0.0
    for label, weight in ATTACKS:
        acc += weight
        if r <= acc:
            return label
    return "BENIGN"


def generate(path: Path, rows: int = 5000) -> Path:
    random.seed(42)
    path.parent.mkdir(parents=True, exist_ok=True)
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    internal = [f"192.168.1.{i}" for i in range(10, 60)]
    external = [f"10.0.{random.randint(0, 5)}.{random.randint(1, 254)}" for _ in range(40)]
    ports = [22, 53, 80, 443, 8080, 3389, 445, 21, 25, 3306]

    with open(path, "w", encoding="utf-8") as fh:
        fh.write(
            "Flow ID,Source IP,Destination IP,Source Port,Destination Port,"
            "Protocol,Timestamp,Total Length,Label\n"
        )
        for i in range(rows):
            label = weighted_label()
            proto = random.choice(["TCP", "UDP", "ICMP"])
            ts = start + timedelta(seconds=i * random.uniform(0.05, 2.0))
            src = random.choice(internal)
            dst = random.choice(external) if label == "BENIGN" else random.choice(external + internal)
            sport = random.randint(1024, 65535)
            dport = random.choice(ports) if label != "BENIGN" else random.choice([80, 443, 53])
            length = random.randint(60, 1500)
            fh.write(
                f"flow-{i},{src},{dst},{sport},{dport},{proto},"
                f"{ts.strftime('%Y-%m-%d %H:%M:%S')},{length},{label}\n"
            )
    return path


if __name__ == "__main__":
    out = settings.datasets_dir / "sample_flows.csv"
    result = generate(out)
    print(f"Wrote {result}")
