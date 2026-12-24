"""Each wrong idea really fails on the input it is shown with."""

import json
from collections import Counter, OrderedDict, deque
from collections.abc import Callable
from itertools import combinations
from typing import Any

import pytest

from thinktrace_api.config import REPO_ROOT
from thinktrace_api.feedback.telling_cases import TELLING_CASES

PROBLEMS = REPO_ROOT / "content" / "problems"


def _groups(words: list[str]) -> list[list[str]]:
    groups: dict[frozenset[str], list[str]] = {}
    for word in words:
        groups.setdefault(frozenset(word), []).append(word)
    return list(groups.values())


def _order(n: int, prereqs: list[list[int]]) -> list[int]:
    waits = Counter(b for _, b in prereqs)
    ready = [c for c in range(n) if not waits[c]]
    for course in ready:
        for b, a in prereqs:  # the wrong way round
            if b == course:
                waits[a] -= 1
                if not waits[a]:
                    ready.append(a)
    return ready


def _coins(coins: list[int], amount: int) -> int:
    used = 0
    for coin in sorted(coins, reverse=True):
        used, amount = used + amount // coin, amount % coin
    return -1 if amount else used


def _islands(grid: list[list[int]]) -> int:
    land = {(r, c) for r, row in enumerate(grid) for c, cell in enumerate(row) if cell}
    count = 0
    while land:
        count, todo = count + 1, [land.pop()]
        for r, c in todo:
            near = {(r + a, c + b) for a in (-1, 0, 1) for b in (-1, 0, 1)} & land
            land -= near
            todo.extend(near)
    return count


def _levels(root: dict[str, Any]) -> list[list[int]]:
    queue, levels = deque([root]), []
    while queue:
        level = []
        while queue:
            node = queue.popleft()
            level.append(node["value"])
            queue.extend(child for child in (node["left"], node["right"]) if child)
        levels.append(level)
    return levels


def _window(s: str) -> int:
    last: dict[str, int] = {}
    left = best = 0
    for at, char in enumerate(s):
        if char in last:
            left = last[char] + 1
        last[char] = at
        best = max(best, at - left + 1)
    return best


def _lru(ops: list[list[Any]]) -> list[int | None]:
    kept: OrderedDict[int, int] = OrderedDict()
    out: list[int | None] = [None]
    for op in ops[1:]:
        if op[0] == "get":
            out.append(kept.get(op[1], -1))
            continue
        kept.pop(op[1], None)
        if len(kept) == ops[0][1]:
            kept.popitem(last=False)
        kept[op[1]] = op[2]
        out.append(None)
    return out


def _merge(intervals: list[list[int]]) -> list[list[int]]:
    merged: list[list[int]] = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = end
        else:
            merged.append([start, end])
    return merged


def _merge_lists(a: list[int], b: list[int]) -> list[int]:
    a, b, out = a[:], b[:], []
    while a and b:
        out.append(a.pop(0) if a[0] <= b[0] else b.pop(0))
    return out


def _min_stack(ops: list[list[Any]]) -> list[int | None]:
    stack: list[int] = []
    least: list[int] = []
    out: list[int | None] = []
    for op in ops:
        out.append(None)
        if op[0] == "push":
            stack.append(op[1])
            if not least or op[1] < least[-1]:
                least.append(op[1])
        elif op[0] == "pop":
            if stack.pop() == least[-1]:
                least.pop()
        else:
            out[-1] = stack[-1] if op[0] == "top" else least[-1] if least else None
    return out


def _pair(nums: list[int], target: int) -> list[int]:
    seen: dict[int, int] = {}
    for at, value in enumerate(nums):
        seen[value] = at
        if target - value in seen:
            return [seen[target - value], at]
    return []


def _products(nums: list[int]) -> list[int]:
    product = 1
    for value in nums:
        product *= value
    return [product // value if value else 0 for value in nums]


def _reverse(head: list[int]) -> list[int]:
    # The first node points at nothing now, so the walk ends there and the rest is lost.
    return head[:1]


def _search(nums: list[int], target: int) -> int:
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if nums[mid] == target:
            return mid
        lo, hi = (mid + 1, hi) if nums[mid] < target else (lo, mid - 1)
    return -1


def _search_stops_early(nums: list[int], target: int) -> int:
    lo, hi = 0, len(nums) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] == target:
            return mid
        lo, hi = (mid + 1, hi) if nums[mid] < target else (lo, mid - 1)
    return -1


