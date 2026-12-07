"""
Leaky Bucket Traffic Shaping & Congestion Control Module
Implements the genuine Leaky Bucket algorithm (Tanenbaum / Comer Computer Networks specification).
Packets enter a finite capacity buffer at variable burst rates and are leaked out at a constant rate.
If the queue exceeds the bucket capacity, incoming packets are dropped due to buffer overflow.
"""

import time
from typing import Dict, Any, List, Optional


class LeakyBucket:
    """
    Leaky Bucket Traffic Shaper.
    - capacity: maximum number of packets the bucket queue can hold
    - leak_rate: number of packets transmitted (leaked) per second
    """
    def __init__(self, capacity: int = 10, leak_rate: float = 2.0):
        self.capacity = max(1, int(capacity))
        self.leak_rate = max(0.001, float(leak_rate))  # packets per second
        self.queue: List[Dict[str, Any]] = []
        self.last_leak_time: Optional[float] = None
        self.total_arrived = 0
        self.total_leaked = 0
        self.total_dropped = 0

    def set_parameters(self, capacity: Optional[int] = None, leak_rate: Optional[float] = None, current_time: Optional[float] = None):
        """Allows real-time reconfiguration of bucket capacity and leak rate."""
        self._leak_accrued(current_time)
        if capacity is not None:
            self.capacity = max(1, int(capacity))
        if leak_rate is not None:
            self.leak_rate = max(0.001, float(leak_rate))

    def _leak_accrued(self, current_time: Optional[float] = None) -> int:
        """
        Calculates elapsed time and leaks packets at the defined leak_rate.
        Tanenbaum / Comer standard: Leaky bucket leaks at a constant rate.
        If the queue is empty, no leak credit can be accumulated.
        Returns the number of packets leaked during this interval.
        """
        now = current_time if current_time is not None else time.time()
        if self.last_leak_time is None:
            self.last_leak_time = now
            return 0

        if now < self.last_leak_time:
            self.last_leak_time = now
            return 0

        elapsed = now - self.last_leak_time
        if elapsed <= 0:
            return 0

        # If queue is empty, reset last_leak_time to current time so no past credit accumulates
        if len(self.queue) == 0:
            self.last_leak_time = now
            return 0

        packets_to_leak = int(elapsed * self.leak_rate)
        if packets_to_leak > 0:
            actual_leaked = min(packets_to_leak, len(self.queue))
            for _ in range(actual_leaked):
                if self.queue:
                    self.queue.pop(0)
            self.total_leaked += actual_leaked

            if len(self.queue) == 0:
                # Bucket is now empty; cannot save future credits
                self.last_leak_time = now
            else:
                # Advance last_leak_time by time corresponding to leaked packets,
                # preserving fractional remainder for next interval
                self.last_leak_time += (actual_leaked / self.leak_rate)
            return actual_leaked
        return 0

    def admit_packet(self, packet_record: Dict[str, Any], current_time: Optional[float] = None) -> Dict[str, Any]:
        """
        Attempts to admit an incoming packet into the leaky bucket queue.
        Returns admission status (ACCEPTED or DROPPED_OVERFLOW).
        """
        now = current_time if current_time is not None else time.time()
        self.total_arrived += 1
        self._leak_accrued(now)

        current_size = len(self.queue)
        if current_size >= self.capacity:
            # Buffer overflow: packet dropped!
            self.total_dropped += 1
            return {
                "admitted": False,
                "status": "DROPPED - LEAKY BUCKET OVERFLOW",
                "drop_reason": f"Leaky Bucket Queue Overflow (Queue {current_size}/{self.capacity})",
                "queue_size_before": current_size,
                "capacity": self.capacity,
                "congestion_level": "OVERFLOW",
                "timestamp": now
            }
        else:
            # Packet accepted into buffer
            packet_entry = {
                "packet_id": packet_record.get("packet_id", "UNKNOWN"),
                "entry_time": now,
                "packet_size": packet_record.get("packet_size", 64),
                "ingress_router": packet_record.get("ingress_router", "ROUTER_1")
            }
            self.queue.append(packet_entry)
            new_size = len(self.queue)
            congestion = self.get_congestion_level(new_size)

            return {
                "admitted": True,
                "status": "ACCEPTED_INTO_BUCKET",
                "queue_size_after": new_size,
                "capacity": self.capacity,
                "congestion_level": congestion,
                "timestamp": now
            }

    def get_queue_counts_by_node(self, current_time: Optional[float] = None) -> Dict[str, int]:
        """Returns active queue occupancy grouped by ingress router."""
        self._leak_accrued(current_time)
        counts: Dict[str, int] = {}
        for item in self.queue:
            router_id = item.get("ingress_router", "ROUTER_1")
            counts[router_id] = counts.get(router_id, 0) + 1
        return counts

    def pop_transmitted_packet(self) -> Optional[Dict[str, Any]]:
        """Removes and returns one packet from the front of the queue if available."""
        if self.queue:
            pkt = self.queue.pop(0)
            self.total_leaked += 1
            return pkt
        return None

    def get_congestion_level(self, current_size: Optional[int] = None) -> str:
        """Categorizes congestion level based on current buffer occupancy."""
        if current_size is None:
            current_size = len(self.queue)
        pct = (current_size / self.capacity) * 100.0 if self.capacity > 0 else 100.0
        if pct < 40.0:
            return "LOW"
        elif pct < 75.0:
            return "MEDIUM"
        elif pct <= 100.0:
            return "HIGH"
        return "OVERFLOW"

    def get_status(self, current_time: Optional[float] = None) -> Dict[str, Any]:
        """Returns comprehensive bucket state for UI and monitoring."""
        self._leak_accrued(current_time)
        size = len(self.queue)
        utilization = round((size / self.capacity) * 100.0, 1) if self.capacity > 0 else 0.0
        congestion = self.get_congestion_level(size)

        return {
            "capacity": self.capacity,
            "current_queue_size": size,
            "leak_rate_pkts_sec": self.leak_rate,
            "utilization_percent": utilization,
            "congestion_level": congestion,
            "total_arrived": self.total_arrived,
            "total_leaked": self.total_leaked,
            "total_dropped": self.total_dropped,
            "queued_packet_ids": [p["packet_id"] for p in self.queue]
        }

    def reset(self):
        """Resets the leaky bucket state."""
        self.queue.clear()
        self.last_leak_time = None
        self.total_arrived = 0
        self.total_leaked = 0
        self.total_dropped = 0
