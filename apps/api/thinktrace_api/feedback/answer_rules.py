"""Comparing the answer to a question or drill with its list of points.

Only lists that an answer covers in words are compared. Resume and behavioural prompts ask for
the learner's own story, and the gym for a way of speaking, so nothing is checked for those.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from thinktrace_api.feedback.matching import (
    Claim,
    compared,
    find_mistake,
    find_point,
    read_claims,
    says_otherwise,
    sentences,
)
from thinktrace_api.feedback.reading import is_word_list
from thinktrace_api.feedback.sense import reads_as_sentences
from thinktrace_api.feedback.session_rules import FOUND, GAP, NOT_OBSERVED, PARTLY, STRENGTH, UNOBSERVED, FindingLevel

# The lists in an item's body to look for, and the list of common mistakes, by item kind.
CHECKED = {
    "question": (("key_points",), "common_mistakes"),
    "exercise": (("required_concepts",), "misconceptions"),
    "topic": (("clarify", "components", "trade_offs"), "common_mistakes"),
    "scenario": (("expected_reasoning",), None),
}
# Where an item's body keeps the question itself.
QUESTION_NAMES = ("question", "prompt", "title")
REVIEW = "review"
REVIEW_LIST = "findings"
# A finding on the line next to the expected one is about the same code.
LINES_APART = 1
# A point with this share of its words there counts, whatever else the sentence fits.
CLEAR_SHARE = 0.6
# As long as the name of a thing gets: "least recently used".
NAME_WORDS = 3


@dataclass(frozen=True)
class PointMatch:
    # The point's place in its list, from 0.
    point: int
    # The learner's own words.
    quote: str


@dataclass(frozen=True)
class PossibleMistake:
    mistake: str
    quote: str


@dataclass(frozen=True)
class AnswerCheck:
    # Every list that was looked at, with the points that were found.
    points: Mapping[str, Sequence[PointMatch]]
    sizes: Mapping[str, int]
    mistakes: Sequence[PossibleMistake] = field(default=())
    # False when the words could not be read as sentences, so nothing was compared.
    readable: bool = True
    # True when there was nothing but names of things in a row, which says nothing about any of them.
    only_names: bool = False

    def to_json(self) -> dict[str, Any]:
        return {
            "points": {
                name: [{"point": m.point, "quote": m.quote} for m in found] for name, found in self.points.items()
            },
            "mistakes": [{"mistake": m.mistake, "quote": m.quote} for m in self.mistakes],
            "readable": self.readable,
            "only_names": self.only_names,
        }


@dataclass(frozen=True)
class ListFinding:
    list_id: str
    kind: str
    level: FindingLevel
    evidence: list[dict[str, Any]]
    explanation: str


def _points(
    points: Sequence[str], texts: Sequence[str], question: str, doubted: Mapping[str, float]
) -> list[PointMatch]:
    """The points that were found. Points in one list often share words, so a sentence that fits
    one of them well is not also counted for another that it barely fits. A sentence that denies
    a point, or says it about the wrong one of two compared things, does not make it. Neither does
    one that is nearer to a common mistake: `doubted` has how near it is."""
    things = compared(question, points)
    said = read_claims(texts, things)
    matches = {}
    for at, point in enumerate(points):
        wanted = read_claims([point], things)[0]

        def fits(start: int, length: int, wanted: list[Claim] = wanted) -> bool:
            return not says_otherwise(wanted, [c for claims in said[start : start + length] for c in claims])

        match = find_point(point, texts, fits=fits)
        if match is not None and match.share >= doubted.get(texts[match.start], 0.0):
            matches[at] = match
    best: dict[int, float] = {}
    for match in matches.values():
        for sentence in range(match.start, match.start + match.length):
            best[sentence] = max(best.get(sentence, 0.0), match.share)
    return [
        PointMatch(at, " ".join(texts[match.start : match.start + match.length]))
        for at, match in matches.items()
        if match.share >= CLEAR_SHARE or match.share >= best[match.start]
    ]


def _review(expected: Sequence[Mapping[str, Any]], given: Sequence[Mapping[str, Any]]) -> list[PointMatch]:
    """A learner's finding is the expected one when it is about the same kind of thing in the
    same place, or says the same."""
    found = []
    for at, wanted in enumerate(expected):
        for finding in given:
            line, place = finding.get("line"), wanted.get("line")
            near = line is not None and place is not None and abs(line - place) <= LINES_APART
            same_words = find_point(str(wanted["comment"]), [finding["comment"]]) is not None
            if (near and finding["kind"] == wanted["kind"]) or same_words:
                found.append(PointMatch(at, finding["comment"]))
                break
    return found


def check_answer(
    item_kind: str, body: Mapping[str, Any], answer: str | None, response: Mapping[str, Any] | None
) -> AnswerCheck | None:
    """What the answer seems to cover, or None when there are no words to look at."""
    if item_kind == REVIEW:
        given = (response or {}).get("findings") or []
        expected = body.get(REVIEW_LIST) or []
        if not given or not expected:
            return None
        return AnswerCheck({REVIEW_LIST: _review(expected, given)}, {REVIEW_LIST: len(expected)})
    if item_kind not in CHECKED or not answer:
        return None
    names, mistakes_name = CHECKED[item_kind]
    texts = sentences(answer)
    lists = {name: body[name] for name in names if body.get(name)}
    if not lists:
        return None
    # Several lines of notes are a fair way to answer. One row of names, or a name on each line, says
    # nothing about any of them.
    bare = len(texts) == 1 or all(len(text.split()) <= NAME_WORDS for text in texts)
    only_names = bare and all(is_word_list(text) for text in (texts if len(texts) == 1 else [", ".join(texts)]))
    if only_names or not reads_as_sentences(texts):
        nothing: dict[str, Sequence[PointMatch]] = {name: [] for name in lists}
        sizes = {name: len(points) for name, points in lists.items()}
        return AnswerCheck(nothing, sizes, (), readable=only_names, only_names=only_names)
    question = next((str(body[name]) for name in QUESTION_NAMES if body.get(name)), "")
    mistakes = []
    doubted: dict[str, float] = {}
    for mistake in (body.get(mistakes_name) or []) if mistakes_name else []:
        match = find_mistake(mistake, texts)
        if match is not None:
            mistakes.append(PossibleMistake(mistake, texts[match.start]))
            doubted[texts[match.start]] = max(match.share, doubted.get(texts[match.start], 0.0))
    return AnswerCheck(
        {name: _points(points, texts, question, doubted) for name, points in lists.items()},
        {name: len(points) for name, points in lists.items()},
        mistakes,
    )


def findings(check: AnswerCheck) -> list[ListFinding]:
    """One finding for each list: how much of it was found, with the words it was found in."""
    made = []
    for name, found in check.points.items():
        size = check.sizes[name]
        evidence = [{"kind": "answer", "point": m.point, "quote": m.quote} for m in found]
        if not found:
            text = "None of these points were found in your words. You may have made them in another way."
            if check.only_names:
                text = (
                    "You named things, and said nothing about them yet. Write one sentence for the most important one."
                )
            elif not check.readable:
                text = "Your words are in an order that could not be read as sentences, so they were not compared."
            made.append(ListFinding(name, UNOBSERVED, NOT_OBSERVED, evidence, text))
            continue
        level = FOUND if len(found) * 2 >= size else PARTLY
        text = f"Words from {len(found)} of {size} points were found. Whether you explained them is for you to judge."
        made.append(ListFinding(name, STRENGTH if level == FOUND else GAP, level, evidence, text))
    return made
