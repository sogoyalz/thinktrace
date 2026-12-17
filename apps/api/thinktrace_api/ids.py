"""Time-ordered UUIDs (version 7, RFC 9562).

Python 3.12 has no uuid.uuid7, so this is a small local implementation: a 48-bit Unix time
in milliseconds, then the version and variant bits, then 74 random bits. Time-ordered keys
keep B-tree indexes compact, and ids sort roughly by creation time.
"""

from __future__ import annotations

import secrets
import time
import uuid

_MASK_48 = (1 << 48) - 1
_MASK_62 = (1 << 62) - 1


def uuid7(timestamp_ms: int | None = None) -> uuid.UUID:
    ms = (time.time_ns() // 1_000_000 if timestamp_ms is None else timestamp_ms) & _MASK_48
    rand = secrets.randbits(74)
    rand_a = rand >> 62  # 12 bits
    rand_b = rand & _MASK_62  # 62 bits
    value = (ms << 80) | (0x7 << 76) | (rand_a << 64) | (0b10 << 62) | rand_b
    return uuid.UUID(int=value)


def uuid7_timestamp_ms(value: uuid.UUID) -> int:
    return value.int >> 80
