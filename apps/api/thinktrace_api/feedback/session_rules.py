"""Setting what a practice session shows beside its problem's rubric.

Each criterion gets one finding with a level:

- "found": what these rules look for was there;
- "partly": some of it was;
- "unchecked": the learner did say something on this, and nothing here can tell whether it is right;
- "conflict": two things in the session do not go together, such as a claim and a failed test;
- "not_observed": nothing to go on. Never a fault.

None of these is a grade. The rules compare words, test runs and the shape of the code. They
cannot tell whether an argument is right, so no text here may say that it is: only what was
found, where, and what the learner can check. docs/FEEDBACK.md explains why there is no score.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Literal

from thinktrace_api.feedback import code_facts, complexity, concepts, doubts, work
from thinktrace_api.feedback.evidence import Evidence, Record, RunFact, Statement
from thinktrace_api.feedback.growth import UNKNOWN
from thinktrace_api.feedback.matching import Claim, find_point, ideas, is_denied, read_claims, says_otherwise, share
from thinktrace_api.feedback.reading import denies, plain
from thinktrace_api.feedback.sense import Library, reads_as_sentences

# The kinds of finding, named as in content/coaching/feedback.json.
STRENGTH = "observed-strength"
GAP = "observed-gap"
UNOBSERVED = "unobserved"
REVISION = "revision"

FindingLevel = Literal["found", "partly", "unchecked", "conflict", "not_observed"]
FOUND: FindingLevel = "found"
PARTLY: FindingLevel = "partly"
UNCHECKED: FindingLevel = "unchecked"
CONFLICT: FindingLevel = "conflict"
NOT_OBSERVED: FindingLevel = "not_observed"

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
# "It can be empty", "in any order", "I can't assume that ...": the plan has to work for more inputs.
_ALLOWS_MORE = re.compile(
    r"\b(?:can|may|might|could) (?:also |still |even )?(?:be|contain|have|hold|repeat|include|come)\b|"
    r"\bany order\b|(?:can't|cannot|can\u2019t) assume\b",
    re.IGNORECASE,
)
_OTHER_WAY = re.compile(
    r"\b(brute|naive|baseline|simple(?:st)? (?:approach|way)|alternative\w*|instead|could also|rather than|"
    r"another (?:way|option|approach)|trade-?offs?|slow(?:er)?|better|versus|compared)\b",
    re.IGNORECASE,
)
_CHANGED = re.compile(
    r"\b(actually|on second thought|i (?:was|had) (?:wrong|missed)|that(?:'s| is) wrong|that violates|"
    r"(?:i'll|i will|i'd|let me|i) (?:change|switch|fix|correct|replace|rewrite|move to|"
    r"reverse (?:that|this|the (?:order|check|comparison|two))))\b",
    re.IGNORECASE,
)
_TAKEN_BACK = re.compile(
    r"\b(wait|nothing says|no,|hold on|scratch that|never mind|not (?:promised|given|guaranteed))", re.IGNORECASE
)
_TEST_WORDS = re.compile(
    r"\b(test\w*|edge|(?<!base )cases?|examples?|try|check (?:with|an?|the)|"
    r"(?:has|have|ought) to (?:pass|fail|give|say)|should (?:pass|fail|give|return|be))\b",
    re.IGNORECASE,
)
# "I did not test ...", "I haven't tried ...", "I will not assume anything": it was not done. "I
# can't assume that it is sorted" does say something about the input.
_NOT_DONE = re.compile(
    r"(?:\bnot|\bnever|n['\u2019]t)\s+(?:(?:test|try|tried|check|confirm|clarif)\w*|assum\w+ anything)\b",
    re.IGNORECASE,
)
# The tests as the reason: "it passed every test, so it always works", "because all tests pass".
# Tests show that some inputs work, never that all do.
_PASSED = (
    r"(?:\b(?:tests?|examples?)\b[^.;]*?\b(?:pass(?:e[sd]|ing)?|green|works?|gives? the (?:right|correct|expected))\b"
    r"|\bpass(?:e[sd]|ing)\b[^.;]*?\b(?:tests?|examples?)\b)"
)
_TESTS_AS_REASON = re.compile(
    rf"\b(?:because|since)\s+(?:\w+\s+){{0,2}}{_PASSED}|"
    rf"{_PASSED}[^.;]*\b(?:so|therefore|hence|which means|that means)\b",
    re.IGNORECASE,
)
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


# Words for inputs that fit any problem, so a question about them is never "off the problem".
_INPUT_WORDS = frozenset(
    ideas(
        "input output empty single duplicate repeat negative positive zero sorted order unique valid invalid null none "
        "large small size length range limit maximum minimum number integer string character value list array index "
        "memory change modify in place return answer guarantee contain case overflow"
    )
)


# What a short question asks about those inputs.
_MAY_BE = frozenset(ideas("allow permit possible expect assume there"))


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
    # What people often get wrong here. Only ever used to ask for a second look.
    common_mistakes: Sequence[str] = ()
    # Its id and its words, to tell whether the learner's words are about it.
    id: str = ""
    title: str = ""
    statement: str = ""

    def words(self) -> frozenset[str]:
        """Every idea in what the problem and its rubric say."""
        texts = [
            self.title,
            self.statement,
            self.correctness,
            *self.assumptions,
            *self.edge_cases,
            *(f"{a.name}. {a.idea}" for a in self.approaches),
            *(fact for criterion in self.criteria for fact in criterion.expected),
        ]
        return frozenset(idea for text in texts for idea in ideas(text)) | _INPUT_WORDS


@dataclass(frozen=True)
class Finding:
    criterion_id: str
    kind: str
    level: FindingLevel
    evidence: tuple[Evidence, ...]
    explanation: str


@dataclass(frozen=True)
class _Judged:
    kind: str
    level: FindingLevel
    quotes: Sequence[Statement]
    explanation: str
    runs: Sequence[RunFact] = ()
    # The rubric's point, or the approach, that a sentence was matched with.
    concepts: Mapping[Statement, str] = field(default_factory=dict)


def clock(t_ms: int) -> str:
    minutes, seconds = divmod(t_ms // 1000, 60)
    return f"{minutes}:{seconds:02d}"


def _matched(points: Iterable[str], statements: Sequence[Statement]) -> dict[str, list[Statement]]:
    """Each point that was covered, with the sentences that cover it. A sentence that denies the
    point does not cover it."""
    texts = [s.text for s in statements]
    said = read_claims(texts)
    found = {}
    for point in points:
        wanted = read_claims([point])[0]

        def fits(start: int, length: int, wanted: list[Claim] = wanted) -> bool:
            return not says_otherwise(wanted, [c for claims in said[start : start + length] for c in claims])

        match = find_point(point, texts, fits=fits)
        if match is not None:
            found[point] = list(statements[match.start : match.start + match.length])
    return found


def _states_another_cost(point: str, text: str) -> bool:
    """Both give a cost in time, or both in space, and it is not the same one."""
    wanted, said = complexity.claims(point), complexity.claims(text)
    for of in (complexity.TIME, complexity.SPACE):
        costs, given = {c.cost for c in wanted if c.of == of}, {c.cost for c in said if c.of == of}
        if costs and given and not costs & given:
            return True
    return False


def _concepts(*matches: Mapping[str, Sequence[Statement]]) -> dict[Statement, str]:
    """The first point each sentence was matched with. The learner sees it as "Read as", so a point
    with another cost than the sentence gives is left out: "O(n) time" is never read as "O(n^2) time"."""
    named: dict[Statement, str] = {}
    for found in matches:
        for point, statements in found.items():
            for statement in statements:
                if not _states_another_cost(point, statement.text):
                    named.setdefault(statement, point)
    return named


def _about(facts: ProblemFacts, statement: Statement) -> bool:
    """The sentence has something to do with the problem: two of its ideas, and a third of them."""
    said = set(ideas(statement.text))
    shared = said & facts.words()
    return len(shared) >= 2 and len(shared) * 3 >= len(said)


def _touches(facts: ProblemFacts, statement: Statement) -> bool:
    """Less than `_about`: two ideas of the problem's own, whatever else is said. Enough to say
    "you said this", never to praise."""
    return len(set(ideas(statement.text)) & (facts.words() - _INPUT_WORDS)) >= 2


def _unique(statements: Iterable[Statement]) -> list[Statement]:
    return sorted(dict.fromkeys(statements), key=lambda s: s.t_ms)


def _has_reason(statement: Statement) -> bool:
    return _REASON.search(statement.text) is not None and not is_denied(statement.text)


def _not_seen(text: str) -> _Judged:
    return _Judged(UNOBSERVED, NOT_OBSERVED, (), text)


def _asks_about_input(text: str) -> bool:
    """A short question with nothing but input words in it: "Can the list be empty?"."""
    words = set(ideas(text))
    return text.endswith("?") and len(words) >= 2 and words <= _INPUT_WORDS | _MAY_BE


def _reason_to_check(
    facts: ProblemFacts, statements: Sequence[Statement], record: Record
) -> tuple[Statement, str] | None:
    """The first reason that turns round what the problem's own facts say. One from before a change
    of plan is left alone: the learner has moved on from it."""
    changed = max((s.t_ms for s in record.statements if _CHANGED.search(s.text)), default=-1)
    criterion = next((c for c in facts.criteria if c.id == "correctness"), None)
    known = [facts.correctness, *(criterion.expected if criterion else ()), *(a.idea for a in facts.approaches)]
    for statement in statements:
        if statement.t_ms < changed or not (_has_reason(statement) or _GENERAL.search(statement.text)):
            continue
        why = doubts.doubted_reason(statement.text, known, facts.common_mistakes)
        if why is not None:
            return statement, why
    return None


def _assumptions(facts: ProblemFacts, criterion: Criterion, record: Record) -> _Judged:
    first_run = min((r.t_ms for r in record.runs), default=None)
    early = [s for s in record.statements if first_run is None or s.t_ms <= first_run]
    asked = [
        s
        for s in early
        if (len(ideas(s.text)) >= 3 or _asks_about_input(s.text))
        and (s.text.endswith("?") or _ASSUME.search(s.text) is not None)
        and _about(facts, s)
        and not is_denied(s.text)
        and (s.text.endswith("?") or _NOT_DONE.search(s.text) is None)
    ]
    covered = _matched([*criterion.expected, *facts.assumptions], early)
    problem = [facts.statement, *facts.assumptions, *facts.edge_cases]
    changed = max((s.t_ms for s in early if _CHANGED.search(s.text) or _TAKEN_BACK.search(s.text)), default=-1)
    for statement in early:
        if statement.t_ms < changed:
            continue
        taken = doubts.doubted_assumption(statement.text, problem)
        if taken is not None:
            text = f"At {clock(statement.t_ms)} you took the input to be {taken}. I didn't find that in the problem. "
            text += "Read it again, or ask: if it isn't promised, your plan has to work without it."
            return _Judged(GAP, CONFLICT, [statement], text)
    if not asked and not covered:
        return _not_seen(
            "I didn't recognise a question or an assumption about the input. That isn't a mistake in "
            "what you said; it's an opportunity. Next time, say in one sentence what the input can and can't contain "
            "before you plan."
        )
    quotes = _unique([*asked, *(s for found in covered.values() for s in found)])
    concepts = _concepts(covered)
    when = clock(quotes[0].t_ms)
    if asked and not covered and not any(s.text.endswith("?") or _ALLOWS_MORE.search(s.text) for s in asked):
        # A question is good whatever the answer, and so is being ready for more than the problem
        # says. What is taken for granted can be wrong.
        text = f"At {when} you said what you assume. I didn't find it in the problem, and nothing I know speaks "
        return _Judged(GAP, UNCHECKED, quotes, text + "against it either. Read the problem again, or ask.")
    if asked and len(asked) + len(covered) >= 2:
        text = f"From {when} you asked about the input or said what you assume, before your first run. Check that "
        return _Judged(STRENGTH, FOUND, quotes, text + "each assumption agrees with the problem.", concepts=concepts)
    if asked or len(covered) >= 2:
        said_empty = any("empty" in s.text.lower() for s in early)
        other = "whether values can repeat" if said_empty else "what to do with an empty input"
        text = f"At {when} you said something about what the input can contain. One more question, such as {other}, "
        return _Judged(STRENGTH, FOUND, quotes, text + "would add to it.", concepts=concepts)
    text = f"At {when} you touched on what the input can contain, but not as an assumption. Say it as one, so the "
    return _Judged(GAP, PARTLY, quotes, text + "interviewer can correct you early.", concepts=concepts)


def _not_in_the_code(record: Record, since: int) -> tuple[Statement, str] | None:
    """A structure the learner said they use, from `since` on, that the final code has no sign of."""
    if record.final_code is None:
        return None
    submits = [r for r in record.runs if r.kind == "submit"]
    finished = bool(submits) and submits[-1].status == "pass"
    there = code_facts.structures_in(record.final_code, finished=finished)
    if there is None:
        return None
    later = [s for s in record.statements if s.t_ms >= since]
    for what, at in code_facts.said_structures([s.text for s in later]).items():
        if what not in there:
            return later[at], what
    return None


def _structures(facts: ProblemFacts, record: Record) -> dict[str, list[Statement]]:
    """The structures the learner said they use that a known approach uses too, or that are in
    their code. The code can speak for an approach that the rules do not know."""
    known = {
        what: approach.name
        for approach in reversed(facts.approaches)
        for what in code_facts.structures_named(f"{approach.name}. {approach.idea}")
    }
    there = code_facts.structures_in(record.final_code or "") or frozenset()
    found: dict[str, list[Statement]] = {}
    for what, at in code_facts.said_structures([s.text for s in record.statements]).items():
        if what in known:
            found.setdefault(known[what], []).append(record.statements[at])
        elif what in there:
            found.setdefault(f"{what}, which your final code uses", []).append(record.statements[at])
    return found


_DOES = re.compile(r"\b(?:i|we)(?:'ll| will| would| can| then| first| only| just| also| simply)* [a-z]+", re.IGNORECASE)


# "Edge cases I would try: ...", "I'd test an empty list". Not "I try every coin", nor "I check that
# the stack is empty", which are steps of a solution.
_TO_TEST = re.compile(
    r"^\W*(?:(?:my|some|the|other) )?(?:(?:edge|test|corner) cases?|tests?|cases? (?:to|i))\b|"
    r"\b(?:i|we)(?:['\u2019](?:d|ll)| would| will| should| want to| need to)? (?:also |then |first )?(?:test|try)\b"
    r"(?! (?:to|every|each|all|both|adding|taking)\b)",
    re.IGNORECASE,
)


def _lists_tests(facts: ProblemFacts, text: str) -> bool:
    """It says what to test, not how to solve the problem."""
    return _TO_TEST.search(text) is not None and bool(_cases_in(text, [*facts.edge_cases, *_COMMON_EDGES]))


def _unknown_way(facts: ProblemFacts, statements: Sequence[Statement]) -> list[Statement]:
    """Sentences that tell how the learner goes about it, in words that fit no known approach."""
    return [
        s
        for s in statements
        if _DOES.search(s.text)
        and len(ideas(s.text)) >= 7
        and _touches(facts, s)
        and not s.text.endswith("?")
        and not is_denied(s.text)
        and _NOT_DONE.search(s.text) is None
        and not complexity.claims(s.text)
    ]


def _approach(facts: ProblemFacts, criterion: Criterion, record: Record) -> _Judged:
    statements = [s for s in record.statements if not _lists_tests(facts, s.text)]
    named: dict[str, list[Statement]] = {}
    for approach in facts.approaches:
        found = _matched([approach.name, approach.idea], statements)
        if found:
            named[approach.name] = [s for quotes in found.values() for s in quotes]
    covered = _matched(criterion.expected, statements)
    structures = {
        what: kept
        for what, found in _structures(facts, record).items()
        if (kept := [s for s in found if s in statements])
    }
    concepts = _concepts(named, covered, structures)
    related = _unique(s for found in (named, covered, structures) for quotes in found.values() for s in quotes)
    changed = [s for s in statements if _CHANGED.search(s.text) and len(ideas(s.text)) >= 4 and _about(facts, s)]
    missing = _not_in_the_code(record, changed[0].t_ms if changed else 0)
    if not related and not changed and missing is None and (told := _unknown_way(facts, statements)):
        when = clock(told[0].t_ms)
        submits = [r for r in record.runs if r.kind == "submit"]
        text = f"At {when} you told how you would solve it, in a way that I don't know for this problem. "
        if submits and submits[-1].status == "pass":
            text += (
                f"Your last submit passed all {submits[-1].total} tests, so it may well work. Say what it stores or "
            )
            return _Judged(STRENGTH, FOUND, told, text + "compares at each step, and what it costs.", submits[-1:])
        # Naming a method says nothing about whether it fits. Without a passed submit, nothing here does.
        text += "I can't tell whether it works. Try it on a small example, step by step, and say what it stores or "
        return _Judged(GAP, UNCHECKED, told, text + "compares at each one.")
    if not related and not changed and missing is None:
        text = "I didn't recognise an approach that I know for this problem. You may have had one clearly in "
        text += (
            "mind, or used one I don't know. Next time, say the idea in a sentence or two before you write the code."
        )
        return _not_seen(text)
    if missing is not None:
        statement, what = missing
        text = f"At {clock(statement.t_ms)} you said you use {what}, but I didn't find one in your final code. If you "
        text += "changed your mind, say so when it happens, and why. If the code does it in another way, say how."
        return _Judged(GAP, CONFLICT, _unique([statement, *related[:2]]), text, concepts=concepts)
    explained = [s for s in related if _has_reason(s) or len(ideas(s.text)) >= 7]
    others = [s for s in statements if _OTHER_WAY.search(s.text) and len(ideas(s.text)) >= 4 and _about(facts, s)]
    if changed:
        reasons = [s for s in statements if changed[0].t_ms - 30_000 <= s.t_ms <= changed[0].t_ms + 30_000]
        why = any(_has_reason(s) for s in reasons) or len(reasons) >= 2
        quotes = _unique([*changed[:2], *explained])
        when = clock(changed[0].t_ms)
        if why:
            text = f"At {when} you changed your plan, with words around it that seem to say why. A change of plan is "
            text += "not a mistake or a contradiction. Check that a listener would hear what made you change it."
            return _Judged(REVISION, FOUND if related else PARTLY, quotes, text, concepts=concepts)
        text = (
            f"At {when} you changed your plan, but I didn't recognise the reason. Say what you noticed that made you "
        )
        return _Judged(REVISION, PARTLY, quotes, text + "change it.", concepts=concepts)
    when = clock(related[0].t_ms)
    if explained and (others or len(named) > 1):
        text = f"From {when} you described an approach and mentioned another way to do it. Check that you said why you "
        quotes = _unique([*explained, *others])
        return _Judged(STRENGTH, FOUND, quotes, text + "chose this one, and what it costs.", concepts=concepts)
    if explained:
        text = f"At {when} you described an approach. I didn't recognise an alternative. You may have known "
        text += "one: naming it, with its cost, shows that you weighed the choice."
        return _Judged(STRENGTH, FOUND, explained, text, concepts=concepts)
    text = f"At {when} you named an approach, and I didn't recognise how it works here. Say what it stores "
    return _Judged(GAP, PARTLY, related, text + "or compares, and why that fits this problem.", concepts=concepts)


def _how_it_went(judged: _Judged, record: Record) -> str:
    """What the hints and the order of work add to what is said about the approach. They are
    facts to learn from: they never change the level."""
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
    return _REASON.search(text) is not None and _GENERAL.search(text) is not None and not is_denied(text)


# "This works because ...", "that is right, since ...": said to be the reason, in whatever words.
_WORKS_BECAUSE = re.compile(
    r"\b(?:works?|correct|valid|safe|enough|(?:is|are|be|always|(?:it|that)['\u2019]s) right)\b"
    r"[^.;]{0,25}?\b(?:because|since)\b(?P<why>.+)",
    re.IGNORECASE,
)
_NOT = re.compile(r"\b(?:not|never|no|cannot)\b|n['\u2019]t\b", re.IGNORECASE)


def _says_why(facts: ProblemFacts, text: str) -> bool:
    """The learner says that this is why it works, with something of the problem in it. It is only
    ever quoted: whether it is a reason at all, nothing here can tell. "It does not work because"
    is no reason why it does."""
    said = _WORKS_BECAUSE.search(text)
    if said is None or _NOT.search(re.split(r"[.;,]", text[: said.start("why")])[0]):
        return False
    return len(set(ideas(said["why"])) & facts.words()) >= 2


def _correctness(facts: ProblemFacts, criterion: Criterion, record: Record) -> _Judged:
    statements = [s for s in record.statements if not s.text.endswith("?") and not _TESTS_AS_REASON.search(s.text)]
    covered = {
        point: found
        for point, found in _matched(criterion.expected, statements).items()
        if any(_has_reason(s) or _GENERAL.search(s.text) for s in found)
    }
    wanted = read_claims([facts.correctness])[0]
    claims = dict(zip(statements, read_claims([s.text for s in statements]), strict=True))
    backed = [
        s
        for s in statements
        if share(facts.correctness, s.text)[1] >= 3
        and _GENERAL.search(s.text)
        and not says_otherwise(wanted, claims[s])
    ]
    argued = [
        s
        for s in statements
        if (_argues(s.text) and len(ideas(s.text)) >= 5 and _about(facts, s)) or _says_why(facts, s.text)
    ]
    submits = [r for r in record.runs if r.kind == "submit"]
    last = submits[-1] if submits else None
    concepts = _concepts(covered)
    reasons = _unique([*(s for found in covered.values() for s in found), *backed, *argued])
    reasons = [s for s in reasons if len(ideas(s.text)) >= 3]
    if last is not None and last.status == "timeout" and last.passed > 0:
        text = f"Your last submit, at {clock(last.t_ms)}, ran out of time after {last.passed} of {last.total} tests. "
        text += "The idea may be right, but too slow for a large input. Look for work it repeats, and count how often "
        return _Judged(GAP, CONFLICT, reasons, text + "the innermost step runs.", [last], concepts)
    if last is not None and last.status != "pass":
        text = f"Your last submit, at {clock(last.t_ms)}, passed {last.passed} of {last.total} tests. "
        if reasons:
            text += "You also gave a reason why it should work, and the two do not agree yet. Go back to the reason "
            text += "with the first failing test in hand: one of them needs to change."
            return _Judged(GAP, CONFLICT, reasons, text, [last], concepts)
        text += (
            "I also didn't recognise a reason why it should work. Trace the first failing test by hand, then say what "
        )
        return _Judged(GAP, CONFLICT, (), text + "has to hold at every step.", [last])
    doubted = _reason_to_check(facts, statements, record)
    if doubted is not None:
        statement, why = doubted
        text = f"At {clock(statement.t_ms)} you gave a reason that {why}. I may have read it wrongly. Look for a "
        text += "small input where it would give the wrong answer; if there is none, say why."
        return _Judged(GAP, CONFLICT, [statement], text, [last] if last else [])
    if not reasons:
        if last is not None:
            text = f"Your submit at {clock(last.t_ms)} passed all {last.total} tests, but I didn't recognise a "
            text += "reason why it works. If you gave one, say it more directly: what holds for every input, not just "
            text += "the tests?"
            return _Judged(GAP, PARTLY, (), text, [last])
        return _not_seen(
            "I didn't recognise a reason why your solution is correct. You may have had one. Next "
            "time, say what is always true while your code runs, and why that gives the right answer."
        )
    runs = [last] if last else []
    when = clock(reasons[0].t_ms)
    tests = f", and your last submit passed all {last.total} tests" if last else ""
    if argued or backed or len(reasons) >= 2:
        # Measured (docs/FEEDBACK_REPORT.md): wrong reasons use the same words as right ones, also
        # those that match the problem's own argument. So a reason is never praised.
        text = f"From {when} you gave a reason why your approach should always work{tests}. I can't tell whether the "
        text += (
            "reason holds. Test it: does it use something that is true at every step, and does it leave no case out?"
        )
        return _Judged(GAP, UNCHECKED, reasons, text, runs)
    text = f"At {when} you touched on why this works{tests}. Finish the thought: give a reason that holds for every "
    return _Judged(GAP, PARTLY, reasons, text + "input.", runs, concepts)


# "Each lookup is constant time", "constant work per node": what one step costs, not all of them.
_STEP = (
    r"(?:look-?up|step|check|comparison|operation|push|pop|peek|read|call|node|element|item|number|cell|character|"
    r"letter|value|entry|key|interval|insert(?:ion)?|access|swap|update)"
)
_ONE_STEP = re.compile(
    rf"\b(?:each|every|per|a single|one|an?|the) (?:\w+ ){{0,2}}?{_STEP}\b|"
    r"\blook(?:ing|s)? (?:\w+ ){0,3}?up\b|\b(?:look-?ups|insertions|pushing|popping)\b|"
    r"\b(?:checking|inserting|adding|reading|searching)\b[^.;,]{0,25}\b(?:set|map|dictionary|table|stack|queue)\b|"
    r"\b(?:for|at|in|on) (?:each|every)\b",
    re.IGNORECASE,
)
# "Checking every number is constant" is about all of them, "looking up every number" is not.
_ALL_OF_IT = re.compile(
    r"\b(?:total|overall|whole|entire|all|altogether)\b|\b(?!looking)\w+ing every\b|"
    r"\b(?:go|walk|loop|run|pass)\w* (?:over|through)\b",
    re.IGNORECASE,
)
_CAUSE = re.compile(r"\b(?:because|since|so)\b", re.IGNORECASE)


def _of_one_step(facts: ProblemFacts, statement: Statement, claim: complexity.Claim) -> bool:
    """A constant time that is only said of one step. "O(1), since every lookup is constant" says it
    of the whole as well, and where a problem asks for a cost per call, that is the whole."""
    constant = complexity.Claim("constant", complexity.TIME)
    if claim != constant or any("constant" in {c.cost for c in complexity.claims(a.time)} for a in facts.approaches):
        return False
    parts = [part for part in _CAUSE.split(statement.text) if constant in complexity.claims(part)]
    return _ALL_OF_IT.search(statement.text) is None and all(_ONE_STEP.search(part) for part in parts)


def _times_in(facts: ProblemFacts, statement: Statement) -> set[str]:
    """The time costs a sentence gives for all of the work."""
    claims = set(complexity.claims(statement.text))
    return {c.cost for c in claims if c.of == complexity.TIME and not _of_one_step(facts, statement, c)}


def _known_times(facts: ProblemFacts) -> set[str]:
    known = {claim.cost for approach in facts.approaches for claim in complexity.claims(approach.time)}
    for criterion in facts.criteria:
        if criterion.id == "complexity":
            known |= {c.cost for fact in criterion.expected for c in complexity.claims(fact) if c.of == complexity.TIME}
    return known


def _usual_time(facts: ProblemFacts, stated: Sequence[tuple[Statement, complexity.Claim]]) -> bool:
    known = _known_times(facts)
    return any(claim.of == complexity.TIME and claim.cost in known for _, claim in stated)


def unexpected_times(facts: ProblemFacts, statements: Sequence[Statement]) -> list[tuple[Statement, complexity.Claim]]:
    """The time costs given, when none of them is usual for this problem. With one usual cost
    among them it is empty: the others may belong to a baseline. A cost that could not be read is
    left out: nothing can be said against it."""
    known = _known_times(facts)
    times = [
        (s, claim)
        for s in statements
        if not s.text.endswith("?")
        for claim in dict.fromkeys(complexity.claims(s.text))
        if claim.of == complexity.TIME and claim.cost != UNKNOWN and not _of_one_step(facts, s, claim)
    ]
    return times if known and all(claim.cost not in known for _, claim in times) else []


def names_without_reason(facts: ProblemFacts, statements: Sequence[Statement]) -> bool:
    """An approach is named, with nothing about how or why it works here."""
    criterion = next((c for c in facts.criteria if c.id == "approach"), None)
    if criterion is None:
        return False
    return _approach(facts, criterion, Record(statements=statements, code=(), runs=())).level == PARTLY


def _other_cost(facts: ProblemFacts, statements: Sequence[Statement]) -> tuple[Statement, Approach] | None:
    """A sentence that names one of the known approaches and gives it another time."""
    names = {approach.name: set(ideas(approach.name)) for approach in facts.approaches}
    for statement in statements:
        times = _times_in(facts, statement)
        if not times or UNKNOWN in times or statement.text.endswith("?") or doubts.turned_down(statement.text):
            continue
        said = {claim.idea for claim in read_claims([statement.text])[0] if not claim.denied}
        fits = {name: len(words & said) for name, words in names.items() if len(words & said) * 3 >= len(words) * 2}
        best = [name for name, count in fits.items() if count == max(fits.values())]
        if len(best) != 1:
            continue
        approach = next(a for a in facts.approaches if a.name == best[0])
        usual = {claim.cost for claim in complexity.claims(approach.time)}
        if "+" in approach.time and "log" in approach.time:
            continue  # its parts are often given one by one: "counting is linear, the heap costs log k"
        if usual and UNKNOWN not in usual and not times & usual:
            return statement, approach
    return None


# How an approach works, in the words that learners and the problems use for it.
_TECHNIQUES = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"\bbinary search\b(?! tree)|\bhal(?:f|ves|ved?|ving)\b",
        r"\b(?:sliding )?window\b",
        r"\bpointers?\b|\bboth ends\b",
        r"\bqueues?\b|\bdeques?\b",
        r"\bstacks?\b",
        r"\bheaps?\b",
        r"\bbuckets?\b",
        r"\bsort(?:s|ed|ing)?\b",
        r"\b(?:hash ?)?maps?\b|\bdictionar(?:y|ies)\b|\bsets?\b",
    )
)


def _other_technique(facts: ProblemFacts, statements: Sequence[Statement]) -> tuple[Statement, Approach] | None:
    """A sentence that says how it works, with a time that belongs to another way of doing it."""
    for statement in statements:
        times = _times_in(facts, statement)
        if not times or UNKNOWN in times or statement.text.endswith("?") or doubts.turned_down(statement.text):
            continue
        said = [technique for technique in _TECHNIQUES if technique.search(statement.text)]
        ways = [a for a in facts.approaches if any(t.search(f"{a.name}. {a.idea}") for t in said)]
        usual = {claim.cost for a in ways for claim in complexity.claims(a.time)}
        # A sum such as "n + d log k" is often given one part at a time.
        if ways and UNKNOWN not in usual and not times & usual and not any("+" in a.time for a in ways):
            return statement, ways[0]
    return None


def _more_than_it_keeps(facts: ProblemFacts, statements: Sequence[Statement]) -> tuple[Statement, Approach] | None:
    """A space that grows, said of a way that keeps a fixed number of things."""
    for statement in statements:
        spaces = {c.cost for c in complexity.claims(statement.text) if c.of == complexity.SPACE}
        if not spaces or spaces & {"constant", UNKNOWN} or doubts.turned_down(statement.text):
            continue
        said = [technique for technique in _TECHNIQUES if technique.search(statement.text)]
        ways = [a for a in facts.approaches if any(t.search(f"{a.name}. {a.idea}") for t in said)]
        usual = {claim.cost for a in ways for claim in complexity.claims(f"{a.space} space")}
        # Another way that needs more space may be meant when several are named.
        if usual == {"constant"} and len(said) == 1:
            return statement, ways[0]
    return None


def _unexpected_space(
    facts: ProblemFacts, stated: Sequence[tuple[Statement, complexity.Claim]]
) -> tuple[Statement, str] | None:
    """A space that none of the known ways needs. Constant and linear have rules of their own, and
    a recursive search may keep one call for each halving."""
    known = {c.cost for a in facts.approaches for c in complexity.claims(f"{a.space} space")}
    if not known or UNKNOWN in known:
        return None
    spaces = [claim.cost for _, claim in stated if claim.of == complexity.SPACE]
    if spaces and spaces[-1] in known:
        return None  # the last word on it is a usual one
    for statement, claim in stated:
        if claim.of != complexity.SPACE or claim.cost in {*known, UNKNOWN, "constant", "linear"}:
            continue
        halves = claim.cost == "logarithmic" and "logarithmic" in _known_times(facts)
        if not halves and not doubts.turned_down(statement.text):
            return statement, claim.cost
    return None


def _more_work(statement: Statement, described: str) -> _Judged:
    text = f"At {clock(statement.t_ms)} the work you described and the time you gave don't go together. What you "
    text += f"described sounds {described} to me. Take n values: how many steps does your description come to?"
    return _Judged(GAP, CONFLICT, [statement], text)


def _less_than_its_work(facts: ProblemFacts, statements: Sequence[Statement]) -> tuple[Statement, str] | None:
    """A sentence that gives a time and describes more work than that, with the work it describes."""
    for statement in statements:
        times = sorted(_times_in(facts, statement))
        if statement.text.endswith("?") or doubts.turned_down(statement.text):
            continue
        # In "for every amount I try every coin" the sizes differ, and the cost names both. Rows
        # times columns is the size of the grid itself.
        sizes = _two_sizes(statement.text)
        if not times and sizes is not None and sizes[1] == {"row", "col"}:
            times = ["linear"]  # in the number of cells
        product = sizes is not None and sizes[0] == "*" and sizes[1] != {"row", "col"}
        if not product and (described := work.less_than_described(statement.text, times)) is not None:
            return statement, described
        if "logarithmic" in _known_times(facts) and work.more_than_halving(statement.text, times):
            return statement, "logarithmic"
        if work.side_by_side_multiplied(statement.text, times):
            return statement, "linear"
    return None


_RECURSION = re.compile(r"\brecurs\w*", re.IGNORECASE)
_STORES = r"(?:stor|sav|cach|memo|remember|keep)\w*"
_STORES_NOTHING = re.compile(
    rf"\b(?:plain|naive|simple|pure|basic) recurs\w*|\b{_STORES} nothing\b|"
    rf"(?:\b(?:without|no|not|never|nothing)|n['\u2019]t)\b[^.;,]{{0,20}}\b{_STORES}",
    re.IGNORECASE,
)
# Signs that recursion is only the first idea, or what the answer is not.
_NOT_THE_RECURSION = re.compile(
    r"\b(?:slow\w*|explod\w*|exponential|again|instead|better|but|loops?|tables?|lists?|arrays?|fill\w*|bottom|"
    r"iterat\w*|variables?|last two|not needed)\b|(?:\b(?:no|not|without|never)|n['\u2019]t)\b[^.;,]{0,12}\brecurs",
    re.IGNORECASE,
)


def _recomputes(facts: ProblemFacts, statements: Sequence[Statement]) -> tuple[Statement, Approach] | None:
    """Recursion that is said to store nothing, with a cost that only stored results give. The
    cost often comes in the next sentence. With any sign of another way it is left alone: most
    learners name the slow recursion only to leave it."""
    slow = next((a for a in facts.approaches if "exponential" in {c.cost for c in complexity.claims(a.time)}), None)
    fast = any("exponential" not in {c.cost for c in complexity.claims(a.time)} for a in facts.approaches)
    everything = " ".join(s.text for s in statements)
    if slow is None or not fast or _NOT_THE_RECURSION.search(everything) or doubts.turned_down(everything):
        return None
    for before, statement in zip([None, *statements], statements, strict=False):
        text = f"{before.text if before else ''} {statement.text}"
        times = _times_in(facts, statement)
        if not times or times & {"exponential", UNKNOWN} or statement.text.endswith("?"):
            continue
        stores = re.search(rf"\b{_STORES}", _STORES_NOTHING.sub(" ", everything), re.IGNORECASE)
        if _RECURSION.search(text) and _STORES_NOTHING.search(text) and not stores:
            return statement, slow
    return None


_NOT_COUNTED = re.compile(
    r"\b(tail|besides|excluding|apart from|except|not counting|without counting)\b", re.IGNORECASE
)


def _forgotten_stack(stated: Sequence[tuple[Statement, complexity.Claim]]) -> Statement | None:
    """Constant space, said of recursion: every level keeps a call, whatever the problem."""
    for statement, claim in stated:
        if claim == complexity.Claim("constant", complexity.SPACE) and re.search(r"\brecurs", statement.text, re.I):
            if not doubts.turned_down(statement.text) and _NOT_COUNTED.search(statement.text) is None:
                return statement
    return None


def _stores_for_free(
    facts: ProblemFacts, stated: Sequence[tuple[Statement, complexity.Claim]]
) -> tuple[Statement, str] | None:
    """Constant space, said of something that grows, when no known approach has that time without
    more space. A map with a fixed size is right for some problems, and those have such an approach."""
    times = {claim.cost for _, claim in stated if claim.of == complexity.TIME}
    for approach in facts.approaches:
        space = {claim.cost for claim in complexity.claims(f"{approach.space} space")}
        time = {claim.cost for claim in complexity.claims(approach.time)}
        if (space == {"constant"} or not space) and (not times or times & time):
            return None
    spaces = [(s, claim) for s, claim in stated if claim.of == complexity.SPACE]
    if not spaces or any(claim.cost != "constant" for _, claim in spaces):
        return None
    for statement, _ in stated:
        if doubts.turned_down(statement.text):
            continue
        for what, name in code_facts.GROWING.items():
            if what in code_facts.structures_named(statement.text):
                return statement, name
        if re.search(r"\brecurs", statement.text, re.IGNORECASE):
            return statement, "recursion, which keeps a call for every level"
    return None


_GROWS = re.compile(
    r"\b(?:grows?|doubl(?:e|es|ing)|twice (?:as|the)|cuts?|halves|no matter how|however (?:long|large|big|many)|"
    r"whatever the size|the same number of|(?:only|just) once|at most once|a fixed number|a handful)\b",
    re.IGNORECASE,
)
_WORK = re.compile(
    r"\b(?:work|steps?|looks?|times?|memory|space|remember|store|keep|hold|visit|touch|once|million|longer|size)\w*\b",
    re.IGNORECASE,
)


# "An entry for every n", "all the numbers in a set", in the sentence that calls the space constant.
_ONE_FOR_EACH = re.compile(
    r"\b(?:entry|entries|slot|cell|result|answer|value|number|item)s? (?:for|per) (?:every|each)\b|"
    r"\b(?:every|all)(?: (?:of )?the)? \w+ (?:in|into) (?:it|an?|the|my)\b",
    re.IGNORECASE,
)
_FIXED_SIZE = re.compile(r"\b(?:alphabet|letters?|fixed|at most|digits?|characters?|limit\w*|bound\w*|\d{2,})\b", re.I)
_NO_EXTRA = re.compile(r"\b(?:no|without(?: any)?|zero) (?:extra|additional|more) (?:space|memory|storage)\b", re.I)


def _keeps_them_all(statements: Sequence[Statement]) -> Statement | None:
    """A sentence that keeps something for each value and calls that no space, or a constant one."""
    for statement in statements:
        text = statement.text
        if text.endswith("?") or doubts.turned_down(text) or _FIXED_SIZE.search(text) or not _ONE_FOR_EACH.search(text):
            continue
        spaces = {claim.cost for claim in complexity.claims(text) if claim.of == complexity.SPACE}
        kept = code_facts.structures_named(text) & set(code_facts.GROWING) or re.search(
            r"\b(?:table|memo|cache)\b", text
        )
        if kept and (spaces == {"constant"} or (not spaces and _NO_EXTRA.search(text))):
            return statement
    return None


_SIZES = ("constant", "logarithmic", "linear", "n log n", "quadratic", "cubic", "exponential")
_SO_IN_ALL = re.compile(r"\bso\b[^.;]{0,25}\b(?:overall|in total|altogether|as a whole|the whole)\b", re.IGNORECASE)
_MADE_LESS = re.compile(r"\b(?:amorti\w+|but|instead|worst|only|replac\w*|avoid\w*|better|unless|except)\b", re.I)


def _total_below_a_part(statements: Sequence[Statement]) -> Statement | None:
    """ "Every pair, which is quadratic, so overall it is linear": the whole costs less than its part."""
    for statement in statements:
        cut = _SO_IN_ALL.search(statement.text)
        if cut is None or statement.text.endswith("?") or _MADE_LESS.search(statement.text):
            continue
        part, whole = (
            [_SIZES.index(c.cost) for c in complexity.claims(half) if c.of == complexity.TIME and c.cost in _SIZES]
            for half in (statement.text[: cut.start()], statement.text[cut.start() :])
        )
        if part and whole and max(whole) < max(part):
            return statement
    return None


_CORRECTS = re.compile(r"^\W*(?:actually|sorry|hmm+|oops|wait|no,|correction|scratch that|on second thought)\b", re.I)


def _last_word(
    statements: Sequence[Statement], stated: Sequence[tuple[Statement, complexity.Claim]]
) -> list[tuple[Statement, complexity.Claim]]:
    """The costs without those that the learner then corrected: "Actually ..., so it is O(h)"."""
    place = {id(s): at for at, s in enumerate(statements)}
    kept = list(stated)
    for at, statement in enumerate(statements):
        if _CORRECTS.search(statement.text) or _CHANGED.search(statement.text) or _TAKEN_BACK.search(statement.text):
            again = {claim.of for s, claim in stated if place[id(s)] == at}
            if again and re.search(r"\b(?:call stack|space|memory)\b", statement.text, re.IGNORECASE):
                again.add(complexity.SPACE)  # "the call stack counts too, so it is O(h)"
            kept = [(s, claim) for s, claim in kept if place[id(s)] >= at or claim.of not in again]
    return kept


# A cost of two sizes, said in words: "V plus E time", "the time is amount times the number of
# coins", "k log k". "Every time I add left plus right" is none.
_ONE_SIZE = (
    r"(?:the )?(?:(?:number|size|length|amount|total) of (?:the )?)?"
    r"(?!(?:two|three|four|five|many|several|few|some|and|as|longer|more|faster|slower|each|every|an?|per|in|over|"
    r"on|for|to|or|if|because|so|through|when|it|i|we|that|this|one|with|the)\b)[a-z]\w*"
)
_TWO_SIZES = rf"{_ONE_SIZE} (?:plus|times) {_ONE_SIZE}"
_COST_OF_TWO = re.compile(
    rf"\b(?:(?:time|space|memory|cost|complexity)(?:['\u2019]s| is| of| would be|:)|takes?|costs?|runs? in) "
    rf"(?:about |roughly |only |just )?{_TWO_SIZES}\b|"
    rf"\b{_TWO_SIZES} (?:in )?(?:time|space|memory|steps|work|total|all|overall|altogether)\b|"
    r"\b[a-z] log (?:of )?[a-z]\b",
    re.IGNORECASE,
)
# A cost in everyday words, whatever else the sentence is about.
_COST_IN_WORDS = re.compile(
    r"\b(?:time|work|memory|space|steps|cost)\b[^.;]{0,30}\b(?:grows?|doubles?|goes up|increases?|rises?)\b|"
    r"\b(?:takes?|needs?|costs?)\b[^.;]{0,20}\btwice\b|"
    r"\b(?:one|a single|only one|two) (?:pass|scan|walk)(?:es|s)?\b|"
    r"\b(?:go(?:es|ing)?|walk\w*|loop\w*|pass\w*|scan\w*|run\w*|visit\w*|touch\w*)\b[^.;,]{0,30}\bonce\b|"
    r"\ba constant (?:number|amount) of\b",
    re.IGNORECASE,
)


_SIZE_WORDS = {
    "columns": "col",
    "column": "col",
    "cols": "col",
    "rows": "row",
    "coins": "coin",
    "courses": "v",
    "vertices": "v",
}
_SIZE_WORDS |= {"edges": "e", "prerequisites": "e", "pairs": "e", "nodes": "v"}


def _two_sizes(text: str) -> tuple[str, frozenset[str]] | None:
    """ "Rows times columns", "O(V + E)", "amount times the number of coins", as the sign and the two sizes."""
    bare = re.sub(r"\bthe (?:number|amount) of\b|\bnumber of\b|\bthe\b", " ", text.lower())
    found = re.search(r"\b([a-z]+)\s*(times|plus|\*|\+)\s*([a-z]+)\b", re.sub(r"\s+", " ", bare))
    if found is None:
        return None
    sign = "+" if found[2] in ("plus", "+") else "*"
    return sign, frozenset(_SIZE_WORDS.get(word, word) for word in (found[1], found[3]))


def _known_two_sizes(facts: ProblemFacts, statement: Statement) -> bool:
    said = _two_sizes(statement.text)
    return said is not None and any(said == _two_sizes(a.time) for a in facts.approaches)


def _grows_in_words(facts: ProblemFacts, statement: Statement) -> bool:
    text = statement.text
    if text.endswith("?") or is_denied(text):
        return False
    if _COST_IN_WORDS.search(text) is not None or (
        _COST_OF_TWO.search(text) is not None and not complexity.names_a_cost(text)
    ):
        return True
    return _GROWS.search(text) is not None and len(set(_WORK.findall(text.lower()))) >= 2 and _touches(facts, statement)


def _leads_there(facts: ProblemFacts, record: Record, times_said: Sequence[tuple[Statement, complexity.Claim]]) -> bool:
    """Whether the words about the work, or the approach they name, go with a time that is given."""
    given = {claim.cost for _, claim in times_said}
    if any(work.described(s.text, also_ruled_out=True) in given for s in record.statements):
        return True
    # Asked for a cost per call, a constant one is the whole answer. And words about what is kept
    # belong to the space, which has its own checks.
    if "constant" in given & _known_times(facts):
        return True
    kept = (s for s in record.statements if _KEPT_THINGS.search(s.text))
    if any(claim.of == complexity.SPACE for s in kept for claim in complexity.claims(s.text)):
        return True
    return any(_named_with_its_cost(facts, s) for s, _ in times_said)


def _named_with_its_cost(facts: ProblemFacts, statement: Statement) -> bool:
    times = _times_in(facts, statement)
    for approach in facts.approaches:
        usual = {claim.cost for claim in complexity.claims(approach.time)}
        way = f"{approach.name}. {approach.idea}"
        if times & usual and any(t.search(way) and t.search(statement.text) for t in _TECHNIQUES):
            return True
    return False


# A constant space without the word for it: "only two numbers are kept", "no extra space".
_KEEPS_FEW = re.compile(
    r"\b(?:no|without(?: any)?|zero) (?:extra|additional|more) (?:space|memory|storage)\b|"
    r"\b(?:only|just|besides|apart from the output,?)(?: \w+){0,4} (?:one|two|three|a few|a couple of|1|2|3) (?:\w+ )?"
    r"(?:numbers?|ind(?:ices|exes)|pointers?|variables?|references?|totals?|counters?|integers?|nodes?)\b",
    re.IGNORECASE,
)


_KEPT_THINGS = re.compile(
    r"\b(?:(?:call )?stack|recursion|queue|set|map|heap|memory|space)\b[^.]{0,40}"
    r"\b(?:is|holds?|keeps?|grows?|can|deep|takes?|wide)\b|"
    r"\bfor the (?:recursion|(?:call )?stack|queue|map|set|heap|table)\b",
    re.IGNORECASE,
)


def _spaces_in_words(facts: ProblemFacts, record: Record) -> list[tuple[Statement, complexity.Claim]]:
    """Sentences that say that next to nothing is kept, where one of the usual ways does that."""
    if not any(c.cost == "constant" for a in facts.approaches for c in complexity.claims(f"{a.space} space")):
        return []
    said = [s for s in record.statements if _KEEPS_FEW.search(s.text) and not s.text.endswith("?")]
    return [(s, complexity.Claim("constant", complexity.SPACE)) for s in said if not is_denied(s.text)]


# "The queue can hold n times in the worst case": a linear space without the word for it.
_HOLDS_ALL = re.compile(
    r"\b(?:stack|queue|set|map|dictionary|table|heap|list)\b(?: \w+){0,2} (?:holds?|contains?|grows? to|reach(?:es)?) "
    r"(?:up to |at most |all )?n\b",
    re.IGNORECASE,
)


def _spaces_that_grow(facts: ProblemFacts, record: Record) -> list[tuple[Statement, complexity.Claim]]:
    if not any(c.cost == "linear" for a in facts.approaches for c in complexity.claims(f"{a.space} space")):
        return []
    said = [s for s in record.statements if _HOLDS_ALL.search(s.text) and not s.text.endswith("?")]
    return [(s, complexity.Claim("linear", complexity.SPACE)) for s in said if not is_denied(s.text)]


def _complexity(facts: ProblemFacts, criterion: Criterion, record: Record) -> _Judged:
    # Each cost of a sentence once: a sentence that repeats one is not looked at that many times.
    stated = [
        (s, claim)
        for s in record.statements
        if not s.text.endswith("?")
        for claim in dict.fromkeys(complexity.claims(s.text))
    ]
    stated = _last_word(record.statements, stated)
    if stated and all(claim.of == complexity.TIME for _, claim in stated):
        stated += _spaces_in_words(facts, record) or _spaces_that_grow(facts, record)
    if (all_kept := _keeps_them_all(record.statements)) is not None:
        text = (
            f"At {clock(all_kept.t_ms)} you said that something is kept for each value, and that this needs no space "
        )
        text += "that grows. How much is kept once there are a million values?"
        return _Judged(GAP, CONFLICT, [all_kept], text)
    if (smaller := _total_below_a_part(record.statements)) is not None:
        text = f"At {clock(smaller.t_ms)} the whole you gave costs less than one of its parts. It can't be faster than "
        text += "its slowest part: which of the two is it?"
        return _Judged(GAP, CONFLICT, [smaller], text)
    if not stated and (told := [s for s in record.statements if _known_two_sizes(facts, s)]):
        if (short := _less_than_its_work(facts, told)) is not None:
            return _more_work(*short)
        text = (
            f"At {clock(told[0].t_ms)} you gave a cost in the sizes of this problem, and it is one of the usual ones "
        )
        if any(_has_reason(s) for s in told):
            text += "for the time, with where it comes from. Add the memory to complete the answer."
        else:
            text += "for the time. Say which step runs that often, and add the memory."
        return _Judged(GAP, PARTLY, told, text)
    if not stated and (told := [s for s in record.statements if _grows_in_words(facts, s)]):
        text = (
            f"At {clock(told[0].t_ms)} you said something about how the work or the memory grows. I can only compare "
        )
        text += "a cost with a name, such as O(n), O(V + E) or “linear”. Add it for time and for space, with "
        text += "what the letters are."
        return _Judged(GAP, UNCHECKED, told, text)
    if not stated:
        return _not_seen(
            "I didn't recognise a time or space cost. If you gave one, name it in a way I know, such "
            "as O(n) or “linear”. Mention both, with what the size stands for."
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
        return _Judged(GAP, CONFLICT, _unique(s for s, _ in times), text)
    said = [s for s, _ in stated]
    other = _other_cost(facts, said) or _other_technique(facts, said) or _recomputes(facts, record.statements)
    if other is not None:
        statement, approach = other
        text = f"At {clock(statement.t_ms)} the time you gave isn't the usual one for what you named: I know "
        text += f"“{approach.name}” with {approach.time}. Yours may differ. Count how often each step runs."
        return _Judged(GAP, CONFLICT, [statement], text)
    if (more := _more_than_it_keeps(facts, said)) is not None:
        statement, approach = more
        text = f"At {clock(statement.t_ms)} the space you gave is more than I expected for “{approach.name}”, which "
        text += "keeps the same few things however long the input is. List what yours keeps. What of it grows?"
        return _Judged(GAP, CONFLICT, [statement], text)
    if (odd := _unexpected_space(facts, stated)) is not None:
        statement, cost = odd
        text = (
            f"At {clock(statement.t_ms)} you gave a {cost} space, which isn't one I expected for the usual approaches "
        )
        text += "to this problem. List what yours keeps at the same time. How much is that for n values?"
        return _Judged(GAP, CONFLICT, [statement], text)
    if (forgotten := _forgotten_stack(stated)) is not None:
        text = f"At {clock(forgotten.t_ms)} you gave a constant space for a recursive version. Each call waits on the "
        text += "call stack until the one below it is done, so the space grows with the depth. How deep can it get?"
        return _Judged(GAP, CONFLICT, [forgotten], text)
    if (free := _stores_for_free(facts, stated)) is not None:
        statement, what = free
        text = f"At {clock(statement.t_ms)} you gave a constant space, and you also named {what}. If it can grow with "
        text += "the input, the space grows too. If it has a fixed limit, say so."
        return _Judged(GAP, CONFLICT, [statement], text)
    times_said = [(s, claim) for s, claim in stated if claim.of == complexity.TIME]
    if (
        times_said
        and all(claim.cost == "linear" for _, claim in times_said)
        and code_facts.loops_over_itself(record.final_code or "")
    ):
        text = f"At {clock(times_said[0][0].t_ms)} you gave a linear time, but your final code has a loop over the "
        text += "input inside another loop over the same input. Count how often the inner one runs in all."
        return _Judged(GAP, CONFLICT, _unique(s for s, _ in times_said), text)
    if (
        times_said
        and all(claim.cost == "logarithmic" for _, claim in times_said)
        and code_facts.goes_through_all(record.final_code or "")
    ):
        text = (
            f"At {clock(times_said[0][0].t_ms)} you gave a logarithmic time, but your final code has a loop that goes "
        )
        text += "through the whole input. How many steps does it take when the target is not there?"
        return _Judged(GAP, CONFLICT, _unique(s for s, _ in times_said), text)
    if (short := _less_than_its_work(facts, said)) is not None:
        return _more_work(*short)
    unread = _unique(s for s, claim in stated if claim.cost == UNKNOWN)
    if unread and not any(c.of == complexity.TIME and c.cost != UNKNOWN for _, c in stated):
        text = f"At {clock(unread[0].t_ms)} you gave a cost I couldn't read, so I can't say whether it fits. "
        text += "Check it by counting how often each step runs, and write it in its simplest form, such as O(n log n)."
        return _Judged(GAP, PARTLY, unread, text)
    spaces = [(s, claim) for s, claim in stated if claim.of == complexity.SPACE]
    if spaces and all(c.cost == "constant" for _, c in spaces) and code_facts.grows(record.final_code or ""):
        text = (
            f"At {clock(spaces[0][0].t_ms)} you gave a constant space, but your final code keeps a map or a set. Its "
        )
        text += "size may have a fixed limit; if it does, say so. If not, the space grows with the input."
        return _Judged(GAP, CONFLICT, _unique(s for s, _ in spaces), text)
    both = {claim.of for _, claim in stated} == {complexity.TIME, complexity.SPACE} or any(
        # "O(n), and the call stack is as deep as the tree, which is O(n)": the second is what is kept.
        len(complexity.claims(s.text)) >= 2 and _KEPT_THINGS.search(s.text)
        for s in quotes
    )
    why = any(
        (_has_reason(s) or len(ideas(complexity.without_costs(s.text))) >= 4) and _about(facts, s) for s in quotes
    )
    known = " The time is one of the usual ones for this problem." if _usual_time(facts, stated) else ""
    if why and times_said and not _leads_there(facts, record, times_said):
        text = (
            f"At {when} you gave a cost with words about where it comes from. I can't tell whether they lead to that "
        )
        text += (
            "cost. Check it yourself: say which step repeats, how often it runs for n values, and what one run costs."
        )
        return _Judged(GAP, UNCHECKED, quotes, text)
    if both and why:
        text = f"At {when} you gave a cost in time and in space, with words about where it comes from.{known} Check "
        return _Judged(STRENGTH, FOUND, quotes, text + "that it is the cost of the code you wrote, not of the plan.")
    if both or why:
        missing = "what it comes from" if both else "the other half, time or space,"
        text = f"At {when} you gave a cost.{known} Add {missing} to complete the answer."
        return _Judged(GAP, PARTLY, quotes, text)
    text = f"At {when} you named a cost without saying what it comes from.{known} Say which step repeats, how often, "
    return _Judged(GAP, PARTLY, quotes, text + "and what you keep in memory.")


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
    said = [
        s
        for s in record.statements
        if not s.text.endswith("?") and not is_denied(s.text) and _NOT_DONE.search(s.text) is None
    ]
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
            "I didn't find a test run, or recognise a case you would try. Next time, name two cases "
            "that could break your code, and say what each should give."
        )
    when = clock(min([*(s.t_ms for s in quotes), *(r.t_ms for r in runs)]))
    if len(cases) >= 2:
        text = f"From {when} you named cases to try. Check that you also said what each of them should give."
        if runs and not tried:
            text += " You submitted without running the examples first; a quick run catches small slips."
        return _Judged(STRENGTH, FOUND, quotes, text, runs)
    if cases:
        text = f"At {when} you named a case to test. Look for one more that could break your code, such as an empty "
        return _Judged(GAP, PARTLY, quotes, text + "or repeated input.", runs)
    text = f"You ran the tests at {when}, but I didn't recognise a case of your own. Say out loud which "
    return _Judged(GAP, PARTLY, (), text + "input worries you, and what it should give.", runs)


def _communication(facts: ProblemFacts, criterion: Criterion, record: Record) -> _Judged:
    """Whether decisions come with reasons. Never accent, fluency, speed or silence."""
    statements = [s for s in record.statements if len(ideas(s.text)) >= 3 and _about(facts, s)]
    if not statements:
        return _not_seen(
            "I didn't find any notes or words about this problem, so there is nothing to say about how you explained "
            "your work."
        )
    decisions = [s for s in statements if _DECISION.search(s.text)]
    reasoned = [s for s in statements if _has_reason(s)]
    covered = _matched(criterion.expected, statements)
    concepts = _concepts(covered)
    both = [s for s in decisions if _has_reason(s)]
    best = _unique([*both, *(s for found in covered.values() for s in found), *reasoned])
    if len(reasoned) >= 2 and decisions:
        text = f"From {clock(best[0].t_ms)} I found {len(reasoned)} sentences that give a reason with a word such as "
        text += "“because” or “so”. Read them again: would someone who can't see your screen follow them?"
        return _Judged(STRENGTH, FOUND, best, text, concepts=concepts)
    if reasoned:
        text = f"At {clock(best[0].t_ms)} you gave a reason along with what you did. Do that for each decision, and "
        return _Judged(GAP, PARTLY, best, text + "end with a short summary.", concepts=concepts)
    quotes = _unique(decisions) or statements
    text = f"At {clock(quotes[0].t_ms)} you said what you would do, and I didn't recognise why. Add a short "
    return _Judged(GAP, PARTLY, quotes, text + "reason to each decision.", concepts=concepts)


_RULES: dict[str, Callable[[ProblemFacts, Criterion, Record], _Judged]] = {
    "assumptions": _assumptions,
    "approach": _approach,
    "correctness": _correctness,
    "complexity": _complexity,
    "testing": _testing,
    "communication": _communication,
}


def _look_again(judged: _Judged, statement: Statement, ask: str) -> _Judged:
    """A sentence that states something known to go wrong. A failed submit stays part of it."""
    text = f"At {clock(statement.t_ms)} you said something that I would look at again. {ask}"
    if judged.level == CONFLICT and judged.runs:
        last = judged.runs[-1]
        text += f" Your last submit passed {last.passed} of {last.total} tests, which may have the same cause."
    return _Judged(GAP, CONFLICT, [statement], text, judged.runs)


def _explained_way(facts: ProblemFacts, record: Record, reading: concepts.Reading, judged: _Judged) -> _Judged:
    """The approach: whether the learner said how it works, or only which one it is."""
    told = reading.in_state("explained", "how")
    if judged.level == CONFLICT or judged.kind == REVISION:
        return judged
    if told:
        quotes = _unique([record.statements[at] for heard in told for at in heard.at])
        labels = {record.statements[at]: heard.concept.label for heard in told for at in heard.at}
        text = f"At {clock(quotes[0].t_ms)} you explained {told[0].concept.label}. "
        if len(told) > 1:
            text += f"You also explained {told[1].concept.label}. Say which one you chose, and why."
        elif judged.level == FOUND and _OTHER_WAY.search(" ".join(s.text for s in judged.quotes)):
            text += "You mentioned another way too. Check that you said why you chose this one."
        else:
            text += "Next time, name one other way and its cost: it shows that you weighed the choice."
        return _Judged(STRENGTH, FOUND, _unique([*quotes, *judged.quotes]), text, judged.runs, labels)
    if (brief := reading.in_state("brief", "how")) and judged.level in (FOUND, NOT_OBSERVED, UNCHECKED):
        quotes = [record.statements[at] for at in brief[0].at]
        text = f"At {clock(quotes[0].t_ms)} you named the idea in a few words. {brief[0].concept.ask}"
        return _Judged(GAP, PARTLY, quotes, text, judged.runs)
    if (unsure := reading.in_state("unsure", "how")) and judged.level in (FOUND, NOT_OBSERVED, UNCHECKED):
        quotes = [record.statements[at] for at in unsure[0].at]
        text = f"At {clock(quotes[0].t_ms)} you described {unsure[0].concept.label}, and said that you were not sure. "
        return _Judged(GAP, PARTLY, quotes, text + unsure[0].concept.ask)
    if judged.level == FOUND and not judged.runs and concepts.knows(facts.id):
        if any(_KNOWN_NAME.search(s.text) for s in judged.quotes) and not any(
            _DOES.search(s.text) and len(ideas(s.text)) >= 7 for s in judged.quotes
        ):
            ask = next(h.concept.ask for h in reading.heard if h.concept.kind == "how")
            text = f"At {clock(judged.quotes[0].t_ms)} you mentioned an approach. I did not recognise how it works "
            return _Judged(GAP, PARTLY, judged.quotes, text + f"here. {ask}", concepts=judged.concepts)
    if judged.level == NOT_OBSERVED and concepts.knows(facts.id) and (named := _named_way(facts, record)) is not None:
        ask = next(h.concept.ask for h in reading.heard if h.concept.kind == "how")
        text = f"At {clock(named.t_ms)} you named a technique that is used for this problem. Now say how. {ask}"
        return _Judged(GAP, PARTLY, [named], text)
    return judged


_SHORT_NAMES = {"dp": "dynamic programming", "bfs": "breadth first", "dfs": "depth first", "memoisation": "memo"}


def _named_way(facts: ProblemFacts, record: Record) -> Statement | None:
    """A sentence that names one of the problem's techniques, and nothing about how it is used."""
    ways = plain(" ".join(f"{a.name}. {a.idea}." for a in facts.approaches))
    ways += " dynamic programming" if re.search(r"\bbest\(|\bways\(|\bcache\b", ways) else ""
    for statement in record.statements:
        if statement.text.endswith("?") or is_denied(statement.text) or denies(plain(statement.text)):
            continue
        for name in _KNOWN_NAME.findall(plain(statement.text)):
            if _SHORT_NAMES.get(name, name) in ways or name in ways:
                return statement
    return None


