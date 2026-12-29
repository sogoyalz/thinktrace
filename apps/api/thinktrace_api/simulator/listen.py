"""What the interviewer makes of the learner's own words: at most one follow-up question.

The rules in the policy (engine.py) react to what the learner does. This looks at what they wrote or
said, and at their code, and picks the one thing most worth asking about:

1. a sentence that states something known to go wrong, or that the problem does not promise;
2. words and code that do not go together, or a cost that does not fit the plan;
3. what the signal is about and the words leave open: a cost without its memory, a test that is not
   named, an idea the learner is not sure of or gave in a few words, a reason that is missing.

It uses the same reading as the feedback (feedback/concepts.py, session_rules.py), so the two never
disagree. It is as deterministic as the policy, and as limited: it compares words. So a follow-up only
ever asks. It never says that something is right or wrong, and never gives a step of the solution.

With no words, or nothing to ask, the answer is None and the policy goes on alone. The website does the
same when this cannot be reached.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any, Literal

from thinktrace_api.feedback import complexity, concepts, session_rules
from thinktrace_api.feedback.concept_data import CONCEPTS, COSTS, ProblemConcepts
from thinktrace_api.feedback.evidence import Record, Statement
from thinktrace_api.feedback.matching import ideas, share
from thinktrace_api.feedback.session_rules import ProblemFacts

# Why a follow-up is asked, for the learner and the replay.
Why = Literal["second_look", "promise", "code", "cost", "unsure", "short", "reason", "way", "test", "given", "stuck"]

PREFIX = "probe-"
# Follow-ups that fit any problem. None may give a step away or say that something is right.
GENERAL: Mapping[str, str] = {
    "promise": "Where does the problem promise that? If it does not, what changes in your plan?",
    "code-differs": "I don't see that in your code. Did your plan change, or does the code do it another way?",
    "example": "Take a small input and go through that again. Does it always hold?",
    "cost-check": "Let's count it together: which step repeats, how often does it run, and what does one run cost?",
    "cost-named": "How does the running time grow with the input? Name it, and say what n stands for.",
    "cost-space": "And the memory: what do you keep, and how does that grow with the input?",
    "cost-why": "Where does that cost come from? Point at the step that repeats.",
    "how": "Take the first example. What does your plan do with it, step by step?",
    "edge": "Which input would worry you most here, and what should your code return for it?",
    "may-happen": "That can happen, so be ready for it. What should your code do then?",
    "failing": "Let's slow down. Take the smallest failing case and say what each variable holds after every line.",
}
_MEMORY = re.compile(r"\b(?:space|memory|storage)\b", re.IGNORECASE)
_GIVEN = "Take this as given: {}. What does that change for your plan?"

# Where the learner says how they will do it, and where there is code to compare that with.
_PLANS = frozenset({"proposes_brute", "proposes_optimal"})
_HAS_CODE = frozenset({"implementation", "testing", "conclusion"})
# Too common in every problem to show that a question is about one of its facts.
_ANY_INPUT = frozenset(
    ideas(
        "input list array value number string character element node output function return answer problem allow order"
    )
)


@dataclass(frozen=True)
class FollowUp:
    id: str
    why: Why
    # The sentence it is about.
    about: Statement | None = None


@dataclass(frozen=True)
class Hearing:
    ask: FollowUp | None = None
    # The problem's own follow-ups that the learner's words already answer.
    covered: tuple[str, ...] = ()


def questions(problem_id: str, assumptions: Sequence[str]) -> dict[str, str]:
    """Every follow-up that may be asked about a problem, with its words."""
    known = CONCEPTS.get(problem_id, ProblemConcepts(()))
    own = {_own(problem_id, item.id): item.ask for item in known.concepts}
    own |= {_own(problem_id, item.id): item.ask for item in known.wrong}
    costs = {f"{PREFIX}cost-{c.id}": c.ask for c in COSTS if not c.problems or problem_id in c.problems}
    given = {_own(problem_id, f"given-{at}"): _GIVEN.format(text) for at, text in enumerate(assumptions, 1)}
    return {**{f"{PREFIX}{name}": text for name, text in GENERAL.items()}, **own, **costs, **given}


def _own(problem_id: str, name: str) -> str:
    return f"{PREFIX}{problem_id}-{name}"


def listen(
    facts: ProblemFacts,
    statements: Sequence[Statement],
    *,
    stage: str,
    signal: str,
    code: str | None = None,
    said: Iterable[str] = (),
    follow_ups: Sequence[Mapping[str, Any]] = (),
) -> Hearing:
    """The follow-up for one signal. `statements` are the learner's words so far, oldest first;
    `said` are the lines the interviewer has said already."""
    asked = frozenset(said)
    if signal == "test_fails":
        return Hearing(_first(_still_failing(asked), asked))
    record = Record(statements=statements, code=(), runs=(), final_code=code if stage in _HAS_CODE else None)
    if not statements:
        return Hearing()
    return Hearing(_first(_worth_asking(facts, record, stage, signal), asked), _covered(follow_ups, statements))


def _first(found: Iterable[FollowUp], asked: frozenset[str]) -> FollowUp | None:
    return next((item for item in found if item.id not in asked), None)


def _still_failing(asked: frozenset[str]) -> Iterable[FollowUp]:
    # The policy has two lines for a failing test. After them the same failure needs another way in.
    if {"ivb-test-10", "ivb-test-02"} <= asked:
        yield _general("failing", "stuck")


def _general(name: str, why: Why, about: Statement | None = None) -> FollowUp:
    return FollowUp(f"{PREFIX}{name}", why, about)


def _worth_asking(facts: ProblemFacts, record: Record, stage: str, signal: str) -> Iterable[FollowUp]:
    said = record.statements
    if signal == "asks_clarification":
        yield from _given(facts, said)
        return
    reading = concepts.read(facts.id, [s.text for s in said])
    for doubt in sorted(reading.doubts, key=lambda d: -d.at):
        name = f"{PREFIX}cost-{doubt.id}" if doubt.part == concepts.COMPLEXITY else _own(facts.id, doubt.id)
        yield FollowUp(name, "second_look", said[doubt.at])
    findings = {f.criterion_id: f for f in session_rules.evaluate(facts, record)}
    # A doubt makes a conflict too, and has a question of its own.
    yield from _conflicts({c: f for c, f in findings.items() if reading.doubt(c) is None}, said)
    if signal == "restates_problem" or signal == "states_assumption":
        return
    if signal == "states_complexity" or (stage == "conclusion" and signal == "answers"):
        yield from _about_cost(findings.get("complexity"), said)
        return
    if stage == "testing":
        testing = findings.get("testing")
        if testing is not None and testing.level == session_rules.NOT_OBSERVED:
            yield _general("edge", "test")
        return
    yield from _about_plan(facts, reading, said, signal)


def _quoted(finding: session_rules.Finding, said: Sequence[Statement]) -> Statement | None:
    quotes = {e.quote for e in finding.evidence if e.quote}
    return next((s for s in said if s.text in quotes), None)


_CONFLICTS: Mapping[str, tuple[str, Why]] = {
    "assumptions": ("promise", "promise"),
    "approach": ("code-differs", "code"),
    "correctness": ("example", "second_look"),
    "complexity": ("cost-check", "cost"),
}


def _conflicts(findings: Mapping[str, session_rules.Finding], said: Sequence[Statement]) -> Iterable[FollowUp]:
    for criterion, (name, why) in _CONFLICTS.items():
        finding = findings.get(criterion)
        if finding is not None and finding.level == session_rules.CONFLICT:
            yield _general(name, why, _quoted(finding, said))


def _about_cost(finding: session_rules.Finding | None, said: Sequence[Statement]) -> Iterable[FollowUp]:
    if finding is None or finding.level == session_rules.FOUND:
        return
    stated = [(s, c) for s in said if not s.text.endswith("?") for c in dict.fromkeys(complexity.claims(s.text))]
    if finding.level == session_rules.NOT_OBSERVED:
        yield _general("cost-named", "cost")
    elif stated and not any(_MEMORY.search(s.text) or c.of == complexity.SPACE for s, c in stated):
        yield _general("cost-space", "cost", stated[-1][0])
    elif finding.level != session_rules.UNCHECKED:
        # "Unchecked" is a cost with its reason, which nothing here can judge. Asking again adds nothing.
        yield _general("cost-why", "cost", _quoted(finding, said))


def _about_plan(
    facts: ProblemFacts, reading: concepts.Reading, said: Sequence[Statement], signal: str
) -> Iterable[FollowUp]:
    """The plan and the reason for it, in the order in which an interviewer needs them."""

    def ask(heard: concepts.Heard, why: Why) -> FollowUp:
        return FollowUp(_own(facts.id, heard.concept.id), why, said[heard.at[-1]] if heard.at else None)

    yield from (ask(h, "unsure") for h in reading.in_state("unsure", "how", "why", "part"))
    way = [*reading.in_state("explained", "how"), *reading.in_state("brief", "how")]
    if not way and signal in _PLANS:
        yield _general("how", "way")
        return
    if not reading.in_state("explained", "how"):
        yield from (ask(h, "short") for h in reading.in_state("brief", "how"))
    if signal == "proposes_brute":
        return  # Why it works is seldom the question; the policy asks where the time goes.
    if way and not reading.in_state("explained", "why"):
        yield from (ask(h, "short") for h in reading.in_state("brief", "why"))
        yield from (replace(ask(h, "reason"), about=None) for h in reading.in_state("missing", "why")[:1])


def _given(facts: ProblemFacts, said: Sequence[Statement]) -> Iterable[FollowUp]:
    """The newest question about the input that the problem itself answers. A kind of input that can
    come is given back as a question; what the problem promises is told."""
    newest = next((s for s in reversed(said) if s.text.endswith("?")), None)
    words = _special(newest.text) if newest else frozenset()
    if newest is None or not words:
        return
    cases = [
        len(special)
        for case in facts.edge_cases
        if (special := _special(case)) and special <= words and len(special) * 2 >= len(words)
    ]
    promised = [
        (shared, -at)
        for at, text in enumerate(facts.assumptions, 1)
        if (shared := len(words & (special := _special(text)))) * 2 >= len(words)
        and (shared >= 2 or (shared == 1 and _first_idea(text) in words and len(special) <= 2))
    ]
    if cases and (not promised or max(cases) >= max(promised)[0]):
        yield _general("may-happen", "given", newest)
    elif promised:
        yield FollowUp(_own(facts.id, f"given-{-max(promised)[1]}"), "given", newest)


def _first_idea(text: str) -> str | None:
    return next((idea for idea in ideas(text) if idea not in _ANY_INPUT), None)


def _special(text: str) -> frozenset[str]:
    return frozenset(ideas(text)) - _ANY_INPUT


def _covered(follow_ups: Sequence[Mapping[str, Any]], said: Sequence[Statement]) -> tuple[str, ...]:
    """Follow-ups that need not be asked: one sentence or another has every point of the answer."""
    texts = [s.text for s in said if not s.text.endswith("?")]

    def answered(point: str) -> bool:
        return any(part >= 0.75 and shared >= 2 for part, shared in (share(point, text) for text in texts))

    return tuple(f["id"] for f in follow_ups if f.get("expected") and all(answered(p) for p in f["expected"]))
