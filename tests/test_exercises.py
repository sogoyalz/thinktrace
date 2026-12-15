"""The spoken exercise bank: every prompt clip has a complete text entry, and the bank matches the plan."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from tools.audio.scripts import SCRIPTS_DIR, SYMBOL_RE

ROOT = Path(__file__).resolve().parents[1]
BANK = json.loads((ROOT / "content" / "exercises" / "bank.json").read_text())
PROBLEMS = {p.name for p in (ROOT / "content" / "problems").iterdir() if p.is_dir()}
PLANNED = {"verbal": 50, "complexity": 30, "compare": 20, "edge": 20}
TEXT_FIELDS = ("topic", "prompt", "hint", "model_answer")
LIST_FIELDS = ("required_concepts", "accepted_alternatives", "misconceptions")


def entries() -> list[dict[str, Any]]:
    return [e for items in BANK["sets"].values() for e in items]


def test_bank_has_the_planned_counts_and_unique_ids() -> None:
    assert Counter(e["kind"] for e in entries()) == PLANNED
    ids = [e["id"] for e in entries()]
    assert len(ids) == len(set(ids))
    prompts = [e["prompt"].lower() for e in entries()]
    assert len(prompts) == len(set(prompts))


def test_every_entry_is_complete_and_linked() -> None:
    for e in entries():
        for f in TEXT_FIELDS:
            assert isinstance(e[f], str) and e[f].strip(), (e["id"], f)
        for f in LIST_FIELDS:
            assert isinstance(e[f], list), (e["id"], f)
        assert len(e["required_concepts"]) >= 2, e["id"]
        assert e["misconceptions"], e["id"]
        assert e["difficulty"] in {"easy", "medium", "hard"}, e["id"]
        assert e["problem_id"] is None or e["problem_id"] in PROBLEMS, e["id"]
        assert e["id"].startswith(f"ex-{e['kind']}-"), e["id"]
        assert len(e["model_answer"]) > len(e["hint"]), e["id"]


def test_prompts_are_written_for_speech() -> None:
    for e in entries():
        assert not SYMBOL_RE.search(e["prompt"]), e["id"]


def test_each_set_has_a_script_whose_clips_are_exactly_its_prompts() -> None:
    for gid, items in BANK["sets"].items():
        script = json.loads((SCRIPTS_DIR / f"{gid}.json").read_text())
        assert script["category"] == "exercise"
        turns = [(t["id"], t["text"]) for t in script["turns"]]
        assert turns == [(e["id"], e["prompt"]) for e in items], gid
        assert {t["speaker"] for t in script["turns"]} == {"instructor"}
