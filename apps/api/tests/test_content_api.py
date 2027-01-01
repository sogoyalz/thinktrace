"""The read-only content API (Step 4) against a small, hand-made content release.

Each test seeds its rows on the test's own connection; the app reads through the same
connection (ConnectionDatabase), and everything is rolled back afterwards.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from tests import factories as f
from tests.conftest import client_for
from tests.content_seed import CLIP_SHA, HIDDEN_MARKER, V1, Seeded, build_app, make_store, seed_content
from thinktrace_api.content_import import activate_release
from thinktrace_api.models import ItemProgress, LessonProgress
from thinktrace_api.storage import LocalStorage
from thinktrace_api.viewer import Viewer

pytestmark = pytest.mark.anyio


@pytest.fixture
async def content(session: AsyncSession) -> Seeded:
    return await seed_content(session)


@pytest.fixture
def store(tmp_path: Path) -> LocalStorage:
    return make_store(tmp_path)


@pytest.fixture
async def api(connection: AsyncConnection, content: Seeded, store: LocalStorage) -> AsyncIterator[AsyncClient]:
    async with client_for(build_app(connection, storage=store)) as client:
        yield client


async def get_json(client: AsyncClient, path: str, status: int = 200) -> Any:
    response = await client.get(V1 + path)
    assert response.status_code == status, response.text
    return response.json()


# --- no content yet --------------------------------------------------------------------------


async def test_every_content_route_answers_503_before_a_release_is_active(
    connection: AsyncConnection, session: AsyncSession
) -> None:
    await seed_content(session, status="staged")
    async with client_for(build_app(connection)) as client:
        for path in ("/modules", "/search?q=deadlock", "/problems", "/lessons/course-01", "/demos"):
            body = await get_json(client, path, 503)
            assert body["error"]["code"] == "no_active_release"


# --- modules and items -----------------------------------------------------------------------


async def test_modules_in_course_order_without_hidden_ones(api: AsyncClient) -> None:
    modules = await get_json(api, "/modules")
    assert [(m["id"], m["item_count"]) for m in modules] == [
        ("course", 1),
        ("os", 3),
        ("pressure", 1),
        ("debugging", 1),
    ]
    assert [m["id"] for m in await get_json(api, "/modules?kind=knowledge")] == ["os"]


async def test_module_detail_has_settings_and_levels_in_order(api: AsyncClient) -> None:
    module = await get_json(api, "/modules/os")
    assert module["settings"] == {"answer_seconds": 90}
    assert module["levels"] == [{"level": "intro", "count": 1}, {"level": "core", "count": 2}]


@pytest.mark.parametrize(
    ("path", "status", "code"),
    [
        ("/modules/nope", 404, "module_not_found"),
        ("/modules/coaching", 404, "module_not_found"),
        ("/modules/coaching/items", 404, "module_not_found"),
        ("/modules/coaching/items/coach-deadlock", 404, "module_not_found"),
        ("/modules/os/items/nope", 404, "item_not_found"),
        ("/modules/os/items/greedy-coins", 404, "item_not_found"),
        ("/modules/Bad_Slug", 422, "validation_error"),
        ("/problems/nope", 404, "problem_not_found"),
        ("/problems/nope/rubric", 404, "problem_not_found"),
        ("/problems/all-subsets/rubric", 404, "rubric_not_found"),
        ("/lessons/nope", 404, "lesson_not_found"),
        ("/lessons/os-processes", 404, "lesson_not_found"),
        ("/demos/nope", 404, "demo_not_found"),
    ],
)
async def test_missing_things_are_404(api: AsyncClient, path: str, status: int, code: str) -> None:
    body = await get_json(api, path, status)
    assert body["error"]["code"] == code


async def test_items_are_paginated_with_a_total(api: AsyncClient) -> None:
    first = await get_json(api, "/modules/os/items?page_size=2")
    assert (first["total"], first["page"], first["page_size"]) == (3, 1, 2)
    assert [i["id"] for i in first["items"]] == ["os-processes", "os-deadlock"]
    second = await get_json(api, "/modules/os/items?page_size=2&page=2")
    assert [i["id"] for i in second["items"]] == ["os-scheduling"]
    beyond = await get_json(api, "/modules/os/items?page=9")
    assert (beyond["items"], beyond["total"]) == ([], 3)


@pytest.mark.parametrize("query", ["page_size=51", "page_size=0", "page=0", "page=abc", "page=10001"])
async def test_page_limits_are_enforced(api: AsyncClient, query: str) -> None:
    body = await get_json(api, f"/modules/os/items?{query}", 422)
    assert body["error"]["fields"]


async def test_page_size_of_50_is_allowed(api: AsyncClient) -> None:
    assert (await get_json(api, "/modules/os/items?page_size=50"))["page_size"] == 50


async def test_items_filter_by_level_and_text(api: AsyncClient) -> None:
    core = await get_json(api, "/modules/os/items?level=core")
    assert [i["id"] for i in core["items"]] == ["os-deadlock", "os-scheduling"]
    # A word from the indexed text, a stemmed form, and part of a title.
    assert [i["id"] for i in (await get_json(api, "/modules/os/items?q=locks"))["items"]] == ["os-deadlock"]
    assert [i["id"] for i in (await get_json(api, "/modules/os/items?q=schedulers"))["items"]] == [
        "os-processes",
        "os-scheduling",
    ]
    assert [i["id"] for i in (await get_json(api, "/modules/os/items?q=proc"))["items"]] == ["os-processes"]
    # LIKE wildcards in the query are matched literally.
    assert [i["id"] for i in (await get_json(api, "/modules/os/items?q=%25_fair"))["items"]] == ["os-scheduling"]
    assert (await get_json(api, "/modules/os/items?q=%25"))["total"] == 1


async def test_the_same_slug_in_two_modules_is_two_items(api: AsyncClient) -> None:
    pressure = await get_json(api, "/modules/pressure/items/greedy-coins")
    debugging = await get_json(api, "/modules/debugging/items/greedy-coins")
    assert (pressure["kind"], debugging["kind"]) == ("scenario", "challenge")
    assert debugging["body"]["fixed_code"].startswith("def fewest_coins")
    assert pressure["progress"] is None


async def test_item_detail_has_the_whole_body(api: AsyncClient) -> None:
    item = await get_json(api, "/modules/course/items/course-01")
    assert item["audio_group_id"] == "course-01"
    assert item["has_audio"] is True
    assert item["body"]["turns"][0]["clip_id"] == "course-01-01"


async def test_signed_in_users_see_their_progress_privately(
    connection: AsyncConnection, session: AsyncSession, content: Seeded
) -> None:
    user = f.user()
    await f.add(session, user)
    await f.add(
        session,
        ItemProgress(user_id=user.id, module_id="os", item_id="os-deadlock", status="practised", attempts_count=2),
        # Same slug in another module: must not leak into the os list.
        ItemProgress(user_id=user.id, module_id="pressure", item_id="os-processes", status="confident"),
    )
    viewer = Viewer(user_id=user.id, email=user.email, role="learner")
    async with client_for(build_app(connection, viewer=viewer)) as client:
        response = await client.get(f"{V1}/modules/os/items")
        detail = await get_json(client, "/modules/os/items/os-deadlock")
    progress = {i["id"]: i["progress"] for i in response.json()["items"]}
    assert progress["os-processes"] is None
    assert progress["os-deadlock"]["status"] == "practised"
    assert progress["os-deadlock"]["attempts_count"] == 2
    assert detail["progress"]["status"] == "practised"
    assert response.headers["cache-control"] == "private, no-cache"
    assert "etag" not in response.headers


# --- search ----------------------------------------------------------------------------------


async def test_search_ranks_marks_and_hides_coaching(api: AsyncClient) -> None:
    result = await get_json(api, "/search?q=deadlock")
    assert result["total"] == 1  # the coaching line also says "deadlock" but is hidden
    hit = result["items"][0]
    assert (hit["module_id"], hit["module_title"], hit["id"]) == ("os", "Operating systems", "os-deadlock")
    assert {"text": "deadlock", "match": True} in hit["snippet"]
    assert all(set(part) == {"text", "match"} for part in hit["snippet"])


async def test_search_ranks_title_matches_first(api: AsyncClient) -> None:
    # "scheduler" is in os-scheduling's title and body, but only in os-processes' body, so
    # os-scheduling ranks first although it comes later in the module.
    result = await get_json(api, "/search?q=scheduler")
    assert [h["id"] for h in result["items"]] == ["os-scheduling", "os-processes"]


async def test_search_filters_by_module(api: AsyncClient) -> None:
    both = await get_json(api, "/search?q=coin")
    assert {(h["module_id"], h["id"]) for h in both["items"]} == {
        ("pressure", "greedy-coins"),
        ("debugging", "greedy-coins"),
    }
    only = await get_json(api, "/search?q=coin&module=debugging")
    assert [(h["module_id"], h["id"]) for h in only["items"]] == [("debugging", "greedy-coins")]
    paged = await get_json(api, "/search?q=coin&page_size=1&page=2")
    assert (paged["total"], len(paged["items"])) == (2, 1)


async def test_search_accepts_any_text(api: AsyncClient) -> None:
    for q in ['"two threads" -memory', "deadlock OR process", "a & b | !c", "(((", "the"]:
        response = await api.get(f"{V1}/search", params={"q": q})
        assert response.status_code == 200, q
    assert (await get_json(api, "/search?q=the"))["total"] == 0


@pytest.mark.parametrize("query", ["", "q=", f"q={'x' * 201}", "q=deadlock&module=Bad Slug"])
async def test_search_validates_its_input(api: AsyncClient, query: str) -> None:
    await get_json(api, f"/search?{query}", 422)


# --- problems --------------------------------------------------------------------------------


async def test_problems_go_from_easy_to_hard_and_filter(api: AsyncClient) -> None:
    listed = await get_json(api, "/problems")
    assert [p["id"] for p in listed["items"]] == ["pair-sum", "all-subsets", "word-ladder"]
    assert [p["id"] for p in (await get_json(api, "/problems?difficulty=hard"))["items"]] == ["word-ladder"]
    assert [p["id"] for p in (await get_json(api, "/problems?topic=recursion"))["items"]] == ["all-subsets"]
    assert [p["id"] for p in (await get_json(api, "/problems?topic=graphs"))["items"]] == ["word-ladder"]
    assert [p["id"] for p in (await get_json(api, "/problems?q=subsets"))["items"]] == ["all-subsets"]
    assert [p["id"] for p in (await get_json(api, "/problems?q=transformation"))["items"]] == ["word-ladder"]
    assert [p["id"] for p in (await get_json(api, "/problems?q=ladd"))["items"]] == ["word-ladder"]
    await get_json(api, "/problems?difficulty=impossible", 422)


async def test_problem_brief_shows_examples_and_hints_but_no_hidden_tests_or_answers(api: AsyncClient) -> None:
    response = await api.get(f"{V1}/problems/pair-sum")
    problem = response.json()
    assert problem["signature"].startswith("def pair_sum")
    assert problem["starter_code"].startswith("def pair_sum")
    assert problem["assumptions"] == ["the list fits in memory"]
    assert [h["id"] for h in problem["hints"]] == ["hint-1", "hint-2"]
    assert problem["examples"] == [
        {"case_id": "example-1", "input": {"values": [2, 7, 11], "target": 9}, "expected": [0, 1], "position": 0}
    ]
    assert problem["hidden_test_count"] == 1
    for secret in (str(HIDDEN_MARKER), "edge-1", "SECRET-APPROACH", "SECRET-EDGE", "SECRET-CORRECTNESS"):
        assert secret not in response.text


async def test_rubric(api: AsyncClient) -> None:
    rubric = await get_json(api, "/problems/pair-sum/rubric")
    assert rubric["criteria"] == [{"id": "assumptions", "weight": 100}]
    assert rubric["common_mistakes"] == ["reusing an index"]


# --- judge bundle ----------------------------------------------------------------------------


async def _session_for(session: AsyncSession, release_id: uuid.UUID, *, status: str = "active") -> tuple[Any, Any]:
    user = f.user()
    await f.add(session, user)
    practice = f.practice_session(user.id, release_id, status=status)
    await f.add(session, practice)
    return user, practice


async def test_judge_bundle_needs_sign_in(connection: AsyncConnection, content: Seeded) -> None:
    async with client_for(build_app(connection)) as client:
        body = await get_json(client, f"/problems/pair-sum/judge-bundle?session_id={uuid.uuid4()}", 401)
    assert body["error"]["code"] == "not_authenticated"


@pytest.mark.parametrize("case", ["no_session", "draft", "other_user", "other_problem"])
async def test_judge_bundle_needs_your_active_session_for_that_problem(
    connection: AsyncConnection, session: AsyncSession, content: Seeded, case: str
) -> None:
    owner, practice = await _session_for(session, content.release_id, status="draft" if case == "draft" else "active")
    stranger = f.user()
    await f.add(session, stranger)
    viewer_user = stranger if case == "other_user" else owner
    session_id = uuid.uuid4() if case == "no_session" else practice.id
    problem_id = "all-subsets" if case == "other_problem" else "pair-sum"
    viewer = Viewer(user_id=viewer_user.id, email=viewer_user.email, role="learner")
    async with client_for(build_app(connection, viewer=viewer)) as client:
        body = await get_json(client, f"/problems/{problem_id}/judge-bundle?session_id={session_id}", 403)
    assert body["error"]["code"] == "no_active_session"


async def test_judge_bundle_has_every_test_from_the_sessions_release(
    connection: AsyncConnection, session: AsyncSession, content: Seeded
) -> None:
    user, practice = await _session_for(session, content.release_id)
    # A newer release becomes active; the session keeps the tests it started with.
    newer = await seed_content(session, status="staged", title_suffix=" (new)")
    await activate_release(session, newer.release_id)
    viewer = Viewer(user_id=user.id, email=user.email, role="learner")
    async with client_for(build_app(connection, viewer=viewer)) as client:
        response = await client.get(f"{V1}/problems/pair-sum/judge-bundle", params={"session_id": str(practice.id)})
    assert response.status_code == 200, response.text
    bundle = response.json()
    assert bundle["release_id"] == str(content.release_id)
    assert [(t["case_id"], t["visible"]) for t in bundle["tests"]] == [("example-1", True), ("edge-1", False)]
    assert bundle["tests"][1]["input"]["values"][0] == -HIDDEN_MARKER
    assert response.headers["cache-control"] == "private, no-store"


# --- lessons and demos -----------------------------------------------------------------------


async def test_lesson_has_turns_group_and_captions_in_order(api: AsyncClient) -> None:
    lesson = await get_json(api, "/lessons/course-01")
    assert (lesson["module_id"], lesson["kind"]) == ("course", "chapter")
    assert lesson["group"]["objective"] == "Why reasoning out loud matters"
    assert [(c["asset_id"], c["display_text"], c["has_audio"]) for c in lesson["clips"]] == [
        ("course-01-01", "Welcome to the first chapter.", True),
        ("course-01-02", "Let me think out loud.", False),
    ]
    assert lesson["body"]["turns"][0]["clip_id"] == "course-01-01"
    for internal in ("storage_key", "sha256", CLIP_SHA):
        assert internal not in str(lesson)
    assert lesson["progress"] is None


async def test_lesson_progress_for_a_signed_in_user(
    connection: AsyncConnection, session: AsyncSession, content: Seeded
) -> None:
    user = f.user()
    await f.add(session, user)
    await f.add(session, LessonProgress(user_id=user.id, module_id="course", item_id="course-01", last_turn_index=3))
    viewer = Viewer(user_id=user.id, email=user.email, role="learner")
    async with client_for(build_app(connection, viewer=viewer)) as client:
        lesson = await get_json(client, "/lessons/course-01")
    assert lesson["progress"] == {"last_turn_index": 3, "completed_at": None}


async def test_demos_list_filters_and_detail(api: AsyncClient) -> None:
    listed = await get_json(api, "/demos")
    assert [d["id"] for d in listed["items"]] == ["replay-pair-sum", "replay-word-ladder"]
    assert "events" not in listed["items"][0]
    worked = await get_json(api, "/demos?category=worked-interview")
    assert [d["id"] for d in worked["items"]] == ["replay-word-ladder"]
    for_problem = await get_json(api, "/demos?problem_id=pair-sum&page_size=1")
    assert (for_problem["total"], [d["id"] for d in for_problem["items"]]) == (1, ["replay-pair-sum"])
    demo = await get_json(api, "/demos/replay-pair-sum")
    assert demo["events"] == [{"t_ms": 0, "type": "speech", "turn": "t-1"}]
    assert demo["feedback"] == [{"criterion": "assumptions"}]


# --- caching ---------------------------------------------------------------------------------


async def test_content_is_public_for_five_minutes_with_a_release_etag(api: AsyncClient, content: Seeded) -> None:
    response = await api.get(f"{V1}/modules")
    assert response.headers["cache-control"] == "public, max-age=300"
    assert response.headers["x-content-release"] == str(content.release_id)
    assert content.release_id.hex in response.headers["etag"]
    assert "Cookie" in response.headers["vary"]


@pytest.mark.parametrize("form", ["{etag}", "W/{etag}", '"other", {etag}', "*"])
async def test_a_matching_etag_gets_304(api: AsyncClient, form: str) -> None:
    etag = (await api.get(f"{V1}/problems/pair-sum")).headers["etag"]
    response = await api.get(f"{V1}/problems/pair-sum", headers={"If-None-Match": form.format(etag=etag)})
    assert response.status_code == 304
    assert response.content == b""
    assert response.headers["etag"] == etag
    assert response.headers["cache-control"] == "public, max-age=300"


async def test_the_etag_changes_when_a_new_release_is_activated(
    connection: AsyncConnection, session: AsyncSession, content: Seeded
) -> None:
    async with client_for(build_app(connection)) as client:
        old = (await client.get(f"{V1}/modules")).headers["etag"]
        newer = await seed_content(session, status="staged")
        # Staging alone changes nothing.
        assert (await client.get(f"{V1}/modules", headers={"If-None-Match": old})).status_code == 304
        await activate_release(session, newer.release_id)
        response = await client.get(f"{V1}/modules", headers={"If-None-Match": old})
    assert response.status_code == 200
    assert response.headers["etag"] != old
    assert newer.release_id.hex in response.headers["etag"]


async def test_the_etag_changes_with_the_build(api: AsyncClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """Two deployments of one version may shape the same content differently."""
    monkeypatch.setenv("SOURCE_COMMIT", "a" * 40)
    old = (await api.get(f"{V1}/modules")).headers["etag"]
    assert (await api.get(f"{V1}/modules", headers={"If-None-Match": old})).status_code == 304
    monkeypatch.setenv("SOURCE_COMMIT", "b" * 40)
    response = await api.get(f"{V1}/modules", headers={"If-None-Match": old})
    assert response.status_code == 200
    assert response.headers["etag"] != old


async def test_errors_are_not_cached(api: AsyncClient) -> None:
    response = await api.get(f"{V1}/modules/nope")
    assert response.headers["cache-control"] == "no-store"
    assert "etag" not in response.headers


# --- OpenAPI ---------------------------------------------------------------------------------


async def test_openapi_lists_every_step_4_route(api: AsyncClient) -> None:
    paths = set((await api.get("/api/openapi.json")).json()["paths"])
    assert {
        f"{V1}/modules",
        f"{V1}/modules/{{module_id}}",
        f"{V1}/modules/{{module_id}}/items",
        f"{V1}/modules/{{module_id}}/items/{{item_id}}",
        f"{V1}/search",
        f"{V1}/problems",
        f"{V1}/problems/{{problem_id}}",
        f"{V1}/problems/{{problem_id}}/rubric",
        f"{V1}/problems/{{problem_id}}/judge-bundle",
        f"{V1}/lessons/{{lesson_id}}",
        f"{V1}/demos",
        f"{V1}/demos/{{demo_id}}",
        f"{V1}/audio/{{asset_id}}",
    } <= paths
    # The development-only file route is not part of the public API.
    assert not any(path.startswith(f"{V1}/storage") for path in paths)
