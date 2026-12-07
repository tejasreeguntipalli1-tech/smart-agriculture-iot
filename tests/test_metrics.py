"""
Tests for Network Metrics Engine:
- Exact mathematical verification of Packet Loss %
- Exact mathematical verification of Throughput
- Average Delay and Hop Count accounting
"""

import time
import pytest
from algorithms.metrics import NetworkMetricsEngine


def test_packet_loss_calculation():
    """Test 8 requirement: mathematical verification of packet loss."""
    metrics = NetworkMetricsEngine()

    # 10 packets sent, 3 dropped
    for i in range(10):
        metrics.record_packet_sent({"packet_size": 100})

    for i in range(3):
        metrics.record_packet_drop("Leaky Bucket Overflow")

    # Packet Loss % = (3 / 10) * 100 = 30.0%
    assert metrics.get_packet_loss_percent() == 30.0


def test_throughput_calculation():
    metrics = NetworkMetricsEngine()
    # Mock start time to exactly 2.0 seconds ago
    metrics.simulation_start_time = time.time() - 2.0

    # Deliver 2 packets of 250 bytes each = 500 bytes = 4000 bits
    for _ in range(2):
        metrics.record_packet_delivery({"packet_size": 250}, delay_ms=10.0, hop_count=3)

    tp = metrics.get_throughput()
    # 4000 bits / ~2.0 seconds ~ 2000 bps
    assert tp["delivered_bits"] == 4000
    assert 1800 <= tp["throughput_bps"] <= 2200
    assert metrics.get_average_hop_count() == 3.0
    assert metrics.get_average_delay_ms() == 10.0
