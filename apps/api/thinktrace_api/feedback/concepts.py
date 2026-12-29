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
from thinktrace_api.feedback.concept_data import CONCEPTS, Concept, ProblemConcepts
from thinktrace_api.feedback.reading import denies, is_unsure, is_word_list, plain, says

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
    r"(?:i will|i would|let me|i) (?:change|switch|reverse|fix|correct|replace|rewrite))\b"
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
    r"\b(?:cases?|i (?:would|will) test|test with|first idea|baseline|brute force|naive|simplest idea|tempting)\b|"
    r"\b(?:empty|single|one)\b[^.]*,[^.]*,"
)


@dataclass(frozen=True)
class _CostDoubt:
    id: str
    patterns: tuple[str, ...]
    ask: str
    unless: tuple[str, ...] = ()
    # Only for these problems; for all when empty.
    problems: frozenset[str] = frozenset()


_LOOP = r"(?:loop\w*|go|going|scan\w*|walk\w*|look\w*|compar\w*|check\w*|iterat\w*|multipl\w*)"
_HASH = r"({map}|{set}|lookups?|hash\w*)"
_ALWAYS = r"(guarantee\w*|always|every (?:possible |single )?(?:situation|case|input)|any case|worst[ -]case|no matter what|never more than)"
_TWICE = frozenset(("stair-ways", "non-adjacent-sum", "fewest-coins"))
_COSTS = (
    _CostDoubt(
        "always-constant",
        (
            rf"{_HASH} .. {_ALWAYS} .. {{constant}}",
            rf"{_HASH} .. {{constant}} .. {_ALWAYS}",
            rf"{_ALWAYS} .. {{constant}} .. {_HASH}",
        ),
        "A hash map or set is constant on average. What happens to one lookup when many keys land in the same place?",
        unless=(
            r"(average|not|amorti[sz]ed|expected|usually|but|space|memory|pointers?|variables?|letters?|alphabet)",
        ),
    ),
    _CostDoubt(
        "step-for-all",
        (
            r"{constant} ... (so|therefore|hence|thus|means|which makes) .. (the )?.. (whole|entire|total|complete|overall|algorithm|solution|"
            r"running time|everything|all) .. ... {constant}",
            r"(whole|entire|total|overall|everything|all|this|algorithm|solution|grouping|it) .. {constant} .. (because|since|as) .. ... "
            r"(lookup\w*|access|{map}|{set}|each|one)",
            r"(because|since|as) .. ({map}|{set}|lookups?|access\w*|table) .. {constant} .. ... (all|whole|total|everything|runs?|takes) .. {constant}",
            r"({map}|{set}|lookups?|access\w*|table) .. constant .. (so|therefore|thus|hence) .. ... {constant}",
        ),
        "That is the cost of one step. How many times does the step run for a list of n values?",
        unless=(r"(per|each) (operation|call|get|put|lookup|step)", r"(space|memory|extra)"),
    ),
    _CostDoubt(
        "loops-linear",
        (
            r"(nested|two|double) .. loops? .. ... {linear}",
            r"(each|every|all) .. ... {loop} .. (over |through |at |with )*.. (all|every|each|whole|entire|rest|others?|other) .. ... {linear}".replace(
                "{loop}", _LOOP
            ),
            r"(every|all|each) .. pairs? .. ... {linear}",
        ),
        "For one value, how many others does the inner step look at? And for all n values together?",
        unless=(
            r"({map}|{set}|{queue}|{stack}|{square}|at most once|once|separate|after (?:each other|another)|one after|"
            r"space|memory|not|nested loops? (?:is|are|takes?) {square}|instead|avoid\w*|log|better|letters?)",
        ),
    ),
    _CostDoubt(
        "sort-linear",
        (
            r"sort\w* .. ... {linear}",
            r"{linear} .. ... (because|since|as) .. ... sort\w*",
        ),
        "What does the sort itself cost? The whole can't be faster than its slowest part.",
        unless=(
            r"(log|already sorted|is sorted|are sorted|not sort\w*|without|instead|no sort\w*|counting sort|bucket\w*|space|memory|avoid\w*|"
            r"sorted (?:order|lists?|input|array|half|halves)|after (?:the )?sort\w*|sweep .. {linear}|extra|slower|dominat\w*)",
        ),
    ),
    _CostDoubt(
        "scan-constant",
        (
            r"(whole|entire|all|every|through) .. (list|stack|array|table|elements?|values?|entries|nodes?|items?) .. ... {constant}",
        ),
        "How many elements does that step look at when there are n of them?",
        unless=(r"(space|memory|each|per|not|once|extra|average|instead|without|only|letters?|alphabet)",),
    ),
    _CostDoubt(
        "stores-constant",
        (
            r"{store} .. (every|each|all|visited|seen|the) .. ... {seen} .. ... (memory|space) .. {constant}",
            r"{store} .. (every|each|all|visited|seen|the) .. ... {seen} .. ... {constant} .. (memory|space)",
        ),
        "How many things are in it at the end, for a long input?",
        unless=(r"(alphabet|26|twenty|letters?|fixed|besides|not|at most k|only k|instead|two pointers|pointers?)",),
    ),
    _CostDoubt(
        "scan-then-halve",
        (
            r"(loop|scan|walk|linear|one by one|go) .. ... binary search .. ... {log}",
            r"(walk|scan|step|go|move|loop) .. (left|back|right|along|outwards?) .. ... {log}",
        ),
        "What does the walk cost on its own, when the list is long? Which part is the slowest?",
        unless=(r"(instead|{linear}|not|without|rather than|better|slower|o\(n)",),
    ),
    _CostDoubt(
        "recursion-linear",
        (
            r"(plain|naive|simple|without (?:caching|memo\w*|a cache|storing|remembering)|no (?:cache|caching|memo\w*)) .. ... {linear}",
            r"(calls? itself twice|two (?:recursive )?calls|recurs\w* .. (?:both|twice|two)) .. ... {linear}",
        ),
        "Write down the calls for n = 5. How many are there, and how often is the call for 2 made?",
        unless=(r"(but|{square}|exponential|with (?:caching|memo\w*|a cache)|memo\w* makes|space|not linear|instead)",),
        problems=_TWICE,
    ),
    _CostDoubt(
        "inner-loop-square",
        (
            r"(while|loop|inner|nested) .. ... (inside|in|within|nested) .. ... {square}",
            r"two pointers .. ... {square}",
        ),
        "Count over the whole run: how often can one element enter, and how often can it leave?",
        unless=(r"(not|looks?|seems?|brute|but|instead|better|slower|would|pairs?|naive|although|though|even)",),
        problems=frozenset(("recent-requests", "longest-unique-window", "sorted-pair-sum")),
    ),
    _CostDoubt(
        "list-removal-constant",
        (
            r"(remov\w*|delet\w*|tak\w* out) .. ... (plain|normal|python|simple|ordinary|middle|array) .. ... {constant}",
            r"(plain|normal|python|simple|ordinary) (list|array) .. ... (remov\w*|delet\w*|tak\w* out|every operation) .. ... {constant}",
        ),
        "What has to happen to the elements behind it when one leaves the middle of a list?",
        unless=(r"(not|linked|doubly|end|last|slower|node|would|instead)",),
    ),
    _CostDoubt(
        "every-with-every",
        (
            r"(every|each) (?:node|element|value) of one .. ... (every|each|all) .. (?:node|element|value) .. (of )?.. other",
            r"o\((?:m\*n|mn|mtimesn|n\*m)\)",
        ),
        "After one comparison, how many nodes are done with? So how many comparisons can there be?",
        unless=(r"(not|instead|would|brute)",),
        problems=frozenset(("merge-sorted-lists",)),
    ),
    _CostDoubt(
        "passes-multiply",
        (r"(two|both|left|right) .. pass(?:es)? .. ... {square}",),
        "Do the two passes run one after the other, or one inside the other? Count the steps for n values.",
        unless=(r"(not|instead|brute|would|slower|pairs?)",),
        problems=frozenset(("product-of-others",)),
    ),
    _CostDoubt(
        "tree-log",
        (r"(tree|height|down|levels?|nodes?) .. ... {log}", r"{log} .. ... (tree|height|levels?|down)"),
        "How many nodes does your code visit? And how deep is a tree where every node has one child?",
        unless=(r"(balanced|space|stack|not|if|best case|{linear}|memory|height)",),
        problems=frozenset(("level-order", "tree-depth", "tree-inorder", "valid-search-tree")),
    ),
    _CostDoubt(
        "border-only",
        (r"o\((?:rows|m|r)\+(?:cols|n|c|columns)\)", r"(time|is|takes) .. rows? plus col\w*"),
        "How many cells can the search visit in an open grid of 100 by 100?",
        unless=(r"(not|space|path|steps?)$",),
        problems=frozenset(("island-count", "shortest-grid-route")),
    ),
)


def _fits(patterns: Sequence[str], words: str) -> bool:
    return any(says(line, words) for line in patterns if not line.startswith("! ")) and not any(
        says(line[2:], words) for line in patterns if line.startswith("! ")
    )


# The misconception is named to turn it down: "a set of letters is not enough", "that would fail".
def _meant(text: str) -> bool:
    return not text.rstrip().endswith("?") and not wording.turned_down(text)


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
        for cost in _COSTS:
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
            found.setdefault("unsure" if unsure else _length(both), (at, after))
    best: State = next((s for s in ("explained", "brief", "unsure") if s in found), "missing")
    return Heard(concept, best, found.get(best, ()))


def _length(words: str) -> State:
    return "explained" if sum(word[0].isalnum() for word in words.split()) >= LEAST_WORDS else "brief"


def _unsure_next(words: Sequence[str], usable: Sequence[int], at: int) -> bool:
    """ "... But I am not sure why." speaks of the sentence before it."""
    return at + 1 in usable and is_unsure(words[at + 1]) and len(words[at + 1].split()) <= 12
