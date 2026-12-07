"""
Comprehensive End-to-End Packet Lifecycle Tests
Validates all 8 specific test scenarios mandated by the project specification.
"""

import pytest
from network.simulator import NetworkSimulator
from algorithms.packet import Packet


@pytest.fixture(autouse=True)
def clean_simulator():
    sim = NetworkSimulator.get_instance()
    sim.reset()
    yield sim
    sim.reset()


def test_scenario_1_normal_transmission(clean_simulator):
    """
    TEST 1: Normal Transmission
    Generate exactly 1 packet.
    Expected:
    Sensor -> Route selected -> Leaky bucket accepts -> Multi-hop -> Server receives -> CRC passes -> Decrypt succeeds -> Delivered
    Generated = 1, Delivered = 1, Dropped = 0
    """
    sim = clean_simulator
    res = sim.generate_single_packet("SOIL_1")

    assert res["status"] == "DELIVERED"
    assert res["crc_status"] == "VALID"
    assert res["is_encrypted"] is True
    assert res["recovered_payload"] is not None

    state = sim.get_state()
    assert state["metrics"]["packets_generated"] == 1
    assert state["metrics"]["packets_delivered"] == 1
    assert state["metrics"]["packets_dropped"] == 0
    assert state["metrics"]["packet_loss_percent"] == 0.0


def test_scenario_2_crc_error_injection(clean_simulator):
    """
    TEST 2: CRC Error
    Generate 1 packet with injected error.
    Expected:
    CRC mismatch -> Packet rejected
    Generated = 1, Delivered = 0, CRC Errors = 1
    """
    sim = clean_simulator
    res = sim.generate_single_packet("SOIL_1", force_crc_error=True)

    assert res["status"] == "REJECTED - CRC ERROR"
    assert res["crc_status"] == "ERROR DETECTED"
    assert res["recovered_payload"] is None  # Must NOT decrypt corrupted frame!

    state = sim.get_state()
    assert state["metrics"]["packets_generated"] == 1
    assert state["metrics"]["packets_delivered"] == 0
    assert state["metrics"]["crc_errors"] == 1
    assert state["metrics"]["packets_dropped"] == 1


def test_scenario_3_leaky_bucket_overflow(clean_simulator):
    """
    TEST 3: Leaky Bucket Overflow
    Bucket Capacity = 3, Output Rate = 0.01 (very slow leak).
    Generate 10 packets rapidly.
    Expected:
    Some accepted, remaining overflow and drop. Dropped packets do not reach server.
    """
    sim = clean_simulator
    sim.leaky_bucket.set_parameters(capacity=3, leak_rate=0.01)

    results = sim.generate_batch(count=10, sensor_id="WEATHER_1")

    dropped_count = sum(1 for r in results if r["status"] == "DROPPED - LEAKY BUCKET OVERFLOW")
    delivered_count = sum(1 for r in results if r["status"] == "DELIVERED")

    assert dropped_count > 0
    assert delivered_count <= 3
    assert dropped_count + delivered_count == 10

    state = sim.get_state()
    assert state["metrics"]["drops_leaky_bucket"] == dropped_count
    assert state["metrics"]["packet_loss_percent"] > 0.0


def test_scenario_4_dynamic_routing_cost_change(clean_simulator):
    """
    TEST 4: Routing cost adaptation
    """
    sim = clean_simulator
    # Route for SOIL_1 initially:
    # SOIL_1 -> ROUTER_1 -> ROUTER_2 -> SERVER (cost: 1 + 2 + 1 = 4)
    # vs SOIL_1 -> ROUTER_3 -> SERVER (cost: 3 + 3 = 6)
    initial_route = sim.topology.find_route("SOIL_1", "SERVER")
    assert initial_route["path"] == ["SOIL_1", "ROUTER_1", "ROUTER_2", "SERVER"]

    # Make ROUTER_3 -> SERVER ultra cheap (cost 1) and SOIL_1 -> ROUTER_3 cheap (cost 1)
    sim.topology.update_link_cost("SOIL_1", "ROUTER_3", 1)
    sim.topology.update_link_cost("ROUTER_3", "SERVER", 1)

    # Now SOIL_1 -> ROUTER_3 -> SERVER is 1 + 1 = 2 (cheapest!)
    new_route = sim.topology.find_route("SOIL_1", "SERVER")
    assert new_route["path"] == ["SOIL_1", "ROUTER_3", "SERVER"]
    assert new_route["total_cost"] == 2


def test_scenario_5_multi_hop_traversal(clean_simulator):
    """
    TEST 5: Multi-hop
    Verify packet does not jump directly to server, and hop logs are recorded.
    """
    sim = clean_simulator
    res = sim.generate_single_packet("SOIL_1")

    assert len(res["route"]) >= 3
    assert len(res["hops"]) == len(res["route"]) - 1
    # Check intermediate nodes
    assert res["hops"][0]["from_node"] == "SOIL_1"
    assert res["hops"][-1]["to_node"] == "SERVER"
    # TTL decremented at each hop
    for hop in res["hops"]:
        assert hop["ttl_remaining"] < res["original_ttl"]


def test_scenario_6_encryption_integrity(clean_simulator):
    """
    TEST 6: Encryption
    Original != Encrypted, Recovered == Original.
    """
    sim = clean_simulator
    res = sim.generate_single_packet("WEATHER_2")

    assert res["original_payload"] != res["encrypted_payload"]
    assert res["recovered_payload"] == res["original_payload"]


def test_scenario_7_framing_byte_stuffing(clean_simulator):
    """
    TEST 7: Framing with byte stuffing
    """
    sim = clean_simulator
    res = sim.generate_single_packet("IRRIG_1", framing_override="byte_stuffing")

    assert res["framed_payload"].startswith("~")
    assert res["framed_payload"].endswith("~")
    assert res["status"] == "DELIVERED"


def test_scenario_8_ttl_expiration_and_encrypted_counter(clean_simulator):
    """
    TEST 8: TTL expiration drop & encrypted packets counter + bounded loss %.
    """
    sim = clean_simulator
    sim.generate_single_packet("SOIL_1")
    state_ok = sim.get_state()
    assert state_ok["metrics"]["encrypted_packets"] == 1

    low_ttl_pkt = Packet.create_from_sensor("SOIL", "SOIL_1", priority="HIGH")
    low_ttl_pkt.ttl = 1
    res = sim.process_packet_lifecycle(low_ttl_pkt)
    assert res["status"] == "DROPPED - TTL EXPIRED"
    assert res["priority"] == "HIGH"

    state = sim.get_state()
    assert state["metrics"]["drops_ttl_expired"] == 1
    assert 0.0 <= state["metrics"]["packet_loss_percent"] <= 100.0


def test_scenario_9_leaky_bucket_loss_percentage_bounded(clean_simulator):
    """
    Ensure overflow drops are counted in packets_sent so Packet Loss % stays in [0, 100].
    """
    sim = clean_simulator
    sim.leaky_bucket.set_parameters(capacity=3, leak_rate=0.01)
    sim.generate_batch(count=10, sensor_id="SOIL_1")
    state = sim.get_state()
    assert state["metrics"]["packets_sent"] == 10
    assert state["metrics"]["packets_delivered"] == 3
    assert state["metrics"]["packets_dropped"] == 7
    assert state["metrics"]["packet_loss_percent"] == 70.0
    assert state["topology"]["nodes"][5]["queue_size"] == 3  # ROUTER_1 queue size synced
