"""
Network Security / Encryption Module
Implements real AES-256-CBC symmetric encryption using the Python 'cryptography' library.
Provides:
- AES-256 Key management via environment variable or secure runtime generation
- PKCS7 padding / unpadding
- Encryption (Plaintext -> Ciphertext)
- Decryption (Ciphertext -> Plaintext after PKCS7 unpadding)
- Cryptographic metadata for educational inspection

Security Note:
AES-256-CBC provides confidentiality via a 256-bit key and random 128-bit IVs,
but CBC mode alone without a MAC (e.g., HMAC-SHA256 or AES-GCM) does NOT
provide cryptographic authenticated integrity against arbitrary active tampering.
"""

import os
import base64
import hashlib
from typing import Dict, Any, Optional
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.backends import default_backend


class CryptoError(Exception):
    """Exception raised on encryption/decryption failures."""
    pass


class AES256Manager:
    """
    Real AES-256-CBC Cipher Manager.
    Uses 256-bit (32-byte) key and 128-bit (16-byte) Initialization Vector (IV).
    Reads optional AGRI_IOT_AES_KEY from environment; otherwise generates an
    ephemeral cryptographically random 256-bit key in memory for the session.
    """
    _RUNTIME_KEY: Optional[bytes] = None

    @classmethod
    def _get_key(cls) -> bytes:
        env_key = os.environ.get("AGRI_IOT_AES_KEY")
        if env_key:
            # Derive an exact 32-byte (256-bit) key via SHA-256 from configured secret
            return hashlib.sha256(env_key.encode("utf-8")).digest()
        if cls._RUNTIME_KEY is None:
            cls._RUNTIME_KEY = os.urandom(32)
        return cls._RUNTIME_KEY

    @classmethod
    def get_key_fingerprint(cls) -> str:
        """Returns non-sensitive key identifier for UI verification."""
        source = "env:AGRI_IOT_AES_KEY" if os.environ.get("AGRI_IOT_AES_KEY") else "ephemeral-runtime-urandom"
        return f"AES-256-CBC (32 bytes, source={source})"

    @classmethod
    def encrypt(cls, plaintext: str) -> Dict[str, Any]:
        """
        Encrypts plaintext string using AES-256-CBC with PKCS7 padding.
        Returns ciphertext as base64 string and metadata.
        """
        if not isinstance(plaintext, str):
            raise CryptoError("Plaintext must be a string")
        try:
            data_bytes = plaintext.encode('utf-8')
            
            # PKCS7 padding to 128-bit block size (16 bytes)
            padder = padding.PKCS7(128).padder()
            padded_data = padder.update(data_bytes) + padder.finalize()

            # Random 16-byte IV for semantic security
            iv = os.urandom(16)

            cipher = Cipher(
                algorithms.AES(cls._get_key()),
                modes.CBC(iv),
                backend=default_backend()
            )
            encryptor = cipher.encryptor()
            ciphertext = encryptor.update(padded_data) + encryptor.finalize()

            # Combine IV + ciphertext and base64 encode
            combined = iv + ciphertext
            b64_cipher = base64.b64encode(combined).decode('ascii')

            return {
                "algorithm": "AES-256-CBC",
                "key_size_bits": 256,
                "block_size_bytes": 16,
                "padding": "PKCS7",
                "authenticated_encryption": False,
                "iv_hex": iv.hex(),
                "ciphertext_b64": b64_cipher,
                "plaintext_length": len(data_bytes),
                "padded_length": len(padded_data),
                "is_encrypted": True
            }
        except CryptoError:
            raise
        except Exception as e:
            raise CryptoError(f"Encryption failed: {str(e)}")

    @classmethod
    def decrypt(cls, ciphertext_b64: str) -> Dict[str, Any]:
        """
        Decrypts base64 encoded IV+ciphertext string.
        Recovers original plaintext after PKCS7 unpadding.
        """
        if not isinstance(ciphertext_b64, str) or not ciphertext_b64.strip():
            raise CryptoError("Ciphertext must be a non-empty base64 string")
        try:
            combined = base64.b64decode(ciphertext_b64.encode('ascii'), validate=True)
            if len(combined) < 32 or (len(combined) - 16) % 16 != 0:
                raise CryptoError("Invalid ciphertext length for AES-256-CBC (must be IV + 16-byte blocks)")

            iv = combined[:16]
            ciphertext = combined[16:]

            cipher = Cipher(
                algorithms.AES(cls._get_key()),
                modes.CBC(iv),
                backend=default_backend()
            )
            decryptor = cipher.decryptor()
            padded_data = decryptor.update(ciphertext) + decryptor.finalize()

            # PKCS7 unpadding
            unpadder = padding.PKCS7(128).unpadder()
            data_bytes = unpadder.update(padded_data) + unpadder.finalize()
            plaintext = data_bytes.decode('utf-8')

            return {
                "recovered_plaintext": plaintext,
                "algorithm": "AES-256-CBC",
                "decryption_status": "SUCCESS",
                "is_valid": True
            }
        except CryptoError:
            raise
        except Exception as e:
            raise CryptoError(f"Decryption failed: {str(e)}")
