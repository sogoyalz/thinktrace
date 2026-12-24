"""For each problem, one of its own tests on which a well-known wrong idea fails.

The rules cannot tell whether a reason is right. The learner can, with an input that separates a
right reason from a wrong one. The inputs and what they should give come from the problem's tests,
and tests/test_telling_cases.py runs each wrong idea to see that it does fail there.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Telling:
    case_id: str
    # Follows "It shows what goes wrong with".
    idea: str


_HANGS_ON_NOT = re.compile(r"\b(?:no|not|only|without)\b")

TELLING_CASES: dict[str, Telling] = {
    "all-subsets": Telling("one", "leaving out the empty subset"),
    "anagram-check": Telling("same-letters-different-counts", "comparing only which letters appear"),
    "anagram-groups": Telling("counts-matter", "using the set of letters as the key"),
    "balanced-delimiters": Telling("closer-first", "only counting brackets of each kind"),
    "course-order": Telling("chain", "reading a pair the wrong way round"),
    "cycle-check": Telling("repeats-no-cycle", "taking a repeated value for a repeated node"),
    "duplicate-check": Telling("repeat-at-end", "comparing only values that stand next to each other"),
    "fewest-coins": Telling("greedy-fails", "always taking the largest coin that fits"),
    "island-count": Telling("diagonal", "joining cells that touch only at a corner"),
    "level-order": Telling("missing-left", "going through the queue while it still grows"),
    "longest-unique-window": Telling("stale-position", "moving the left edge back to an old position"),
    "lru-cache": Telling("get-changes-order", "counting only a put as a use"),
    "merge-intervals": Telling("contained", "taking the end of whichever interval starts later"),
    "merge-sorted-lists": Telling("uneven", "stopping when one of the lists runs out"),
    "min-stack": Telling("repeated-min", "keeping a minimum only when it is strictly smaller"),
    "non-adjacent-sum": Telling("skip-two", "choosing between the even and the odd positions"),
    "pair-sum": Telling("single-no-reuse", "storing a value before looking for its partner"),
    "product-of-others": Telling("one-zero", "dividing the product of everything"),
    "recent-requests": Telling("exact-boundary", "dropping a request that is exactly as old as the window"),
    "reverse-list": Telling("two", "turning a pointer round before keeping the next node"),
    "rotated-search": Telling("rotation-by-one", "searching as if the list had not been rotated"),
    "shortest-grid-route": Telling("blocked-start", "not checking whether the start itself is open"),
    "sorted-first-match": Telling("all-same", "returning the first match that the search lands on"),
    "sorted-pair-sum": Telling("same-value-once", "letting both pointers meet on one element"),
    "sorted-search": Telling("last", "stopping while one element has not been looked at"),
    "stair-ways": Telling("zero", "saying that there is no way to climb zero steps"),
    "top-k-frequent": Telling("rare-first", "picking the largest values and not the most frequent"),
    "tree-depth": Telling("uneven", "counting the edges and not the nodes"),
    "tree-inorder": Telling("full-seven", "writing a node down before its left side"),
    "valid-search-tree": Telling("deep-violation", "comparing each node only with its own children"),
}


def known_mistakes(problem_id: str, listed: list[str]) -> list[str]:
    """What people often get wrong here: the problem's own list, and the idea that its case shows.
    An idea that hangs on "no" or "not" is left out. The rules compare words, and the right answer
    ("there is one way to climb zero steps") has the same ones."""
    telling = TELLING_CASES.get(problem_id)
    return [*listed, telling.idea] if telling and not _HANGS_ON_NOT.search(telling.idea) else listed
