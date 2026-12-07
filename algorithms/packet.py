"""
Packet Definition and Sensor Data Generation Module
Implements:
1. Agricultural sensor models (Soil, Weather, Irrigation)
2. Unified Packet structure representing the complete lifecycle
"""

import json
import random
import time
from typing import Dict, Any, Optional, List


class SensorDataGenerator:
    """
    Simulates real-world agricultural sensor readings.
    Provides realistic telemetry within typical agronomic ranges.
    """
    @staticmethod
    def generate_soil_data(sensor_id: str = "SOIL_1") -> Dict[str, Any]:
        """
        Moisture (15% - 45% volumetric water content)
        Soil Temperature (18.0°C - 35.0°C)
        Soil pH (5.5 - 7.5 optimum for crops)
        """
        return {
            "sensor_id": sensor_id,
            "sensor_type": "SOIL_SENSOR",
            "soil_moisture": round(random.uniform(22.0, 38.0), 1),
            "soil_temperature": round(random.uniform(21.0, 31.0), 1),
            "soil_ph": round(random.uniform(6.0, 7.2), 2),
            "timestamp": time.time(),
            "timestamp_iso": time.strftime("%Y-%m-%d %H:%M:%S")
        }

    @staticmethod
    def generate_weather_data(sensor_id: str = "WEATHER_1") -> Dict[str, Any]:
        """
        Air Temperature (20°C - 38°C)
        Relative Humidity (40% - 90%)
        Rainfall (0.0 - 15.0 mm)
        Wind Speed (1.5 - 18.0 km/h)
        """
        return {
            "sensor_id": sensor_id,
            "sensor_type": "WEATHER_SENSOR",
            "temperature": round(random.uniform(24.0, 34.0), 1),
            "humidity": round(random.uniform(45.0, 85.0), 1),
            "rainfall": round(random.uniform(0.0, 5.0) if random.random() > 0.6 else 0.0, 1),
            "wind_speed": round(random.uniform(3.0, 14.0), 1),
            "timestamp": time.time(),
            "timestamp_iso": time.strftime("%Y-%m-%d %H:%M:%S")
        }

    @staticmethod
    def generate_irrigation_data(controller_id: str = "IRRIG_1") -> Dict[str, Any]:
        """
        Water Level (30% - 98% reservoir)
        Valve Status (OPEN / CLOSED)
        Flow Rate (0.0 - 25.0 L/min)
        """
        valve_open = random.choice([True, False])
        return {
            "controller_id": controller_id,
            "sensor_type": "IRRIGATION_CONTROLLER",
            "water_level": round(random.uniform(40.0, 95.0), 1),
            "valve_status": "OPEN" if valve_open else "CLOSED",
            "flow_rate": round(random.uniform(8.0, 22.5), 1) if valve_open else 0.0,
            "timestamp": time.time(),
            "timestamp_iso": time.strftime("%Y-%m-%d %H:%M:%S")
        }


