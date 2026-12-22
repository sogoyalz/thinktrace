"""Finding an expected point in what a learner wrote or said, by comparing words.

Words are lower-cased, cut to their stem and replaced by one name per idea (synonyms.py). A
point is found in a sentence, or two in a row, when enough of the point's words are there. This
can miss a good answer in unusual words, and can match a poor one that uses the right words, so
nothing that shows a match may call it certain, and nothing may call a missing match wrong.

Two things besides the words decide whether a sentence makes a point (read_claims): whether it
denies what the point says, and whether it says it about the other of two things that a question
compares, such as TCP and UDP.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Sequence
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
_CONTRACTIONS = (
    ("can't", "cannot"),
    ("won't", "will not"),
    ("n't", " not"),
    ("'d", " would"),
    ("'ll", " will"),
    ("'re", " are"),
    ("'ve", " have"),
    ("'m", " am"),
    ("'s", ""),
    ("'", " "),
)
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
# Words that turn what follows them in a clause into its opposite. "Without" is not one: "without
# a visited set it loops forever" says that the set is needed.
_DENIES = frozenset("not never cannot nor none neither nobody hardly".split())
# These are only about the thing right after them: "no special case for the first node".
_LACKS = frozenset("no lose lack ignore".split())
_LACKS_IDEAS = 2
# "a hash set rather than a list", "one lock instead of two"
_IN_PLACE_OF = {"rather": "than", "instead": "of"}
# Words that deny the rest of the sentence: "it is not true that ...".
_DENIAL = re.compile(
    r"\b(?:not (?:at all |really |quite )?(?:true|correct|right|accurate|the case)\b|"
    r"(?:false|untrue|incorrect|wrong|nonsense|a (?:myth|misconception|mistake|lie)) "
    r"(?:that|to (?:say|think|believe|claim))\b|"
    r"do not (?:think|believe|agree)\b)"
)
_CLAUSE_END = re.compile(r"[.!?;:,()]+|\b(?:while|whereas|whilst|but|and|because|so|although|though|however|then)\b")
_CLAUSE_PARTS = re.compile(f"({_CLAUSE_END.pattern})")
# After "not ...," so few ideas go on with the list: "not a reliable, ordered byte stream".
_LISTED_IDEAS = 3
_PRONOUN = re.compile(r"\s*(?:it|its|they|their|this|that|these|those|which|here)\b")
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
_DENY_STEMS = frozenset(stem(word) for word in _DENIES)
_LACK_STEMS = frozenset(stem(word) for word in _LACKS)
_IN_PLACE_STEMS = {stem(word): stem(after) for word, after in _IN_PLACE_OF.items()}


@lru_cache(maxsize=4096)
def ideas(text: str) -> tuple[str, ...]:
    """The text's words in order, as stems and idea names, without the stopwords."""
    return tuple(idea for idea, _ in _read(text))


def _read(text: str) -> list[tuple[str, bool]]:
    """The text's ideas in order, each with whether a word before it denies it. A known phrase,
    such as "not found", is one idea and denies nothing."""
    stems = _stems(text)
    found: list[tuple[str, bool]] = []
    denied = False
    lacking = 0  # how many more ideas a "no" is about

    def add(idea: str) -> None:
        nonlocal lacking
        found.append((idea, denied or lacking > 0))
        lacking = max(lacking - 1, 0)

    at = 0
    while at < len(stems):
        for length in range(min(_LONGEST, len(stems) - at), 0, -1):
            name = _PHRASES.get(tuple(stems[at : at + length]))
            if name is not None:
                add(name)
                at += length
                break
        else:
            word, after = stems[at], stems[at + 1] if at + 1 < len(stems) else ""
            if word in _LACK_STEMS:
                lacking = _LACKS_IDEAS
            elif (word in _DENY_STEMS and after not in ("only", "just")) or _IN_PLACE_STEMS.get(word) == after:
                denied = True
            if word not in _STOP_STEMS:
                add(word)
            at += 1
    return found


def is_negated(text: str) -> bool:
    return not _NEGATIONS.isdisjoint(_WORD.findall(_plain(text)))


