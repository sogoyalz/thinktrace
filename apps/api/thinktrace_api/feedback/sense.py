"""Whether a learner's words can be compared with a problem at all.

The other rules look for words, and words can be there without an explanation: in any order, or
about something else. Two questions are asked first:

- Do they read as sentences? English function words rarely stand in some orders ("the of", "a
  is because"). In real speech and notes hardly any do; in the same words shuffled, 11 to 36 in
  100. This is about word order only. It says nothing about accent, grammar or
  fluency, and short or telegraphic notes are never held to it.
- Are they about this problem? Each problem is known by the words that few other problems use.
  Words that fit another problem far better are not evidence about this one.

A "no" is never a fault. It only means that these rules have nothing to go on.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import cached_property

from thinktrace_api.feedback.matching import ideas

_ARTICLES = frozenset("a an the my your our their its every each this".split())
_PREPOSITIONS = frozenset("of to in on at from with by for into onto than".split())
_AUXILIARIES = frozenset("is are was were be been am has have had can will would should could must does do did".split())
_JOINING = frozenset("and or but because so if when while that which where then as".split())
_PRONOUNS = frozenset("i we you they he she it".split())
_FUNCTION = _ARTICLES | _PREPOSITIONS | _AUXILIARIES | _JOINING | _PRONOUNS
_TOKEN = re.compile(r"[a-z]+(?:'[a-z]+)?|[0-9]+|[.;:!?]")
_END = frozenset(".;:!?")

# What rarely follows a word of each kind. "i" is left out: here it is often the name of an index.
_ODD_AFTER: tuple[tuple[frozenset[str], frozenset[str]], ...] = (
    (frozenset("a an the my your our their its every".split()), (_FUNCTION - {"i"}) | _END),
    (frozenset(("this", "each")), _ARTICLES | _PRONOUNS | (_PREPOSITIONS - {"of", "to", "in", "on", "at"})),
    (
        _PREPOSITIONS,
        (_AUXILIARIES - {"be", "do", "have", "has"}) | frozenset("and but because so then we they he she".split()),
    ),
    (frozenset("of than from into with".split()), _END),
    (frozenset("we they he she".split()), _ARTICLES | _PREPOSITIONS | frozenset("is because but so".split()) | _END),
    (frozenset(("because", "if")), frozenset("and or but because are was of".split()) | _END),
    (frozenset("and or but".split()), frozenset("and or but of".split()) | _END),
    (frozenset("is are was be".split()), frozenset("is are was we they can will would has have does".split())),
    (
        frozenset("can will would should could must".split()),
        (_AUXILIARIES - {"be", "have", "do"}) | _PREPOSITIONS | frozenset("and but because".split()),
    ),
)
_ODD = {word: frozenset().union(*(odd for words, odd in _ODD_AFTER if word in words)) for word in _FUNCTION}

# Real text has a slip now and then, and a short one proves nothing: so many, and this share of the rest.
ODD_LEAST = 1.5
ODD_SHARE = 0.045
# So many different ideas with no word said twice and nothing to break them up is a list of words.
LIST_IDEAS = 14


def _disorder(text: str) -> tuple[int, int]:
    """How many function words are followed by one that hardly ever follows them, and of how many."""
    tokens = _TOKEN.findall(text.lower().replace("\u2019", "'"))
    letters = "b" in tokens  # then "a" is a letter as well: "a b b a", "from b to a"
    pairs = [(a, b) for a, b in zip(tokens, tokens[1:], strict=False) if a in _FUNCTION and not (letters and a == "a")]
    # "I, I think the, the map" is someone thinking, not disorder.
    return sum(b in _ODD[a] and a != b for a, b in pairs), len(pairs)


def reads_as_sentences(texts: Sequence[str]) -> bool:
    """False when the words are in no order that could mean something."""
    odd, of = _disorder(" ".join(texts))
    if odd >= ODD_LEAST + ODD_SHARE * of:
        return False
    return not any(_is_word_list(text) for text in texts)


def _is_word_list(text: str) -> bool:
    words = re.findall(r"[a-z']+", text.lower())
    return len(set(words)) == len(words) and re.search(r"[,;:()]", text) is None and len(set(ideas(text))) >= LIST_IDEAS


# --- which problem the words are about --------------------------------------------------------

# Words that fit another problem this much better are about that one...
OTHER_SHARE = 0.6
# ...or this much, when little fits either of them: a few everyday words are shared by chance. All
# the right answers that were set aside by mistake had a best fit below 1.7, and a share from 0.46.
LITTLE_FITS = 2.0
OTHER_SHARE_OF_LITTLE = 0.4
# ...when at least this many of its own words are there.
OTHER_WORDS = 5
_RARE = 1.0


@dataclass(frozen=True)
class Library:
    """The words of each problem in a release: its id, its title and its ideas."""

    titles: Mapping[str, str]
    words: Mapping[str, frozenset[str]]

    @cached_property
    def _weights(self) -> dict[str, float]:
        """How much an idea says about which problem it is: nothing if every problem has it."""
        used_by = Counter(idea for words in self.words.values() for idea in words)
        return {idea: math.log(len(self.words) / count) for idea, count in used_by.items()}

    def _fit(self, problem_id: str, said: frozenset[str]) -> float:
        words = self.words[problem_id]
        all_of_them = sum(self._weights[idea] for idea in words)
        return sum(self._weights[idea] for idea in said & words) / math.sqrt(all_of_them) if all_of_them else 0.0

    def fits_better(self, problem_id: str, texts: Sequence[str]) -> str | None:
        """The title of another problem that the words clearly fit better, or None."""
        if problem_id not in self.words or len(self.words) < 2:
            return None
        said = frozenset(idea for text in texts for idea in ideas(text))
        best = max(self.words, key=lambda other: (self._fit(other, said), other))
        own_words = [idea for idea in said & self.words[best] if self._weights[idea] >= _RARE]
        if best == problem_id or len(own_words) < OTHER_WORDS:
            return None
        fit = self._fit(best, said)
        least = OTHER_SHARE if fit >= LITTLE_FITS else OTHER_SHARE_OF_LITTLE
        return self.titles[best] if self._fit(problem_id, said) < least * fit else None
