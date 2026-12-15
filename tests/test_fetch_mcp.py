"""Batch MCP fetch: host allowlist and idempotent re-runs (no network)."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from tools.audio.fetch_mcp import check_url, run_batch
from tools.audio.record_mcp import RecordError

MP3 = b"ID3" + b"\x00" * 2048


@pytest.mark.parametrize("url", ["http://elevenlabsusercontent.com/a.mp3", "https://evil.example/a.mp3",
                                 "https://elevenlabsusercontent.com.evil.example/a.mp3", "file:///etc/passwd"])
def test_rejects_other_hosts_and_schemes(url: str) -> None:
    with pytest.raises(RecordError):
        check_url(url)


def test_accepts_elevenlabs_content_host() -> None:
    check_url("https://elevenlabsusercontent.com/database/x/content.mp3?Signature=abc")


def test_batch_registers_once_and_skips_on_rerun(tmp_path: Path) -> None:
    calls: list[str] = []
    audio = MP3
    if shutil.which("ffmpeg"):
        clip = tmp_path / "src.mp3"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
                        "-codec:a", "libmp3lame", str(clip)], check=True, timeout=30)
        audio = clip.read_bytes()

    def fake_fetch(url: str, dest: Path) -> None:
        check_url(url)
        calls.append(url)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(audio)

    items = [{"asset_id": "sfm-recover-01", "node_id": "N", "credits": 76,
              "urls": ["https://elevenlabsusercontent.com/1.mp3", "https://elevenlabsusercontent.com/2.mp3"]}]
    ledger = tmp_path / "l.jsonl"
    assert run_batch(items, "F", ledger, tmp_path / "audio", tmp_path / "in", fake_fetch) == []
    assert len(calls) == 2
    assert run_batch(items, "F", ledger, tmp_path / "audio", tmp_path / "in", fake_fetch) == []
    assert len(calls) == 2  # skipped: already registered


def test_bad_url_is_reported_not_raised(tmp_path: Path) -> None:
    items = [{"asset_id": "sfm-recover-01", "urls": ["https://evil.example/x.mp3"]}]

    def fetch(url: str, dest: Path) -> None:
        check_url(url)

    problems = run_batch(items, "F", tmp_path / "l.jsonl", tmp_path / "audio", tmp_path / "in", fetch)
    assert problems and "refusing" in problems[0]
