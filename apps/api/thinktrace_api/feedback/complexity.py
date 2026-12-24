"""Reading time and space costs out of words: "O(n log n)", "linear time", "constant space"."""

from __future__ import annotations

import re
from dataclasses import dataclass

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
_OPEN = re.compile(r"\b(?:whether|(?:sure|know|say|tell|checked) (?:if|that))\b[^.;,]*$", re.IGNORECASE)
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


def claims(text: str) -> list[Claim]:
    """Every cost the text states, each with what it is the cost of. A cost whose clause names
    neither is taken as time, which is what people usually mean. A cost the text denies is left
    out, and one that cannot be read has the cost "unknown"."""
    found: list[Claim] = []
    for hit in _CLAIM.finditer(text):
        before = _CLAUSE.split(text[: hit.start()])[-1]
        if _DENIED.search(before) or _OPEN.search(text[: hit.start()]):
            continue
        if hit.group("body") is not None:
            cost = growth_of(hit.group("body"))
        elif hit.group("said") is not None:
            cost = _spoken_class(hit.group("said"))
        else:
            cost = next(name for at, (name, _) in enumerate(_CLASSES) if hit.group(f"c{at}") is not None)
        after = _CLAUSE.split(text[hit.end() :], maxsplit=1)[0]
        of = next((kind for part in (after, before) if (kind := _kind(part)) is not None), TIME)
        found.append(Claim(cost, of))
    return found


def names_a_cost(text: str) -> bool:
    """Whether the text has a cost in it at all, also one that it denies."""
    return _CLAIM.search(text) is not None


def without_costs(text: str) -> str:
    """What is left when the costs and the words "time" and "space" are taken out."""
    return re.sub(r"\b(?:time|space|memory|extra|complexity|cost)\b", " ", _CLAIM.sub(" ", text), flags=re.IGNORECASE)


def _kind(words: str) -> str | None:
    space, time = _SPACE_WORD.search(words), _TIME_WORD.search(words)
    if space and time:
        return SPACE if space.start() < time.start() else TIME
    return SPACE if space else TIME if time else None