# Techniques that learners name without saying how they are used.
_KNOWN_NAME = re.compile(
    r"\b(?:hash ?(?:map|table|set)|dictionary|binary search|two pointers|sliding window|dynamic programming|dp|"
    r"backtracking|recursion|bfs|dfs|breadth[- ]first|depth[- ]first|stack|queue|heap|greedy|memoi[sz]ation)\b",
    re.IGNORECASE,
)


def _explained_reason(facts: ProblemFacts, record: Record, reading: concepts.Reading, judged: _Judged) -> _Judged:
    """Why it works. A reason that says what this problem hangs on is the only one that is called
    explained; any other stays "not checked"."""
    reasons, halves = reading.in_state("explained", "why"), reading.in_state("explained", "part")
    if judged.level == CONFLICT:
        said = max((s.t_ms for s in judged.quotes), default=-1)
        # A doubt about something from before the learner said how it really is.
        if judged.runs or not any(record.statements[h.at[0]].t_ms > said for h in reasons):
            return judged
    unsaid = reading.in_state("missing", "why")
    told = [*reasons, *halves]
    submits = [r for r in record.runs if r.kind == "submit"]
    runs = submits[-1:]
    if told:
        labels = {record.statements[at]: heard.concept.label for heard in told for at in heard.at}
        quotes = _unique(labels)
        named = " and ".join(heard.concept.label for heard in told[:2])
        text = f"At {clock(quotes[0].t_ms)} you explained {named}. "
        if reasons:
            if runs:
                text += f"Your last submit passed all {runs[0].total} tests, which goes with it. "
            text += f"To go further: {unsaid[0].concept.ask}" if unsaid else "Try it once on a small input of your own."
            return _Judged(STRENGTH, FOUND, quotes, text, runs, labels)
        text += f"That is one part of the reason. {unsaid[0].concept.ask}" if unsaid else ""
        return _Judged(GAP, PARTLY, quotes, text.strip(), runs, labels)
    if brief := reading.in_state("brief", "why"):
        quotes = [record.statements[at] for at in brief[0].at]
        text = f"At {clock(quotes[0].t_ms)} you touched on {brief[0].concept.label}, in a few words. "
        return _Judged(GAP, PARTLY, quotes, text + brief[0].concept.ask, runs)
    if unsure := reading.in_state("unsure", "why", "part"):
        quotes = [record.statements[at] for at in unsure[0].at]
        text = f"At {clock(quotes[0].t_ms)} you touched on {unsure[0].concept.label}, and said that you were not sure. "
        return _Judged(GAP, PARTLY, quotes, text + unsure[0].concept.ask, runs)
    if unsaid and judged.level in (UNCHECKED, NOT_OBSERVED, PARTLY):
        return replace(judged, explanation=f"{judged.explanation} A question to try it on: {unsaid[0].concept.ask}")
    return judged


