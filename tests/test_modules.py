"""Advanced modules A, B, D, F, G and H: structure, links to the problem packs and audio scripts,
and, for the solution studio, that every compared approach really passes the problem's tests."""

from __future__ import annotations

import collections
import json
import random
import re
from pathlib import Path
from typing import Any

import pytest

from tools.audio.scripts import SYMBOL_RE, load_groups
from tools.problems import answer, cases_for, load_ref, normalize, passes

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"
PROBLEMS = {p.name: json.loads((p / "problem.json").read_text()) for p in (CONTENT / "problems").iterdir() if p.is_dir()}
ASSETS = {a.asset_id: a for g in load_groups() for a in g.assets}
SPOKEN_BAD = re.compile(r"[<>{}\[\]]|TODO|TBD")


def read(rel: str) -> dict[str, Any]:
    doc: dict[str, Any] = json.loads((CONTENT / rel).read_text(encoding="utf-8"))
    return doc


def voiced(audio_id: str, text: str) -> None:
    """The item's audio clip exists in a script and speaks exactly the item's text."""
    assert audio_id in ASSETS, audio_id
    assert ASSETS[audio_id].display_text == text, audio_id
    assert not SYMBOL_RE.search(text) and not SPOKEN_BAD.search(text), audio_id


# ---- A: Interview Under Pressure ----
PRESSURE = read("pressure/scenarios.json")


def test_pressure_coverage() -> None:
    sc = PRESSURE["scenarios"]
    assert len(sc) >= 40 and len({s["id"] for s in sc}) == len(sc)
    assert {s["problem_id"] for s in sc} == set(PROBLEMS)
    kinds = collections.Counter(s["kind"] for s in sc)
    assert set(kinds) <= set(PRESSURE["kinds"])
    assert sum(1 for k in kinds if kinds[k] >= 4) >= 6, kinds


@pytest.mark.parametrize("s", PRESSURE["scenarios"], ids=[s["id"] for s in PRESSURE["scenarios"]])
def test_pressure_scenario(s: dict[str, Any]) -> None:
    voiced(s["audio"], s["interviewer"])
    assert ASSETS[s["audio"]].speaker_role == "interviewer-b"
    assert len(s["expected_reasoning"]) >= 3 and s["model_response"] and s["coaching"]
    if s["answer_approach"] is not None:
        assert s["answer_approach"] in {a["id"] for a in PROBLEMS[s["problem_id"]]["approaches"]}


# ---- B: Multiple Solution Studio ----
STUDIO = read("studio/comparisons.json")["comparisons"]


def test_studio_covers_every_problem() -> None:
    assert {c["problem_id"] for c in STUDIO} == set(PROBLEMS) and len(STUDIO) == 30


@pytest.mark.parametrize("c", STUDIO, ids=[c["problem_id"] for c in STUDIO])
def test_studio_matches_pack_and_runs(c: dict[str, Any]) -> None:
    pid = c["problem_id"]
    pack = {a["id"]: a for a in PROBLEMS[pid]["approaches"]}
    assert [a["id"] for a in c["approaches"]] == list(pack) and c["default_approach"] in pack
    for a in c["approaches"]:
        assert (a["function"], a["time"], a["space"]) == (pack[a["id"]]["function"], pack[a["id"]]["time"],
                                                            pack[a["id"]]["space"])
        assert a["prefer_when"]
    voiced(c["audio"], c["summary"])
    tests = json.loads((CONTENT / "problems" / pid / "tests.json").read_text())
    ref = load_ref(pid)
    fns = [getattr(ref, a["function"]) for a in c["approaches"]]
    for a, fn in zip(c["approaches"], fns, strict=True):
        for case in cases_for(pack[a["id"]], tests):
            assert passes(pid, fn, case, tests["check"]), (fn.__name__, case["id"])
    rng = random.Random(f"studio-{pid}")
    for _ in range(100):
        inp = ref.random_input(rng)
        outs = [normalize(answer(f, inp, tests["check"]), tests["check"]) for f in fns]
        assert all(o == outs[0] for o in outs), inp


# ---- D: Communication Gym ----
GYM = read("gym/exercises.json")


def test_gym_shape() -> None:
    ex = GYM["exercises"]
    assert len(ex) >= 30 and len({e["id"] for e in ex}) == len(ex)
    kinds = collections.Counter(e["kind"] for e in ex)
    assert {"explain-30", "explain-60", "defend", "complexity", "describe-bug", "recover", "improve",
            "correctness", "uncertainty"} <= set(kinds)
    for e in ex:
        assert e["problem_id"] in PROBLEMS and set(e["focus"]) <= set(GYM["criteria"])
        assert e["time_limit_s"] in (30, 45, 60) and e["model_answer"] and e["hints"]
        assert (e["kind"] == "improve") == ("weak_version" in e)
        voiced(e["audio"], e["prompt"])


# ---- F: Behavioural ----
BEHAVE = read("behavioral/prompts.json")


def test_behavioural_has_no_invented_answers() -> None:
    ps = BEHAVE["prompts"]
    assert len(ps) >= 8
    for p in ps:
        assert not {"model_answer", "example_answer", "sample_answer"} & set(p), "no invented stories"
        assert p["include"] and p["avoid"] and p["structure"] == BEHAVE["structure"]
        voiced(p["audio"], p["prompt"])
    assert "behave-intro" in ASSETS


# ---- G: Interruptions ----
INTR = read("interruptions/drills.json")
FEELING = re.compile(r"\b(nervous|anxious|stress|stressed|panic|confiden\w*|upset|frustrat\w*|emotion\w*)\b", re.I)


def test_interruptions_never_infer_feelings() -> None:
    ds = INTR["drills"]
    assert len(ds) >= 12
    for d in ds:
        assert not FEELING.search(d["when"]), f"{d['id']}: triggers must be observable, not feelings"
        assert d["model_recovery"] and d["principle"]
        voiced(d["audio"], d["interviewer"])
        assert ASSETS[d["audio"]].speaker_role == "interviewer-b"


# ---- H: System design ----
SD = read("system_design/topics.json")


def test_system_design_topics() -> None:
    ts = SD["topics"]
    assert len(ts) >= 6
    for t in ts:
        assert len(t["clarify"]) >= 3 and len(t["components"]) >= 3 and t["trade_offs"] and t["common_mistakes"]
        voiced(t["audio"], t["intro"])
        voiced(t["walkthrough_audio"], t["walkthrough"])
        assert t["walkthrough_audio"] == f"{t['id']}-walkthrough"
    voiced(SD["framing_audio"], SD["framing"])
