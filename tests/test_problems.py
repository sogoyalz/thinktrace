"""Reference solutions vs authored tests, brute-force oracles and deliberately wrong solutions."""

from __future__ import annotations

import importlib.util
import json
import random
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tools.audio.scripts import SYMBOL_RE

PROBLEMS = Path(__file__).resolve().parents[1] / "content" / "problems"
IDS = sorted(p.name for p in PROBLEMS.iterdir() if p.is_dir())


def load_ref(pid: str) -> Any:
    spec = importlib.util.spec_from_file_location(f"ref_{pid.replace('-', '_')}", PROBLEMS / pid / "reference.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def valid_pair(nums: list[int], target: int, got: list[int]) -> bool:
    if got == []:
        return not any(nums[i] + nums[j] == target for i in range(len(nums)) for j in range(i + 1, len(nums)))
    return len(got) == 2 and 0 <= got[0] < got[1] < len(nums) and nums[got[0]] + nums[got[1]] == target


def normalize(got: Any, check: str) -> Any:
    """Compare answers whose order the problem leaves open."""
    if check == "unordered":
        return sorted(got)
    if check == "sorted-groups":
        return sorted(sorted(g) for g in got)
    if check in ("valid-topo", "valid-pair"):  # any valid answer is accepted; compare only feasibility
        return bool(got)
    return got


def valid_topo(n: int, prereqs: list[list[int]], got: list[int], expected: list[int]) -> bool:
    if not expected:
        return got == []
    pos = {c: i for i, c in enumerate(got)}
    return sorted(got) == list(range(n)) and all(pos[b] < pos[a] for a, b in prereqs)


def passes(pid: str, fn: Callable[..., Any], case: dict[str, Any], check: str) -> bool:
    got = fn(**json.loads(json.dumps(case["input"])))  # fresh copy per call
    if check == "valid-pair":
        return valid_pair(case["input"]["nums"], case["input"]["target"], got)
    if check == "valid-topo":
        return valid_topo(case["input"]["n"], case["input"]["prereqs"], got, case["expected"])
    return bool(normalize(got, check) == normalize(case["expected"], check))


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
        for case in tests["cases"]:
            assert passes(pid, fn, case, tests["check"]), (appr["id"], case["id"])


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
        outs = [normalize(f(**json.loads(json.dumps(inp))), check) for f in fns]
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


@pytest.mark.parametrize("pid,fn", [
    ("pair-sum", wrong_pair_insert_first),
    ("sorted-first-match", wrong_sorted_any_match),
    ("balanced-delimiters", wrong_balanced_counts),
    ("shortest-grid-route", wrong_grid_ignores_walls),
    ("tree-inorder", wrong_tree_preorder),
])
def test_wrong_solution_fails_some_case(pid: str, fn: Callable[..., Any]) -> None:
    tests = json.loads((PROBLEMS / pid / "tests.json").read_text())
    assert not all(passes(pid, fn, c, tests["check"]) for c in tests["cases"])
