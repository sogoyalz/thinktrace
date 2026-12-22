"""Content loaders on the real files, and broken copies that must fail with clear messages.

No database: these run everywhere, including CI.
"""

from __future__ import annotations

import ast
import json
import re
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from thinktrace_api.config import REPO_ROOT
from thinktrace_api.content_import import ContentBundle, ContentError, load_content
from thinktrace_api.content_import.loaders import MODULES, TRANSCRIPT_CHECKS, storage_key

# docs/WEBSITE_BUILD_PLAN.md, section 3.
EXPECTED_MODULE_ITEMS = {
    "course": 16,
    "algohear": 30,
    "interviews": 90,
    "resume": 40,
    "behavioral": 32,
    "system-design": 20,
    "exercises": 120,
    "gym": 30,
    "interruptions": 15,
    "pressure": 57,
    "debugging": 30,
    "code-review": 8,
    "consistency": 60,
    "studio": 30,
    "coaching": 25,
}
KNOWLEDGE_MODULES = ("os", "concurrency", "databases", "networking", "oop", "testing")
EXPECTED_TABLES = {
    "problems": 30,
    "problem_tests": 283,
    "rubrics": 30,
    "modules": 21,
    "audio_groups": 272,
    "audio_clips": 2282,
    "content_items": 890,
    "replay_demos": 35,
    "simulator_policies": 1,
}


@pytest.fixture(scope="module")
def bundle() -> ContentBundle:
    return load_content(REPO_ROOT)


# --- the real content ----------------------------------------------------------------------


def test_real_content_has_the_planned_counts(bundle: ContentBundle) -> None:
    counts = bundle.counts()
    assert counts["tables"] == EXPECTED_TABLES
    modules = counts["modules"]
    assert sum(modules[m] for m in KNOWLEDGE_MODULES) == 287
    assert {m: n for m, n in modules.items() if m not in KNOWLEDGE_MODULES} == EXPECTED_MODULE_ITEMS
    assert counts["tests"] == {"visible": 49, "hidden": 234}


def test_every_module_is_listed_in_order(bundle: ContentBundle) -> None:
    rows = bundle.tables["modules"]
    assert [r["id"] for r in rows] == [m.id for m in MODULES]
    assert [r["position"] for r in rows] == list(range(len(MODULES)))
    assert all(r["about"] for r in rows)


def test_items_are_numbered_from_zero_in_each_module(bundle: ContentBundle) -> None:
    by_module: dict[str, list[int]] = {}
    for item in bundle.tables["content_items"]:
        by_module.setdefault(item["module_id"], []).append(item["position"])
    assert all(positions == list(range(len(positions))) for positions in by_module.values())


def test_a_slug_may_repeat_across_modules(bundle: ContentBundle) -> None:
    modules = {i["module_id"] for i in bundle.tables["content_items"] if i["id"] == "greedy-coins"}
    assert modules == {"pressure", "debugging"}


def test_only_example_cases_are_visible(bundle: ContentBundle) -> None:
    for case in bundle.tables["problem_tests"]:
        assert case["visible"] is (case["kind"] == "example")


def test_problems_take_the_check_mode_from_tests_json(bundle: ContentBundle) -> None:
    modes = {p["id"]: p["check_mode"] for p in bundle.tables["problems"]}
    assert modes["pair-sum"] == "valid-pair"
    tests = json.loads((REPO_ROOT / "content/problems/anagram-groups/tests.json").read_text())
    assert modes["anagram-groups"] == tests["check"]


def test_items_keep_their_source_object(bundle: ContentBundle) -> None:
    source = json.loads((REPO_ROOT / "content/knowledge/os.json").read_text())["questions"][0]
    item = next(i for i in bundle.tables["content_items"] if i["module_id"] == "os" and i["id"] == source["id"])
    assert item["body"] == source
    assert item["title"] == source["question"]
    assert item["level"] == source["level"]


def test_script_turns_name_the_clip_they_play(bundle: ContentBundle) -> None:
    clips = {c["asset_id"] for c in bundle.tables["audio_clips"]}
    for item in bundle.tables["content_items"]:
        if item["module_id"] in ("course", "algohear", "interviews"):
            for turn in item["body"]["turns"]:
                assert turn["clip_id"] == turn.get("reuse", turn["id"])
                assert turn["clip_id"] in clips or item["body"].get("allow_partial")


