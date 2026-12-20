"""Reference solutions vs authored tests, brute-force oracles and deliberately wrong solutions."""

from __future__ import annotations

import json
import random
import re
import signal
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tools.audio.scripts import SYMBOL_RE
from tools.problems import (  # noqa: F401 - some are re-exported
    answer,
    build,
    cases_for,
    is_large,
    load_ref,
    normalize,
    passes,
    valid_pair,
    valid_topo,
)

PROBLEMS = Path(__file__).resolve().parents[1] / "content" / "problems"
IDS = sorted(p.name for p in PROBLEMS.iterdir() if p.is_dir())


P0 = {"balanced-delimiters", "pair-sum", "shortest-grid-route", "sorted-first-match", "tree-inorder"}
INVENTORY = Path(__file__).resolve().parents[1] / "content" / "audio" / "expansion" / "inventory.json"


def test_curriculum_problems_exist() -> None:
    inv = json.loads(INVENTORY.read_text())
    planned = set(inv["existing_problems"]) | {p["id"] for p in inv["new_problems"]}
    assert P0 <= set(IDS)
    assert planned == set(IDS) and len(IDS) == 30


SPOKEN_BAD = re.compile(r"[<>{}\[\]]|TODO|TBD")
FU_KEYS = {"id", "stage", "difficulty", "trigger", "text", "expected", "alternatives", "hint_level", "rubric",
           "fallback_text"}


@pytest.mark.parametrize("pid", IDS)
def test_pack_teaching_metadata(pid: str) -> None:
    problem = json.loads((PROBLEMS / pid / "problem.json").read_text())
    rubric_ids = {c["id"] for c in json.loads((PROBLEMS / pid / "rubric.json").read_text())["criteria"]}
    for key in ("learning_objectives", "approaches", "edge_cases", "common_mistakes", "communication_mistakes",
                "follow_ups", "hints", "assumptions", "correctness"):
        assert problem.get(key), f"{pid}: missing {key}"
    assert len(problem["follow_ups"]) == 4 and len(problem["hints"]) >= 2
    for fu in problem["follow_ups"]:
        assert FU_KEYS <= set(fu), fu["id"]
        assert fu["rubric"] in rubric_ids
        assert not SYMBOL_RE.search(fu["text"]) and not SPOKEN_BAD.search(fu["text"]), fu["id"]
    for h in problem["hints"]:
        assert not SYMBOL_RE.search(h["text"]) and not SPOKEN_BAD.search(h["text"]), h["id"]


@pytest.mark.parametrize("pid", IDS)
def test_every_documented_approach_passes(pid: str) -> None:
    problem = json.loads((PROBLEMS / pid / "problem.json").read_text())
    tests = json.loads((PROBLEMS / pid / "tests.json").read_text())
    ref = load_ref(pid)
    for appr in problem["approaches"]:
        fn = getattr(ref, appr["function"])
        for case in cases_for(appr, tests):
            assert passes(pid, fn, case, tests["check"]), (appr["id"], case["id"])


def _approaches(*, slow: bool) -> list[tuple[str, dict[str, Any], dict[str, Any]]]:
    found = []
    for pid in IDS:
        tests = json.loads((PROBLEMS / pid / "tests.json").read_text())
        for appr in json.loads((PROBLEMS / pid / "problem.json").read_text())["approaches"]:
            if bool(appr.get("too_slow")) is slow:
                found.append((pid, appr, tests))
    return found


SLOW = _approaches(slow=True)
# The browser is a few times slower than this and stops a run after five seconds. A slow approach
# must still be busy after this long, and a good one must be done with every case well before.
TOO_LONG_S = 1.5


@pytest.mark.parametrize(("pid", "appr", "tests"), SLOW, ids=[f"{pid}-{a['id']}" for pid, a, _ in SLOW])
def test_slow_approaches_do_not_finish_the_large_cases(
    pid: str, appr: dict[str, Any], tests: dict[str, Any]
) -> None:
    class StillBusyError(BaseException):
        pass

    def stop(*_: object) -> None:
        raise StillBusyError

    fn = getattr(load_ref(pid), appr["function"])
    large = [c for c in tests["cases"] if is_large(c)]
    assert large
    before = signal.signal(signal.SIGALRM, stop)
    signal.setitimer(signal.ITIMER_REAL, TOO_LONG_S)
    try:
        assert not all(passes(pid, fn, case, tests["check"]) for case in large)
    except StillBusyError:
        pass
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, before)


