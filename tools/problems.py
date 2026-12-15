"""Problem packs: load a pack's reference module and check an answer against an authored test case.

Shared by the tests and by tools that record real test results (tools/replay.py)."""

from __future__ import annotations

import importlib.util
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

PROBLEMS = Path(__file__).resolve().parents[1] / "content" / "problems"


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
