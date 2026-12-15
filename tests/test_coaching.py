"""Coaching feedback: every observation cites evidence, unobserved items cite none, and the
scripts speak exactly the lines in content/coaching/feedback.json."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent
DOC = json.loads((ROOT / "content" / "coaching" / "feedback.json").read_text(encoding="utf-8"))
ITEMS: list[dict[str, Any]] = DOC["items"]
SETS = {"coach-1": 8, "coach-2": 8, "coach-3": 9}


def test_shape() -> None:
    assert len({i["id"] for i in ITEMS}) == len(ITEMS) == 25
    assert {s: sum(1 for i in ITEMS if i["set"] == s) for s in SETS} == SETS
    assert {i["kind"] for i in ITEMS} == set(DOC["kinds"])


@pytest.mark.parametrize("item", ITEMS, ids=lambda i: i["id"])
def test_item_is_evidence_linked(item: dict[str, Any]) -> None:
    rubric = json.loads((ROOT / "content" / "problems" / item["problem_id"] / "rubric.json").read_text())
    assert item["criterion"] in {c["id"] for c in rubric["criteria"]}
    line = item["line"]
    if item["kind"] == "unobserved":
        assert item["segment"] is None
        assert line.startswith("I didn't hear"), "an unobserved opportunity must say it was not observed"
        return
    seg = item["segment"]
    assert isinstance(seg["time_s"], int) and seg["time_s"] >= 0
    assert seg.get("quote") or seg.get("event"), "an observation needs a quote or a recorded event"
    assert line.split()[0] in {"At", "Between", "Twenty"}, "the line opens with when it happened"
    if item["kind"] == "snapshot":
        assert seg.get("submitted") is False and isinstance(seg.get("code_version"), int)
        assert "draft" in line
    if item["kind"] == "revision":
        assert seg.get("quote")


@pytest.mark.parametrize("set_id", sorted(SETS))
def test_scripts_speak_the_lines(set_id: str) -> None:
    script = json.loads((ROOT / "content" / "audio" / "scripts" / f"{set_id}.json").read_text(encoding="utf-8"))
    expected = [(f"{i['id']}-feedback", i["line"]) for i in ITEMS if i["set"] == set_id]
    assert [(t["id"], t["text"]) for t in script["turns"]] == expected
    assert script["category"] == "coaching"
    assert {t["speaker"] for t in script["turns"]} == {"instructor"}
