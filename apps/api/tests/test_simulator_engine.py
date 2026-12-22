"""The simulator's rules against the golden interviews in content/simulator/fixtures.json. The
website's copy of the rules is tested with the same file (features/simulator/engine.test.ts)."""

from __future__ import annotations

import json
from dataclasses import replace
from functools import cache
from typing import Any

import pytest

from thinktrace_api.config import REPO_ROOT
from thinktrace_api.simulator.engine import (
    FollowUp,
    InterviewProblem,
    Step,
    UnknownSignalError,
    advance,
    check_steps,
    run,
    start_state,
)

CONTENT = REPO_ROOT / "content"
POLICY: dict[str, Any] = json.loads((CONTENT / "simulator" / "policy.json").read_text())
FIXTURES: list[dict[str, Any]] = json.loads((CONTENT / "simulator" / "fixtures.json").read_text())["fixtures"]


@cache
def problem(problem_id: str) -> InterviewProblem:
    body = json.loads((CONTENT / "problems" / problem_id / "problem.json").read_text())
    return InterviewProblem(
        problem_id,
        tuple(FollowUp(f["id"], f["stage"]) for f in body["follow_ups"] if f["id"] not in POLICY["leave_out"]),
    )


def steps(fixture: dict[str, Any]) -> list[Step]:
    return [Step(s["event"], tuple(s["say"]), s["stage"], s["hint_level"]) for s in fixture["expected"]]


@pytest.mark.parametrize("fixture", FIXTURES, ids=[f["id"] for f in FIXTURES])
def test_every_golden_interview_runs_exactly(fixture: dict[str, Any]) -> None:
    interview = problem(fixture["problem_id"])
    assert run(fixture["events"], POLICY, interview) == steps(fixture)
    assert check_steps(steps(fixture), POLICY, interview) is None


def test_the_hint_ladder_goes_one_rung_at_a_time_to_the_key_idea() -> None:
    state, interview = start_state(POLICY), problem("pair-sum")
    for signal in ("start", "proposes_brute"):
        state, _ = advance(state, signal, POLICY, interview)
    given = []
    for _ in range(5):
        state, step = advance(state, "asks_for_hint", POLICY, interview)
        given.append((step.hint_level, step.say))
    assert given == [
        (1, ("ivb-support-02",)),
        (2, ("hint-pair-sum-1",)),
        (3, ("hint-pair-sum-2",)),
        (4, ("sim-hint-direct",)),
        (4, ("ivb-support-06",)),
    ]


def test_the_hint_level_starts_again_in_a_new_stage() -> None:
    result = run(["start", "proposes_brute", "asks_for_hint", "proposes_optimal"], POLICY, problem("pair-sum"))
    assert [s.hint_level for s in result] == [0, 0, 1, 0]


def test_the_check_finds_the_first_step_that_does_not_follow_the_rules() -> None:
    fixture = FIXTURES[0]
    interview, recorded = problem(fixture["problem_id"]), steps(fixture)
    assert check_steps([*recorded[:3], replace(recorded[3], stage="done"), *recorded[4:]], POLICY, interview) == 3
    assert check_steps([*recorded[:2], replace(recorded[2], say=()), *recorded[3:]], POLICY, interview) == 2
    assert check_steps([*recorded[:1], replace(recorded[1], signal="sings")], POLICY, interview) == 1
    assert check_steps(recorded[1:], POLICY, interview) == 0  # the start is missing


def test_unknown_signals_are_refused_and_unmatched_ones_change_nothing() -> None:
    state = start_state(POLICY)
    with pytest.raises(UnknownSignalError):
        advance(state, "sings", POLICY, problem("pair-sum"))
    after, step = advance(state, "code_done", POLICY, problem("pair-sum"))
    assert after == state
    assert step == Step("code_done", (), "opening", 0)
