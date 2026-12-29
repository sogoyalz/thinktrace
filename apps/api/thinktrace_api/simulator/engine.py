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

With a signal may come what was heard in the learner's words (listen.py): one follow-up question to
ask, and the problem's questions that are answered already. The follow-up takes the place of the
line that the rule would say. After a signal that "holds", it also keeps the interview in its stage
until it is answered. The policy's `probes` say after which signals one may be asked and how many a
stage may have, so an interview always moves on. Without them, or with nothing heard, the rules
decide alone.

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
    # The follow-ups about the learner's words that may be asked, and how many: a key of the
    # policy's probes.max_per_stage.
    probes: frozenset[str] = frozenset()
    depth: str = "standard"


@dataclass(frozen=True)
class Heard:
    """What the learner's words gave: a follow-up to ask, and questions that need no asking."""

    ask: str | None = None
    covered: tuple[str, ...] = ()


@dataclass(frozen=True)
class InterviewState:
    stage: str
    hint_level: int = 0
    said: frozenset[str] = field(default_factory=frozenset)
    # Follow-ups about the learner's words in this stage.
    probed: int = 0


@dataclass(frozen=True)
class Step:
    signal: str
    say: tuple[str, ...]
    stage: str
    hint_level: int
    # What was heard, as far as the rules used it.
    asks: str | None = None
    covered: tuple[str, ...] = ()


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


def _next_stage(state: InterviewState, signal: str, policy: Mapping[str, Any], *, asks: bool) -> str:
    rule = find_rule(policy, state.stage, signal)
    if rule is None or rule["next"] is None or (asks and signal in policy["probes"]["holds"]):
        return state.stage
    return str(rule["next"])


def _may_ask(
    line: str | None, state: InterviewState, signal: str, policy: Mapping[str, Any], problem: InterviewProblem
) -> bool:
    probes = policy.get("probes")
    if line is None or probes is None or signal not in probes["signals"]:
        return False
    if line in state.said or line not in problem.probes:
        return False
    here = _next_stage(state, signal, policy, asks=True) == state.stage
    most: int = probes["max_per_stage"][problem.depth]
    return signal in probes["uncounted"] or (state.probed if here else 0) < most


def advance(
    state: InterviewState,
    signal: str,
    policy: Mapping[str, Any],
    problem: InterviewProblem,
    heard: Heard = Heard(),  # noqa: B008 - frozen
) -> tuple[InterviewState, Step]:
    """The interview after one signal, and what the interviewer says to it."""
    if signal not in policy["events"]:
        raise UnknownSignalError(signal)
    asks = heard.ask if _may_ask(heard.ask, state, signal, policy, problem) else None
    covered = tuple(f.id for f in problem.follow_ups if f.id in heard.covered and f.id not in state.said)
    state = replace(state, said=state.said | set(covered))
    say: list[str] = []
    rule = find_rule(policy, state.stage, signal)
    if asks is not None:
        say.append(asks)
        state = replace(state, said=state.said | {asks})
    elif rule is not None:
        for selector in rule["say"]:
            line = _resolve(selector, state, policy, problem)
            if line is not None:
                say.append(line[0])
                state = replace(state, hint_level=line[1], said=state.said | {line[0]})
    stage = _next_stage(state, signal, policy, asks=asks is not None)
    if stage != state.stage:
        state = replace(state, stage=stage, hint_level=0, probed=0)
    if asks is not None and signal not in policy["probes"]["uncounted"]:
        state = replace(state, probed=state.probed + 1)
    return state, Step(signal, tuple(say), state.stage, state.hint_level, asks, covered)


def run(
    signals: Iterable[str],
    policy: Mapping[str, Any],
    problem: InterviewProblem,
    heard: Mapping[int, Heard] | None = None,
) -> list[Step]:
    """A whole interview, from its first signal. `heard` has what came with a signal, by its place."""
    state, steps = start_state(policy), []
    for at, signal in enumerate(signals):
        state, step = advance(state, signal, policy, problem, (heard or {}).get(at, Heard()))
        steps.append(step)
    return steps


def check_steps(recorded: Sequence[Step], policy: Mapping[str, Any], problem: InterviewProblem) -> int | None:
    """The position of the first recorded step the rules do not give, or None if all agree."""
    state = start_state(policy)
    for index, step in enumerate(recorded):
        try:
            state, expected = advance(state, step.signal, policy, problem, Heard(step.asks, step.covered))
        except UnknownSignalError:
            return index
        if expected != step:
            return index
    return None
