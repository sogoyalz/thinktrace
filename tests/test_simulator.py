"""Branching simulator: golden fixtures, policy properties, and that every clip it can play exists."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

from tools.audio.scripts import load_groups
from tools.simulator import TABLE, askable, find_rule, follow_ups, load_policy, run, table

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
    depth = fixture.get("depth", "standard")
    got = [s.as_dict() for s in run(fixture["problem_id"], fixture["events"], POLICY, fixture.get("heard"), depth)]
    assert got == fixture["expected"]


@pytest.mark.parametrize("fixture", FIXTURES, ids=[f["id"] for f in FIXTURES])
def test_session_properties(fixture: dict[str, Any]) -> None:
    said = [c for s in fixture["expected"] for c in s["say"]]
    assert len(said) == len(set(said)), "a clip was played twice"
    # The words of a follow-up about the learner's own words come from the API, and are only shown.
    asked = {s["asks"] for s in fixture["expected"] if "asks" in s}
    assert set(said) - asked <= CLIPS, f"clips without audio script: {set(said) - asked - CLIPS}"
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


def test_follow_ups_are_bounded_in_every_stage() -> None:
    probes = POLICY["probes"]
    assert set(probes["holds"]) | set(probes["uncounted"]) <= set(probes["signals"]) <= set(POLICY["events"])
    assert probes["max_per_stage"] == {"light": 1, "standard": 2, "deep": 3}
    # Neither a quiet spell nor the clock ever leads to a question about the learner's words.
    assert not {"silent_long", "coding_silent", "time_low", "time_up", "finishes"} & set(probes["signals"])
    for fixture in FIXTURES:
        counts: dict[int, int] = {}
        visit, stage = 0, POLICY["start_stage"]
        for step in fixture["expected"]:
            visit, stage = visit + (step["stage"] != stage), step["stage"]
            if "asks" in step and step["event"] not in probes["uncounted"]:
                counts[visit] = counts.get(visit, 0) + 1
        assert all(n <= probes["max_per_stage"][fixture.get("depth", "standard")] for n in counts.values())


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


TEXTS = {a.asset_id: a.display_text for g in load_groups() for a in g.assets}
# Words that tell a learner they did well, or that what they have works.
PRAISE = re.compile(
    r"\b(good|great|nice|well done|right track|solid|well-chosen|well chosen|clear explanation|clearly|works|"
    r"correct|perfect|excellent|reasonable|strong(est)?|real progress|that's right)\b",
    re.IGNORECASE,
)
# Not about what the learner did, or a question.
NOT_PRAISE = {"ivb-conclude-14", "fu-duplicate-check-4", "fu-sorted-first-match-4"}
# The room sees this one: tests failed, the code changed, and now they pass.
SEEN_BY_THE_ROOM = {"fixes_bug"}


def _reachable(rule: dict[str, Any]) -> set[str]:
    return {o for selector in rule["say"] for o in selector.split("|") if ":" not in o}


def test_the_interviewer_never_praises_what_it_cannot_know() -> None:
    """A button is the learner's word for it. It must not be answered with "that sounds solid"."""
    lines = {line for r in POLICY["rules"] if r["event"] not in SEEN_BY_THE_ROOM for line in _reachable(r)}
    for problem in PROBLEMS:
        lines |= {fu["id"] for fu in askable(problem, POLICY)}
        lines |= {rung["clip"].replace("{problem}", problem) for rung in POLICY["hint_ladder"].values()}
    praising = {line: TEXTS[line] for line in lines - NOT_PRAISE if PRAISE.search(TEXTS[line])}
    assert praising == {}


def test_an_interview_of_buttons_alone_hears_no_praise() -> None:
    """The path that was found in the audit: every button pressed, nothing said or written."""
    for problem in PROBLEMS:
        steps = run(problem, next(f["events"] for f in FIXTURES if f["path"] == "strong"))
        said = [line for s in steps for line in s.say if line not in NOT_PRAISE]
        assert [TEXTS[line] for line in said if PRAISE.search(TEXTS[line])] == []


def test_every_line_left_out_is_a_follow_up() -> None:
    known = {fu["id"] for problem in PROBLEMS for fu in follow_ups(problem)}
    assert set(POLICY["leave_out"]) <= known


def test_the_table_of_rules_is_the_one_in_force() -> None:
    assert TABLE.read_text(encoding="utf-8") == table()
