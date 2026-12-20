"""The Lessons API (Step 10): the lesson list, a lesson's turns, code and test runs, and saving
the learner's place.

The seeded release has one course chapter with one turn. These tests add an interview that
reuses the chapter's clip for its first turn and has a replay demo with code and a test run.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from tests import factories as f
from tests.conftest import client_for
from tests.content_seed import V1, Seeded, build_app, seed_content
from thinktrace_api.content_import.writer import activate_release
from thinktrace_api.models import AudioClip, AudioGroup, ContentItem, LessonProgress, Module, ReplayDemo, User
from thinktrace_api.viewer import Viewer, get_viewer

pytestmark = pytest.mark.anyio

INTERVIEW = "pair-sum-weak"


@pytest.fixture
async def content(session: AsyncSession) -> Seeded:
    seeded = await seed_content(session)
    r = seeded.release_id
    await f.add(
        session,
        f.module(r, "interviews", kind="interviews", title="Interviews", position=9),
        AudioGroup(
            release_id=r, group_id=INTERVIEW, title="Pair Sum", category="weak-variant", sequence=2, review_status="x"
        ),
    )
    await f.add(
        session,
        AudioClip(
            release_id=r,
            asset_id=f"{INTERVIEW}-02",
            group_id=INTERVIEW,
            position=0,
            speaker_role="candidate",
            display_text="A map.",
            duration_ms=900,
            sha256=None,
            storage_key=None,
        ),
        f.item(
            r,
            INTERVIEW,
            "interviews",
            kind="interview",
            title="Pair Sum: weak communication",
            problem_id="pair-sum",
            audio_group_id=INTERVIEW,
            body={
                "compare_with": "pair-sum-strong",
                "turns": [
                    {
                        "id": f"{INTERVIEW}-01",
                        "clip_id": "course-01-01",
                        "speaker": "interviewer",
                        "text": "Find a pair.",
                        "note": "problem statement, reused",
                    },
                    {"id": f"{INTERVIEW}-02", "clip_id": f"{INTERVIEW}-02", "speaker": "candidate", "text": "A map."},
                ],
            },
        ),
        ReplayDemo(
            release_id=r,
            id=f"replay-{INTERVIEW}",
            group_id=INTERVIEW,
            problem_id="pair-sum",
            category="weak-variant",
            title="Pair Sum",
            duration_ms=3600,
            events=[
                {"t_ms": 0, "type": "speech", "turn": f"{INTERVIEW}-01"},
                {
                    "t_ms": 1,
                    "type": "code_snapshot",
                    "turn": f"{INTERVIEW}-02",
                    "approach": "hash",
                    "code": "def pair_sum(): ...",
                    "basis": "reference implementation",
                },
                {"t_ms": 2, "type": "test_run", "turn": f"{INTERVIEW}-02", "passed": 5, "total": 6},
            ],
            feedback=[],
        ),
    )
    return seeded


@pytest.fixture
async def learner(session: AsyncSession, content: Seeded) -> User:
    user = f.user()
    await f.add(session, user)
    return user


@pytest.fixture
async def signed_in(connection: AsyncConnection, learner: User) -> AsyncIterator[AsyncClient]:
    viewer = Viewer(user_id=learner.id, email=learner.email, role="learner")
    async with client_for(build_app(connection, viewer=viewer)) as client:
        yield client


@pytest.fixture
async def anonymous(connection: AsyncConnection, content: Seeded) -> AsyncIterator[AsyncClient]:
    async with client_for(build_app(connection)) as client:
        yield client


async def get_json(client: AsyncClient, path: str) -> Any:
    response = await client.get(V1 + path)
    assert response.status_code == 200, response.text
    return response.json()


async def save(client: AsyncClient, lesson_id: str, body: Any, *, csrf: bool = True) -> Response:
    headers = {}
    if csrf:
        headers["X-CSRF-Token"] = (await client.get(f"{V1}/auth/csrf")).json()["csrf_token"]
    return await client.post(f"{V1}/lessons/{lesson_id}/progress", json=body, headers=headers)


# --- reading --------------------------------------------------------------------------------


async def test_the_list_has_every_lesson_with_its_length(anonymous: AsyncClient) -> None:
    chapter, interview = await get_json(anonymous, "/lessons")
    assert (chapter["id"], chapter["module_kind"], chapter["category"]) == ("course-01", "course", "course")
    assert (chapter["turn_count"], chapter["duration_ms"], chapter["has_code"]) == (1, 2100, False)
    assert (chapter["problem_id"], chapter["problem_title"]) == (None, None)
    assert (interview["id"], interview["category"]) == (INTERVIEW, "weak-variant")
    assert interview["problem_title"] == "Pair Sum"
    # 2,100 ms for the clip it reuses from the chapter, and 900 ms for its own.
    assert (interview["turn_count"], interview["duration_ms"], interview["has_code"]) == (2, 3000, True)
    assert chapter["progress"] is None and interview["progress"] is None


async def test_the_list_is_cached_for_everyone_only_when_signed_out(
    anonymous: AsyncClient, signed_in: AsyncClient
) -> None:
    assert (await anonymous.get(f"{V1}/lessons")).headers["cache-control"] == "public, max-age=300"
    assert (await signed_in.get(f"{V1}/lessons")).headers["cache-control"] == "private, no-cache"


async def test_a_lesson_has_its_turns_code_and_runs(anonymous: AsyncClient) -> None:
    lesson = await get_json(anonymous, f"/lessons/{INTERVIEW}")
    assert lesson["module_kind"] == "interviews"
    assert (lesson["problem_title"], lesson["compare_with"]) == ("Pair Sum", "pair-sum-strong")
    first, second = lesson["turns"]
    # The reused clip belongs to the chapter; the turn still has its length and its audio.
    assert first == {
        "id": f"{INTERVIEW}-01",
        "clip_id": "course-01-01",
        "speaker_role": "interviewer",
        "text": "Find a pair.",
        "note": "problem statement, reused",
        "duration_ms": 2100,
        "has_audio": True,
    }
    assert (second["speaker_role"], second["note"], second["has_audio"]) == ("candidate", None, False)
    assert lesson["code"] == [
        {
            "turn_id": f"{INTERVIEW}-02",
            "approach": "hash",
            "code": "def pair_sum(): ...",
            "basis": "reference implementation",
        }
    ]
    assert lesson["runs"] == [{"turn_id": f"{INTERVIEW}-02", "passed": 5, "total": 6}]


async def test_a_lesson_without_a_demo_has_no_code(anonymous: AsyncClient) -> None:
    lesson = await get_json(anonymous, "/lessons/course-01")
    assert (lesson["code"], lesson["runs"], lesson["compare_with"]) == ([], [], None)
    assert lesson["turns"][0]["speaker_role"] == "instructor"  # from the clip: this turn names no speaker


# --- saving the learner's place -------------------------------------------------------------


async def test_saving_a_place_shows_in_the_lesson_and_the_list(signed_in: AsyncClient) -> None:
    response = await save(signed_in, INTERVIEW, {"last_turn_index": 1})
    assert response.status_code == 200, response.text
    assert response.json() == {"last_turn_index": 1, "completed_at": None}
    assert (await get_json(signed_in, f"/lessons/{INTERVIEW}"))["progress"] == {
        "last_turn_index": 1,
        "completed_at": None,
    }
    chapter, interview = await get_json(signed_in, "/lessons")
    assert chapter["progress"] is None
    assert interview["progress"]["last_turn_index"] == 1
    assert interview["progress"]["updated_at"]


async def test_completing_keeps_the_first_date_and_can_be_taken_back(
    signed_in: AsyncClient, session: AsyncSession, learner: User
) -> None:
    long_ago = datetime.now(UTC) - timedelta(days=30)
    await f.add(
        session,
        LessonProgress(
            user_id=learner.id, module_id="interviews", item_id=INTERVIEW, last_turn_index=1, completed_at=long_ago
        ),
    )
    again = (await save(signed_in, INTERVIEW, {"last_turn_index": 1, "completed": True})).json()
    assert datetime.fromisoformat(again["completed_at"]) == long_ago
    # Going through the lesson again moves the place but does not undo "complete".
    moved = (await save(signed_in, INTERVIEW, {"last_turn_index": 0})).json()
    assert moved["last_turn_index"] == 0
    assert datetime.fromisoformat(moved["completed_at"]) == long_ago
    undone = (await save(signed_in, INTERVIEW, {"last_turn_index": 0, "completed": False})).json()
    assert undone["completed_at"] is None
    done = (await save(signed_in, INTERVIEW, {"last_turn_index": 0, "completed": True})).json()
    assert datetime.fromisoformat(done["completed_at"]) > long_ago


async def test_one_learners_place_is_not_anothers(
    connection: AsyncConnection, session: AsyncSession, signed_in: AsyncClient
) -> None:
    await save(signed_in, "course-01", {"last_turn_index": 0, "completed": True})
    other = f.user()
    await f.add(session, other)
    viewer = Viewer(user_id=other.id, email=other.email, role="learner")
    async with client_for(build_app(connection, viewer=viewer)) as client:
        assert (await get_json(client, "/lessons/course-01"))["progress"] is None
        assert all(item["progress"] is None for item in await get_json(client, "/lessons"))


async def test_the_list_kept_in_memory_never_holds_a_learners_place(
    connection: AsyncConnection, session: AsyncSession, learner: User
) -> None:
    """One server, as in real use: the list is read once and then shared by everyone."""
    other = f.user()
    await f.add(session, other)
    await f.add(
        session, LessonProgress(user_id=learner.id, module_id="interviews", item_id=INTERVIEW, last_turn_index=1)
    )
    app = build_app(connection)
    seen: list[Any] = []
    async with client_for(app) as client:
        for user in (learner, other, None, learner):
            viewer = Viewer(user_id=user.id, email=user.email, role="learner") if user else Viewer()
            app.dependency_overrides[get_viewer] = lambda viewer=viewer: viewer
            _, interview = await get_json(client, "/lessons")
            seen.append(interview["progress"] and interview["progress"]["last_turn_index"])
    assert seen == [1, None, None, 1]


async def test_the_list_follows_a_new_release(
    connection: AsyncConnection, session: AsyncSession, content: Seeded
) -> None:
    async with client_for(build_app(connection)) as client:
        assert (await get_json(client, "/lessons"))[1]["title"] != "Another title"
        second = f.release(status="staged")
        await f.add(session, second)
        await f.add(
            session,
            Module(release_id=second.id, id="course", kind="course", title="Course", position=0),
            AudioGroup(
                release_id=second.id,
                group_id="course-09",
                title="Another title",
                category="course",
                sequence=1,
                review_status="approved",
            ),
        )
        await f.add(
            session,
            ContentItem(
                release_id=second.id,
                module_id="course",
                id="course-09",
                kind="chapter",
                position=0,
                title="Another title",
                body={"turns": []},
                audio_group_id="course-09",
            ),
        )
        await activate_release(session, second.id)
        assert [lesson["title"] for lesson in await get_json(client, "/lessons")] == ["Another title"]


@pytest.mark.parametrize(
    ("lesson_id", "body", "status", "code"),
    [
        ("nope", {"last_turn_index": 0}, 404, "lesson_not_found"),
        ("os-processes", {"last_turn_index": 0}, 404, "lesson_not_found"),
        (INTERVIEW, {"last_turn_index": 2}, 422, "turn_out_of_range"),
        (INTERVIEW, {"last_turn_index": -1}, 422, "validation_error"),
        (INTERVIEW, {}, 422, "validation_error"),
        (INTERVIEW, {"last_turn_index": 0, "user_id": "someone"}, 422, "validation_error"),
    ],
)
async def test_a_bad_place_is_refused_and_nothing_is_saved(
    signed_in: AsyncClient, session: AsyncSession, lesson_id: str, body: Any, status: int, code: str
) -> None:
    response = await save(signed_in, lesson_id, body)
    assert (response.status_code, response.json()["error"]["code"]) == (status, code)
    assert await session.scalar(select(func.count()).select_from(LessonProgress)) == 0


async def test_saving_needs_sign_in_and_a_csrf_token(anonymous: AsyncClient, signed_in: AsyncClient) -> None:
    assert (await save(anonymous, INTERVIEW, {"last_turn_index": 0})).status_code == 401
    refused = await save(signed_in, INTERVIEW, {"last_turn_index": 0}, csrf=False)
    assert (refused.status_code, refused.json()["error"]["code"]) == (403, "csrf_failed")
