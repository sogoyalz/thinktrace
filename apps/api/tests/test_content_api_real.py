"""The content API over the real content in content/: every module, problem, lesson and demo.

The release is imported once for this module and committed (an import takes a few seconds),
then deleted when the module's tests are done, so other test modules still start empty.
"""

from __future__ import annotations

import asyncio
import uuid
from collections import Counter
from collections.abc import AsyncIterator, Iterator
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from tests.conftest import client_for
from tests.content_seed import V1, build_app
from thinktrace_api.config import REPO_ROOT
from thinktrace_api.content_import import import_bundle, load_content
from thinktrace_api.content_import.loaders import MODULES
from thinktrace_api.db import normalise_url
from thinktrace_api.models import ContentRelease
from thinktrace_api.routers.attempts import CHECKLISTS
from thinktrace_api.routers.drills import DRILL_MODULE_KINDS
from thinktrace_api.routers.questions import QUESTION_MODULE_KINDS

pytestmark = pytest.mark.anyio

VISIBLE_MODULES = [spec.id for spec in MODULES if spec.kind != "coaching"]
LESSON_MODULES = ("course", "algohear", "interviews")


@pytest.fixture(scope="module")
def real_release(database_url: str) -> Iterator[uuid.UUID]:
    bundle = load_content(REPO_ROOT)

    async def run(release_id: uuid.UUID | None) -> uuid.UUID:
        engine = create_async_engine(normalise_url(database_url), poolclass=NullPool)
        try:
            async with AsyncSession(engine, expire_on_commit=False) as session, session.begin():
                if release_id is not None:
                    await session.execute(delete(ContentRelease).where(ContentRelease.id == release_id))
                    return release_id
                result = await import_bundle(session, bundle, git_commit=None, imported_by="test", activate=True)
                return result.release_id
        finally:
            await engine.dispose()

    release_id = asyncio.run(run(None))
    try:
        yield release_id
    finally:
        asyncio.run(run(release_id))


@pytest.fixture
async def api(connection: AsyncConnection, real_release: uuid.UUID) -> AsyncIterator[AsyncClient]:
    async with client_for(build_app(connection)) as client:
        yield client


async def get_json(client: AsyncClient, path: str) -> Any:
    response = await client.get(V1 + path)
    assert response.status_code == 200, (path, response.text)
    return response.json()


