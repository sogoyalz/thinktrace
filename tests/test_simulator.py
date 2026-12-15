"""Branching simulator: golden fixtures, policy properties, and that every clip it can play exists."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tools.audio.scripts import load_groups
from tools.simulator import find_rule, follow_ups, load_policy, run

ROOT = Path(__file__).resolve().parents[1]
POLICY = load_policy()
FIXTURES: list[dict[str, Any]] = json.loads((ROOT / "content" / "simulator" / "fixtures.json").read_text())["fixtures"]
CLIPS = {a.asset_id for g in load_groups() for a in g.assets}
PROBLEMS = sorted(p.name for p in (ROOT / "content" / "problems").iterdir() if p.is_dir())


def test_fixture_coverage() -> None:
    assert len(FIXTURES) >= 30
    assert {f["problem_id"] for f in FIXTURES} == set(PROBLEMS)
    fired = {(s["stage_before"], e) for f in FIXTURES for s, e in zip(_stages(f), f["events"], strict=True)}
    for rule in POLICY["rules"]:
        if rule["stage"] != "*":
            assert (rule["stage"], rule["event"]) in fired, f"rule never exercised: {rule['stage']}/{rule['event']}"
    assert {e for f in FIXTURES for e in f["events"]} == set(POLICY["events"]), "every event appears in a fixture"


def _stages(fixture: dict[str, Any]) -> list[dict[str, str]]:
    before = POLICY["start_stage"]
    out = []
    for step in fixture["expected"]:
        out.append({"stage_before": before})
        before = step["stage"]
    return out


@pytest.mark.parametrize("fixture", FIXTURES, ids=[f["id"] for f in FIXTURES])
def test_fixture_replays_exactly(fixture: dict[str, Any]) -> None:
    got = [s.as_dict() for s in run(fixture["problem_id"], fixture["events"])]
    assert got == fixture["expected"]


@pytest.mark.parametrize("fixture", FIXTURES, ids=[f["id"] for f in FIXTURES])
def test_session_properties(fixture: dict[str, Any]) -> None:
    said = [c for s in fixture["expected"] for c in s["say"]]
    assert len(said) == len(set(said)), "a clip was played twice"
    assert set(said) <= CLIPS, f"clips without audio script: {set(said) - CLIPS}"
    prev_stage, prev_level = POLICY["start_stage"], 0
    for s in fixture["expected"]:
        if s["stage"] == prev_stage:
            assert s["hint_level"] in (prev_level, prev_level + 1), "hint level must climb one step at a time"
        else:
            assert s["hint_level"] == 0, "hint level resets when the stage changes"
        prev_stage, prev_level = s["stage"], s["hint_level"]
    if "finishes" in fixture["events"] or "time_up" in fixture["events"]:
        assert fixture["expected"][-1]["stage"] == "done"


def test_policy_is_well_formed() -> None:
    stages, events = set(POLICY["stages"]), set(POLICY["events"])
    for rule in POLICY["rules"]:
        assert rule["stage"] in stages | {"*"} and rule["event"] in events
        assert rule["next"] is None or rule["next"] in stages
        for selector in rule["say"]:
            for option in selector.split("|"):
                if option.startswith("fu:"):
                    continue
                if option == "hint:next":
                    continue
                assert option in CLIPS, option
    for level, rung in POLICY["hint_ladder"].items():
        for pid in PROBLEMS:
            assert rung["clip"].replace("{problem}", pid) in CLIPS, (level, pid)
    keys = [(r["stage"], r["event"]) for r in POLICY["rules"]]
    assert len(keys) == len(set(keys)), "two rules for the same stage and event"


def test_silence_is_never_escalated() -> None:
    """Long silence only ever gets a check-in or reassurance, never a hint or a stage change."""
    rule = find_rule(POLICY, "implementation", "silent_long")
    assert rule is not None and rule["next"] is None
    assert all("hint" not in s for s in rule["say"])
    steps = run("pair-sum", ["start", "silent_long", "silent_long", "silent_long"])
    assert all(s.hint_level == 0 and s.stage == "understanding" for s in steps)


def test_follow_up_selector_uses_the_problem() -> None:
    steps = run("pair-sum", ["start", "proposes_brute", "states_complexity"])
    stages = {f["id"]: f["stage"] for f in follow_ups("pair-sum")}
    assert steps[-1].say and stages[steps[-1].say[0]] == "optimization"
