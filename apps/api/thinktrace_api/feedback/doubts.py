"""Statements that do not go with what the problem itself says.

Each check needs something definite on both sides: words of the learner, and a fact, a listed mistake
or a promise of the problem that they turn round. Sounding wrong is not enough, and a learner who
names a mistake to reject it ("a set of letters is not enough, because ...") is never doubted.
A doubt asks for a check. It does not say that the learner is wrong: these are still rules on words.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence

from thinktrace_api.feedback.matching import find_mistake, ideas

# The mistake is named in order to turn it down, or as something that is not what the learner does.
_TURNED_DOWN = re.compile(
    r"\b(not enough|isn't enough|would|could|otherwise|(?:can )?fails?|wrong|mistake|instead of|rather than|"
    r"looks? (?:like|as if|as though|right|fine|good|quadratic|linear)|seems?|"
    r"los(?:e|es|ing)|throws? away|caught|catch(?:es)?|not always|(?:isn't|doesn't|does not) always|"
    r"(?:can't|cannot|can not|don't|do not|not|must not|mustn't|never) "
    r"(?:just|only|simply|assume|use|do|try|take|need|compare|rely))\b|\?",
    re.IGNORECASE,
)
_CLAUSE = re.compile(r"[.!?;:,]+|\b(?:because|since|so|and|but|while|whereas|if|when|then)\b", re.IGNORECASE)
_BEFORE = re.compile(r"\bbefore\b", re.IGNORECASE)

# Words that turn a statement round when one stands where the other should.
_OPPOSITES = (
    (r"most recent(?:ly)?", r"least recent(?:ly)?"),
    (r"most (?:frequent|common)", r"(?:least|less) (?:frequent|common)"),
    (r"larger|largest|bigger|biggest|greater|greatest|maximum", r"smaller|smallest|lower|lowest|minimum"),
    (r"left half|left side", r"right half|right side"),
)
# "The front holds the oldest": which end is which is the learner's own choice.
_PLACE = re.compile(r"\b(front|back|head|tail|start|end|top|bottom)\b", re.IGNORECASE)
_ALIKE = 2  # ideas that two clauses share besides the opposites, before one can turn the other round


def turned_down(text: str) -> bool:
    return _TURNED_DOWN.search(text.replace("\u2019", "'")) is not None


def _clauses(text: str) -> list[str]:
    return [part for part in _CLAUSE.split(text) if part.strip()]


def _order(clause: str) -> tuple[frozenset[str], frozenset[str]] | None:
    """What comes before what: "checking before inserting"."""
    parts = _BEFORE.split(clause)
    if len(parts) != 2:
        return None
    first, second = (frozenset(ideas(part)) for part in parts)
    return (first - second, second - first) if first - second and second - first else None


def _order_turned(said: str, facts: Iterable[str]) -> bool:
    mine = [found for clause in _clauses(said) if (found := _order(clause)) is not None]
    theirs = [found for fact in facts for clause in _clauses(fact) if (found := _order(clause)) is not None]
    return any(
        a_first & b_second and a_second & b_first and not (a_first & b_first or a_second & b_second)
        for a_first, a_second in mine
        for b_first, b_second in theirs
    )


def _opposite(said: str, facts: Iterable[str]) -> bool:
    for one, other in _OPPOSITES:
        for here, there in ((one, other), (other, one)):
            mine, wanted = re.compile(rf"\b(?:{here})\b", re.I), re.compile(rf"\b(?:{there})\b", re.I)
            if mine.search(said) is None or wanted.search(said) is not None:
                continue
            for clause in _clauses(said):
                if mine.search(clause) is None or _PLACE.search(clause):
                    continue
                words = set(ideas(mine.sub(" ", clause)))
                parts = [part for fact in facts for part in _clauses(fact)]
                against = max((_shared(words, wanted, part) for part in parts), default=0)
                # A fact may speak of both. Then the one with more of the learner's words counts.
                if against >= _ALIKE and against > max((_shared(words, mine, part) for part in parts), default=0):
                    return True
    return False


def _shared(words: set[str], turning: re.Pattern[str], part: str) -> int:
    return len(words & set(ideas(turning.sub(" ", part)))) if turning.search(part) else 0


# What these say lies in the order of the words, which find_mistake does not see.
_ORDERED = re.compile(r"\b(before|after|when|instead|starting|without)\b", re.IGNORECASE)


def _is_mistake(said: str, mistake: str) -> bool:
    if (wrong := _order(mistake)) is not None:
        mine = [found for clause in _clauses(said) if (found := _order(clause)) is not None]
        return any(first & wrong[0] and second & wrong[1] for first, second in mine) and not _order_turned(
            said, [mistake]
        )
    return _ORDERED.search(mistake) is None and find_mistake(mistake, [said]) is not None


_PICKS = re.compile(
    r"\b(greedy|(?:largest|biggest|smallest|highest|closest|nearest)\b[^.]*\bfirst|always (?:take|taking|open|opening|"
    r"pick|picking|choose|choosing|use|using)\b[^.]*\b(?:largest|biggest|smallest|highest))\b",
    re.IGNORECASE,
)
_GREEDY = re.compile(r"\bgreed", re.IGNORECASE)


def doubted_reason(text: str, facts: Sequence[str], mistakes: Sequence[str]) -> str | None:
    """Why a reason should be looked at again, as the end of "This ...", or None."""
    if turned_down(text):
        return None
    if _order_turned(text, facts):
        return "puts two steps in the other order than I expected"
    if _opposite(text, facts):
        return "says the opposite of what I expected here"
    if _PICKS.search(text) and any(_GREEDY.search(mistake) for mistake in mistakes):
        return "picks greedily, and there are inputs of this problem where that fails"
    if any(_is_mistake(text, mistake) for mistake in mistakes):
        return "is close to a common mistake in this problem"
    return None


_ASSUMES = re.compile(r"\b(assum\w*|suppose|presum\w*|given that|must be|is always|are always)\b", re.IGNORECASE)
_DENIES = r"(?:not|never|n't|no|need not|arbitrary|any)\b[^.;,]{0,20}"
# What learners take for granted: the words for it, and the words of a problem that rule it out.
_PROMISES = (
    ("in sorted order", r"\b(?:sorted|in (?:ascending|increasing|sorted) order)\b", None),
    ("a search tree", r"\bsearch tree\b", rf"\b{_DENIES}search tree\b"),
    ("never negative", r"\b(?:positive|non-?negative|no negatives?)\b", r"\bnegative (?:values?|numbers?)\b"),
    (
        "without repeats",
        r"\b(?:distinct|unique|no (?:duplicates|repeats)|(?:never|not|don't) repeat)\b",
        r"\b(?:duplicates?|repeat(?:s|ed)?|equal values)\b",
    ),
    ("in no order", r"\b(?:unsorted|not sorted|not in order|in any order|in random order)\b", r"\bsorted\b"),
    (
        "used only once",
        r"\b(?:only|at most|just|exactly) once\b|\bonly one time\b",
        r"\b(?:reused?|any number of times|as often as|as many (?:times )?as|unlimited|more than once)\b",
    ),
    ("never empty", r"\b(?:never|not|isn't) empty\b|\bat least one\b", r"\bempty\b"),
)
_NOT = re.compile(r"\b(?:not|never|un|isn't|aren't|need not be|may not be)[ -]?$", re.IGNORECASE)


def doubted_assumption(text: str, problem: Sequence[str]) -> str | None:
    """What the learner takes for granted although the problem does not promise it, or None."""
    plain = text.replace("\u2019", "'")
    if turned_down(plain) or _ASSUMES.search(plain) is None:
        return None
    taken = plain[_ASSUMES.search(plain).start() :]  # type: ignore[union-attr]
    for name, claimed, ruled_out in _PROMISES:
        hit = re.search(claimed, taken, re.IGNORECASE)
        # "It may be unsorted" takes away what the problem promises; "it may be sorted" adds nothing.
        maybe = hit is not None and re.search(r"\bmay\b|\bmight\b|\bcan\b", taken[: hit.start()])
        if hit is None or (maybe and name not in ("in no order", "used only once")):
            continue
        promised = any(
            re.search(claimed, fact, re.I) and not re.search(rf"\b{_DENIES}(?:{claimed})", fact, re.I)
            for fact in problem
        )
        if ruled_out is None:
            if (_NOT.search(taken[: hit.start()]) is None) != promised:
                return name if not promised else "not " + name
        elif not promised and any(re.search(ruled_out, fact, re.I) for fact in problem):
            return name
    return None
