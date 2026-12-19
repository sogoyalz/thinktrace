"""Reading time and space costs out of words: "O(n log n)", "linear time", "constant space"."""

from __future__ import annotations

import re
from dataclasses import dataclass

TIME = "time"
SPACE = "space"

# In this order: the first pattern that fits a place in the text wins.
_CLASSES = (
    ("n log n", r"n\s*(?:\*|times)?\s*log\s*n|linearithmic"),
    ("exponential", r"exponential|two to the (?:power )?n"),
    ("quadratic", r"quadratic|n squared"),
    ("logarithmic", r"logarithmic|\blog(?: of)? n\b|\blog time"),
    ("linear", r"\blinear\b|proportional to"),
    ("constant", r"\bconstant\b"),
)
_BIG_O = r"\bo\s*\((?P<body>[^()]*(?:\([^()]*\)[^()]*)*)\)"
# As it is said out loud, or written down from speech: "O of n", "big O of v plus e".
_SPOKEN = (
    r"\bo of (?P<said>two to the (?:power (?:of )?)?\w|\w+ squared|(?:\w+ )?log (?:of )?\w\b|one\b|1\b|"
    r"\w\b(?: (?:plus|times) \w\b)?)"
)
_CLAIM = re.compile(
    "|".join([_BIG_O, _SPOKEN, *(f"(?P<c{at}>{pattern})" for at, (_, pattern) in enumerate(_CLASSES))]), re.I
)
_SPACE_WORD = re.compile(r"\b(space|memory|storage|stack|extra)\b", re.IGNORECASE)
_TIME_WORD = re.compile(r"\b(time|runs?|steps?|lookups?|passe?s?|operations?|scan|visit\w*)\b", re.IGNORECASE)
_CLAUSE = re.compile(r"[,;:.]\s|\band\b|\bwith\b|\bplus\b", re.IGNORECASE)


@dataclass(frozen=True)
class Claim:
    cost: str
    # "time" or "space"
    of: str


def _big_o_class(body: str) -> str:
    """The kind of growth, whatever the letters: O(k), O(V + E) and O(rows * cols) are all
    linear in the size of the input they name."""
    body = re.sub(r"\s+", " ", body.lower().replace("\u00b2", "^2").replace("**", "^")).strip()
    has_log = "log" in body
    if re.search(r"\b2\s*\^", body):
        return "exponential"
    if re.search(r"\^\s*2", body):
        return "quadratic"
    if has_log:
        return "logarithmic" if re.fullmatch(r"log\s*\(?\w+\)?", body) else "n log n"
    return "constant" if body == "1" else "linear"


def _spoken_class(words: str) -> str:
    words = words.lower()
    if words.startswith("two to"):
        return "exponential"
    if words.endswith("squared"):
        return "quadratic"
    if "log" in words:
        return "logarithmic" if words.startswith("log") else "n log n"
    return "constant" if words in ("one", "1") else "linear"


def claims(text: str) -> list[Claim]:
    """Every cost the text states, each with what it is the cost of. A cost whose clause names
    neither is taken as time, which is what people usually mean."""
    found: list[Claim] = []
    for hit in _CLAIM.finditer(text):
        if hit.group("body") is not None:
            cost = _big_o_class(hit.group("body"))
        elif hit.group("said") is not None:
            cost = _spoken_class(hit.group("said"))
        else:
            cost = next(name for at, (name, _) in enumerate(_CLASSES) if hit.group(f"c{at}") is not None)
        after = _CLAUSE.split(text[hit.end() :], maxsplit=1)[0]
        before = _CLAUSE.split(text[: hit.start()])[-1]
        of = next((kind for part in (after, before) if (kind := _kind(part)) is not None), TIME)
        found.append(Claim(cost, of))
    return found


def _kind(words: str) -> str | None:
    space, time = _SPACE_WORD.search(words), _TIME_WORD.search(words)
    if space and time:
        return SPACE if space.start() < time.start() else TIME
    return SPACE if space else TIME if time else None