def _with_concepts(
    facts: ProblemFacts, criterion: Criterion, record: Record, reading: concepts.Reading, judged: _Judged
) -> _Judged:
    """What the words say about this problem's own reasoning goes before what they look like."""
    doubt = reading.doubt(criterion.id)
    if doubt is not None:
        return _look_again(judged, record.statements[doubt.at], doubt.ask)
    if criterion.id == "approach":
        return _explained_way(facts, record, reading, judged)
    if criterion.id == "correctness":
        return _explained_reason(facts, record, reading, judged)
    return judged


def _checked(finding: Finding, record: Record) -> Finding:
    """The finding with only the evidence that is really in the record. A finding that claims to
    have seen something, with nothing left to show for it, becomes "not observed"."""
    evidence = tuple(e for e in finding.evidence if record.holds(e))
    if evidence == finding.evidence:
        return finding
    if evidence:
        return replace(finding, evidence=evidence)
    text = "I couldn't point at what this was based on, so there is nothing to say."
    return replace(finding, kind=UNOBSERVED, level=NOT_OBSERVED, evidence=(), explanation=text)


def _no_use_for_words(facts: ProblemFacts, record: Record, library: Library | None) -> str | None:
    """Why the learner's words cannot be compared with this problem, or None if they can."""
    texts = [s.text for s in record.statements]
    if not reads_as_sentences(texts):
        return (
            "The words in your notes or recording are in an order I can't read as sentences, so I didn't compare them. "
            "If they came from a recording, check its text: you can correct it, then ask for feedback again."
        )
    other = library.fits_better(facts.id, texts) if library else None
    if other is not None:
        return (
            f"Your words fit another problem, “{other}”, much better than this one, so I didn't compare them with "
            "this problem. If they are about this one, name the things in it: what comes in, what you keep, and what "
            "you return."
        )
    return None


