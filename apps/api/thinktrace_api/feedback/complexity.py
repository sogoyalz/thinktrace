"""Reading time and space costs out of words: "O(n log n)", "linear time", "constant space"."""

from __future__ import annotations

import re
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from functools import lru_cache

from thinktrace_api.feedback.growth import growth_of

TIME = "time"
SPACE = "space"

# "A constant number of pointers" is a constant space.
_KEPT = r"(?:extra |additional )?(?:space|memory|storage|variables?|pointers?|counters?|values?)\b"
# In this order: the first pattern that fits a place in the text wins.
_CLASSES = (
    ("n log n", r"n\s*(?:\*|times)?\s*log\s*n|linearithmic"),
    ("factorial", r"\bn factorial\b|\bfactorial (?:time|space|cost|complexity|growth)\b"),
    ("exponential", r"exponential|two to the (?:power )?n"),
    ("cubic", r"\bcubic\b|\bn cubed\b"),
    ("n squared log n", r"\bn squared (?:times )?log n\b"),
    ("quadratic", r"quadratic|n squared"),
    ("square root", r"\bsquare root (?:of n|time)\b"),
    ("logarithmic", r"logarithmic|\blog(?: of)? n\b|\blog time"),
    ("linear", r"\blinear\b|proportional to"),
    # "Visited a constant number of times" says how often one thing is done, not what all of it costs.
    ("constant", rf"\bconstant\b(?! (?:number|amount) of (?!{_KEPT}))"),
)
_BIG_O = r"\bo\s*\((?P<body>(?:[^()]|\((?:[^()]|\([^()]*\))*\))*)\)"
# As it is said out loud, or written down from speech: "O of n", "big O of v plus e".
_NUMBER_WORDS = {"one": "1", "two": "2", "three": "3", "four": "4", "ten": "10", "third": "3", "fourth": "4"}
_POWER = r"(?: (?:squared|cubed|factorial)\b| to the (?:power (?:of )?)?(?:\w|two|three|four|third|fourth)\b)?"
_SIZE = rf"(?:(?:log|(?:the )?square root) (?:of )?)?(?:\w|one|two|three|four|ten)\b{_POWER}"
_SPOKEN = rf"\bo of (?P<said>\w+ squared\b(?! log)|{_SIZE}(?: (?:plus |times |(?=log )){_SIZE})*)"
_CLAIM = re.compile(
    "|".join([_BIG_O, _SPOKEN, *(f"(?P<c{at}>{pattern})" for at, (_, pattern) in enumerate(_CLASSES))]), re.I
)
# Just before a cost, these say that the cost is not the one meant: "it is not O(n)", "instead of
# linear time". "Not worse than O(n)" and "not only linear" do state it.
_DENIED = re.compile(
    r"(?:\b(?:not|never|no longer|cannot|instead of|rather than)\b|n['\u2019]t\b)"
    r"(?!\s+(?:worse|more|slower|only|just)\b)(?:\s+[\w'\u2019]+){0,3}\s*(?:big\s*)?$|"
    r"\b(?:better|faster|less) than\s+(?:big\s*)?$",
    re.IGNORECASE,
)
# "I am not sure if it is linear", "I don't know whether ...": nothing is claimed.
_OPEN = re.compile(r"\b(?:whether|(?:sure|know|say|tell|checked) (?:if|that))\b", re.IGNORECASE)
_STOP = re.compile(r"[.;,]")
# How far back a denial is looked for: it reaches over three words.
_DENIAL_REACH = 200
_SPACE_WORD = re.compile(r"\b(space|memory|storage|stack|extra)\b", re.IGNORECASE)
_TIME_WORD = re.compile(r"\b(time|runs?|steps?|lookups?|passe?s?|operations?|scan|visit\w*)\b", re.IGNORECASE)
_CLAUSE = re.compile(r"[,;:.]\s|\band\b|\bwith\b|\bplus\b", re.IGNORECASE)


@dataclass(frozen=True)
class Claim:
    # The kind of growth (growth.py), or "unknown"
    cost: str
    # "time" or "space"
    of: str


def _spoken_class(words: str) -> str:
    return growth_of(" ".join(_NUMBER_WORDS.get(word, word) for word in words.lower().split()))


# The rules ask about the same sentence again and again.
@lru_cache(maxsize=4096)
def claims(text: str) -> tuple[Claim, ...]:
    """Every cost the text states, each with what it is the cost of. A cost whose clause names
    neither is taken as time, which is what people usually mean. A cost the text denies is left
    out, and one that cannot be read has the cost "unknown"."""
    # One look at the whole text for each pattern. Looking again before every cost took minutes on a
    # long note that repeats one.
    clauses = [(cut.start(), cut.end()) for cut in _CLAUSE.finditer(text)]
    clause_starts, clause_ends = [start for start, _ in clauses], [end for _, end in clauses]
    opened, closed = [word.end() for word in _OPEN.finditer(text)], [stop.start() for stop in _STOP.finditer(text)]
    space, time = ([word.start() for word in words.finditer(text)] for words in (_SPACE_WORD, _TIME_WORD))
    found: list[Claim] = []
    last_end = 0
    for hit in _CLAIM.finditer(text):
        earlier = bisect_right(clause_ends, hit.start())
        begins = clause_ends[earlier - 1] if earlier else 0
        if _DENIED.search(text[max(begins, hit.start() - _DENIAL_REACH) : hit.start()]):
            continue
        doubts, stops = bisect_right(opened, hit.start()), bisect_left(closed, hit.start())
        if doubts and (not stops or closed[stops - 1] < opened[doubts - 1]):
            continue
        if hit.group("body") is not None:
            cost = growth_of(hit.group("body"))
        elif hit.group("said") is not None:
            cost = _spoken_class(hit.group("said"))
        else:
            cost = next(name for at, (name, _) in enumerate(_CLASSES) if hit.group(f"c{at}") is not None)
        later = bisect_left(clause_starts, hit.end())
        ends = clause_starts[later] if later < len(clauses) else len(text)
        of = _kind(space, time, hit.end(), ends) or _kind(space, time, begins, hit.start())
        if of is None and not text[begins : hit.start()].strip() and earlier:
            # "..., with two numbers in memory, O(1)": the clause before says what it is the cost of.
            before = clause_ends[earlier - 2] if earlier > 1 else 0
            if not (found and last_end > before):
                of = _kind(space, time, before, begins)
        of, last_end = of or TIME, hit.end()
        found.append(Claim(cost, of))
    return tuple(found)


def names_a_cost(text: str) -> bool:
    """Whether the text has a cost in it at all, also one that it denies."""
    return _CLAIM.search(text) is not None


def without_costs(text: str) -> str:
    """What is left when the costs and the words "time" and "space" are taken out."""
    return re.sub(r"\b(?:time|space|memory|extra|complexity|cost)\b", " ", _CLAIM.sub(" ", text), flags=re.IGNORECASE)


def _kind(space: list[int], time: list[int], start: int, end: int) -> str | None:
    """Which comes first between two places in the text: a word about space, or one about time."""
    firsts = [
        (words[at], kind)
        for kind, words in ((SPACE, space), (TIME, time))
        if (at := bisect_left(words, start)) < len(words) and words[at] < end
    ]
    return min(firsts)[1] if firsts else None
