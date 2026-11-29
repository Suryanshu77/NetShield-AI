"""Interface discovery and authorized live packet capture using Scapy.

Platform notes:
- Live capture requires administrative/root privileges and an explicit,
  user-selected interface. We never start capture automatically.
- Only passive sniffing on the chosen interface is performed; no scanning,
  no packet injection, no traffic interception beyond local observation.
"""

from __future__ import annotations

import threading
import time
from collections import defaultdict
from datetime import datetime, timezone
from typing import Callable

import psutil

try:
    from scapy.all import ICMP, IP, TCP, UDP, sniff  # type: ignore
    from scapy.layers.inet6 import IPv6  # type: ignore

    SCAPY_AVAILABLE = True
except Exception:  # pragma: no cover - environment without scapy/Npcap
    SCAPY_AVAILABLE = False
    sniff = None  # type: ignore


def list_interfaces() -> list[dict]:
    """Return local network interfaces with address information."""
    stats = psutil.net_if_stats()
    addrs = psutil.net_if_addrs()
    interfaces = []
    for name, stat in stats.items():
        ipv4 = []
        ipv6 = []
        for a in addrs.get(name, []):
            if a.family.name == "AF_INET":
                ipv4.append(a.address)
            elif a.family.name == "AF_INET6":
                ipv6.append(a.address)
        interfaces.append(
            {
                "name": name,
                "is_up": bool(stat.isup),
                "speed_mbps": int(stat.speed) if stat.speed > 0 else None,
                "mtu": stat.mtu,
                "ipv4": ipv4,
                "ipv6": ipv6[:2],
            }
        )
    interfaces.sort(key=lambda i: (not i["is_up"], i["name"]))
    return interfaces


class PacketCapture:
    """Sniffs packets on one interface in a background thread.

    Calls `on_packet(dict)` for every captured packet. Counters are kept
    in-memory; persistence is handled by the caller.
    """

    def __init__(
        self,
        interface: str,
        on_packet: Callable[[dict], None],
        on_error: Callable[[str], None] | None = None,
        max_packets: int | None = None,
    ):
        self.interface = interface
        self.on_packet = on_packet
        self.on_error = on_error
        self.max_packets = max_packets
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.packet_count = 0
        self.byte_count = 0
        self.protocol_counts: dict[str, int] = defaultdict(int)
        self.top_talkers: dict[str, int] = defaultdict(int)
        self.port_hits: dict[int, int] = defaultdict(int)
        self.started_at: datetime | None = None
        self.error: str | None = None

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive() and not self._stop.is_set()

    def start(self) -> None:
        if not SCAPY_AVAILABLE:
            raise RuntimeError(
                "Scapy is unavailable in this environment. "
                "Install scapy and Npcap (Windows) to enable live capture."
            )
        if self.running:
            return
        self.started_at = datetime.now(timezone.utc)
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="packet-capture", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = 5.0) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=timeout)

    def _run(self) -> None:
        try:
            def _handler(pkt):  # noqa: ANN001
                if self._stop.is_set():
                    return False  # stop sniffing
                if self.max_packets is not None and self.packet_count >= self.max_packets:
                    return False
                try:
                    record = self._to_record(pkt)
                except Exception:
                    return None
                self.packet_count += 1
                self.byte_count += int(record["length"])
                self.protocol_counts[record["protocol"]] += 1
                if record["src_ip"] != "-":
                    self.top_talkers[record["src_ip"]] += 1
                if record["dst_port"]:
                    self.port_hits[record["dst_port"]] += 1
                try:
                    self.on_packet(record)
                except Exception as exc:  # never kill the sniffer on handler errors
                    if self.on_error:
                        self.on_error(str(exc))
                return None

            sniff(
                iface=self.interface,
                prn=_handler,
                stop_filter=lambda _: self._stop.is_set(),
                store=False,
            )
        except Exception as exc:
            self.error = str(exc)
            if self.on_error:
                self.on_error(str(exc))

    @staticmethod
    def _to_record(pkt) -> dict:  # noqa: ANN001
        length = len(pkt)
        protocol = "OTHER"
        src_ip = dst_ip = "-"
        src_port = dst_port = 0
        flags = None
        info = None

        if IP in pkt:
            ip = pkt[IP]
            src_ip, dst_ip = ip.src, ip.dst
            protocol = "IP"
        elif IPv6 is not None and IPv6 in pkt:
            ip6 = pkt[IPv6]
            src_ip, dst_ip = ip6.src, ip6.dst
            protocol = "IPv6"

        if TCP in pkt:
            protocol = "TCP"
            tcp = pkt[TCP]
            src_port, dst_port = int(tcp.sport), int(tcp.dport)
            flags = str(tcp.flags)
            info = f"TCP {src_port}->{dst_port} flags={flags}"
        elif UDP in pkt:
            protocol = "UDP"
            udp = pkt[UDP]
            src_port, dst_port = int(udp.sport), int(udp.dport)
            info = f"UDP {src_port}->{dst_port}"
        elif ICMP in pkt:
            protocol = "ICMP"
            icmp = pkt[ICMP]
            info = f"ICMP type={icmp.type} code={icmp.code}"

        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "protocol": protocol,
            "src_ip": src_ip,
            "dst_ip": dst_ip,
            "src_port": src_port,
            "dst_port": dst_port,
            "length": length,
            "flags": flags,
            "info": info,
        }

    def snapshot_stats(self) -> dict:
        elapsed = 0.0
        if self.started_at:
            elapsed = (datetime.now(timezone.utc) - self.started_at).total_seconds()
        return {
            "interface": self.interface,
            "running": self.running,
            "packet_count": self.packet_count,
            "byte_count": self.byte_count,
            "duration_seconds": round(elapsed, 2),
            "packets_per_second": round(self.packet_count / elapsed, 2) if elapsed > 0 else 0.0,
            "protocol_counts": dict(self.protocol_counts),
            "top_talkers": dict(sorted(self.top_talkers.items(), key=lambda x: -x[1])[:10]),
            "top_dst_ports": dict(sorted(self.port_hits.items(), key=lambda x: -x[1])[:10]),
            "error": self.error,
        }
