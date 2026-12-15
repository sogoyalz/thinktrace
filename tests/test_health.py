"""Audio health check: log parsing, flag rules, and a real decode of a generated tone when ffmpeg exists."""

from __future__ import annotations

import hashlib
import shutil
import subprocess
from pathlib import Path

import pytest

from tools.audio.health import Measure, check, judge, parse_ffmpeg, summarize

LOG = """[silencedetect @ 0x1] silence_start: -0.01
[silencedetect @ 0x1] silence_end: 0.4 | silence_duration: 0.41
[silencedetect @ 0x1] silence_start: 3.0
[silencedetect @ 0x1] silence_end: 6.2 | silence_duration: 3.2
[Parsed_volumedetect_1 @ 0x2] mean_volume: -21.5 dB
[Parsed_volumedetect_1 @ 0x2] max_volume: -1.2 dB
[silencedetect @ 0x1] silence_start: 9.1
[mp3 @ 0x3] Header missing
[mp3float @ 0x4] Error while decoding stream #0:0: Invalid data found when processing input
"""


def test_parse_reads_silences_loudness_and_errors() -> None:
    m = parse_ffmpeg(LOG, 10.0)
    assert m.silences == [(0.0, 0.4), (3.0, 6.2), (9.1, 10.0)]
    assert (m.mean_db, m.max_db) == (-21.5, -1.2)
    assert len(m.decode_errors) == 1 and "Invalid data" in m.decode_errors[0]


def test_judge_flags() -> None:
    asset = {"spoken_text": "x" * 140, "duration_ms": 10000}
    clean = Measure(duration_s=10.0, mean_db=-20, silences=[(0.0, 0.3), (4.0, 4.9)])
    assert judge(asset, clean) == []
    bad = Measure(duration_s=10.0, mean_db=-40, silences=[(0.0, 2.0), (4.0, 7.0)], decode_errors=["boom"])
    assert set(judge(asset, bad)) == {"decode-error", "long-leading-silence", "long-pause", "quiet"}
    assert "fast-for-text" in judge({"spoken_text": "x" * 300, "duration_ms": 5000}, Measure(duration_s=5.0))
    assert "slow-for-text" in judge({"spoken_text": "x" * 20, "duration_ms": 5000}, Measure(duration_s=5.0))
    assert "duration-drift" in judge(asset, Measure(duration_s=11.0))
    assert judge(asset, Measure(duration_s=None)) == ["no-duration"]


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
def test_check_decodes_real_files_and_catches_missing_and_tampered(tmp_path: Path) -> None:
    clip = tmp_path / "tone.mp3"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=300:duration=4",
                    "-ac", "1", str(clip)], check=True)
    digest = hashlib.sha256(clip.read_bytes()).hexdigest()
    base = {"category": "c", "speaker_role": "r", "spoken_text": "y" * 50, "duration_ms": 4000}
    assets = [
        base | {"asset_id": "good", "path": "tone.mp3", "file_sha256": digest},
        base | {"asset_id": "gone", "path": "missing.mp3", "file_sha256": digest},
    ]
    rows = {r["asset_id"]: r for r in check(assets, root=tmp_path, workers=2)}
    assert rows["good"]["flags"] == []
    assert rows["good"]["measure"]["duration_s"] == pytest.approx(4.0, abs=0.1)
    assert rows["gone"]["flags"] == ["missing"]
    tampered = [base | {"asset_id": "t", "path": "tone.mp3", "file_sha256": "0" * 64}]
    assert "hash-mismatch" in check(tampered, root=tmp_path)[0]["flags"]
    shared = [base | {"asset_id": "a", "path": "tone.mp3", "file_sha256": digest},
              base | {"asset_id": "b", "path": "tone.mp3", "file_sha256": digest, "spoken_text": "z" * 50}]
    assert all("shared-file-different-text" in r["flags"] for r in check(shared, root=tmp_path))
    summary = summarize(list(rows.values()))
    assert summary["hard_failures"] == ["gone"] and summary["clean"] == 1