def test_debugging_items_carry_their_code_and_clips(bundle: ContentBundle) -> None:
    item = next(i for i in bundle.tables["content_items"] if i["module_id"] == "debugging" and i["id"] == "self-pair")
    body = item["body"]
    assert body["buggy_code"] == (REPO_ROOT / "content/debugging/self-pair/buggy.py").read_text()
    assert body["fixed_code"] == (REPO_ROOT / "content/debugging/self-pair/fixed.py").read_text()
    assert set(body["audio_clips"]) == {"question", "hint", "explanation"}
    assert item["audio_group_id"] == body["set"]


def test_every_item_points_at_an_audio_group(bundle: ContentBundle) -> None:
    groups = {g["group_id"] for g in bundle.tables["audio_groups"]}
    assert all(i["audio_group_id"] in groups for i in bundle.tables["content_items"])


def test_clips_have_storage_keys_built_from_id_and_digest(bundle: ContentBundle) -> None:
    for clip in bundle.tables["audio_clips"]:
        assert clip["storage_key"] == storage_key(clip["asset_id"], clip["sha256"])
        assert re.fullmatch(r"audio/[a-z0-9._-]+\.[0-9a-f]{64}\.mp3", clip["storage_key"])


def test_transcript_status_comes_from_the_check_of_the_same_file(bundle: ContentBundle) -> None:
    checks = json.loads((REPO_ROOT / TRANSCRIPT_CHECKS).read_text())["clips"]
    manifest = {a["asset_id"]: a for a in json.loads((REPO_ROOT / "content/audio/manifest.json").read_text())["assets"]}
    for clip in bundle.tables["audio_clips"]:
        check = checks.get(clip["asset_id"])
        same_file = check is not None and check["path"] == manifest[clip["asset_id"]]["path"]
        assert clip["stt_status"] == (check["status"] if same_file else None)


def test_every_item_is_searchable(bundle: ContentBundle) -> None:
    keys = {(i["module_id"], i["id"]) for i in bundle.tables["content_items"]}
    assert set(bundle.search) == keys
    assert all(title for title, _ in bundle.search.values())


def test_the_hash_is_stable(bundle: ContentBundle) -> None:
    assert load_content(REPO_ROOT).content_hash == bundle.content_hash


# --- reference solutions stay out ------------------------------------------------------------


def test_reference_solutions_are_never_read(bundle: ContentBundle) -> None:
    assert not [p for p in bundle.files_read if p.endswith("reference.py")]
    assert not [p for p in bundle.files_read if p.endswith(".mp3")]


def _reference_bodies() -> list[str]:
    """The body (without the def line) of every function in every reference.py."""
    bodies: list[str] = []
    for path in sorted((REPO_ROOT / "content/problems").glob("*/reference.py")):
        source = path.read_text()
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.FunctionDef) and len(node.body) > 1:
                body = ast.get_source_segment(source, node)
                assert body is not None
                bodies.append(body.split("\n", 1)[1])
    return bodies


def test_no_problem_field_contains_reference_code(bundle: ContentBundle) -> None:
    bodies = _reference_bodies()
    assert bodies
    for table in ("problems", "problem_tests", "rubrics"):
        text = json.dumps(bundle.tables[table])
        leaked = [b for b in bodies if json.dumps(b)[1:-1] in text]
        assert leaked == [], f"{table} contains reference.py code"


