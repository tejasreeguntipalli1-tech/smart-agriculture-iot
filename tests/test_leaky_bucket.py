"""
Tests for Leaky Bucket Congestion Control Module:
- Capacity management
- Packet admission within capacity
- Queue overflow and drop when capacity exceeded
- Timed leak rate drain
"""

import time
import pytest
from algorithms.leaky_bucket import LeakyBucket


def test_leaky_bucket_admission_and_overflow():
    """Test 3 requirement: Capacity = 3, generate > 3 packets rapidly."""
    bucket = LeakyBucket(capacity=3, leak_rate=1.0)
    now = 1000.0  # Simulated frozen time

    # Packet 1
    res1 = bucket.admit_packet({"packet_id": "P1"}, current_time=now)
    assert res1["admitted"] is True
    assert res1["queue_size_after"] == 1

    # Packet 2
    res2 = bucket.admit_packet({"packet_id": "P2"}, current_time=now)
    assert res2["admitted"] is True
    assert res2["queue_size_after"] == 2

    # Packet 3
    res3 = bucket.admit_packet({"packet_id": "P3"}, current_time=now)
    assert res3["admitted"] is True
    assert res3["queue_size_after"] == 3

    # Packet 4 (Bucket full -> must drop!)
    res4 = bucket.admit_packet({"packet_id": "P4"}, current_time=now)
    assert res4["admitted"] is False
    assert res4["status"] == "DROPPED - LEAKY BUCKET OVERFLOW"
    assert res4["congestion_level"] == "OVERFLOW"
    assert bucket.total_dropped == 1


def test_leaky_bucket_timed_drain():
    bucket = LeakyBucket(capacity=5, leak_rate=2.0)
    t0 = 1000.0

    # Fill 4 packets
    for i in range(4):
        bucket.admit_packet({"packet_id": f"P{i}"}, current_time=t0)
    assert len(bucket.queue) == 4

    # Advance time by 1.0 second -> leak_rate is 2.0 pkts/sec -> 2 packets leaked
    t1 = t0 + 1.0
    bucket._leak_accrued(current_time=t1)
    assert len(bucket.queue) == 2

    # Advance another 1.0 second -> remaining 2 packets leak
    t2 = t1 + 1.0
    bucket._leak_accrued(current_time=t2)
    assert len(bucket.queue) == 0


def test_leaky_bucket_no_idle_credit_accumulation():
    """Verify that idle periods do not accumulate leak credits to flush subsequent bursts."""
    bucket = LeakyBucket(capacity=5, leak_rate=2.0)
    t0 = 1000.0

    # Let 100 seconds pass while empty
    bucket._leak_accrued(current_time=t0 + 100.0)
    assert len(bucket.queue) == 0

    # Admit 4 packets at t = 1100.0 (burst arrival)
    t_burst = t0 + 100.0
    for i in range(4):
        res = bucket.admit_packet({"packet_id": f"BURST_{i}"}, current_time=t_burst)
        assert res["admitted"] is True

    # Queue must contain all 4 packets, not flushed immediately!
    assert len(bucket.queue) == 4
    status = bucket.get_status(current_time=t_burst)
    assert status["current_queue_size"] == 4

    # Now advance 1 second -> exactly 2 packets leak
    bucket._leak_accrued(current_time=t_burst + 1.0)
    assert len(bucket.queue) == 2


def test_leaky_bucket_reconfigure_and_reset():
    """Verify set_parameters and reset correctly clear or update state."""
    bucket = LeakyBucket(capacity=5, leak_rate=2.0)
    bucket.admit_packet({"packet_id": "P1"}, current_time=100.0)
    assert len(bucket.queue) == 1

    bucket.set_parameters(capacity=8, leak_rate=4.0)
    assert bucket.capacity == 8
    assert bucket.leak_rate == 4.0

    bucket.reset()
    assert len(bucket.queue) == 0
    assert bucket.total_arrived == 0
    assert bucket.total_leaked == 0
    assert bucket.total_dropped == 0

