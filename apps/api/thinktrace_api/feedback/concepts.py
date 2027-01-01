"""What a learner's sentences say about the reasoning of one problem.

Each concept of the problem (concept_data.py) ends in one of these states:

- "explained": a sentence states the relation, neither denied nor asked;
- "brief": the same in a handful of words, which names the idea more than it explains it;
- "unsure": the same, with a sign that the learner is guessing;
- "missing": no sentence states it. The words for it may still be there.

A doubt is a sentence that states a known misconception, or a cost that cannot belong to what it
describes. Later words win: a doubt from before a change of plan is dropped. Both the feedback and
the interviewer's follow-up questions are built on this, so they never disagree.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Literal

from thinktrace_api.feedback import doubts as wording
from thinktrace_api.feedback.concept_data import CONCEPTS, COSTS, Concept, ProblemConcepts
from thinktrace_api.feedback.reading import denies, is_unsure, is_word_list, plain, says, turns_round

State = Literal["explained", "brief", "unsure", "missing"]
# Fewer words than this name an idea and explain nothing: "Count, then use a heap."
LEAST_WORDS = 9
COMPLEXITY = "complexity"


@dataclass(frozen=True)
class Heard:
    concept: Concept
    state: State
    # The sentences that say it, as places in the list that was read.
    at: tuple[int, ...] = ()


@dataclass(frozen=True)
class Doubt:
    id: str
    # The rubric's criterion it is about.
    part: str
    ask: str
    at: int


@dataclass(frozen=True)
class Reading:
    heard: Sequence[Heard] = ()
    doubts: Sequence[Doubt] = ()
    # Sentences that only name things.
    lists: frozenset[int] = field(default_factory=frozenset)

    def in_state(self, state: State, *kinds: str) -> list[Heard]:
        return [h for h in self.heard if h.state == state and h.concept.kind in kinds]

    def doubt(self, part: str) -> Doubt | None:
        return next((d for d in self.doubts if d.part == part), None)


CHANGED = re.compile(
    r"\b(?:actually|on second thought|i (?:was|had) (?:wrong|missed)|that is wrong|that was wrong|scratch that|"
    r"correction|no , wait|wait , no|let me correct|i take that back|"
    r"(?:hmm+|sorry|oops) (?:, )?(?:no|not|wait|that|it|i)|"
    r"(?:i will|i would|let me|i) (?:change|switch|fix|correct|replace|rewrite))\b"
)


# The learner has seen that something does not work: "that's wrong", "the loop never ends", "but it
# should be false". What they said before it is on its way to being mended.
NOTICED = re.compile(
    r"\b(?:wrong|mistake|the problem is|does not work|fails?|failed|broken?|breaks?|never ends|lost|lose|loses|should be|"
    r"should have|instead|switch|fix|i assumed|not as i|not necessarily|expensive|stale|not allowed|not enough|"
    r"but (?:the )?(?:best|right|correct|it|that|i|this|one)|sometimes|has to be|better than)\b"
)
# A list of inputs to try, or an idea named as the first and not the last one.
_NOT_A_CLAIM = re.compile(
    r"(?<!worst )(?<!average )(?<!best )(?<!every )(?<!base )\bcases?\b|\b(?:i (?:would|will) test|test with|first idea|baseline|brute force|naive|simplest idea|tempting)\b|"
    r"\b(?:empty|single (?:element|node|value|coin|character|interval))\b[^.]*,[^.]*,"
)


def _fits(patterns: Sequence[str], words: str) -> bool:
    return any(says(line, words) for line in patterns if not line.startswith("! ")) and not any(
        says(line[2:], words) for line in patterns if line.startswith("! ")
    )


# The misconception is named to turn it down: "a set of letters is not enough", "that would fail".
def _meant(text: str) -> bool:
    # "I use a stack instead of a queue" is a claim of its own.
    claimed = re.sub(r"\b(?:instead of|rather than)\b", "and not", text, flags=re.IGNORECASE)
    # "The courses that I could finish" turns nothing down either.
    claimed = re.sub(r"\b(i|we|pointer|one) could\b", r"\1 can", claimed, flags=re.IGNORECASE)
    return not text.rstrip().endswith("?") and not wording.turned_down(claimed)


def read(problem_id: str, texts: Sequence[str]) -> Reading:
    """What the sentences say, oldest first."""
    known = CONCEPTS.get(problem_id, ProblemConcepts(()))
    words = [plain(text) for text in texts]
    lists = frozenset(at for at, text in enumerate(texts) if is_word_list(text))
    asked = {at for at, text in enumerate(texts) if text.rstrip().endswith("?")}
    usable = [at for at in range(len(texts)) if at not in lists and at not in asked and not denies(words[at])]
    changed = max((at for at in range(len(texts)) if CHANGED.search(words[at])), default=-1)

    heard = [_hear(concept, words, usable) for concept in known.concepts]
    found: list[Doubt] = []
    for at in usable:
        if at < changed or not _meant(texts[at]) or _NOT_A_CLAIM.search(words[at]):
            continue
        for mistake in known.wrong:
            if _fits(mistake.patterns, words[at]) and not _fits(mistake.unless, words[at]):
                found.append(Doubt(mistake.id, mistake.part, mistake.ask, at))
        for cost in COSTS:
            if cost.problems and problem_id not in cost.problems:
                continue
            if _fits(cost.patterns, words[at]) and not _fits(cost.unless, words[at]):
                found.append(Doubt(cost.id, COMPLEXITY, cost.ask, at))
    return Reading(tuple(heard), tuple(d for d in found if not _mended(d, heard, words, usable)), lists)


def _mended(doubt: Doubt, heard: Sequence[Heard], words: Sequence[str], usable: Sequence[int]) -> bool:
    """Later on the learner noticed a fault, and then said how it should be."""
    noticed = next((at for at in usable if at > doubt.at and NOTICED.search(words[at])), None)
    if noticed is None:
        return False
    # The first time a concept is said may lie before the doubt, so what follows is read again.
    after = [at for at in usable if at >= noticed]
    return any(_hear(h.concept, words, after).state in ("explained", "brief") for h in heard)


def knows(problem_id: str) -> bool:
    return problem_id in CONCEPTS


def _hear(concept: Concept, words: Sequence[str], usable: Sequence[int]) -> Heard:
    """The best that is said of it: explained, else brief, else unsure."""
    found: dict[State, tuple[int, ...]] = {}
    for at in usable:
        # A reason with a "not" put into it is another reason. In the steps of a way, "if it is not
        # in the map yet" is part of the way.
        if concept.kind == "why" and any(turns_round(line, words[at]) for line in concept.patterns):
            continue
        if _fits(concept.patterns, words[at]):
            unsure = is_unsure(words[at]) or _unsure_next(words, usable, at)
            found.setdefault("unsure" if unsure else _length(words[at]), (at,))
    # A relation that takes two sentences: "... is in the map. So when the second one comes, ..."
    across = [line for line in concept.patterns if " ... " in line or line.startswith("! ")]
    for at, after in zip(usable, usable[1:], strict=False):
        if "explained" in found:
            break
        both = f"{words[at]} {words[after]}"
        if after == at + 1 and _fits(across, both):
            unsure = is_unsure(words[at]) or is_unsure(words[after])
            found.setdefault("unsure" if unsure else _length(both, 2), (at, after))
    best: State = next((s for s in ("explained", "brief", "unsure") if s in found), "missing")
    return Heard(concept, best, found.get(best, ()))


def _length(words: str, sentences: int = 1) -> State:
    """Two short remarks in a row are still short: "Two pointers. If it is too small, move one." """
    least = LEAST_WORDS if sentences == 1 else LEAST_WORDS + 6
    return "explained" if sum(word[0].isalnum() for word in words.split()) >= least else "brief"


def _unsure_next(words: Sequence[str], usable: Sequence[int], at: int) -> bool:
    """ "... But I am not sure why." speaks of the sentence before it."""
    return at + 1 in usable and is_unsure(words[at + 1]) and len(words[at + 1].split()) <= 12
