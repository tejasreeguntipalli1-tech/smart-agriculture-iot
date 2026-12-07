"""
Network Node Class
Represents devices in the Smart Agriculture IoT topology:
- Sensors (Soil, Weather)
- Actuators (Irrigation Controller)
- Intermediate Routers & Gateways
- Central Server
"""

from typing import Dict, Any, List


class Node:
    """
    Agricultural Network Node representation.
    """
    def __init__(
        self,
        node_id: str,
        name: str,
        node_type: str,
        ip_address: str,
        x: int,
        y: int,
        status: str = "ACTIVE"
    ):
        self.node_id = node_id
        self.name = name
        self.node_type = node_type  # SENSOR, ROUTER, GATEWAY, SERVER, ACTUATOR
        self.ip_address = ip_address
        self.x = x
        self.y = y
        self.status = status  # ACTIVE, IDLE, CONGESTED, FAILED
        self.packets_sent = 0
        self.packets_received = 0
        self.packets_dropped = 0
        self.queue_size = 0
        self.neighbors: List[str] = []

    def record_send(self):
        self.packets_sent += 1

    def record_receive(self):
        self.packets_received += 1

    def record_drop(self):
        self.packets_dropped += 1

    def reset_stats(self):
        self.packets_sent = 0
        self.packets_received = 0
        self.packets_dropped = 0
        self.queue_size = 0
        self.status = "ACTIVE"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id,
            "name": self.name,
            "node_type": self.node_type,
            "ip_address": self.ip_address,
            "x": self.x,
            "y": self.y,
            "status": self.status,
            "packets_sent": self.packets_sent,
            "packets_received": self.packets_received,
            "packets_dropped": self.packets_dropped,
            "queue_size": self.queue_size,
            "neighbors": self.neighbors
        }
