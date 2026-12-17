from __future__ import annotations

import time
import uuid

from thinktrace_api.ids import uuid7, uuid7_timestamp_ms


def test_uuid7_has_version_and_variant() -> None:
    value = uuid7()
    assert value.version == 7
    assert value.variant == uuid.RFC_4122


def test_uuid7_carries_its_creation_time() -> None:
    before = time.time_ns() // 1_000_000
    value = uuid7()
    after = time.time_ns() // 1_000_000
    assert before <= uuid7_timestamp_ms(value) <= after


def test_uuid7_sorts_by_time() -> None:
    earlier = [uuid7(timestamp_ms=1_700_000_000_000 + i) for i in range(50)]
    assert sorted(earlier) == earlier


def test_uuid7_is_random_within_a_millisecond() -> None:
    values = {uuid7(timestamp_ms=1_700_000_000_000) for _ in range(1000)}
    assert len(values) == 1000