@pytest.mark.parametrize("pid", IDS)
def test_large_cases_are_hidden_and_come_last(pid: str) -> None:
    """A solution that is too slow still gets the results of every small case first."""
    cases = json.loads((PROBLEMS / pid / "tests.json").read_text())["cases"]
    marks = [is_large(c) for c in cases]
    assert marks == sorted(marks)
    assert all(c["kind"] != "example" for c in cases if is_large(c))
    assert all(build(c["input"]) == c["input"] for c in cases if not is_large(c)), "recipes are for large cases"


@pytest.mark.parametrize("pid", IDS)
def test_approaches_agree_on_random_inputs(pid: str) -> None:
    """Brute force acts as the oracle for the optimized solution (seeded, reproducible)."""
    ref = load_ref(pid)
    if not hasattr(ref, "random_input"):
        pytest.skip("no random generator for this pack")
    problem = json.loads((PROBLEMS / pid / "problem.json").read_text())
    check = json.loads((PROBLEMS / pid / "tests.json").read_text())["check"]
    fns = [getattr(ref, a["function"]) for a in problem["approaches"]]
    rng = random.Random(pid)
    for _ in range(300):
        inp = ref.random_input(rng)
        outs = [normalize(answer(f, inp, check), check) for f in fns]
        assert all(o == outs[0] for o in outs), (inp, outs)


@pytest.mark.parametrize("pid", IDS)
def test_pack_is_consistent(pid: str) -> None:
    problem = json.loads((PROBLEMS / pid / "problem.json").read_text())
    tests = json.loads((PROBLEMS / pid / "tests.json").read_text())
    rubric = json.loads((PROBLEMS / pid / "rubric.json").read_text())
    assert problem["id"] == tests["problem_id"] == rubric["problem_id"] == pid
    assert problem["function"] in problem["signature"] and problem["function"] in problem["starter_code"]
    ids = [c["id"] for c in tests["cases"]]
    assert len(ids) == len(set(ids)) and len(ids) >= 6
    assert {c["kind"] for c in tests["cases"]} == {"example", "edge"}
    assert sum(c["weight"] for c in rubric["criteria"]) == 100


@pytest.mark.parametrize("pid", IDS)
def test_reference_passes_authored_cases(pid: str) -> None:
    tests = json.loads((PROBLEMS / pid / "tests.json").read_text())
    fn = getattr(load_ref(pid), json.loads((PROBLEMS / pid / "problem.json").read_text())["function"])
    for case in tests["cases"]:
        assert passes(pid, fn, case, tests["check"]), case["id"]


def test_reference_does_not_mutate_input() -> None:
    nums = [3, 1, 3]
    load_ref("pair-sum").pair_sum(nums, 6)
    assert nums == [3, 1, 3]


# --- randomized oracle comparisons (seeded, reproducible) ---

def test_pair_sum_matches_brute_force() -> None:
    f = load_ref("pair-sum").pair_sum
    rng = random.Random(1)
    for _ in range(2000):
        nums = [rng.randint(-6, 6) for _ in range(rng.randint(0, 8))]
        target = rng.randint(-12, 12)
        assert valid_pair(nums, target, f(nums, target))


def test_sorted_first_match_matches_scan() -> None:
    f = load_ref("sorted-first-match").sorted_first_match
    rng = random.Random(2)
    for _ in range(2000):
        nums = sorted(rng.randint(-5, 5) for _ in range(rng.randint(0, 10)))
        t = rng.randint(-6, 6)
        assert f(nums, t) == (nums.index(t) if t in nums else -1)


def balanced_oracle(s: str) -> bool:
    prev = None
    while prev != s:
        prev, s = s, s.replace("()", "").replace("[]", "").replace("{}", "")
    return s == ""


def test_balanced_matches_reduction_oracle() -> None:
    f = load_ref("balanced-delimiters").balanced_delimiters
    rng = random.Random(3)
    for _ in range(3000):
        s = "".join(rng.choice("()[]{}") for _ in range(rng.randint(0, 8)))
        assert f(s) == balanced_oracle(s), s


