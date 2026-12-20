"""Rating a practice session on its problem's rubric.

Each criterion gets one finding: 0 (the submitted code clearly did not work, and nothing
explains it), 1 (partly), 2 (enough), 3 (strong), or None for "not observed". None is never a
fault: it means that nothing in the notes, the transcript or the runs showed it. The rules see
words, not meaning, so every explanation says what was found, never that an answer is right.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, replace

from thinktrace_api.feedback import complexity
from thinktrace_api.feedback.evidence import Evidence, Record, RunFact, Statement
from thinktrace_api.feedback.growth import UNKNOWN
from thinktrace_api.feedback.matching import find_point, ideas, share

# The kinds of finding, named as in content/coaching/feedback.json.
STRENGTH = "observed-strength"
GAP = "observed-gap"
UNOBSERVED = "unobserved"
REVISION = "revision"

MAX_EVIDENCE = 4
# What an interview records when code comes before an approach, and the hint that gives the
# problem's key idea away (content/simulator/policy.json).
RUSHED = "rushes_to_code"
KEY_IDEA = "sim-hint-direct"

_REASON = re.compile(
    r"\b(because|since|so that|that way|which means|that means|otherwise|therefore|hence|the reason|matters|so if|"
    r"if [^.]{8,}, |, so |so (?:i|it|the|that|each|any|every|no|nothing|when|whenever)\b)",
    re.IGNORECASE,
)
_GENERAL = re.compile(
    r"\b(any|every|each|always|never|only|invariant|induction|at most|at least|exactly|guarantee\w*|must|already|"
    r"nothing|no longer|can't|cannot|until|whole|all)\b",
    re.IGNORECASE,
)
_ASSUME = re.compile(
    r"\b(assum\w+|suppose|confirm|clarif\w+|we count|treat\w*|i take it|given that|the input (?:is|can|may))\b", re.I
)
_OTHER_WAY = re.compile(
    r"\b(brute|naive|baseline|simple(?:st)? (?:approach|way)|alternative\w*|instead|could also|rather than|"
    r"another (?:way|option|approach)|trade-?offs?|slow(?:er)?|better|versus|compared)\b",
    re.IGNORECASE,
)
_CHANGED = re.compile(
    r"\b(actually|on second thought|i (?:was|had) (?:wrong|missed)|that(?:'s| is) wrong|that violates|"
    r"(?:i'll|i will|i'd|let me|i) (?:change|switch|reverse|fix|correct|replace|rewrite|move to))\b",
    re.IGNORECASE,
)
_TEST_WORDS = re.compile(r"\b(test\w*|edge|(?<!base )cases?|examples?|try|check with)\b", re.IGNORECASE)
_DECISION = re.compile(
    r"\b(i'll|i will|i'd|i would|i can|i keep|i use|i need|i count|i start|i add|i check|i want|let me|my plan|"
    r"first,|then i|the (?:idea|plan|approach|map|set|stack|queue|heap|table|window|state|key) )\b",
    re.IGNORECASE,
)
# What interviewers usually try first, whatever the problem.
_COMMON_EDGES = (
    "empty",
    "single element",
    "duplicate values",
    "negative values",
    "very large input",
    "no answer",
    "already sorted",
)


# In a test case, these words name the kind of input and not what is special about it.
_PLAIN_INPUT = frozenset(
    ideas("value element node list string tree array input target order number case amount course word item target")
)


@dataclass(frozen=True)
class Criterion:
    id: str
    name: str
    expected: Sequence[str]


@dataclass(frozen=True)
class Approach:
    name: str
    idea: str
    time: str
    space: str


@dataclass(frozen=True)
class ProblemFacts:
    criteria: Sequence[Criterion]
    approaches: Sequence[Approach] = ()
    assumptions: Sequence[str] = ()
    edge_cases: Sequence[str] = ()
    correctness: str = ""


@dataclass(frozen=True)
class Finding:
    criterion_id: str
    kind: str
    rating: int | None
    evidence: tuple[Evidence, ...]
    explanation: str


@dataclass(frozen=True)
class _Judged:
    kind: str
    rating: int | None
    quotes: Sequence[Statement]
    explanation: str
    runs: Sequence[RunFact] = ()


def clock(t_ms: int) -> str:
    minutes, seconds = divmod(t_ms // 1000, 60)
    return f"{minutes}:{seconds:02d}"


def _matched(points: Iterable[str], statements: Sequence[Statement]) -> dict[str, list[Statement]]:
    """Each point that was covered, with the sentences that cover it."""
    texts = [s.text for s in statements]
    found = {}
    for point in points:
        match = find_point(point, texts)
        if match is not None:
            found[point] = list(statements[match.start : match.start + match.length])
    return found


def _unique(statements: Iterable[Statement]) -> list[Statement]:
    return sorted(dict.fromkeys(statements), key=lambda s: s.t_ms)


def _has_reason(statement: Statement) -> bool:
    return _REASON.search(statement.text) is not None


def _not_seen(text: str) -> _Judged:
    return _Judged(UNOBSERVED, None, (), text)


def _assumptions(facts: ProblemFacts, criterion: Criterion, record: Record) -> _Judged:
    first_run = min((r.t_ms for r in record.runs), default=None)
    early = [s for s in record.statements if first_run is None or s.t_ms <= first_run]
    asked = [
        s for s in early if len(ideas(s.text)) >= 3 and (s.text.endswith("?") or _ASSUME.search(s.text) is not None)
    ]
    covered = _matched([*criterion.expected, *facts.assumptions], early)
    if not asked and not covered:
        return _not_seen(
            "I didn't find a question or an assumption about the input. That isn't a mistake in what you said; it's "
            "an opportunity. Next time, say in one sentence what the input can and can't contain before you plan."
        )
    quotes = _unique([*asked, *(s for found in covered.values() for s in found)])
    when = clock(quotes[0].t_ms)
    if asked and len(asked) + len(covered) >= 2:
        text = f"From {when} you settled what the input can contain before relying on it. Keep doing that."
        return _Judged(STRENGTH, 3, quotes, text)
    if asked or len(covered) >= 2:
        text = f"At {when} you pinned down part of the problem. One more question, such as what to do with an "
        return _Judged(STRENGTH, 2, quotes, text + "empty input, would make the ground firmer.")
    text = f"At {when} you touched on what the input can contain, but not as an assumption. Say it as one, so the "
    return _Judged(GAP, 1, quotes, text + "interviewer can correct you early.")


def _approach(facts: ProblemFacts, criterion: Criterion, record: Record) -> _Judged:
    statements = record.statements
    named: dict[str, list[Statement]] = {}
    for approach in facts.approaches:
        found = _matched([approach.name, approach.idea], statements)
        if found:
            named[approach.name] = [s for quotes in found.values() for s in quotes]
    covered = _matched(criterion.expected, statements)
    related = _unique([*(s for q in named.values() for s in q), *(s for q in covered.values() for s in q)])
    changed = [s for s in statements if _CHANGED.search(s.text) and len(ideas(s.text)) >= 4]
    if not related and not changed:
        return _not_seen(
            "I didn't find a description of your approach. You may have had one clearly in mind. Next time, say the "
            "idea in a sentence or two before you write the code."
        )
    explained = [s for s in related if _has_reason(s) or len(ideas(s.text)) >= 7]
    others = [s for s in statements if _OTHER_WAY.search(s.text) and len(ideas(s.text)) >= 4]
    if changed:
        reasons = [s for s in statements if changed[0].t_ms - 30_000 <= s.t_ms <= changed[0].t_ms + 30_000]
        why = any(_has_reason(s) for s in reasons) or len(reasons) >= 2
        quotes = _unique([*changed[:2], *explained])
        if why:
            text = f"At {clock(changed[0].t_ms)} you changed your plan and said why. That's a change of plan with a "
            return _Judged(
                REVISION, 3 if explained else 2, quotes, text + "reason, not a contradiction, and it is clear."
            )
        text = f"At {clock(changed[0].t_ms)} you changed your plan, but I didn't find the reason. Say what you "
        return _Judged(REVISION, 2 if explained else 1, quotes, text + "noticed that made you change it.")
    when = clock(related[0].t_ms)
    if explained and (others or len(named) > 1):
        text = f"From {when} you explained your approach and set it beside another way to do it. Showing the "
        return _Judged(STRENGTH, 3, _unique([*explained, *others]), text + "trade-off is what makes a choice clear.")
    if explained:
        text = f"At {when} you explained your approach. I didn't find an alternative. You may have known one: naming "
        return _Judged(STRENGTH, 2, explained, text + "it, with its cost, shows that you weighed the choice.")
    text = f"At {when} you named an approach without saying how it works here. Say what it stores or compares, and "
    return _Judged(GAP, 1, related, text + "why that fits this problem.")


def _how_it_went(judged: _Judged, record: Record) -> str:
    """What the hints and the order of work add to what is said about the approach. They are
    facts to learn from: they never change the rating."""
    text = ""
    rushed = record.rushed_t_ms
    # The notes may hold a plan from before that the interview was not told about.
    if rushed is not None and all(s.t_ms > rushed for s in judged.quotes):
        text += f" You started to write code at {clock(rushed)}, before I saw an approach."
        if judged.quotes:  # without them, the advice is there already
            text += " Next time, give the first minutes to the plan: it is easier to change than code."
    if record.hints:
        count = len(record.hints)
        text += f" You used {count} hint{'' if count == 1 else 's'}"
        if any(h.hint_id == KEY_IDEA for h in record.hints):
            text += ", including the one that gives the key idea away. That's a fine way to learn. To see whether it "
            text += "stuck, solve this problem again in a few days without hints."
        else:
            text += ". That's what they are for. Next time, try a small example by hand before you ask for one."
    return text


def _argues(text: str) -> bool:
    return _REASON.search(text) is not None and _GENERAL.search(text) is not None


def _correctness(facts: ProblemFacts, criterion: Criterion, record: Record) -> _Judged:
    statements = [s for s in record.statements if not s.text.endswith("?")]
    covered = {
        point: found
        for point, found in _matched(criterion.expected, statements).items()
        if any(_has_reason(s) or _GENERAL.search(s.text) for s in found)
    }
    backed = [s for s in statements if share(facts.correctness, s.text)[1] >= 3 and _GENERAL.search(s.text)]
    argued = [s for s in statements if _argues(s.text) and len(ideas(s.text)) >= 5]
    submits = [r for r in record.runs if r.kind == "submit"]
    last = submits[-1] if submits else None
    failed = last is not None and last.status != "pass"
    reasons = _unique([*(s for found in covered.values() for s in found), *backed, *argued])
    reasons = [s for s in reasons if len(ideas(s.text)) >= 3]
    if last is not None and last.status == "timeout" and last.passed > 0:
        text = f"Your last submit, at {clock(last.t_ms)}, ran out of time after {last.passed} of {last.total} tests. "
        text += "The idea may be right, but too slow for a large input. Look for work it repeats, and count how often "
        return _Judged(GAP, 1, reasons, text + "the innermost step runs.", [last])
    if last is not None and failed:
        text = f"Your last submit, at {clock(last.t_ms)}, passed {last.passed} of {last.total} tests. "
        if reasons:
            text += "You did give a reason for your approach; go back to it with the first failing test in hand."
            return _Judged(GAP, 1, reasons, text, [last])
        text += "I also didn't find a reason why it should work. Trace the first failing test by hand, then say what "
        return _Judged(GAP, 0 if last.passed * 2 < last.total else 1, (), text + "has to hold at every step.", [last])
    if not reasons:
        if last is not None:
            text = f"Your submit at {clock(last.t_ms)} passed all {last.total} tests, but I didn't find why it works. "
            return _Judged(GAP, 1, (), text + "Give one reason that holds for every input, not just the tests.", [last])
        return _not_seen(
            "I didn't find a reason why your solution is correct. You may have had one. Next time, say what is always "
            "true while your code runs, and why that gives the right answer."
        )
    runs = [last] if last else []
    when = clock(reasons[0].t_ms)
    if len(reasons) >= 2 or ((covered or backed) and argued):
        text = f"From {when} you argued why your approach works for every input, not just the example."
        return _Judged(STRENGTH, 3, reasons, text, runs)
    if argued or backed:
        text = f"At {when} you gave a reason why your approach works. To make it stronger, say what stays true at "
        return _Judged(STRENGTH, 2, reasons, text + "every step, and why nothing is missed.", runs)
    text = f"At {when} you came close to saying why this works. Finish the thought: give a reason that holds for "
    return _Judged(GAP, 1, reasons, text + "every input.", runs)


def unexpected_times(facts: ProblemFacts, statements: Sequence[Statement]) -> list[tuple[Statement, complexity.Claim]]:
    """The time costs given, when none of them is usual for this problem. With one usual cost
    among them it is empty: the others may belong to a baseline. A cost that could not be read is
    left out: nothing can be said against it."""
    known = {claim.cost for approach in facts.approaches for claim in complexity.claims(approach.time)}
    for criterion in facts.criteria:
        if criterion.id == "complexity":
            known |= {c.cost for fact in criterion.expected for c in complexity.claims(fact) if c.of == complexity.TIME}
    times = [
        (s, claim)
        for s in statements
        if not s.text.endswith("?")
        for claim in complexity.claims(s.text)
        if claim.of == complexity.TIME and claim.cost != UNKNOWN
    ]
    return times if known and all(claim.cost not in known for _, claim in times) else []


def names_without_reason(facts: ProblemFacts, statements: Sequence[Statement]) -> bool:
    """An approach is named, with nothing about how or why it works here."""
    criterion = next((c for c in facts.criteria if c.id == "approach"), None)
    if criterion is None:
        return False
    return _approach(facts, criterion, Record(statements=statements, code=(), runs=())).kind == GAP


def _complexity(facts: ProblemFacts, criterion: Criterion, record: Record) -> _Judged:
    stated = [(s, claim) for s in record.statements if not s.text.endswith("?") for claim in complexity.claims(s.text)]
    if not stated:
        return _not_seen(
            "I didn't find a time or space cost. Mention both next time, even briefly, with what the size stands for."
        )
    quotes = _unique(s for s, _ in stated)
    when = clock(quotes[0].t_ms)
    times = unexpected_times(facts, record.statements)
    if times:
        statement, claim = times[0]
        article = "an" if claim.cost[0] in "aeio" or claim.cost.startswith("n ") else "a"
        text = f"At {clock(statement.t_ms)} you gave {article} {claim.cost} time, which isn't one I expected for the "
        text += "usual approaches to this problem. It may be right for yours: check it by counting how often each "
        text += "step runs."
        return _Judged(GAP, 1, _unique(s for s, _ in times), text)
    unread = _unique(s for s, claim in stated if claim.cost == UNKNOWN)
    if unread and not any(c.of == complexity.TIME and c.cost != UNKNOWN for _, c in stated):
        text = f"At {clock(unread[0].t_ms)} you gave a cost I couldn't read, so I can't say whether it fits. "
        text += "Check it by counting how often each step runs, and write it in its simplest form, such as O(n log n)."
        return _Judged(GAP, 1, unread, text)
    both = {claim.of for _, claim in stated} == {complexity.TIME, complexity.SPACE}
    why = any(_has_reason(s) or len(ideas(s.text)) >= 6 for s in quotes)
    if both and why:
        text = f"At {when} you gave the cost in time and in space, and where it comes from. Building the cost from the "
        return _Judged(STRENGTH, 3, quotes, text + "steps is clearer than quoting a formula.")
    if both or why:
        missing = "what it comes from" if both else "the other half, time or space"
        text = f"At {when} you gave a cost. Add {missing}, and the answer is complete."
        return _Judged(STRENGTH, 2, quotes, text)
    text = f"At {when} you named a cost without saying what it comes from. Say which step repeats, how often, and what "
    return _Judged(GAP, 1, quotes, text + "you keep in memory.")


def _cases_in(text: str, cases: Iterable[str]) -> set[str]:
    """The test cases a sentence names. Each is given as what is special about it."""
    said = set(ideas(text))
    named = set()
    for case in cases:
        special = set(ideas(case)) - _PLAIN_INPUT
        if special and len(special & said) * 2 > len(special):
            named.add(" ".join(sorted(special & said)))
    return named


def _testing(facts: ProblemFacts, criterion: Criterion, record: Record) -> _Judged:
    said = [s for s in record.statements if not s.text.endswith("?")]
    cases: set[str] = set()
    quotes = []
    for statement in said:
        named = _cases_in(statement.text, [*criterion.expected, *facts.edge_cases, *_COMMON_EDGES])
        # Cases are often just listed ("An empty list, a single value, ..."), with no verb.
        if named and (_TEST_WORDS.search(statement.text) or (len(named) >= 2 and statement.text.count(",") >= 2)):
            quotes.append(statement)
            cases |= named
    submits = [r for r in record.runs if r.kind == "submit"]
    tried = [r for r in record.runs if r.kind == "run" and (not submits or r.t_ms <= submits[0].t_ms)]
    runs = [*tried[:1], *submits[-1:]]
    if not cases and not runs:
        return _not_seen(
            "I didn't find a test run or a case you would try. Next time, name two cases that could break your code, "
            "and say what each should give."
        )
    when = clock(min([*(s.t_ms for s in quotes), *(r.t_ms for r in runs)]))
    if len(cases) >= 2:
        if runs and not tried:
            text = f"From {when} you named cases that could break your code. You submitted without running the "
            return _Judged(STRENGTH, 2, quotes, text + "example first; a quick run catches small slips.", runs)
        text = f"From {when} you named cases that could break your code. Picking tests for a reason beats running "
        return _Judged(STRENGTH, 3, quotes, text + "random ones.", runs)
    if cases:
        text = f"At {when} you named a case to test. Look for one more that could break your code, such as an empty "
        return _Judged(STRENGTH if tried else GAP, 2 if tried else 1, quotes, text + "or repeated input.", runs)
    text = f"You ran the tests at {when}, but I didn't find a case of your own. Say out loud which input worries you, "
    return _Judged(GAP, 1, (), text + "and what it should give.", runs)


def _communication(facts: ProblemFacts, criterion: Criterion, record: Record) -> _Judged:
    """Whether decisions come with reasons. Never accent, fluency, speed or silence."""
    statements = [s for s in record.statements if len(ideas(s.text)) >= 3]
    if not statements:
        return _not_seen(
            "I didn't find any notes or words to go by, so there is nothing to say about how you explained your work."
        )
    decisions = [s for s in statements if _DECISION.search(s.text)]
    reasoned = [s for s in statements if _has_reason(s)]
    covered = _matched(criterion.expected, statements)
    both = [s for s in decisions if _has_reason(s)]
    best = _unique([*both, *(s for found in covered.values() for s in found), *reasoned])
    if len(reasoned) >= 3 and len(decisions) >= 2:
        text = f"From {clock(best[0].t_ms)} you said what you were doing and why, again and again. That's thinking "
        return _Judged(STRENGTH, 3, best, text + "aloud that an interviewer can follow.")
    if len(reasoned) >= 2 or (reasoned and decisions):
        text = f"At {clock(best[0].t_ms)} you gave a reason along with what you did. Do that for each decision, and "
        return _Judged(STRENGTH, 2, best, text + "end with a short summary.")
    quotes = _unique([*reasoned, *decisions]) or statements
    text = f"At {clock(quotes[0].t_ms)} you said what you would do, but rarely why. Add a short reason to each "
    return _Judged(GAP, 1, quotes, text + "decision.")


_RULES: dict[str, Callable[[ProblemFacts, Criterion, Record], _Judged]] = {
    "assumptions": _assumptions,
    "approach": _approach,
    "correctness": _correctness,
    "complexity": _complexity,
    "testing": _testing,
    "communication": _communication,
}


def _checked(finding: Finding, record: Record) -> Finding:
    """The finding with only the evidence that is really in the record. A finding that claims to
    have seen something, with nothing left to show for it, becomes "not observed"."""
    evidence = tuple(e for e in finding.evidence if record.holds(e))
    if evidence == finding.evidence:
        return finding
    if evidence:
        return replace(finding, evidence=evidence)
    text = "I couldn't point at what this was based on, so it isn't rated."
    return replace(finding, kind=UNOBSERVED, rating=None, evidence=(), explanation=text)


def evaluate(facts: ProblemFacts, record: Record) -> list[Finding]:
    """One finding for each criterion that has a rule, in the rubric's order."""
    findings = []
    for criterion in facts.criteria:
        rule = _RULES.get(criterion.id)
        if rule is None:
            continue
        judged = rule(facts, criterion, record)
        runs = [record.run(r) for r in judged.runs]
        quotes = [record.quote(s) for s in judged.quotes[: MAX_EVIDENCE - len(runs)]]
        finding = Finding(
            criterion_id=criterion.id,
            kind=judged.kind,
            rating=judged.rating,
            evidence=tuple(sorted([*quotes, *runs], key=lambda e: e.t_ms)),
            explanation=judged.explanation + (_how_it_went(judged, record) if criterion.id == "approach" else ""),
        )
        findings.append(_checked(finding, record))
    return findings
