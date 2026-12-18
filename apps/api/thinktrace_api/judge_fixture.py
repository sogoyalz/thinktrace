"""A test fixture for the browser runner: every problem's tests, exactly as the importer would
store them, with the problem's reference solution.

The browser test (apps/web/e2e/runner.spec.ts) runs each reference solution in the real runner
against these tests. Reference solutions are never imported and never served to learners, so
this file is for tests only. It is written outside the repository or under `.local/` (git
ignores it), never where the website could ship it.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from thinktrace_api.content_import import ContentBundle

SAFE_FOLDER = ".local"


class FixtureLocationError(ValueError):
    """The output path is inside the repository but not under `.local/`."""


def check_location(out: Path, repo_root: Path) -> Path:
    """The resolved output path, if it is safe to write reference solutions there."""
    target = out.expanduser().resolve()
    root = repo_root.resolve()
    if target.is_relative_to(root) and not target.is_relative_to(root / SAFE_FOLDER):
        raise FixtureLocationError(
            f"{out} is inside the repository. Write the fixture under {SAFE_FOLDER}/ or outside the "
            "repository: it holds reference solutions, which must never be committed or shipped."
        )
    return target


def judge_fixture(bundle: ContentBundle, repo_root: Path) -> dict[str, Any]:
    """Each problem's function, check mode, tests (in order) and reference solution."""
    tests: dict[str, list[dict[str, Any]]] = {}
    for test in sorted(bundle.tables["problem_tests"], key=lambda t: (t["problem_id"], t["position"])):
        tests.setdefault(test["problem_id"], []).append(
            {
                "case_id": test["case_id"],
                "kind": test["kind"],
                "input": test["input"],
                "expected": test["expected"],
                "visible": test["visible"],
            }
        )
    problems = [
        {
            "id": problem["id"],
            "function_name": problem["function_name"],
            "check_mode": problem["check_mode"],
            "reference": (repo_root / "content" / "problems" / problem["id"] / "reference.py").read_text(),
            "tests": tests.get(problem["id"], []),
        }
        for problem in sorted(bundle.tables["problems"], key=lambda p: p["id"])
    ]
    return {
        "about": "Test fixture for the browser runner. Holds reference solutions: never commit or publish it.",
        "content_hash": bundle.content_hash,
        "problems": problems,
    }
