"""What the interviewer says next: the simulator's rules as a pure state machine.

The policy (content/simulator/policy.json, stored per release) maps a stage and a signal to a
list of selectors and the next stage. A selector is:
- a clip id: say that line;
- "fu:<stage>": the problem's first follow-up for that stage that has not been said;
- "hint:next": the next hint on the ladder; it raises the hint level by one;
- "a|b|c": the first alternative that has something left to say.

A line is never said twice in an interview, and the hint level returns to 0 when the stage
changes. The same signals always give the same interview: nothing here reads a clock, a
database or a random number.

The website runs the same rules in apps/web/src/features/simulator/engine.ts. Both are held to
content/simulator/fixtures.json. This copy checks, when an interview ends, that what the
browser recorded is what the rules say (check_steps).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any


class UnknownSignalError(ValueError):
    """The policy has no such signal."""


@dataclass(frozen=True)
class FollowUp:
    id: str
    stage: str


@dataclass(frozen=True)
class InterviewProblem:
    id: str
    follow_ups: tuple[FollowUp, ...]


@dataclass(frozen=True)
class InterviewState:
    stage: str
    hint_level: int = 0
    said: frozenset[str] = field(default_factory=frozenset)


@dataclass(frozen=True)
class Step:
    signal: str
    say: tuple[str, ...]
    stage: str
    hint_level: int


def start_state(policy: Mapping[str, Any]) -> InterviewState:
    return InterviewState(stage=policy["start_stage"])


def find_rule(policy: Mapping[str, Any], stage: str, signal: str) -> Mapping[str, Any] | None:
    """The first rule for this stage, else the first one for any stage ("*")."""
    for wanted in (stage, "*"):
        for rule in policy["rules"]:
            if rule["stage"] == wanted and rule["event"] == signal:
                found: Mapping[str, Any] = rule
                return found
    return None


def _resolve(
    selector: str, state: InterviewState, policy: Mapping[str, Any], problem: InterviewProblem
) -> tuple[str, int] | None:
    """The line a selector gives and the hint level after it, or None if it has none left."""
    for option in selector.split("|"):
        if option.startswith("fu:"):
            for follow_up in problem.follow_ups:
                if follow_up.stage == option[3:] and follow_up.id not in state.said:
                    return follow_up.id, state.hint_level
        elif option == "hint:next":
            level = state.hint_level + 1
            if level <= policy["max_hint_level"]:
                clip: str = policy["hint_ladder"][str(level)]["clip"].replace("{problem}", problem.id)
                if clip not in state.said:
                    return clip, level
        elif option not in state.said:
            return option, state.hint_level
    return None


def advance(
    state: InterviewState, signal: str, policy: Mapping[str, Any], problem: InterviewProblem
) -> tuple[InterviewState, Step]:
    """The interview after one signal, and what the interviewer says to it."""
    if signal not in policy["events"]:
        raise UnknownSignalError(signal)
    rule = find_rule(policy, state.stage, signal)
    say: list[str] = []
    if rule is not None:
        for selector in rule["say"]:
            line = _resolve(selector, state, policy, problem)
            if line is not None:
                say.append(line[0])
                state = replace(state, hint_level=line[1], said=state.said | {line[0]})
        if rule["next"] is not None and rule["next"] != state.stage:
            state = replace(state, stage=rule["next"], hint_level=0)
    return state, Step(signal=signal, say=tuple(say), stage=state.stage, hint_level=state.hint_level)


def run(signals: Iterable[str], policy: Mapping[str, Any], problem: InterviewProblem) -> list[Step]:
    """A whole interview, from its first signal."""
    state, steps = start_state(policy), []
    for signal in signals:
        state, step = advance(state, signal, policy, problem)
        steps.append(step)
    return steps


def check_steps(recorded: Sequence[Step], policy: Mapping[str, Any], problem: InterviewProblem) -> int | None:
    """The position of the first recorded step the rules do not give, or None if all agree."""
    state = start_state(policy)
    for index, step in enumerate(recorded):
        try:
            state, expected = advance(state, step.signal, policy, problem)
        except UnknownSignalError:
            return index
        if expected != step:
            return index
    return None
