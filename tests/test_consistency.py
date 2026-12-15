"""Speech and code consistency (module E): every label is confirmed by running the code snapshot."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests.test_debugging import BY_ID, load, run_case
from tools.audio.scripts import SYMBOL_RE, load_groups

ROOT = Path(__file__).resolve().parents[1]
DOC = json.loads((ROOT / "content" / "consistency" / "scenarios.json").read_text(encoding="utf-8"))
SCENARIOS: list[dict[str, Any]] = DOC["scenarios"]
CLIPS = {a.asset_id for g in load_groups() for a in g.assets}


def test_shape() -> None:
    assert 30 <= len(SCENARIOS)
    ids = [s["id"] for s in SCENARIOS]
    assert len(ids) == len(set(ids))
    labels = [s["label"] for s in SCENARIOS]
    assert labels.count("consistent") == labels.count("inconsistent"), "matched pairs keep the labels balanced"
    assert set(BY_ID) == {s["challenge"] for s in SCENARIOS}


@pytest.mark.parametrize("s", SCENARIOS, ids=[s["id"] for s in SCENARIOS])
def test_label_matches_running_the_code(s: dict[str, Any]) -> None:
    c = BY_ID[s["challenge"]]
    which = Path(s["code"]).stem
    assert (ROOT / s["code"]).is_file() and which in ("buggy", "fixed")
    fn = load(c["id"], which, s["function"])
    results = [run_case(fn, c, case) for case in c["cases"]]
    reveal = c["cases"][c["reveal_case"]]
    assert s["evidence"]["case"] == reveal["args"] and s["evidence"]["expected"] == reveal["expected"]
    if s["label"] == "consistent":
        assert all(results), "consistent code must pass every case"
    else:
        assert not results[c["reveal_case"]], "inconsistent code must fail the evidence case"
        assert s["evidence"]["actual"] == c["actual_behaviour"]


@pytest.mark.parametrize("s", SCENARIOS, ids=[s["id"] for s in SCENARIOS])
def test_claim_and_reveal(s: dict[str, Any]) -> None:
    assert s["reveal_audio"] in CLIPS
    assert not SYMBOL_RE.search(s["claim"]), "claims are written to be spoken"
    partner = "fixed" if s["id"].endswith("-buggy") else "buggy"
    other = next(x for x in SCENARIOS if x["id"] == f"{s['challenge']}-{partner}")
    assert other["claim"] == s["claim"] and other["label"] != s["label"]