def _route(grid: list[list[int]], start: list[int], end: list[int]) -> int:
    queue, seen = deque([(*start, 0)]), {tuple(start)}
    while queue:
        r, c, steps = queue.popleft()
        if [r, c] == end:
            return steps
        for a, b in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= a < len(grid) and 0 <= b < len(grid[0]) and not grid[a][b] and (a, b) not in seen:
                seen.add((a, b))
                queue.append((a, b, steps + 1))
    return -1


def _ends(nums: list[int], target: int) -> list[int]:
    left, right = 0, len(nums) - 1
    while left <= right:
        total = nums[left] + nums[right]
        if total == target:
            return [left, right]
        left, right = (left + 1, right) if total < target else (left, right - 1)
    return []


def _stairs(n: int) -> int:
    return n if n < 3 else _stairs(n - 1) + _stairs(n - 2)


def _edges(root: dict[str, Any] | None) -> int:
    return -1 if root is None else 1 + max(_edges(root["left"]), _edges(root["right"]))


def _preorder(root: dict[str, Any] | None) -> list[int]:
    return [] if root is None else [root["value"], *_preorder(root["left"]), *_preorder(root["right"])]


def _children_only(root: dict[str, Any] | None) -> bool:
    if root is None:
        return True
    left, right, value = root["left"], root["right"], root["value"]
    fits = (left is None or left["value"] < value) and (right is None or right["value"] > value)
    return fits and _children_only(left) and _children_only(right)


WRONG: dict[str, Callable[..., Any]] = {
    "all-subsets": lambda nums: [list(c) for size in range(1, len(nums) + 1) for c in combinations(nums, size)],
    "anagram-check": lambda a, b: set(a) == set(b),
    "anagram-groups": _groups,
    "balanced-delimiters": lambda s: all(s.count(a) == s.count(b) for a, b in ("()", "[]", "{}")),
    "course-order": _order,
    "cycle-check": lambda values, pos: len(set(values)) < len(values),
    "duplicate-check": lambda nums: any(a == b for a, b in zip(nums, nums[1:], strict=False)),
    "fewest-coins": _coins,
    "island-count": _islands,
    "level-order": _levels,
    "longest-unique-window": _window,
    "lru-cache": _lru,
    "merge-intervals": _merge,
    "merge-sorted-lists": _merge_lists,
    "min-stack": _min_stack,
    "non-adjacent-sum": lambda values: max(sum(values[::2]), sum(values[1::2])),
    "pair-sum": _pair,
    "product-of-others": _products,
    "recent-requests": lambda times, window: [
        sum(t - window < s <= t for s in times[: at + 1]) for at, t in enumerate(times)
    ],
    "reverse-list": _reverse,
    "rotated-search": _search,
    "shortest-grid-route": _route,
    "sorted-first-match": _search,
    "sorted-pair-sum": _ends,
    "sorted-search": _search_stops_early,
    "stair-ways": _stairs,
    "top-k-frequent": lambda nums, k: sorted(set(nums), reverse=True)[:k],
    "tree-depth": _edges,
    "tree-inorder": _preorder,
    "valid-search-tree": _children_only,
}


def test_every_problem_has_one() -> None:
    assert set(TELLING_CASES) == set(WRONG) == {path.parent.name for path in PROBLEMS.glob("*/tests.json")}


@pytest.mark.parametrize("problem_id", sorted(TELLING_CASES))
def test_the_wrong_idea_fails_there(problem_id: str) -> None:
    cases = json.loads((PROBLEMS / problem_id / "tests.json").read_text(encoding="utf-8"))["cases"]
    case = next(c for c in cases if c["id"] == TELLING_CASES[problem_id].case_id)
    # Its input is written out, so that it can be shown.
    assert not case.get("large")
    given = WRONG[problem_id](**case["input"])
    expected = case["expected"]
    if problem_id in ("all-subsets", "anagram-groups", "top-k-frequent"):  # any order is right
        given, expected = sorted(given), sorted(expected)
    assert given != expected, "the wrong idea gives the right answer here"
