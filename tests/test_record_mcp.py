"""MCP import: files land in the ledger as cache hits for the API path, with safety checks."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tools.audio import generate as gen
from tools.audio.ledger import Ledger
from tools.audio.record_mcp import RecordError, record
from tools.audio.scripts import load_groups

MP3 = b"ID3" + b"\x00" * 2048


def cfg() -> dict[str, Any]:
    return {"model_id": "eleven_v4", "credits_per_char": 1.0, "output_format": "mp3_44100_128", "voice_settings": {},
            "voices": {"interviewer": {"voice_id": "vi"}, "candidate": {"voice_id": "vc"}}}


@pytest.fixture
def setup(tmp_path: Path) -> dict[str, Any]:
    d = tmp_path / "scripts"
    d.mkdir()
    for gid, status in (("ok", "approved"), ("draft", "draft")):
        (d / f"{gid}.json").write_text(json.dumps({
            "schema_version": 1, "group_id": gid, "title": gid, "priority": "P0", "sequence": 1,
            "category": "prompt-bank", "review_status": status,
            "turns": [{"id": f"{gid}-01", "speaker": "interviewer", "text": "Hello there."}],
        }))
    clip = tmp_path / "take.mp3"
    if shutil.which("ffmpeg"):  # a real decodable clip when ffmpeg exists
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
                        "-codec:a", "libmp3lame", "-b:a", "64k", str(clip)], check=True, timeout=30)
    else:
        clip.write_bytes(MP3)
    return {"groups": load_groups(d), "ledger": Ledger(tmp_path / "l.jsonl"), "out": tmp_path / "audio", "clip": clip,
            "tmp": tmp_path}


def test_record_then_api_path_sees_cache_hit(setup: dict[str, Any]) -> None:
    e = record(asset_id="ok-01", file=setup["clip"], groups=setup["groups"], config=cfg(), ledger=setup["ledger"],
               out_dir=setup["out"], flow_id="F", node_id="N", credits=6.0)
    assert e["channel"] == "mcp" and e["actual_credits"] == 6.0
    assert Path(e["path"]).is_file()
    if shutil.which("ffprobe"):
        assert 900 <= e["duration_ms"] <= 1200
    plan = gen.build_plan(setup["groups"][1:], cfg(), Ledger(setup["tmp"] / "l.jsonl"), setup["out"], None, None)
    assert len(plan.cached) == 1 and plan.todo == []
    assert Ledger(setup["tmp"] / "l.jsonl").spent() == 6.0


def test_unknown_credits_stay_null_and_count_at_estimate(setup: dict[str, Any]) -> None:
    e = record(asset_id="ok-01", file=setup["clip"], groups=setup["groups"], config=cfg(), ledger=setup["ledger"],
               out_dir=setup["out"])
    assert e["actual_credits"] is None
    assert setup["ledger"].spent() == len("Hello there.")


@pytest.mark.parametrize("case", ["draft", "unknown", "duplicate", "not_mp3", "missing"])
def test_refusals(setup: dict[str, Any], case: str) -> None:
    kw: dict[str, Any] = dict(asset_id="ok-01", file=setup["clip"], groups=setup["groups"], config=cfg(),
                              ledger=setup["ledger"], out_dir=setup["out"])
    if case == "draft":
        kw["asset_id"] = "draft-01"
    if case == "unknown":
        kw["asset_id"] = "nope"
    if case == "duplicate":
        record(**kw)
    if case == "not_mp3":
        bad = setup["tmp"] / "bad.mp3"
        bad.write_bytes(b"<html>expired link</html>")
        kw["file"] = bad
    if case == "missing":
        kw["file"] = setup["tmp"] / "nothing.mp3"
    with pytest.raises(RecordError):
        record(**kw)