# --- broken copies -------------------------------------------------------------------------


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A copy of content/ and the transcript checks, safe to break."""
    shutil.copytree(REPO_ROOT / "content", tmp_path / "content")
    (tmp_path / TRANSCRIPT_CHECKS).parent.mkdir(parents=True)
    shutil.copy(REPO_ROOT / TRANSCRIPT_CHECKS, tmp_path / TRANSCRIPT_CHECKS)
    return tmp_path


def _edit(repo: Path, relative: str, change: Callable[[Any], None]) -> None:
    path = repo / relative
    data = json.loads(path.read_text())
    change(data)
    path.write_text(json.dumps(data, indent=2))


def _problems(repo: Path) -> list[str]:
    with pytest.raises(ContentError) as caught:
        load_content(repo)
    return caught.value.problems


def test_the_copy_loads(repo: Path, bundle: ContentBundle) -> None:
    assert load_content(repo).content_hash == bundle.content_hash


def test_invalid_json_names_the_file_and_line(repo: Path) -> None:
    (repo / "content/resume/prompts.json").write_text('{"about": "x",\n  "prompts": [}\n')
    assert _problems(repo) == ["content/resume/prompts.json: invalid JSON at line 2, column 15: Expecting value"]


def test_a_missing_field_names_the_item(repo: Path) -> None:
    _edit(repo, "content/knowledge/os.json", lambda d: d["questions"][2].pop("key_points"))
    [problem] = _problems(repo)
    assert problem.startswith("content/knowledge/os.json: questions[2 ")
    assert problem.endswith("].key_points: Field required")


def test_a_wrong_value_is_reported(repo: Path) -> None:
    _edit(repo, "content/knowledge/os.json", lambda d: d["questions"][0].update(level="expert"))
    [problem] = _problems(repo)
    assert "questions[0 " in problem
    assert "level" in problem


def test_an_unknown_problem_is_reported(repo: Path) -> None:
    _edit(repo, "content/pressure/scenarios.json", lambda d: d["scenarios"][0].update(problem_id="no-such-problem"))
    [problem] = _problems(repo)
    assert problem.endswith("unknown problem_id 'no-such-problem'")


def test_an_unknown_audio_clip_is_reported(repo: Path) -> None:
    _edit(repo, "content/resume/prompts.json", lambda d: d["prompts"][0].update(audio="no-such-clip"))
    assert any(p.endswith("unknown audio clip 'no-such-clip'") for p in _problems(repo))


def test_a_duplicate_item_is_reported(repo: Path) -> None:
    def duplicate(data: Any) -> None:
        data["drills"][1]["id"] = data["drills"][0]["id"]

    _edit(repo, "content/interruptions/drills.json", duplicate)
    assert any("duplicate id in module 'interruptions'" in p for p in _problems(repo))


def test_rubric_weights_must_add_up_to_100(repo: Path) -> None:
    _edit(repo, "content/problems/pair-sum/rubric.json", lambda d: d["criteria"][0].update(weight=1))
    assert any(
        p.startswith("content/problems/pair-sum/rubric.json: criteria weights add up to") for p in _problems(repo)
    )


def test_a_problem_folder_must_match_its_id(repo: Path) -> None:
    _edit(repo, "content/problems/pair-sum/problem.json", lambda d: d.update(id="pair-sum-2"))
    assert any("does not match the folder name" in p for p in _problems(repo))


def test_a_missing_problem_file_is_reported(repo: Path) -> None:
    (repo / "content/problems/pair-sum/tests.json").unlink()
    assert "content/problems/pair-sum/tests.json: file not found" in _problems(repo)


def test_a_clip_outside_its_group_is_reported(repo: Path) -> None:
    _edit(
        repo, "content/audio/manifest.json", lambda d: d["assets"][0].update(lesson_id="course-01-technical-interviews")
    )
    assert any("not a turn of script group" in p for p in _problems(repo))


def test_a_missing_debugging_file_is_reported(repo: Path) -> None:
    (repo / "content/debugging/self-pair/fixed.py").unlink()
    assert "content/debugging/self-pair/fixed.py: file not found" in _problems(repo)


def test_every_problem_is_reported_at_once(repo: Path) -> None:
    _edit(repo, "content/knowledge/os.json", lambda d: d["questions"][0].update(level="expert"))
    _edit(repo, "content/gym/exercises.json", lambda d: d["exercises"][0].update(time_limit_s=0))
    problems = _problems(repo)
    assert len(problems) == 2
    assert str(ContentError(problems)).startswith("2 content problem(s):")


def test_a_changed_file_changes_the_hash(repo: Path, bundle: ContentBundle) -> None:
    _edit(repo, "content/knowledge/os.json", lambda d: d["questions"][0].update(question="Changed?"))
    assert load_content(repo).content_hash != bundle.content_hash
