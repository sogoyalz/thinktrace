"""Finding an expected point in what a learner wrote or said, by comparing words.

Words are lower-cased, cut to their stem and replaced by one name per idea (synonyms.py). A
point is found in a sentence, or two in a row, when enough of the point's words are there. This
can miss a good answer in unusual words, and can match a poor one that uses the right words, so
nothing that shows a match may call it certain, and nothing may call a missing match wrong.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache

from thinktrace_api.feedback.synonyms import STOPWORDS, SYNONYMS

# The share of a point's words that must be there, and how many at least.
POINT_SHARE = 0.5
POINT_WORDS = 2
# A mistake is only pointed out when nearly all of its words are there.
MISTAKE_SHARE = 0.75
MISTAKE_WORDS = 3

_NUMBERS = {
    "zero": "0",
    "two": "2",
    "three": "3",
    "four": "4",
    "five": "5",
    "six": "6",
    "seven": "7",
    "eight": "8",
    "nine": "9",
    "ten": "10",
}
_CONTRACTIONS = (("can't", "cannot"), ("won't", "will not"), ("n't", " not"), ("'s", ""), ("'", " "))
_NEGATIONS = frozenset("not no never without cannot avoid instead nor nothing none neither unless rather".split())
# Words of someone explaining why a thing is wrong, rather than proposing it.
_WARNINGS = re.compile(
    r"\b(wrong|mistakes?|too (slow|big|large|many|much)|slow|unsafe|risk\w*|danger\w*|breaks?|fails?|loses?|lost|"
    r"drops?|problem|bottleneck|single point|would(n't)?|could|might|if)\b",
    re.IGNORECASE,
)
_OMISSION = re.compile(
    r"^(forget|skip|miss|ignor|omit|leav|not |no |never |without |fail|only |los|describing .* but not)", re.IGNORECASE
)
_WORD = re.compile(r"[a-z0-9]+")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+|\n+")
_SUFFIXES = ("ations", "ation", "ingly", "edly", "ings", "ing", "ied", "ies", "ed", "es", "ly", "s")


def stem(word: str) -> str:
    """A short common form: "stores", "storing" and "stored" are all "stor"."""
    if len(word) <= 3 or word.endswith("ss") or word.isdigit():
        return word
    for suffix in _SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            word = word[: -len(suffix)] + ("y" if suffix in ("ied", "ies") else "")
            break
    if len(word) > 3 and word[-1] == word[-2] and word[-1] not in "sl":
        word = word[:-1]
    return word[:-1] if len(word) > 3 and word.endswith("e") else word


def _plain(text: str) -> str:
    text = text.lower().replace("\u2019", "'")
    for old, new in _CONTRACTIONS:
        text = text.replace(old, new)
    return text


def _stems(text: str) -> list[str]:
    return [stem(_NUMBERS.get(word, word)) for word in _WORD.findall(_plain(text))]


def _phrase_table() -> dict[tuple[str, ...], str]:
    table: dict[tuple[str, ...], str] = {}
    for line in SYNONYMS.strip().splitlines():
        phrases = [phrase.strip() for phrase in line.split(",")]
        name = "_".join(_stems(phrases[0]))
        for phrase in phrases:
            # The first line that names a phrase keeps it.
            table.setdefault(tuple(_stems(phrase)), name)
    return table


_PHRASES = _phrase_table()
_LONGEST = max(len(phrase) for phrase in _PHRASES)
_STOP_STEMS = frozenset(stem(word) for word in STOPWORDS) | STOPWORDS


@lru_cache(maxsize=4096)
def ideas(text: str) -> tuple[str, ...]:
    """The text's words in order, as stems and idea names, without the stopwords."""
    stems = _stems(text)
    found: list[str] = []
    at = 0
    while at < len(stems):
        for length in range(min(_LONGEST, len(stems) - at), 0, -1):
            name = _PHRASES.get(tuple(stems[at : at + length]))
            if name is not None:
                found.append(name)
                at += length
                break
        else:
            if stems[at] not in _STOP_STEMS:
                found.append(stems[at])
            at += 1
    return tuple(found)


def is_negated(text: str) -> bool:
    return not _NEGATIONS.isdisjoint(_WORD.findall(_plain(text)))


def sentences(text: str) -> list[str]:
    """The text's sentences, word for word."""
    return [part.strip() for part in _SENTENCE_END.split(text) if part.strip()]


def share(point: str, text: str) -> tuple[float, int]:
    """How much of the point's ideas the text has, and how many that is."""
    wanted = set(ideas(point))
    if not wanted:
        return 0.0, 0
    hits = len(wanted & set(ideas(text)))
    return hits / len(wanted), hits


@dataclass(frozen=True)
class Match:
    # Where in the list of sentences, and how many sentences from there.
    start: int
    length: int
    share: float

    def beaten_by(self, score: float, length: int) -> bool:
        """Two sentences must cover clearly more than one does."""
        return score > self.share + (0.2 if length > self.length else 0.0)


def find_point(
    point: str, texts: Sequence[str], *, least: float = POINT_SHARE, words: int = POINT_WORDS
) -> Match | None:
    """The best place where the point is covered: the fewest sentences, then the earliest."""
    needed = min(words, len(set(ideas(point))))
    if needed == 0:
        return None
    best: Match | None = None
    for length in (1, 2):
        for start in range(len(texts) - length + 1):
            score, hits = share(point, " ".join(texts[start : start + length]))
            if score >= least and hits >= needed and (best is None or best.beaten_by(score, length)):
                best = Match(start, length, score)
    return best


def find_mistake(mistake: str, texts: Sequence[str]) -> Match | None:
    """Where the answer may say this common mistake. A mistake of leaving something out cannot
    be seen in words, and a sentence that says "never do this" is not the mistake."""
    if _OMISSION.match(mistake):
        return None
    for start, text in enumerate(texts):
        score, hits = share(mistake, text)
        if score < MISTAKE_SHARE or hits < MISTAKE_WORDS or is_negated(text) != is_negated(mistake):
            continue
        if _WARNINGS.search(text) is None or _WARNINGS.search(mistake) is not None:
            return Match(start, 1, score)
    return None
