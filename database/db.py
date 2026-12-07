"""
SQLite Database Storage Module
Stores actual simulation events, packets, nodes, metrics, and transmission hops.
Ensures persistent records without fabricated values.
"""

import sqlite3
import os
import json
import time
from contextlib import closing
from typing import Dict, Any, List, Optional


DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "simulation.db")


def get_db_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=10.0)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initializes the database schema."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with closing(get_db_connection()) as conn:
        cursor = conn.cursor()

        # Nodes table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS nodes (
            node_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            node_type TEXT NOT NULL,
            ip_address TEXT NOT NULL,
            status TEXT NOT NULL,
            packets_sent INTEGER DEFAULT 0,
            packets_received INTEGER DEFAULT 0,
            packets_dropped INTEGER DEFAULT 0,
            queue_size INTEGER DEFAULT 0
        )
        """)

        # Sensor Data table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS sensor_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sensor_id TEXT NOT NULL,
            sensor_type TEXT NOT NULL,
            reading_json TEXT NOT NULL,
            created_at REAL NOT NULL
        )
        """)

        # Packets table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS packets (
            packet_id TEXT PRIMARY KEY,
            source TEXT NOT NULL,
            destination TEXT NOT NULL,
            packet_type TEXT NOT NULL,
            sequence_number INTEGER NOT NULL,
            priority TEXT NOT NULL,
            ttl INTEGER NOT NULL,
            packet_size INTEGER NOT NULL,
            original_payload TEXT NOT NULL,
            encrypted_payload TEXT,
            is_encrypted INTEGER DEFAULT 0,
            framing_method TEXT NOT NULL,
            framed_payload TEXT,
            transmitted_crc TEXT,
            received_crc TEXT,
            recalculated_crc TEXT,
            crc_status TEXT,
            route_json TEXT,
            hop_count INTEGER DEFAULT 0,
            status TEXT NOT NULL,
            drop_reason TEXT,
            drop_node TEXT,
            recovered_payload TEXT,
            error_injected INTEGER DEFAULT 0,
            created_at REAL NOT NULL,
            delivered_at REAL
        )
        """)

        # Transmissions / Hop table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS transmissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            packet_id TEXT NOT NULL,
            hop_number INTEGER NOT NULL,
            from_node TEXT NOT NULL,
            to_node TEXT NOT NULL,
            ttl_remaining INTEGER NOT NULL,
            queue_status TEXT,
            timestamp REAL NOT NULL
        )
        """)

        # Packet Events table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS packet_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            packet_id TEXT,
            event_type TEXT NOT NULL,
            node_id TEXT,
            description TEXT NOT NULL,
            severity TEXT DEFAULT 'INFO',
            timestamp REAL NOT NULL,
            timestamp_str TEXT NOT NULL
        )
        """)

        # Network Metrics snapshot table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS network_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            packets_generated INTEGER,
            packets_sent INTEGER,
            packets_delivered INTEGER,
            packets_dropped INTEGER,
            packet_loss_percent REAL,
            throughput_bps REAL,
            throughput_kbps REAL,
            average_delay_ms REAL,
            average_hop_count REAL,
            crc_errors INTEGER,
            encrypted_packets INTEGER,
            recorded_at REAL NOT NULL
        )
        """)

        # Simulation runs table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS simulation_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_name TEXT NOT NULL,
            started_at REAL NOT NULL,
            ended_at REAL,
            config_json TEXT,
            summary_json TEXT
        )
        """)

        conn.commit()


def save_packet(pkt_dict: Dict[str, Any]):
    """Saves or updates a packet in the SQLite database."""
    try:
        with closing(get_db_connection()) as conn:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT OR REPLACE INTO packets (
                packet_id, source, destination, packet_type, sequence_number,
                priority, ttl, packet_size, original_payload, encrypted_payload,
                is_encrypted, framing_method, framed_payload, transmitted_crc,
                received_crc, recalculated_crc, crc_status, route_json, hop_count,
                status, drop_reason, drop_node, recovered_payload, error_injected,
                created_at, delivered_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                pkt_dict.get("packet_id"),
                pkt_dict.get("source"),
                pkt_dict.get("destination"),
                pkt_dict.get("packet_type"),
                pkt_dict.get("sequence_number", 0),
                pkt_dict.get("priority", "NORMAL"),
                pkt_dict.get("ttl", 16),
                pkt_dict.get("packet_size", 64),
                pkt_dict.get("original_payload", ""),
                pkt_dict.get("encrypted_payload"),
                1 if pkt_dict.get("is_encrypted") else 0,
                pkt_dict.get("framing_method", "byte_stuffing"),
                pkt_dict.get("framed_payload"),
                pkt_dict.get("transmitted_crc"),
                pkt_dict.get("received_crc"),
                pkt_dict.get("recalculated_crc"),
                pkt_dict.get("crc_status"),
                json.dumps(pkt_dict.get("route", [])),
                pkt_dict.get("hop_count", 0),
                pkt_dict.get("status", "CREATED"),
                pkt_dict.get("drop_reason"),
                pkt_dict.get("drop_node"),
                pkt_dict.get("recovered_payload"),
                1 if pkt_dict.get("error_injected") else 0,
                pkt_dict.get("timestamps", {}).get("created", time.time()),
                pkt_dict.get("timestamps", {}).get("delivered")
            ))
            conn.commit()
    except Exception as e:
        print(f"[DB Error] save_packet: {e}")


def log_event(event_type: str, description: str, packet_id: Optional[str] = None, node_id: Optional[str] = None, severity: str = "INFO"):
    """Logs an actual network event to the SQLite database."""
    now = time.time()
    now_str = time.strftime("%H:%M:%S")
    try:
        with closing(get_db_connection()) as conn:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO packet_events (packet_id, event_type, node_id, description, severity, timestamp, timestamp_str)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (packet_id, event_type, node_id, description, severity, now, now_str))
            conn.commit()
    except Exception as e:
        print(f"[DB Error] log_event: {e}")


def get_recent_events(limit: int = 50) -> List[Dict[str, Any]]:
    try:
        with closing(get_db_connection()) as conn:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT * FROM packet_events ORDER BY id DESC LIMIT ?
            """, (limit,))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    except Exception:
        return []