def grid_oracle(grid: list[list[int]], start: list[int], end: list[int]) -> int:
    """Bellman-Ford style relaxation: independent of BFS ordering."""
    rows, cols = len(grid), len(grid[0])
    if grid[start[0]][start[1]] or grid[end[0]][end[1]]:
        return -1
    inf = 10**9
    dist = {(r, c): inf for r in range(rows) for c in range(cols) if not grid[r][c]}
    dist[tuple(start)] = 0  # type: ignore[index]
    for _ in range(len(dist)):
        for (r, c), d in list(dist.items()):
            for n in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if n in dist and dist[n] > d + 1:
                    dist[n] = d + 1
    d = dist[tuple(end)]  # type: ignore[index]
    return -1 if d >= inf else d


def test_grid_route_matches_relaxation_oracle() -> None:
    f = load_ref("shortest-grid-route").shortest_grid_route
    rng = random.Random(4)
    for _ in range(400):
        rows, cols = rng.randint(1, 5), rng.randint(1, 5)
        grid = [[1 if rng.random() < 0.3 else 0 for _ in range(cols)] for _ in range(rows)]
        s = [rng.randrange(rows), rng.randrange(cols)]
        e = [rng.randrange(rows), rng.randrange(cols)]
        assert f(grid, s, e) == grid_oracle(grid, s, e)


def random_tree(rng: random.Random, n: int) -> tuple[Any, list[int]]:
    """Random shape; returns tree and its inorder by construction."""
    if n == 0:
        return None, []
    k = rng.randrange(n)
    left, lv = random_tree(rng, k)
    right, rv = random_tree(rng, n - k - 1)
    v = rng.randint(-50, 50)
    return {"value": v, "left": left, "right": right}, lv + [v] + rv


def test_tree_inorder_recursive_and_iterative_agree() -> None:
    ref = load_ref("tree-inorder")
    rng = random.Random(5)
    for _ in range(500):
        t, expected = random_tree(rng, rng.randint(0, 12))
        assert ref.tree_inorder(t) == expected == ref.tree_inorder_iterative(t)


def test_tree_inorder_iterative_handles_deep_chain() -> None:
    ref = load_ref("tree-inorder")
    t = None
    for v in range(1, 5001):
        t = {"value": v, "left": t, "right": None}
    assert ref.tree_inorder_iterative(t) == list(range(1, 5001))


# --- deliberately wrong solutions must fail at least one authored case ---

def wrong_pair_insert_first(nums: list[int], target: int) -> list[int]:
    seen: dict[int, int] = {}
    for i, v in enumerate(nums):
        seen[v] = i
        if target - v in seen:
            return sorted([seen[target - v], i])
    return []


def wrong_sorted_any_match(nums: list[int], target: int) -> int:
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if nums[mid] == target:
            return mid
        if nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1


def wrong_balanced_counts(s: str) -> bool:
    return all(s.count(o) == s.count(c) for o, c in ("()", "[]", "{}"))


def wrong_grid_ignores_walls(grid: list[list[int]], start: list[int], end: list[int]) -> int:
    return abs(start[0] - end[0]) + abs(start[1] - end[1])


def wrong_tree_preorder(root: Any) -> list[int]:
    return [] if root is None else [root["value"]] + wrong_tree_preorder(root["left"]) + wrong_tree_preorder(root["right"])


UP, DOWN, LEFT, RIGHT = (-1, 0), (1, 0), (0, -1), (0, 1)
STEPS = {"up": UP, "down": DOWN, "left": LEFT, "right": RIGHT}


def islands_with(steps: list[tuple[int, int]]) -> Callable[..., int]:
    def island_count(grid: list[list[int]]) -> int:
        land = {(r, c) for r, row in enumerate(grid) for c, cell in enumerate(row) if cell}
        count = 0
        for cell in sorted(land):
            if cell not in land:
                continue
            count += 1
            land.discard(cell)
            stack = [cell]
            while stack:
                r, c = stack.pop()
                for dr, dc in steps:
                    if (r + dr, c + dc) in land:
                        land.discard((r + dr, c + dc))
                        stack.append((r + dr, c + dc))
        return count
    return island_count


def route_with(steps: list[tuple[int, int]]) -> Callable[..., int]:
    def route(grid: list[list[int]], start: list[int], end: list[int]) -> int:
        free = {(r, c) for r, row in enumerate(grid) for c, cell in enumerate(row) if not cell}
        if tuple(start) not in free or tuple(end) not in free:
            return -1
        far = {(start[0], start[1]): 0}
        queue = list(far)
        for r, c in queue:
            for dr, dc in steps:
                step = (r + dr, c + dc)
                if step in free and step not in far:
                    far[step] = far[(r, c)] + 1
                    queue.append(step)
        return far.get((end[0], end[1]), -1)
    return route


