"""Reasoning Replay demos: every reference resolves, times follow the measured clip durations, code and
test results are real, no clip is duplicated, and the committed file matches the builder."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tools.problems import PROBLEMS, load_ref, passes
from tools.replay import FINAL_APPROACH, GAP_MS, MANIFEST, OUT, build, function_source, render

DOC = json.loads(OUT.read_text(encoding="utf-8"))
DEMOS: list[dict[str, Any]] = DOC["demos"]
MAN = {a["asset_id"]: a for a in json.loads(MANIFEST.read_text(encoding="utf-8"))["assets"]}


def test_file_is_current() -> None:
    assert render(build()) == OUT.read_text(encoding="utf-8"), "run: uv run python -m tools.replay"


def test_count_and_no_duplicate_audio() -> None:
    assert len(DEMOS) >= 30
    clips = [e["clip"] for d in DEMOS for e in d["events"] if e["type"] == "speech"]
    assert len(clips) == len(set(clips)), "a clip appears in more than one place"
    assert DOC["sync"]["precision"] == "clip"


def test_final_approach_table() -> None:
    for gid, aid in FINAL_APPROACH.items():
        pid = json.loads((Path(OUT).parents[1] / "audio" / "scripts" / f"{gid}.json").read_text())["problem_id"]
        approaches = {a["id"] for a in json.loads((PROBLEMS / pid / "problem.json").read_text())["approaches"]}
        assert aid in approaches, (gid, aid)


@pytest.mark.parametrize("d", DEMOS, ids=[d["id"] for d in DEMOS])
def test_timeline(d: dict[str, Any]) -> None:
    times = [e["t_ms"] for e in d["events"]]
    assert times == sorted(times)
    speech = [e for e in d["events"] if e["type"] == "speech"]
    expected_start = 0
    for e in speech:
        clip = MAN[e["clip"]]
        assert clip["status"] == "validated"
        assert e["duration_ms"] == clip["duration_ms"] and e["end_ms"] - e["start_ms"] == clip["duration_ms"]
        assert e["start_ms"] == expected_start
        assert e["transcript"] == clip["display_text"]
        expected_start = e["end_ms"] + GAP_MS
    assert d["duration_ms"] == speech[-1]["end_ms"]
    turns = {e["turn"] for e in speech}
    for e in d["events"]:
        if e.get("turn") is not None:
            assert e["turn"] in turns
        if e["type"] == "approach_change" and e["from_turn"] is not None:
            assert e["from_turn"] in turns
    for f in d["feedback"]:
        for ev in f["evidence"]:
            assert ev in turns or ev.startswith("test_run:")


@pytest.mark.parametrize("d", DEMOS, ids=[d["id"] for d in DEMOS])
def test_code_and_tests_are_real(d: dict[str, Any]) -> None:
    pid = d["problem_id"]
    snaps = [e for e in d["events"] if e["type"] == "code_snapshot"]
    runs = [e for e in d["events"] if e["type"] == "test_run"]
    assert len(snaps) == 1 and len(runs) == 1
    snap, run = snaps[0], runs[0]
    assert snap["code"] == function_source(pid, snap["function"])
    assert run["t_ms"] >= snap["t_ms"]
    tests = json.loads((PROBLEMS / pid / "tests.json").read_text())
    fn = getattr(load_ref(pid), snap["function"])
    recomputed = [passes(pid, fn, c, tests["check"]) for c in tests["cases"]]
    assert [r["passed"] for r in run["results"]] == recomputed
    assert run["passed"] == sum(recomputed) and run["total"] == len(tests["cases"])
    rubric = json.loads((PROBLEMS / pid / "rubric.json").read_text())
    assert [f["criterion"] for f in d["feedback"]] == [c["id"] for c in rubric["criteria"]]
