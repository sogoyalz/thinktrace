"""`thinktrace-api export-judge-fixture`: the tests and reference solutions for the browser
runner's own tests, kept out of the repository and the website."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from thinktrace_api.cli import cli
from thinktrace_api.config import REPO_ROOT
from thinktrace_api.content_import import load_content
from thinktrace_api.judge_fixture import FixtureLocationError, check_location, judge_fixture

runner = CliRunner()
CHECK_MODES = {"exact", "valid-pair", "sorted-groups", "unordered", "valid-topo", "linked-list", "linked-cycle"}


@pytest.fixture(scope="module")
def fixture() -> dict[str, object]:
    return judge_fixture(load_content(REPO_ROOT), REPO_ROOT)


def test_every_problem_comes_with_its_tests_and_reference(fixture: dict[str, object]) -> None:
    bundle = load_content(REPO_ROOT)
    problems = fixture["problems"]
    assert isinstance(problems, list)
    assert len(problems) == len(bundle.tables["problems"]) == 30
    assert sum(len(p["tests"]) for p in problems) == len(bundle.tables["problem_tests"])
    assert {p["check_mode"] for p in problems} == CHECK_MODES
    for problem in problems:
        assert f"def {problem['function_name']}(" in problem["reference"], problem["id"]
        assert problem["tests"], problem["id"]
        assert any(test["visible"] for test in problem["tests"]), problem["id"]


def test_tests_keep_the_importers_order_and_values(fixture: dict[str, object]) -> None:
    problems = fixture["problems"]
    assert isinstance(problems, list)
    two = next(p for p in problems if p["id"] == "anagram-groups")
    source = json.loads((REPO_ROOT / "content" / "problems" / "anagram-groups" / "tests.json").read_text())
    assert [t["case_id"] for t in two["tests"]] == [c["id"] for c in source["cases"]]
    assert two["tests"][0] == {
        "case_id": "example",
        "kind": "example",
        "input": source["cases"][0]["input"],
        "expected": source["cases"][0]["expected"],
        "visible": True,
    }


@pytest.mark.parametrize(
    "place", ["apps/web/public/fixture.json", "apps/web/src/fixture.json", "fixture.json", ".localx/f.json"]
)
def test_refuses_places_inside_the_repository(place: str) -> None:
    with pytest.raises(FixtureLocationError, match="inside the repository"):
        check_location(REPO_ROOT / place, REPO_ROOT)


def test_allows_the_local_folder_and_places_outside(tmp_path: Path) -> None:
    assert (
        check_location(REPO_ROOT / ".local" / "judge.json", REPO_ROOT) == REPO_ROOT.resolve() / ".local" / "judge.json"
    )
    assert check_location(tmp_path / "judge.json", REPO_ROOT) == (tmp_path / "judge.json").resolve()


def test_the_command_writes_the_fixture(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    out = tmp_path / "nested" / "judge.json"
    result = runner.invoke(cli, ["export-judge-fixture", "--out", str(out)])
    assert result.exit_code == 0, result.output
    assert "Wrote 30 problems" in result.output
    assert len(json.loads(out.read_text())["problems"]) == 30


def test_the_command_refuses_a_place_in_the_repository() -> None:
    target = REPO_ROOT / "apps" / "web" / "public" / "judge.json"
    result = runner.invoke(cli, ["export-judge-fixture", "--out", str(target)])
    assert result.exit_code == 1
    assert "inside the repository" in result.output
    assert not target.exists()