def search_tree_allowing(equal_left: bool, equal_right: bool) -> Callable[[Any], bool]:
    def check(node: Any, low: float, high: float) -> bool:
        if node is None:
            return True
        v = node["value"]
        if v < low or v > high or (v == low and not equal_right) or (v == high and not equal_left):
            return False
        return check(node["left"], low, v) and check(node["right"], v, high)
    return lambda root: check(root, float("-inf"), float("inf"))


def wrong_tree_children_only(root: Any) -> bool:
    if root is None:
        return True
    left, right = root["left"], root["right"]
    return ((left is None or left["value"] < root["value"]) and (right is None or right["value"] > root["value"])
            and wrong_tree_children_only(left) and wrong_tree_children_only(right))


def wrong_merge_keeps_last_end(intervals: list[list[int]]) -> list[list[int]]:
    out: list[list[int]] = []
    for start, end in sorted(intervals):
        if out and start <= out[-1][1]:
            out[-1][1] = end
        else:
            out.append([start, end])
    return out


def wrong_merge_joins_neighbours(intervals: list[list[int]]) -> list[list[int]]:
    out: list[list[int]] = []
    for start, end in sorted(intervals):
        if out and start <= out[-1][1] + 1:
            out[-1][1] = max(out[-1][1], end)
        else:
            out.append([start, end])
    return out


def wrong_coins_greedy(coins: list[int], amount: int) -> int:
    used = 0
    for coin in sorted(coins, reverse=True):
        used += amount // coin
        amount %= coin
    return -1 if amount else used


def wrong_top_k_first_seen(nums: list[int], k: int) -> list[int]:
    return list(dict.fromkeys(nums))[:k]


def test_the_helpers_are_right_when_nothing_is_left_out() -> None:
    """Otherwise the wrong solutions below could fail for the wrong reason."""
    right = {"island-count": islands_with([*STEPS.values()]), "shortest-grid-route": route_with([*STEPS.values()]),
             "valid-search-tree": search_tree_allowing(False, False)}
    for pid, fn in right.items():
        tests = json.loads((PROBLEMS / pid / "tests.json").read_text())
        assert all(passes(pid, fn, c, tests["check"]) for c in tests["cases"]), pid


def without(name: str) -> list[tuple[int, int]]:
    return [step for other, step in STEPS.items() if other != name]


@pytest.mark.parametrize("pid,fn", [
    ("pair-sum", wrong_pair_insert_first),
    ("sorted-first-match", wrong_sorted_any_match),
    ("balanced-delimiters", wrong_balanced_counts),
    ("shortest-grid-route", wrong_grid_ignores_walls),
    ("tree-inorder", wrong_tree_preorder),
    *(("island-count", islands_with(without(name))) for name in STEPS),
    ("island-count", islands_with([RIGHT, DOWN])),
    *(("shortest-grid-route", route_with(without(name))) for name in STEPS),
    ("shortest-grid-route", route_with([RIGHT, DOWN])),
    ("valid-search-tree", search_tree_allowing(True, False)),
    ("valid-search-tree", search_tree_allowing(False, True)),
    ("valid-search-tree", wrong_tree_children_only),
    ("merge-intervals", wrong_merge_keeps_last_end),
    ("merge-intervals", wrong_merge_joins_neighbours),
    ("fewest-coins", wrong_coins_greedy),
    ("top-k-frequent", wrong_top_k_first_seen),
])
def test_wrong_solution_fails_some_case(pid: str, fn: Callable[..., Any]) -> None:
    tests = json.loads((PROBLEMS / pid / "tests.json").read_text())
    assert not all(passes(pid, fn, c, tests["check"]) for c in tests["cases"])


def test_numbers_survive_the_browser() -> None:
    """The browser reads a test as JSON, where a whole number above two to the 53 loses its last digits."""

    def numbers(value: Any) -> list[int]:
        if isinstance(value, dict):
            return [n for item in value.values() for n in numbers(item)]
        if isinstance(value, list):
            return [n for item in value for n in numbers(item)]
        return [value] if isinstance(value, int) else []

    for pid in IDS:
        for case in json.loads((PROBLEMS / pid / "tests.json").read_text())["cases"]:
            assert all(abs(n) <= 2**53 for n in numbers(case)), (pid, case["id"])
