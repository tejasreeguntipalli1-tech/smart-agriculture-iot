"""
Central Agricultural IoT Network Simulator
Coordinates the complete packet lifecycle, Leaky Bucket queue,
topology, multi-hop transmission, and real-time state synchronization.
"""

import time
import json
import random
import threading
from typing import Dict, Any, List, Optional
from algorithms.framing import frame_payload, deframe_payload, FramingError
from algorithms.crc import CRC16CCITT
from algorithms.encryption import AES256Manager, CryptoError
from algorithms.leaky_bucket import LeakyBucket
from algorithms.packet import Packet, SensorDataGenerator
from algorithms.metrics import NetworkMetricsEngine
from .topology import AgriculturalTopology
from database.db import save_packet, log_event, init_db, save_sensor_data


class NetworkSimulator:
    """
    Central simulation orchestrator. Single Source of Truth for the network.
    """
    _instance = None

    def __init__(self):
        init_db()
        self.topology = AgriculturalTopology()
        self.leaky_bucket = LeakyBucket(capacity=10, leak_rate=2.0)
        self.metrics = NetworkMetricsEngine()

        # In-memory storage for rapid access and live updates
        self.packets: Dict[str, Packet] = {}
        self.recent_packets_list: List[Dict[str, Any]] = []
        self.server_telemetry: Dict[str, Any] = {
            "SOIL_1": {"soil_moisture": 34.0, "soil_temperature": 28.0, "soil_ph": 6.5, "updated_at": "Never"},
            "SOIL_2": {"soil_moisture": 29.5, "soil_temperature": 27.2, "soil_ph": 6.8, "updated_at": "Never"},
            "WEATHER_1": {"temperature": 31.0, "humidity": 68.0, "rainfall": 2.0, "wind_speed": 7.5, "updated_at": "Never"},
            "WEATHER_2": {"temperature": 30.5, "humidity": 72.0, "rainfall": 0.0, "wind_speed": 6.0, "updated_at": "Never"},
            "IRRIG_1": {"water_level": 72.0, "valve_status": "CLOSED", "flow_rate": 0.0, "updated_at": "Never"}
        }

        # Simulation loop state
        self.is_running = False
        self.simulation_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self.packet_rate_per_sec = 1.0  # Generation rate
        self.framing_method = "byte_stuffing"
        self.next_packet_force_crc_error = False
        self.lock = threading.Lock()

        # Seed initial log
        log_event("SYSTEM_INIT", "Agricultural IoT Network initialized with 10 nodes and Dijkstra routing", node_id="SERVER")

    @classmethod
    def get_instance(cls) -> "NetworkSimulator":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def process_packet_lifecycle(
        self,
        packet: Packet,
        force_crc_error: bool = False,
        framing_override: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Executes the COMPLETE 13-stage packet lifecycle strictly in order.
        """
        with self.lock:
            # 1. Registration
            self.packets[packet.packet_id] = packet
            self.metrics.record_packet_generation(packet.to_dict())
            log_event("PACKET_CREATED", f"Sensor {packet.source} generated packet {packet.packet_id} ({packet.packet_type})",
                      packet_id=packet.packet_id, node_id=packet.source)

            # 2. ENCRYPTION (AES-256-CBC)
            enc_result = AES256Manager.encrypt(packet.original_payload)
            packet.encrypted_payload = enc_result["ciphertext_b64"]
            packet.is_encrypted = True
            self.metrics.record_packet_encrypted()
            packet.encryption_metadata = enc_result
            packet.timestamps["encrypted"] = time.time()
            packet.status = "ENCRYPTED"
            log_event("ENCRYPTED", f"{packet.packet_id} payload encrypted using AES-256-CBC (IV: {enc_result['iv_hex'][:8]}...)",
                      packet_id=packet.packet_id, node_id=packet.source)

            # 3. FRAMING (Byte Stuffing or Character Count)
            chosen_framing = framing_override or self.framing_method
            packet.framing_method = chosen_framing
            frame_result = frame_payload(packet.encrypted_payload, method=chosen_framing)
            packet.framed_payload = frame_result["framed_payload"]
            packet.frame_metadata = frame_result
            packet.timestamps["framed"] = time.time()
            packet.status = "FRAMED"
            log_event("FRAMED", f"{packet.packet_id} framed via {chosen_framing} (Frame size: {frame_result['frame_size_bytes']} bytes)",
                      packet_id=packet.packet_id, node_id=packet.source)

            # 4. CRC-16 GENERATION
            crc_hex = CRC16CCITT.compute_hex(packet.framed_payload)
            packet.transmitted_crc = crc_hex
            log_event("CRC_GENERATED", f"{packet.packet_id} CRC-16-CCITT computed: 0x{crc_hex}",
                      packet_id=packet.packet_id, node_id=packet.source)

            # 5. ROUTING (Dijkstra Shortest Path)
            try:
                route_result = self.topology.find_route(packet.source, packet.destination)
                packet.route = route_result["path"]
                packet.hop_count = route_result["hop_count"]
                route_str = " -> ".join(packet.route)
                log_event("ROUTE_SELECTED", f"Route computed via Dijkstra: {route_str} (Cost: {route_result['total_cost']})",
                          packet_id=packet.packet_id, node_id=packet.source)
            except Exception as e:
                packet.status = "DROPPED - NO ROUTE"
                packet.drop_reason = f"Routing failure: {str(e)}"
                packet.drop_node = packet.source
                self.metrics.record_packet_drop("Routing Failure", packet.to_dict())
                log_event("ROUTE_FAILED", f"Routing failed for {packet.packet_id}: {str(e)}",
                          packet_id=packet.packet_id, node_id=packet.source, severity="ERROR")
                save_packet(packet.to_dict())
                self._record_completed_packet(packet)
                return packet.to_dict()

            # 6. LEAKY BUCKET CONGESTION CONTROL
            ingress_router = packet.route[1] if len(packet.route) > 1 else packet.source
            # Count sensor transmission into ingress node before admission/drop check
            self.metrics.record_packet_sent(packet.to_dict())
            pkt_admission_info = packet.to_dict()
            pkt_admission_info["ingress_router"] = ingress_router
            admission = self.leaky_bucket.admit_packet(pkt_admission_info)
            packet.timestamps["queued"] = time.time()

            if not admission["admitted"]:
                packet.status = "DROPPED - LEAKY BUCKET OVERFLOW"
                packet.drop_reason = admission["drop_reason"]
                packet.drop_node = ingress_router
                packet.timestamps["dropped"] = time.time()
                self.topology.nodes[ingress_router].record_drop()
                self.metrics.record_packet_drop("Leaky Bucket Overflow", packet.to_dict())
                log_event("LEAKY_BUCKET_DROP", f"Packet {packet.packet_id} DROPPED due to Leaky Bucket Overflow at {ingress_router}",
                          packet_id=packet.packet_id, node_id=ingress_router, severity="WARNING")
                save_packet(packet.to_dict())
                self._record_completed_packet(packet)
                return packet.to_dict()

            log_event("LEAKY_BUCKET_QUEUED", f"{packet.packet_id} admitted into Leaky Bucket queue (Occupancy: {admission['queue_size_after']}/{admission['capacity']}, State: {admission['congestion_level']})",
                      packet_id=packet.packet_id, node_id=ingress_router)

            packet.status = "IN_TRANSIT"
            packet.timestamps["transmitted"] = time.time()

            # 7. MULTI-HOP TRANSMISSION
            received_frame = packet.framed_payload
            simulated_channel_error = force_crc_error or self.next_packet_force_crc_error
            if simulated_channel_error:
                packet.error_injected = True
                self.next_packet_force_crc_error = False
                # Corrupt the frame bytes in the physical/data link layer during transit
                received_frame, err_info = CRC16CCITT.inject_error(received_frame)
                log_event("CHANNEL_NOISE_INJECTED", f"Artificial channel corruption injected into {packet.packet_id} frame at byte {err_info['corrupted_index']}",
                          packet_id=packet.packet_id, severity="WARNING")

            # Hop-by-hop traversal
            hop_time_accum = 0.0
            for i in range(len(packet.route) - 1):
                u = packet.route[i]
                v = packet.route[i + 1]
                edge_data = self.topology.graph.adj.get(u, {}).get(v, {"active": True, "delay_ms": 5})

                # Check for simulated link down
                if not edge_data.get("active", True):
                    packet.status = "DROPPED - LINK FAILURE"
                    packet.drop_reason = f"Simulated link failure on link ({u} - {v})"
                    packet.drop_node = u
                    packet.timestamps["dropped"] = time.time()
                    self.topology.nodes[u].record_drop()
                    self.metrics.record_packet_drop("Link Failure", packet.to_dict())
                    log_event("LINK_DROP", f"Packet {packet.packet_id} DROPPED at {u}: link to {v} is DOWN",
                              packet_id=packet.packet_id, node_id=u, severity="ERROR")
                    save_packet(packet.to_dict())
                    self._record_completed_packet(packet)
                    return packet.to_dict()

                # TTL check
                packet.ttl -= 1
                if packet.ttl <= 0:
                    packet.status = "DROPPED - TTL EXPIRED"
                    packet.drop_reason = "Time-To-Live (TTL) decremented to zero"
                    packet.drop_node = u
                    packet.timestamps["dropped"] = time.time()
                    self.topology.nodes[u].record_drop()
                    self.metrics.record_packet_drop("TTL Expired", packet.to_dict())
                    log_event("TTL_DROP", f"Packet {packet.packet_id} DROPPED at {u}: TTL expired",
                              packet_id=packet.packet_id, node_id=u, severity="WARNING")
                    save_packet(packet.to_dict())
                    self._record_completed_packet(packet)
                    return packet.to_dict()

                # Record hop
                self.topology.nodes[u].record_send()
                self.topology.nodes[v].record_receive()
                hop_delay = edge_data.get("delay_ms", 5)
                hop_time_accum += hop_delay

                hop_record = {
                    "hop_number": i + 1,
                    "from_node": u,
                    "to_node": v,
                    "ttl_remaining": packet.ttl,
                    "hop_delay_ms": hop_delay,
                    "timestamp": time.time()
                }
                packet.hops.append(hop_record)
                log_event("HOP_FORWARD", f"{packet.packet_id} forwarded {u} -> {v} (Hop {i+1}, TTL {packet.ttl})",
                          packet_id=packet.packet_id, node_id=u)

            # 8. CRC VERIFICATION AT DESTINATION (SERVER)
            server_node = packet.destination
            is_crc_valid, computed_crc = CRC16CCITT.verify(received_frame, packet.transmitted_crc)
            packet.received_crc = packet.transmitted_crc
            packet.recalculated_crc = computed_crc

            if not is_crc_valid:
                packet.status = "REJECTED - CRC ERROR"
                packet.crc_status = "ERROR DETECTED"
                packet.drop_reason = f"CRC-16 Mismatch: Frame corrupted (Transmitted 0x{packet.transmitted_crc} != Recalculated 0x{computed_crc})"
                packet.drop_node = server_node
                packet.timestamps["dropped"] = time.time()
                self.topology.nodes[server_node].record_drop()
                self.metrics.record_packet_drop("CRC Error", packet.to_dict())
                log_event("CRC_REJECTED", f"Server REJECTED {packet.packet_id}: CRC mismatch (0x{packet.transmitted_crc} vs 0x{computed_crc})",
                          packet_id=packet.packet_id, node_id=server_node, severity="ERROR")
                save_packet(packet.to_dict())
                self._record_completed_packet(packet)
                return packet.to_dict()

            packet.crc_status = "VALID"
            log_event("CRC_VERIFIED", f"Server verified CRC-16 for {packet.packet_id} (0x{computed_crc} matches)",
                      packet_id=packet.packet_id, node_id=server_node)

            # 9. UNFRAMING
            try:
                deframe_res = deframe_payload(received_frame, method=chosen_framing)
                extracted_ciphertext = deframe_res["reconstructed_payload"]
            except FramingError as fe:
                packet.status = "REJECTED - FRAMING ERROR"
                packet.drop_reason = f"Framing parse error: {str(fe)}"
                packet.drop_node = server_node
                self.metrics.record_packet_drop("Framing Error", packet.to_dict())
                log_event("FRAMING_ERROR", f"Framing deframe error for {packet.packet_id}: {str(fe)}",
                          packet_id=packet.packet_id, node_id=server_node, severity="ERROR")
                save_packet(packet.to_dict())
                self._record_completed_packet(packet)
                return packet.to_dict()

            # 10. DECRYPTION (AES-256-CBC)
            try:
                dec_res = AES256Manager.decrypt(extracted_ciphertext)
                recovered_plaintext = dec_res["recovered_plaintext"]
                packet.recovered_payload = recovered_plaintext
                log_event("DECRYPTED", f"Server decrypted {packet.packet_id} using AES-256-CBC key",
                          packet_id=packet.packet_id, node_id=server_node)
            except CryptoError as ce:
                packet.status = "REJECTED - DECRYPTION ERROR"
                packet.drop_reason = f"Decryption failure: {str(ce)}"
                packet.drop_node = server_node
                self.metrics.record_packet_drop("Decryption Error", packet.to_dict())
                log_event("DECRYPT_ERROR", f"Decryption failed for {packet.packet_id}: {str(ce)}",
                          packet_id=packet.packet_id, node_id=server_node, severity="ERROR")
                save_packet(packet.to_dict())
                self._record_completed_packet(packet)
                return packet.to_dict()

            # 11. SERVER DELIVERY & TELEMETRY UPDATE
            packet.status = "DELIVERED"
            packet.timestamps["delivered"] = time.time()
            total_delay = hop_time_accum

            try:
                parsed_data = json.loads(recovered_plaintext)
                src = packet.source
                if src in self.server_telemetry:
                    self.server_telemetry[src].update(parsed_data)
                    self.server_telemetry[src]["updated_at"] = time.strftime("%H:%M:%S")
                save_sensor_data(src, packet.packet_type, parsed_data)
            except Exception as ex:
                print(f"[Simulator] Error updating telemetry: {ex}")

            self.metrics.record_packet_delivery(packet.to_dict(), total_delay, packet.hop_count)
            log_event("PACKET_DELIVERED", f"Packet {packet.packet_id} successfully delivered to Central Server (Latency: {total_delay}ms, Hops: {packet.hop_count})",
                      packet_id=packet.packet_id, node_id=server_node)

            save_packet(packet.to_dict())
            self._record_completed_packet(packet)
            return packet.to_dict()

    def _record_completed_packet(self, packet: Packet):
        """Maintains ring buffer of recent packets for live UI updates."""
        d = packet.to_dict()
        self.recent_packets_list.insert(0, d)
        if len(self.recent_packets_list) > 100:
            self.recent_packets_list.pop()
        self.metrics.take_snapshot(self.leaky_bucket.get_status()["current_queue_size"])

    def generate_single_packet(
        self,
        sensor_id: str = "SOIL_1",
        force_crc_error: bool = False,
        framing_override: Optional[str] = None,
        priority: str = "NORMAL"
    ) -> Dict[str, Any]:
        """Generates and routes a single packet from specified sensor."""
        sensor_type = "SOIL"
        if "WEATHER" in sensor_id:
            sensor_type = "WEATHER"
        elif "IRRIG" in sensor_id:
            sensor_type = "IRRIGATION"

        pkt = Packet.create_from_sensor(sensor_type=sensor_type, sensor_id=sensor_id, priority=priority)
        return self.process_packet_lifecycle(pkt, force_crc_error=force_crc_error, framing_override=framing_override)

    def generate_batch(
        self,
        count: int = 10,
        sensor_id: Optional[str] = None,
        framing_override: Optional[str] = None,
        priority: str = "NORMAL"
    ) -> List[Dict[str, Any]]:
        """Generates multiple packets in quick succession to demonstrate queue behavior."""
        sensors = ["SOIL_1", "SOIL_2", "WEATHER_1", "WEATHER_2", "IRRIG_1"]
        results = []
        for _ in range(count):
            sid = sensor_id if sensor_id else random.choice(sensors)
            res = self.generate_single_packet(sid, framing_override=framing_override, priority=priority)
            results.append(res)
        return results

    def _simulation_worker(self, stop_event: threading.Event):
        """Background continuous packet generator."""
        sensors = ["SOIL_1", "SOIL_2", "WEATHER_1", "WEATHER_2", "IRRIG_1"]
        while not stop_event.is_set() and self.is_running:
            sid = random.choice(sensors)
            self.generate_single_packet(sid)
            interval = 1.0 / max(0.1, self.packet_rate_per_sec)
            if stop_event.wait(interval):
                break

    def start_simulation(self):
        if not self.is_running:
            self.is_running = True
            self._stop_event = threading.Event()
            self.simulation_thread = threading.Thread(
                target=self._simulation_worker, args=(self._stop_event,), daemon=True
            )
            self.simulation_thread.start()
            log_event("SIMULATION_START", f"Continuous simulation started at {self.packet_rate_per_sec} packets/sec", node_id="SERVER")

    def stop_simulation(self):
        if self.is_running:
            self.is_running = False
            self._stop_event.set()
            if self.simulation_thread and self.simulation_thread.is_alive():
                self.simulation_thread.join(timeout=1.0)
            log_event("SIMULATION_STOP", "Continuous simulation paused", node_id="SERVER")

    def reset(self):
        self.stop_simulation()
        with self.lock:
            self.packets.clear()
            self.recent_packets_list.clear()
            Packet.reset_counter()
            self.leaky_bucket.reset()
            self.leaky_bucket.set_parameters(capacity=10, leak_rate=2.0)
            self.packet_rate_per_sec = 1.0
            self.framing_method = "byte_stuffing"
            self.next_packet_force_crc_error = False
            self.metrics.reset()
            self.topology.reset()
            self.server_telemetry = {
                "SOIL_1": {"soil_moisture": 34.0, "soil_temperature": 28.0, "soil_ph": 6.5, "updated_at": "Never"},
                "SOIL_2": {"soil_moisture": 29.5, "soil_temperature": 27.2, "soil_ph": 6.8, "updated_at": "Never"},
                "WEATHER_1": {"temperature": 31.0, "humidity": 68.0, "rainfall": 2.0, "wind_speed": 7.5, "updated_at": "Never"},
                "WEATHER_2": {"temperature": 30.5, "humidity": 72.0, "rainfall": 0.0, "wind_speed": 6.0, "updated_at": "Never"},
                "IRRIG_1": {"water_level": 72.0, "valve_status": "CLOSED", "flow_rate": 0.0, "updated_at": "Never"}
            }
            log_event("SYSTEM_RESET", "Simulation reset to clean baseline", node_id="SERVER")

    def get_state(self) -> Dict[str, Any]:
        """Provides synchronized single source of truth across all frontend views."""
        with self.lock:
            bucket_status = self.leaky_bucket.get_status()
            node_queues = self.leaky_bucket.get_queue_counts_by_node()
            for node_id, node in self.topology.nodes.items():
                node.queue_size = node_queues.get(node_id, 0)
            metrics_summary = self.metrics.get_summary(bucket_status["current_queue_size"])
            return {
                "metrics": metrics_summary,
                "leaky_bucket": bucket_status,
                "topology": self.topology.to_dict(),
                "server_telemetry": self.server_telemetry,
                "is_running": self.is_running,
                "packet_rate": self.packet_rate_per_sec,
                "framing_method": self.framing_method,
                "recent_packets": self.recent_packets_list[:15],
                "charts_data": {
                    "labels": self.metrics.history_time,
                    "throughput_kbps": self.metrics.history_throughput_kbps,
                    "loss_percent": self.metrics.history_loss_pct,
                    "delivered": self.metrics.history_delivered,
                    "dropped": self.metrics.history_dropped,
                    "queue_occupancy": self.metrics.history_queue_occupancy
                }
            }