_ONLY_NAMES = (
    "Your notes name things, and say nothing about them yet. An interviewer hears a list of terms as a start and not "
    "as an answer. Pick the most important one and finish this sentence: “I use it because …”."
)


def evaluate(facts: ProblemFacts, record: Record, library: Library | None = None) -> list[Finding]:
    """One finding for each criterion that has a rule, in the rubric's order."""
    unusable = _no_use_for_words(facts, record, library)
    if unusable is not None:
        record = replace(record, statements=())
    reading = concepts.read(facts.id, [s.text for s in record.statements])
    if reading.lists:
        # A row of names is no statement. If there is nothing else, say so instead of "not observed".
        named = [s for at, s in enumerate(record.statements) if at in reading.lists]
        record = replace(record, statements=[s for s in record.statements if s not in named])
        reading = concepts.read(facts.id, [s.text for s in record.statements])
        if not record.statements:
            unusable = _ONLY_NAMES
    findings = []
    for criterion in facts.criteria:
        rule = _RULES.get(criterion.id)
        if rule is None:
            continue
        judged = _with_concepts(facts, criterion, record, reading, rule(facts, criterion, record))
        if unusable is not None:
            judged = replace(judged, explanation=unusable) if not judged.runs else judged
        runs = [record.run(r) for r in judged.runs]
        quotes = [
            replace(record.quote(s), concept=judged.concepts.get(s)) for s in judged.quotes[: MAX_EVIDENCE - len(runs)]
        ]
        went = _how_it_went(judged, record) if criterion.id == "approach" and unusable is None else ""
        finding = Finding(
            criterion_id=criterion.id,
            kind=judged.kind,
            level=judged.level,
            evidence=tuple(sorted([*quotes, *runs], key=lambda e: e.t_ms)),
            explanation=judged.explanation + went,
        )
        findings.append(_checked(finding, record))
    return findings