async def all_pages(client: AsyncClient, path: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    page = 1
    while True:
        sep = "&" if "?" in path else "?"
        body = await get_json(client, f"{path}{sep}page={page}&page_size=50")
        items += body["items"]
        if len(items) >= body["total"] or not body["items"]:
            assert len(items) == body["total"]
            return items
        page += 1


async def test_every_module_and_item_is_listed(api: AsyncClient) -> None:
    modules = await get_json(api, "/modules")
    assert [m["id"] for m in modules] == VISIBLE_MODULES
    assert sum(m["item_count"] for m in modules) == 890 - 25  # all items but the 25 coaching lines
    for module in modules:
        items = await all_pages(api, f"/modules/{module['id']}/items")
        assert len(items) == module["item_count"], module["id"]
        assert [i["position"] for i in items] == sorted(i["position"] for i in items)
        first = await get_json(api, f"/modules/{module['id']}/items/{items[0]['id']}")
        assert first["body"], module["id"]


async def test_greedy_coins_is_in_two_modules(api: AsyncClient) -> None:
    pressure = await get_json(api, "/modules/pressure/items/greedy-coins")
    debugging = await get_json(api, "/modules/debugging/items/greedy-coins")
    assert (pressure["kind"], debugging["kind"]) == ("scenario", "challenge")


async def test_every_lesson_opens_with_captions_for_each_clip(api: AsyncClient) -> None:
    count = 0
    for module_id in LESSON_MODULES:
        for item in await all_pages(api, f"/modules/{module_id}/items"):
            lesson = await get_json(api, f"/lessons/{item['id']}")
            assert lesson["module_id"] == module_id  # lesson ids are unique across the three modules
            assert lesson["clips"], item["id"]
            assert all(c["display_text"].strip() and c["has_audio"] for c in lesson["clips"]), item["id"]
            assert len(lesson["body"]["turns"]) >= len(lesson["clips"])
            count += 1
    assert count == 16 + 30 + 90


async def test_the_lesson_list_matches_the_lessons(api: AsyncClient) -> None:
    listed = await get_json(api, "/lessons")
    assert Counter(entry["module_kind"] for entry in listed) == {"course": 16, "algohear": 30, "interviews": 90}
    reused = 0
    for entry in listed:
        lesson = await get_json(api, f"/lessons/{entry['id']}")
        turns = lesson["turns"]
        assert len(turns) == entry["turn_count"], entry["id"]
        # Every turn can be read and played, also those that reuse another lesson's clip.
        assert all(t["text"].strip() and t["has_audio"] and t["duration_ms"] for t in turns), entry["id"]
        assert sum(t["duration_ms"] for t in turns) == entry["duration_ms"], entry["id"]
        assert bool(lesson["code"]) == entry["has_code"], entry["id"]
        turn_ids = {t["id"] for t in turns}
        assert {c["turn_id"] for c in lesson["code"] + lesson["runs"]} <= turn_ids, entry["id"]
        if lesson["compare_with"] is not None:
            assert lesson["compare_with"] in {other["id"] for other in listed}
        own = {c["asset_id"] for c in lesson["clips"]}
        reused += sum(t["clip_id"] not in own for t in turns)
    assert sum(entry["has_code"] for entry in listed) == 35
    assert reused == 25


async def test_every_question_is_found_by_its_id(api: AsyncClient) -> None:
    found: Counter[str] = Counter()
    for module in await get_json(api, "/modules"):
        if module["kind"] not in QUESTION_MODULE_KINDS:
            continue
        for page in range(1, module["item_count"] // 50 + 2):
            for item in (await get_json(api, f"/modules/{module['id']}/items?page_size=50&page={page}"))["items"]:
                question = await get_json(api, f"/questions/{item['id']}")
                # Ids are unique across the question modules, so the id alone finds this one.
                assert question["module_id"] == module["id"], item["id"]
                assert question["question_clip"] == question["body"]["audio"], item["id"]
                assert bool(question["walkthrough_clip"]) == (module["kind"] == "system_design"), item["id"]
                assert bool(question["structure"]) == (module["kind"] in ("resume", "behavioral")), item["id"]
                # Every list the learner checks an answer against is there.
                lists = [question["body"][name] for name in CHECKLISTS[question["kind"]]]
                assert all(points and all(isinstance(point, str) for point in points) for points in lists)
                found[module["kind"]] += 1
    assert found == {"knowledge": 287, "resume": 40, "behavioral": 32, "system_design": 20}


async def test_every_drill_has_what_its_page_needs(api: AsyncClient) -> None:
    found: Counter[str] = Counter()
    for module in await get_json(api, "/modules"):
        kind = module["kind"]
        if kind not in DRILL_MODULE_KINDS:
            continue
        ref = "1"
        while ref:
            drill = await get_json(api, f"/drills/{module['id']}/{ref}")
            body, where = drill["body"], f"{module['id']}/{drill['id']}"
            found[kind] += 1
            assert drill["position"] == found[kind] - 1, where
            assert bool(drill["problem"]) == bool(drill["problem_id"]), where
            # A clip is read out before the answer, or after it for the kinds that explain.
            assert bool(drill["prompt_clip"]) == (kind not in ("consistency", "studio")), where
            assert bool(drill["reveal_clip"]) == (kind in ("debugging", "consistency", "studio")), where
            assert all(body[name] for name in CHECKLISTS[drill["kind"]] if kind != "consistency"), where
            if kind == "gym":
                assert set(body["focus"]) <= drill["criteria"].keys() and len(drill["criteria"]) == 5, where
            if kind == "code_review":
                assert {f["kind"] for f in body["findings"]} <= set(drill["finding_kinds"]), where
            if kind == "debugging":
                assert drill["hint_clip"] and body["buggy_code"] != body["fixed_code"], where
            if kind == "consistency":
                assert body["label"] in ("consistent", "inconsistent") and body["code_source"], where
            if kind == "studio":
                assert body["default_approach"] in {a["id"] for a in body["approaches"]}, where
            ref = drill["next"]["id"] if drill["next"] else ""
    assert found == {
        "exercises": 120,
        "gym": 30,
        "interruptions": 15,
        "pressure": 57,
        "debugging": 30,
        "code_review": 8,
        "consistency": 60,
        "studio": 30,
    }


async def test_prompts_about_the_learner_never_have_an_example_answer(api: AsyncClient) -> None:
    allowed = {"id", "prompt", "assesses", "include", "avoid", "structure", "audio"}
    for module in ("resume", "behavioral"):
        for item in (await get_json(api, f"/modules/{module}/items?page_size=50"))["items"]:
            assert set((await get_json(api, f"/questions/{item['id']}"))["body"]) <= allowed, item["id"]


async def test_every_problem_brief_hides_hidden_tests_and_reference_code(api: AsyncClient) -> None:
    problems = await all_pages(api, "/problems")
    assert len(problems) == 30
    examples = hidden = 0
    for summary in problems:
        response = await api.get(f"{V1}/problems/{summary['id']}")
        assert response.status_code == 200
        problem = response.json()
        examples += len(problem["examples"])
        hidden += problem["hidden_test_count"]
        levels = [h.get("level", 0) for h in problem["hints"]]
        assert levels == sorted(levels)
        reference = (REPO_ROOT / "content/problems" / summary["id"] / "reference.py").read_text()
        for line in reference.splitlines():
            line = line.strip()
            if len(line) > 25 and not line.startswith(("def ", "#", '"""', "from ", "import ")):
                assert line not in response.text, (summary["id"], line)
        await get_json(api, f"/problems/{summary['id']}/rubric")
    assert (examples, hidden) == (49, 205)


async def test_every_demo_opens(api: AsyncClient) -> None:
    demos = await all_pages(api, "/demos")
    assert len(demos) == 35
    for demo in demos:
        detail = await get_json(api, f"/demos/{demo['id']}")
        assert detail["events"], demo["id"]


async def test_search_finds_the_deadlock_questions(api: AsyncClient) -> None:
    result = await get_json(api, "/search?q=deadlock&page_size=10")
    found = [(h["module_id"], h["id"]) for h in result["items"]]
    assert ("concurrency", "cc-deadlock") in found[:5]
    assert ("databases", "db-deadlock") in found
    assert all(h["module_id"] != "coaching" for h in result["items"])
    assert all(any(part["match"] for part in h["snippet"]) for h in result["items"])
