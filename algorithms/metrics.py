"""
Network Metrics and Analytics Engine
Implements strict mathematical accounting of network performance:
- Packet loss calculation: (Dropped / Total Sent) * 100
- Genuine Throughput: Successfully Delivered Bits / Transmission Duration
- Hop count and End-to-End Latency averages
- Time-series metric snapshots for Chart.js rendering
"""

import time
from typing import Dict, Any, List, Optional


class NetworkMetricsEngine:
    """
    Central accounting engine ensuring single source of truth across all dashboards and views.
    """
    def __init__(self):
        self.simulation_start_time = time.time()
        self.last_update_time = time.time()

        # Core counters
        self.packets_generated = 0
        self.packets_sent = 0
        self.packets_delivered = 0
        self.packets_dropped = 0

        # Drop categories
        self.drops_leaky_bucket = 0
        self.drops_crc_error = 0
        self.drops_link_failure = 0
        self.drops_ttl_expired = 0

        # Checksum and Security counters
        self.crc_errors = 0
        self.crc_verified_ok = 0
        self.encrypted_packets = 0

        # Data volume in bytes
        self.total_bytes_sent = 0
        self.total_bytes_delivered = 0

        # Latency & Path metrics (for delivered packets)
        self.total_delay_ms = 0.0
        self.total_hop_count = 0

        # Time series history for charts (ring buffer / history list)
        self.history_time: List[str] = []
        self.history_throughput_kbps: List[float] = []
        self.history_loss_pct: List[float] = []
        self.history_delivered: List[int] = []
        self.history_dropped: List[int] = []
        self.history_queue_occupancy: List[int] = []

    def record_packet_generation(self, packet_record: Dict[str, Any]):
        self.packets_generated += 1
        if packet_record.get("is_encrypted"):
            self.encrypted_packets += 1

    def record_packet_encrypted(self):
        self.encrypted_packets += 1

    def record_packet_sent(self, packet_record: Dict[str, Any]):
        self.packets_sent += 1
        size = packet_record.get("packet_size", 64)
        self.total_bytes_sent += size

    def record_packet_delivery(self, packet_record: Dict[str, Any], delay_ms: float, hop_count: int):
        self.packets_delivered += 1
        size = packet_record.get("packet_size", 64)
        self.total_bytes_delivered += size
        self.total_delay_ms += max(0.1, delay_ms)
        self.total_hop_count += max(1, hop_count)
        self.crc_verified_ok += 1

    def record_packet_drop(self, reason: str, packet_record: Optional[Dict[str, Any]] = None):
        self.packets_dropped += 1
        r_upper = reason.upper()
        if "LEAKY BUCKET" in r_upper or "OVERFLOW" in r_upper:
            self.drops_leaky_bucket += 1
        elif "CRC" in r_upper:
            self.drops_crc_error += 1
            self.crc_errors += 1
        elif "LINK" in r_upper:
            self.drops_link_failure += 1
        elif "TTL" in r_upper:
            self.drops_ttl_expired += 1
        else:
            self.drops_link_failure += 1

    def get_packet_loss_percent(self) -> float:
        total = self.packets_sent if self.packets_sent > 0 else self.packets_generated
        if total == 0:
            return 0.0
        return round((self.packets_dropped / total) * 100.0, 2)

    def get_throughput(self) -> Dict[str, float]:
        """
        Calculates throughput based on delivered bits divided by elapsed transmission time.
        """
        elapsed_sec = max(0.5, time.time() - self.simulation_start_time)
        delivered_bits = self.total_bytes_delivered * 8
        bps = delivered_bits / elapsed_sec
        kbps = bps / 1000.0

        return {
            "delivered_bits": delivered_bits,
            "elapsed_seconds": round(elapsed_sec, 2),
            "throughput_bps": round(bps, 2),
            "throughput_kbps": round(kbps, 3)
        }

    def get_average_delay_ms(self) -> float:
        if self.packets_delivered == 0:
            return 0.0
        return round(self.total_delay_ms / self.packets_delivered, 2)

    def get_average_hop_count(self) -> float:
        if self.packets_delivered == 0:
            return 0.0
        return round(self.total_hop_count / self.packets_delivered, 2)

    def get_routing_success_rate(self) -> float:
        total = self.packets_generated
        if total == 0:
            return 100.0
        # Packets not dropped due to routing/link issues
        routing_failures = self.drops_link_failure + self.drops_ttl_expired
        success = max(0, total - routing_failures)
        return round((success / total) * 100.0, 1)

    def take_snapshot(self, current_queue_size: int = 0):
        """Captures a time-slice snapshot for charts."""
        now_str = time.strftime("%H:%M:%S")
        tp = self.get_throughput()
        loss = self.get_packet_loss_percent()

        self.history_time.append(now_str)
        self.history_throughput_kbps.append(tp["throughput_kbps"])
        self.history_loss_pct.append(loss)
        self.history_delivered.append(self.packets_delivered)
        self.history_dropped.append(self.packets_dropped)
        self.history_queue_occupancy.append(current_queue_size)

        # Maintain max 50 points
        if len(self.history_time) > 50:
            self.history_time.pop(0)
            self.history_throughput_kbps.pop(0)
            self.history_loss_pct.pop(0)
            self.history_delivered.pop(0)
            self.history_dropped.pop(0)
            self.history_queue_occupancy.pop(0)

    def get_summary(self, current_queue_size: int = 0) -> Dict[str, Any]:
        """Provides full metrics dictionary for UI and API."""
        tp = self.get_throughput()
        return {
            "packets_generated": self.packets_generated,
            "packets_sent": self.packets_sent,
            "packets_delivered": self.packets_delivered,
            "packets_dropped": self.packets_dropped,
            "packet_loss_percent": self.get_packet_loss_percent(),
            "throughput_bps": tp["throughput_bps"],
            "throughput_kbps": tp["throughput_kbps"],
            "elapsed_time_sec": tp["elapsed_seconds"],
            "total_bytes_sent": self.total_bytes_sent,
            "total_bytes_delivered": self.total_bytes_delivered,
            "average_delay_ms": self.get_average_delay_ms(),
            "average_hop_count": self.get_average_hop_count(),
            "routing_success_rate": self.get_routing_success_rate(),
            "crc_errors": self.crc_errors,
            "crc_verified_ok": self.crc_verified_ok,
            "encrypted_packets": self.encrypted_packets,
            "drops_leaky_bucket": self.drops_leaky_bucket,
            "drops_crc_error": self.drops_crc_error,
            "drops_link_failure": self.drops_link_failure,
            "drops_ttl_expired": self.drops_ttl_expired,
            "current_queue_size": current_queue_size
        }

    def reset(self):
        """Resets all metrics counters."""
        self.simulation_start_time = time.time()
        self.last_update_time = time.time()
        self.packets_generated = 0
        self.packets_sent = 0
        self.packets_delivered = 0
        self.packets_dropped = 0
        self.drops_leaky_bucket = 0
        self.drops_crc_error = 0
        self.drops_link_failure = 0
        self.drops_ttl_expired = 0
        self.crc_errors = 0
        self.crc_verified_ok = 0
        self.encrypted_packets = 0
        self.total_bytes_sent = 0
        self.total_bytes_delivered = 0
        self.total_delay_ms = 0.0
        self.total_hop_count = 0
        self.history_time.clear()
        self.history_throughput_kbps.clear()
        self.history_loss_pct.clear()
        self.history_delivered.clear()
        self.history_dropped.clear()
        self.history_queue_occupancy.clear()
