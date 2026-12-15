"""Ledger digest index and the duration reuse in `validate --assets`. No network, no ffprobe."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from test_generator import MP3, config, write_group

from tools.audio import validate
from tools.audio.audiofile import sha256_file
from tools.audio.ledger import Ledger
from tools.audio.scripts import canonical_digest, load_groups, request_payload


def _generated(led: Ledger, attempt: str, digest: str, **extra: Any) -> None:
    led.append(event="reserved", attempt_id=attempt, asset_id="a", digest=digest, estimated_credits=1)
    led.append(event="generated", attempt_id=attempt, asset_id="a", digest=digest, **extra)


def test_generated_for_returns_latest_and_sees_appends(tmp_path: Path) -> None:
    led = Ledger(tmp_path / "ledger.jsonl")
    assert led.generated_for("d1") is None
    _generated(led, "t1", "d1", path="first.mp3")
    assert led.generated_for("d1")["path"] == "first.mp3"  # type: ignore[index]
    _generated(led, "t2", "d1", path="second.mp3")  # appended after the index was built
    assert led.generated_for("d1")["path"] == "second.mp3"  # type: ignore[index]
    led.append(event="reserved", attempt_id="t3", asset_id="a", digest="d2", estimated_credits=1)
    assert led.generated_for("d2") is None  # an open reservation is not a generation
    assert Ledger(tmp_path / "ledger.jsonl").generated_for("d1")["path"] == "second.mp3"  # type: ignore[index]


@pytest.fixture
def one_clip(tmp_path: Path) -> tuple[list[Any], dict[str, Any], Ledger, Path]:
    write_group(tmp_path / "scripts", "g1", ["One two three four five six seven eight."])
    groups = load_groups(tmp_path / "scripts")
    cfg = config()
    clip = tmp_path / "g1-00.mp3"
    clip.write_bytes(MP3)
    led = Ledger(tmp_path / "ledger.jsonl")
    payload = request_payload(groups[0].assets[0], cfg)
    assert payload is not None
    _generated(led, "t1", canonical_digest(payload), path=str(clip), sha256=sha256_file(clip))
    return groups, cfg, led, clip


def test_unchanged_file_reuses_duration(one_clip: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    groups, cfg, led, _ = one_clip
    calls: list[Path] = []

    def probe(p: Path, timeout_s: float = 20.0) -> int:
        calls.append(p)
        return 3200

    monkeypatch.setattr(validate, "ffprobe_duration_ms", probe)
    first, problems = validate.check_assets(groups, cfg, led)
    assert not problems and first["g1-00"]["duration_ms"] == 3200 and len(calls) == 1
    second, problems = validate.check_assets(groups, cfg, led, previous=first)
    assert not problems and second["g1-00"]["duration_ms"] == 3200 and second["g1-00"]["ok"]
    assert len(calls) == 1  # not probed again


def test_changed_file_is_probed_and_still_checksummed(one_clip: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    groups, cfg, led, clip = one_clip
    calls: list[Path] = []
    monkeypatch.setattr(validate, "ffprobe_duration_ms", lambda p, timeout_s=20.0: calls.append(p) or 3200)
    stale = {"g1-00": {"sha256": "0" * 64, "duration_ms": 1}}
    checks, problems = validate.check_assets(groups, cfg, led, previous=stale)
    assert not problems and checks["g1-00"]["duration_ms"] == 3200 and len(calls) == 1
    clip.write_bytes(MP3 + b"x")  # the cache never hides a checksum mismatch
    _, problems = validate.check_assets(groups, cfg, led, previous=checks)
    assert problems == ["g1-00: checksum differs from ledger"]
