from fastapi import APIRouter
from data.traffic_data import network_stats
from data.live_packets import protocol_counter
from data.alerts import alerts
from data.threat_stats import attack_stats

router = APIRouter(prefix="/traffic", tags=["Traffic"])


@router.get("/packets")
def get_packets():
    from data.live_packets import live_packets
    return list(live_packets)


@router.get("/dashboard")
def dashboard():
    total_records = sum(protocol_counter.values())

    attacks = dict(attack_stats)

    avg_flow_duration = 0
    avg_packet_length = 0
    avg_flow_bytes_per_sec = network_stats.get("bytes_recv", 0) / 1000 if network_stats.get("bytes_recv", 0) > 0 else 0
    avg_flow_packets_per_sec = network_stats.get("packets", 0) / 1000 if network_stats.get("packets", 0) > 0 else 0

    return {
        "total_records": total_records,
        "protocols": {
            "TCP": protocol_counter.get("TCP", 0),
            "UDP": protocol_counter.get("UDP", 0),
            "ICMP": protocol_counter.get("ICMP", 0),
            "Other": sum(v for k, v in protocol_counter.items() if k not in ("TCP", "UDP", "ICMP")),
        },
        "attacks": attacks,
        "statistics": {
            "average_flow_duration": avg_flow_duration,
            "average_packet_length": avg_packet_length,
            "average_flow_bytes_per_sec": avg_flow_bytes_per_sec,
            "average_flow_packets_per_sec": avg_flow_packets_per_sec,
        },
    }