class Packet:
    """
    Network Packet representing the unit of data traveling through the IoT network.
    Maintains all fields across the entire networking lifecycle.
    """
    _seq_counter = 1

    def __init__(
        self,
        packet_id: Optional[str] = None,
        source: str = "SOIL_1",
        destination: str = "SERVER",
        packet_type: str = "SOIL_TELEMETRY",
        raw_payload: Optional[str] = None,
        priority: str = "NORMAL",
        ttl: int = 16
    ):
        if packet_id is None:
            self.packet_id = f"PKT_{Packet._seq_counter:04d}"
            Packet._seq_counter += 1
        else:
            self.packet_id = packet_id

        self.source = source
        self.destination = destination
        self.packet_type = packet_type
        self.sequence_number = Packet._seq_counter
        self.priority = priority
        self.ttl = ttl
        self.original_ttl = ttl

        # Payload and cryptographic representation
        self.original_payload = raw_payload if raw_payload is not None else ""
        self.encrypted_payload: Optional[str] = None
        self.is_encrypted: bool = False
        self.encryption_metadata: Dict[str, Any] = {}

        # Data Link Framing
        self.framing_method: str = "byte_stuffing"
        self.framed_payload: Optional[str] = None
        self.frame_metadata: Dict[str, Any] = {}

        # Cyclic Redundancy Check
        self.transmitted_crc: Optional[str] = None
        self.received_crc: Optional[str] = None
        self.recalculated_crc: Optional[str] = None
        self.crc_status: str = "PENDING"  # PENDING, VALID, CORRUPTED, ERROR DETECTED

        # Routing & Multi-hop
        self.route: List[str] = []
        self.hops: List[Dict[str, Any]] = []
        self.hop_count: int = 0
        self.current_hop_index: int = 0

        # Status and Lifecycle
        self.status: str = "CREATED"  # CREATED, ENCRYPTED, FRAMED, QUEUED, IN_TRANSIT, DELIVERED, DROPPED_*
        self.drop_reason: Optional[str] = None
        self.drop_node: Optional[str] = None
        self.recovered_payload: Optional[str] = None
        self.error_injected: bool = False

        # Metrics / Timestamps
        now = time.time()
        self.timestamps: Dict[str, Optional[float]] = {
            "created": now,
            "encrypted": None,
            "framed": None,
            "queued": None,
            "transmitted": None,
            "delivered": None,
            "dropped": None
        }
        self.packet_size: int = len(self.original_payload.encode('utf-8')) + 28  # 28 bytes header overhead

    @classmethod
    def reset_counter(cls, start: int = 1):
        cls._seq_counter = start

    @classmethod
    def create_from_sensor(
        cls,
        sensor_type: str,
        sensor_id: str,
        destination: str = "SERVER",
        custom_data: Optional[Dict[str, Any]] = None,
        priority: str = "NORMAL"
    ) -> "Packet":
        """Factory method creating a packet directly from agricultural telemetry."""
        if custom_data is not None:
            data = custom_data
        elif "SOIL" in sensor_type.upper():
            data = SensorDataGenerator.generate_soil_data(sensor_id)
        elif "WEATHER" in sensor_type.upper():
            data = SensorDataGenerator.generate_weather_data(sensor_id)
        elif "IRRIG" in sensor_type.upper():
            data = SensorDataGenerator.generate_irrigation_data(sensor_id)
        else:
            data = {"node_id": sensor_id, "data": "GENERIC_TELEMETRY", "timestamp": time.time()}

        payload_str = json.dumps(data, separators=(',', ':'))
        pkt_type = f"{sensor_type.upper()}_TELEMETRY"
        return cls(
            source=sensor_id,
            destination=destination,
            packet_type=pkt_type,
            raw_payload=payload_str,
            priority=priority
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serializes complete packet state for API and frontend display."""
        return {
            "packet_id": self.packet_id,
            "source": self.source,
            "destination": self.destination,
            "packet_type": self.packet_type,
            "sequence_number": self.sequence_number,
            "priority": self.priority,
            "ttl": self.ttl,
            "original_ttl": self.original_ttl,
            "packet_size": self.packet_size,
            "original_payload": self.original_payload,
            "encrypted_payload": self.encrypted_payload,
            "is_encrypted": self.is_encrypted,
            "encryption_metadata": self.encryption_metadata,
            "framing_method": self.framing_method,
            "framed_payload": self.framed_payload,
            "frame_metadata": self.frame_metadata,
            "transmitted_crc": self.transmitted_crc,
            "received_crc": self.received_crc,
            "recalculated_crc": self.recalculated_crc,
            "crc_status": self.crc_status,
            "route": self.route,
            "hops": self.hops,
            "hop_count": self.hop_count,
            "status": self.status,
            "drop_reason": self.drop_reason,
            "drop_node": self.drop_node,
            "recovered_payload": self.recovered_payload,
            "error_injected": self.error_injected,
            "timestamps": self.timestamps
        }
