"""
Cyclic Redundancy Check (CRC) Module
Implements standard CRC-16-CCITT (Polynomial: 0x1021, x^16 + x^12 + x^5 + 1)
Supports:
- Checksum generation
- Verification
- Bit/byte-level error injection
- Bitwise calculation steps for pedagogical demonstration
"""

from typing import Dict, Any, Tuple


class CRC16CCITT:
    """
    CRC-16-CCITT implementation.
    Standard Polynomial: 0x1021 (x^16 + x^12 + x^5 + 1)
    Initial Value: 0xFFFF
    Final XOR: 0x0000
    """
    POLYNOMIAL = 0x1021
    INIT_VALUE = 0xFFFF
    POLY_NAME = "CRC-16-CCITT (x^16 + x^12 + x^5 + 1)"

    @classmethod
    def compute(cls, data: bytes) -> int:
        """
        Computes 16-bit CRC integer using bit-by-bit polynomial division.
        """
        crc = cls.INIT_VALUE
        for byte in data:
            crc ^= (byte << 8)
            for _ in range(8):
                if crc & 0x8000:
                    crc = ((crc << 1) ^ cls.POLYNOMIAL) & 0xFFFF
                else:
                    crc = (crc << 1) & 0xFFFF
        return crc & 0xFFFF

    @classmethod
    def compute_hex(cls, data_str: str) -> str:
        """
        Computes CRC-16 on UTF-8 string data and returns 4-character hex string (e.g. '4F2A').
        """
        data_bytes = data_str.encode('utf-8')
        crc_int = cls.compute(data_bytes)
        return f"{crc_int:04X}"

    @classmethod
    def verify(cls, data_str: str, expected_crc_hex: str) -> Tuple[bool, str]:
        """
        Recalculates CRC and compares with expected hex string.
        Returns (is_valid, calculated_crc_hex).
        """
        computed_hex = cls.compute_hex(data_str)
        is_valid = (computed_hex.upper() == expected_crc_hex.upper())
        return is_valid, computed_hex

    @classmethod
    def inject_error(cls, data_str: str, bit_position: int = 0) -> Tuple[str, Dict[str, Any]]:
        """
        Flips a bit or alters a byte in the data string to simulate channel noise.
        """
        if not data_str:
            return "X", {"corrupted_index": 0, "original_char": "", "corrupted_char": "X"}

        chars = list(data_str)
        # Flip a character roughly in the middle or target index
        idx = min(len(chars) // 2, len(chars) - 1)
        orig = chars[idx]
        # Invert least significant bit of ascii char
        corrupted = chr(ord(orig) ^ 0x01)
        chars[idx] = corrupted
        corrupted_str = "".join(chars)

        return corrupted_str, {
            "corrupted_index": idx,
            "original_char": orig,
            "corrupted_char": corrupted,
            "original_ord": ord(orig),
            "corrupted_ord": ord(corrupted),
            "type": "Bit-flip error injected"
        }

    @classmethod
    def get_division_sample(cls, sample_text: str = "IOT") -> Dict[str, Any]:
        """
        Generates illustrative step-by-step binary states for educational display.
        """
        sample_bytes = sample_text.encode('utf-8')
        steps = []
        crc = cls.INIT_VALUE
        for b_idx, byte in enumerate(sample_bytes):
            crc ^= (byte << 8)
            for bit_i in range(8):
                msb = bool(crc & 0x8000)
                if msb:
                    crc = ((crc << 1) ^ cls.POLYNOMIAL) & 0xFFFF
                else:
                    crc = (crc << 1) & 0xFFFF
                if bit_i == 0 or bit_i == 7:
                    steps.append({
                        "byte_idx": b_idx,
                        "byte_val": hex(byte),
                        "bit_idx": bit_i,
                        "msb_was_set": msb,
                        "current_crc_hex": f"0x{crc:04X}",
                        "current_crc_bin": f"{crc:016b}"
                    })

        return {
            "polynomial_hex": f"0x{cls.POLYNOMIAL:04X}",
            "polynomial_name": cls.POLY_NAME,
            "sample_input": sample_text,
            "final_crc": f"0x{crc:04X}",
            "steps": steps[:8]  # sample of steps for UI demonstration
        }
