"""
Framing Algorithms Module
Implements two standard Data Link Layer framing techniques:
1. Byte / Character Stuffing (HDLC / PPP style)
2. Character Count Framing
"""

from typing import Tuple, Dict, Any


class FramingError(Exception):
    """Exception raised when frame format or verification fails."""
    pass


class ByteStuffingFraming:
    """
    Byte / Character Stuffing implementation (RFC 1662 / HDLC style).
    - FLAG delimiter: '~' (0x7E)
    - ESCAPE delimiter: '}' (0x7D)
    - Escaped FLAG: '}' + '^' (0x7E ^ 0x20 = 0x5E)
    - Escaped ESC:  '}' + ']' (0x7D ^ 0x20 = 0x5D)
    """
    FLAG = '~'
    ESC = '}'
    FLAG_STUFFED = '}^'
    ESC_STUFFED = '}]'

    @classmethod
    def frame(cls, payload: str) -> Dict[str, Any]:
        """
        Takes raw payload string and encloses it in FLAGs with proper character stuffing.
        Returns detailed framing metadata.
        """
        stuffed_chars = []
        stuffing_events = []
        
        for idx, ch in enumerate(payload):
            if ch == cls.FLAG:
                stuffed_chars.append(cls.FLAG_STUFFED)
                stuffing_events.append({
                    "original_index": idx,
                    "character": ch,
                    "stuffed_as": cls.FLAG_STUFFED,
                    "reason": "FLAG collision avoidance"
                })
            elif ch == cls.ESC:
                stuffed_chars.append(cls.ESC_STUFFED)
                stuffing_events.append({
                    "original_index": idx,
                    "character": ch,
                    "stuffed_as": cls.ESC_STUFFED,
                    "reason": "ESC collision avoidance"
                })
            else:
                stuffed_chars.append(ch)

        stuffed_body = "".join(stuffed_chars)
        framed = f"{cls.FLAG}{stuffed_body}{cls.FLAG}"

        return {
            "method": "byte_stuffing",
            "original_payload": payload,
            "framed_payload": framed,
            "frame_size_bytes": len(framed.encode('utf-8')),
            "stuffed_count": len(stuffing_events),
            "stuffing_events": stuffing_events,
            "delimiter": cls.FLAG,
            "escape_char": cls.ESC
        }

    @classmethod
    def deframe(cls, frame_str: str) -> Dict[str, Any]:
        """
        Unstuffs the frame and extracts the original payload.
        Raises FramingError if delimiters are missing or invalid escape sequences exist.
        """
        if not frame_str.startswith(cls.FLAG) or not frame_str.endswith(cls.FLAG) or len(frame_str) < 2:
            raise FramingError("Frame missing valid start or end FLAG delimiters (~)")

        inner = frame_str[1:-1]
        unstuffed = []
        i = 0
        unstuffing_events = []

        while i < len(inner):
            ch = inner[i]
            if ch == cls.ESC:
                if i + 1 >= len(inner):
                    raise FramingError("Dangling escape character at end of frame payload")
                next_ch = inner[i + 1]
                if next_ch == '^':
                    unstuffed.append(cls.FLAG)
                    unstuffing_events.append({"stuffed": cls.FLAG_STUFFED, "recovered": cls.FLAG})
                    i += 2
                elif next_ch == ']':
                    unstuffed.append(cls.ESC)
                    unstuffing_events.append({"stuffed": cls.ESC_STUFFED, "recovered": cls.ESC})
                    i += 2
                else:
                    raise FramingError(f"Invalid escape sequence: {cls.ESC}{next_ch}")
            elif ch == cls.FLAG:
                raise FramingError("Unescaped FLAG character discovered inside frame payload")
            else:
                unstuffed.append(ch)
                i += 1

        recovered = "".join(unstuffed)
        return {
            "method": "byte_stuffing",
            "reconstructed_payload": recovered,
            "frame_length": len(frame_str),
            "unstuffed_count": len(unstuffing_events),
            "is_valid": True
        }


class CharacterCountFraming:
    """
    Character Count Framing implementation.
    Frame header contains the total length of the frame payload as a 4-digit zero-padded number,
    followed by a colon delimiter and the actual data.
    Format: [4-digit-len]:[Payload]
    Example: 0019:TEMP=32.5;HUM=68
    """
    HEADER_LEN = 5  # 4 digits + ':'

    @classmethod
    def frame(cls, payload: str) -> Dict[str, Any]:
        """
        Frames payload with character count header.
        """
        count = len(payload)
        if count > 9999:
            raise FramingError(f"Payload length {count} exceeds 4-digit character count header maximum (9999)")
        framed = f"{count:04d}:{payload}"
        return {
            "method": "character_count",
            "original_payload": payload,
            "framed_payload": framed,
            "frame_size_bytes": len(framed.encode('utf-8')),
            "header_count": count,
            "header_format": "NNNN:PAYLOAD"
        }

    @classmethod
    def deframe(cls, frame_str: str) -> Dict[str, Any]:
        """
        Validates character count header and extracts payload.
        """
        if len(frame_str) < cls.HEADER_LEN:
            raise FramingError("Frame length shorter than minimum header size")

        header_part = frame_str[:4]
        delim = frame_str[4]
        if delim != ':':
            raise FramingError("Invalid character count framing: missing ':' delimiter")

        try:
            expected_count = int(header_part)
        except ValueError:
            raise FramingError(f"Invalid non-numeric character count header: '{header_part}'")

        payload = frame_str[cls.HEADER_LEN:]
        if len(payload) != expected_count:
            raise FramingError(
                f"Character count mismatch: header expects {expected_count} characters, "
                f"but received {len(payload)} characters."
            )

        return {
            "method": "character_count",
            "reconstructed_payload": payload,
            "frame_length": len(frame_str),
            "is_valid": True
        }


def frame_payload(payload: str, method: str = "byte_stuffing") -> Dict[str, Any]:
    """Factory helper to frame payload using chosen method."""
    if method == "character_count":
        return CharacterCountFraming.frame(payload)
    return ByteStuffingFraming.frame(payload)


def deframe_payload(frame_str: str, method: str = "byte_stuffing") -> Dict[str, Any]:
    """Factory helper to deframe payload using chosen method."""
    if method == "character_count":
        return CharacterCountFraming.deframe(frame_str)
    return ByteStuffingFraming.deframe(frame_str)