def is_denied(text: str) -> bool:
    """The sentence says that something is not so: "it is not true that ..."."""
    return _DENIAL.search(_plain(text)) is not None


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
class Claim:
    """One idea in a sentence, with what the sentence says it about."""

    idea: str
    denied: bool
    # Which of the compared things the clause is about, when it opens with one of them.
    about: frozenset[str] = frozenset()


_COMPARES = re.compile(r"\b(differ\w*|compar\w*|contrast|versus|vs|or|between|which|each|prefer|choose|better)\b", re.I)


def compared(question: str, points: Iterable[str]) -> frozenset[str]:
    """The things a question compares, such as TCP and UDP: it names each of them, and each opens
    a clause of its points. Empty when there are fewer than two."""
    if _COMPARES.search(question) is None:
        return frozenset()
    asked = set(ideas(question))
    openings = {found[0] for point in points for clause in _CLAUSE_END.split(_plain(point)) if (found := ideas(clause))}
    things = frozenset(asked & openings)
    return things if len(things) > 1 else frozenset()


def read_claims(texts: Sequence[str], things: frozenset[str] = frozenset()) -> list[list[Claim]]:
    """What each sentence says: its ideas, whether it denies them, and about which of `things`."""
    read = []
    about: frozenset[str] = frozenset()
    for text in texts:
        plain = _plain(text)
        if _PRONOUN.match(plain) is None:
            about = frozenset()  # only "it" and the like still mean what the last sentence was about
        denial = _DENIAL.search(plain)
        parts = (
            [(plain, False)] if denial is None else [(plain[: denial.start()], False), (plain[denial.end() :], True)]
        )
        claims: list[Claim] = []
        for part, flipped in parts:
            alone: frozenset[str] = frozenset()
            listed = False  # inside a list that is denied: "not a reliable, ordered stream"
            for clause, end in zip(*[iter([*_CLAUSE_PARTS.split(part), ""])] * 2, strict=True):
                found = _read(clause)
                if listed and len(found) <= _LISTED_IDEAS and _PRONOUN.match(clause) is None:
                    found = [(idea, True) for idea, _ in found]
                if not found:
                    continue
                listed = end == "," and found[-1][1]
                if found[0][0] in things:
                    about = alone | {found[0][0]}
                    alone = about if len(found) == 1 else frozenset()  # "TCP and UDP both ..."
                claims += [Claim(idea, denied != flipped, about) for idea, denied in found]
        read.append(claims)
    return read


def says_otherwise(point: Sequence[Claim], said: Sequence[Claim]) -> bool:
    """The words are the point's, but at least half of them are denied where the point says them,
    or the other way round, or are said about another of the compared things. The names of those
    things are left out: "I do not think UDP ..." denies something about UDP, not UDP itself."""
    shared = {claim.idea for claim in point} & {claim.idea for claim in said}
    names = {name for claim in (*point, *said) for name in claim.about}
    shared = shared - names or shared
    turned = 0
    for idea in shared:
        wanted = [claim for claim in point if claim.idea == idea]
        turned += not any(
            claim.denied == want.denied
            and (not claim.about or not want.about or not claim.about.isdisjoint(want.about))
            for claim in said
            if claim.idea == idea
            for want in wanted
        )
    return turned * 2 >= len(shared) > 0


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
    point: str,
    texts: Sequence[str],
    *,
    least: float = POINT_SHARE,
    words: int = POINT_WORDS,
    fits: Callable[[int, int], bool] | None = None,
) -> Match | None:
    """The best place where the point is covered: the fewest sentences, then the earliest. With
    `fits`, only places (where they start, how many sentences) that it accepts."""
    needed = min(words, len(set(ideas(point))))
    if needed == 0:
        return None
    best: Match | None = None
    for length in (1, 2):
        for start in range(len(texts) - length + 1):
            score, hits = share(point, " ".join(texts[start : start + length]))
            if score < least or hits < needed or not (best is None or best.beaten_by(score, length)):
                continue
            if fits is None or fits(start, length):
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
