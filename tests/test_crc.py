"""
Tests for CRC-16-CCITT Error Detection Module:
- Calculation correctness
- Verification of intact payloads
- Bit flip error detection
- Error injection simulation
"""

import pytest
from algorithms.crc import CRC16CCITT


def test_crc_calculation_and_verification():
    data = "~TEMP=32.5;HUM=68;PH=6.5~"
    crc_hex = CRC16CCITT.compute_hex(data)

    assert len(crc_hex) == 4
    is_valid, computed_crc = CRC16CCITT.verify(data, crc_hex)
    assert is_valid is True
    assert computed_crc == crc_hex


def test_crc_error_injection_and_detection():
    """Test 2 requirement: CRC mismatch upon error injection."""
    original_frame = "~CIPHERTEXT_PAYLOAD_SOIL_001~"
    original_crc = CRC16CCITT.compute_hex(original_frame)

    # Invert a bit to simulate channel interference
    corrupted_frame, err_meta = CRC16CCITT.inject_error(original_frame)
    assert corrupted_frame != original_frame
    assert err_meta["original_char"] != err_meta["corrupted_char"]

    # Recalculate CRC on the receiver side
    is_valid, recalculated_crc = CRC16CCITT.verify(corrupted_frame, original_crc)

    assert is_valid is False
    assert recalculated_crc != original_crc


def test_crc_division_steps_trace():
    steps_data = CRC16CCITT.get_division_sample("TEST")
    assert "polynomial_hex" in steps_data
    assert steps_data["polynomial_hex"] == "0x1021"
    assert len(steps_data["steps"]) > 0
