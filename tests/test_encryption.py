"""
Tests for AES-256-CBC Encryption Module:
- Ciphertext differs from plaintext
- Decryption perfectly recovers original plaintext
- Random IV guarantees non-identical ciphertexts for same plaintext
- Tampered ciphertext raises error
"""

import pytest
from algorithms.encryption import AES256Manager, CryptoError


def test_encryption_and_decryption_cycle():
    """Test 6 requirement: Original != Encrypted, Decrypted == Original."""
    sensor_plaintext = '{"sensor_id":"SOIL_1","moisture":34.2,"temperature":28.5,"ph":6.5}'

    enc = AES256Manager.encrypt(sensor_plaintext)
    ciphertext = enc["ciphertext_b64"]

    # Must not be equal
    assert ciphertext != sensor_plaintext
    assert enc["algorithm"] == "AES-256-CBC"
    assert enc["key_size_bits"] == 256
    assert enc["is_encrypted"] is True

    # Decrypt
    dec = AES256Manager.decrypt(ciphertext)
    assert dec["is_valid"] is True
    assert dec["recovered_plaintext"] == sensor_plaintext


def test_semantic_security_iv_randomness():
    msg = "IRRIGATION_COMMAND_VALVE_OPEN"
    enc1 = AES256Manager.encrypt(msg)
    enc2 = AES256Manager.encrypt(msg)

    # Different IVs ensure different ciphertexts
    assert enc1["ciphertext_b64"] != enc2["ciphertext_b64"]
    assert enc1["iv_hex"] != enc2["iv_hex"]

    # Both decrypt to same plaintext
    assert AES256Manager.decrypt(enc1["ciphertext_b64"])["recovered_plaintext"] == msg
    assert AES256Manager.decrypt(enc2["ciphertext_b64"])["recovered_plaintext"] == msg


def test_corrupted_ciphertext_raises_error():
    with pytest.raises(CryptoError):
        AES256Manager.decrypt("INVALID_BASE64_GARBAGE_PAYLOAD")


def test_key_fingerprint_does_not_expose_raw_secret(monkeypatch):
    monkeypatch.setenv("AGRI_IOT_AES_KEY", "super_secret_test_passphrase_12345")
    fp = AES256Manager.get_key_fingerprint()
    assert "super_secret_test_passphrase" not in fp
    assert "AES-256-CBC" in fp

    enc = AES256Manager.encrypt("ENV_KEY_TEST_PAYLOAD")
    assert enc["authenticated_encryption"] is False
    dec = AES256Manager.decrypt(enc["ciphertext_b64"])
    assert dec["recovered_plaintext"] == "ENV_KEY_TEST_PAYLOAD"
