"""
Tests for Data Link Layer Framing Algorithms:
- Byte stuffing and unstuffing
- Flag collision handling (Flag inside payload)
- Escape collision handling (Escape inside payload)
- Character count framing and deframing
- Error conditions and exceptions
"""

import pytest
from algorithms.framing import ByteStuffingFraming, CharacterCountFraming, FramingError, frame_payload, deframe_payload


def test_byte_stuffing_normal_payload():
    payload = "TEMP=32.5;HUM=68;PH=6.5"
    framed_res = ByteStuffingFraming.frame(payload)

    assert framed_res["method"] == "byte_stuffing"
    assert framed_res["framed_payload"].startswith("~")
    assert framed_res["framed_payload"].endswith("~")
    assert framed_res["stuffed_count"] == 0

    deframe_res = ByteStuffingFraming.deframe(framed_res["framed_payload"])
    assert deframe_res["is_valid"] is True
    assert deframe_res["reconstructed_payload"] == payload


def test_byte_stuffing_with_flag_in_payload():
    """Test 7 requirement: payload contains reserved FLAG character '~'."""
    payload = "SOIL_DATA~ZONE_1~PH=6.8"
    framed_res = ByteStuffingFraming.frame(payload)

    # The internal '~' must be escaped as '}^'
    assert "}^" in framed_res["framed_payload"]
    assert framed_res["stuffed_count"] == 2

    # Verify receiver accurately recovers original payload
    deframe_res = ByteStuffingFraming.deframe(framed_res["framed_payload"])
    assert deframe_res["reconstructed_payload"] == payload


def test_byte_stuffing_with_escape_in_payload():
    payload = "WEATHER}VAL}DATA"
    framed_res = ByteStuffingFraming.frame(payload)
    assert "}]" in framed_res["framed_payload"]

    deframe_res = ByteStuffingFraming.deframe(framed_res["framed_payload"])
    assert deframe_res["reconstructed_payload"] == payload


def test_byte_stuffing_mixed_escape_sequences():
    payload = "}~}^}]}}~EMPTY_CHECK"
    framed_res = ByteStuffingFraming.frame(payload)
    deframe_res = ByteStuffingFraming.deframe(framed_res["framed_payload"])
    assert deframe_res["reconstructed_payload"] == payload


def test_byte_stuffing_invalid_frame_missing_flags():
    with pytest.raises(FramingError):
        ByteStuffingFraming.deframe("CORRUPTED_FRAME_NO_FLAGS")


def test_character_count_framing():
    payload = "TEMP=31.2;RAIN=0.0"
    framed_res = CharacterCountFraming.frame(payload)

    assert framed_res["framed_payload"].startswith(f"{len(payload):04d}:")
    assert framed_res["framed_payload"].endswith(payload)

    deframe_res = CharacterCountFraming.deframe(framed_res["framed_payload"])
    assert deframe_res["is_valid"] is True
    assert deframe_res["reconstructed_payload"] == payload


def test_character_count_mismatch_error():
    # Artificially truncated payload
    corrupted_frame = "0020:SHORT"
    with pytest.raises(FramingError):
        CharacterCountFraming.deframe(corrupted_frame)