def get_all_packets_db(limit: int = 100) -> List[Dict[str, Any]]:
    try:
        with closing(get_db_connection()) as conn:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT * FROM packets ORDER BY rowid DESC LIMIT ?
            """, (limit,))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    except Exception:
        return []


def save_sensor_data(sensor_id: str, sensor_type: str, reading: Dict[str, Any]) -> int:
    """Persists real agricultural sensor telemetry into SQLite database."""
    now = time.time()
    try:
        with closing(get_db_connection()) as conn:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO sensor_data (sensor_id, sensor_type, reading_json, created_at)
            VALUES (?, ?, ?, ?)
            """, (sensor_id, sensor_type, json.dumps(reading), now))
            conn.commit()
            return cursor.lastrowid
    except Exception as e:
        print(f"[DB Error] save_sensor_data: {e}")
        return -1


def get_recent_sensor_data(limit: int = 50) -> List[Dict[str, Any]]:
    """Retrieves recent sensor telemetry readings with parsed JSON payload."""
    try:
        with closing(get_db_connection()) as conn:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT id, sensor_id, sensor_type, reading_json, created_at
            FROM sensor_data
            ORDER BY id DESC
            LIMIT ?
            """, (limit,))
            rows = cursor.fetchall()
            results = []
            for r in rows:
                item = dict(r)
                try:
                    item["reading"] = json.loads(item["reading_json"])
                except Exception:
                    item["reading"] = {}
                item["timestamp_str"] = time.strftime("%H:%M:%S", time.localtime(item["created_at"]))
                results.append(item)
            return results
    except Exception as e:
        print(f"[DB Error] get_recent_sensor_data: {e}")
        return []

