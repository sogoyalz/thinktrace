"""Questions, attempts, bookmarks and progress (Step 11). The seeded release has a knowledge
module with three questions; these tests add a resume and a system design module."""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from tests import factories as f
from tests.conftest import client_for
from tests.content_seed import CLIP_KEY, V1, Seeded, build_app, seed_content
from thinktrace_api.activity import local_day
from thinktrace_api.models import Attempt, AudioClip, Bookmark, DailyActivity, ItemProgress, User, UserSettings
from thinktrace_api.viewer import Viewer

pytestmark = pytest.mark.anyio

QUESTION = "os-threads"
STRUCTURE = ["goal: what it was for", "result: what happened"]


@pytest.fixture
async def content(session: AsyncSession) -> Seeded:
    seeded = await seed_content(session)
    r = seeded.release_id
    await f.add(
        session,
        f.module(r, "resume", kind="resume", title="Projects", position=8, settings={"structure": STRUCTURE}),
        f.module(
            r, "system-design", kind="system_design", title="System design", position=9, settings={"framing": "F"}
        ),
        AudioClip(
            release_id=r,
            asset_id="threads-clip",
            group_id="course-01",
            position=7,
            speaker_role="interviewer",
            display_text="What is a thread?",
            duration_ms=900,
            sha256=None,
            storage_key=CLIP_KEY,
        ),
    )
    await f.add(
        session,
        f.item(
            r,
            QUESTION,
            "os",
            position=3,
            level="core",
            title="What is a thread?",
            body={"question": "What is a thread?", "key_points": ["a", "b", "c"], "audio": "threads-clip"},
        ),
        f.item(
            r,
            "resume-project",
            "resume",
            kind="prompt",
            title="Walk me through a project.",
            body={"prompt": "Walk me through a project.", "include": ["x", "y"], "avoid": ["z"], "audio": "gone"},
        ),
        f.item(
            r,
            "sd-links",
            "system-design",
            kind="topic",
            title="Design a link shortener",
            body={"clarify": ["1"], "components": ["1", "2"], "trade_offs": ["1"], "walkthrough_audio": "threads-clip"},
        ),
    )
    return seeded


@pytest.fixture
async def learner(session: AsyncSession, content: Seeded) -> User:
    user = f.user()
    await f.add(session, user)
    return user


@pytest.fixture
async def client(connection: AsyncConnection, learner: User) -> AsyncIterator[AsyncClient]:
    viewer = Viewer(user_id=learner.id, email=learner.email, role="learner")
    async with client_for(build_app(connection, viewer=viewer)) as signed_in:
        yield signed_in


@pytest.fixture
async def other(session: AsyncSession, connection: AsyncConnection, content: Seeded) -> AsyncIterator[AsyncClient]:
    user = f.user()
    await f.add(session, user)
    async with client_for(build_app(connection, viewer=Viewer(user_id=user.id, role="learner"))) as signed_in:
        yield signed_in


@pytest.fixture
async def anonymous(connection: AsyncConnection, content: Seeded) -> AsyncIterator[AsyncClient]:
    async with client_for(build_app(connection)) as signed_out:
        yield signed_out


async def get_json(client: AsyncClient, path: str) -> Any:
    response = await client.get(V1 + path)
    assert response.status_code == 200, response.text
    return response.json()


async def send(client: AsyncClient, method: str, path: str, body: Any = None, *, csrf: bool = True) -> Response:
    headers = {}
    if csrf:
        headers["X-CSRF-Token"] = (await client.get(f"{V1}/auth/csrf")).json()["csrf_token"]
    return await client.request(method, V1 + path, json=body, headers=headers)


async def answer(client: AsyncClient, item: str = f"os/items/{QUESTION}", **body: Any) -> Response:
    return await send(client, "POST", f"/modules/{item}/attempts", {"id": str(uuid.uuid4()), "rating": 2, **body})


async def make_due(session: AsyncSession, item_id: str, days_ago: int = 1) -> None:
    await session.execute(
        update(ItemProgress)
        .where(ItemProgress.item_id == item_id)
        .values(next_review_at=datetime.now(UTC) - timedelta(days=days_ago))
    )
    await session.flush()


# --- one question ---------------------------------------------------------------------------


async def test_a_question_is_found_by_its_id(anonymous: AsyncClient) -> None:
    question = await get_json(anonymous, f"/questions/{QUESTION}")
    assert (question["module_id"], question["module_title"], question["module_kind"]) == (
        "os",
        "Operating systems",
        "knowledge",
    )
    assert question["body"]["key_points"] == ["a", "b", "c"]
    assert (question["question_clip"], question["walkthrough_clip"]) == ("threads-clip", None)
    assert (question["structure"], question["framing"], question["progress"]) == ([], None, None)
    assert question["bookmarked"] is False


async def test_a_question_has_its_modules_advice_and_only_clips_that_exist(anonymous: AsyncClient) -> None:
    prompt = await get_json(anonymous, "/questions/resume-project")
    assert (prompt["structure"], prompt["question_clip"]) == (STRUCTURE, None)
    topic = await get_json(anonymous, "/questions/sd-links")
    assert (topic["framing"], topic["walkthrough_clip"]) == ("F", "threads-clip")


@pytest.mark.parametrize("item_id", ["nothing", "greedy-coins", "course-01", "coach-deadlock"])
async def test_only_questions_are_found(anonymous: AsyncClient, item_id: str) -> None:
    response = await anonymous.get(f"{V1}/questions/{item_id}")
    assert (response.status_code, response.json()["error"]["code"]) == (404, "question_not_found")


# --- saving an attempt ----------------------------------------------------------------------


async def test_an_attempt_is_saved_with_its_check_and_next_review(
    client: AsyncClient, session: AsyncSession, learner: User, content: Seeded
) -> None:
    attempt_id = str(uuid.uuid4())
    response = await answer(
        client,
        id=attempt_id,
        answer_text="  It shares memory.  ",
        duration_ms=90_000,
        covered={"key_points": [2, 0, 2]},
        rating=3,
    )
    assert response.status_code == 201, response.text
    saved = response.json()
    assert saved["attempt"] == {
        "id": attempt_id,
        "module_id": "os",
        "item_id": QUESTION,
        "answer_mode": "typed",
        "answer_text": "It shares memory.",
        "duration_ms": 90_000,
        "response": None,
        "self_check": {"covered": {"key_points": [0, 2]}, "total": 3},
        "auto_check": {
            "choice": None,
            "points": {"key_points": []},
            "mistakes": [],
            "readable": True,
            "only_names": False,
        },
        "rating": 3,
        "recording": None,
        "created_at": saved["attempt"]["created_at"],
    }
    progress = saved["progress"]
    assert (progress["status"], progress["attempts_count"], progress["best_rating"]) == ("confident", 1, 3)
    due = datetime.fromisoformat(progress["next_review_at"])
    today = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    assert due == today + timedelta(days=4)

    assert (await get_json(client, f"/questions/{QUESTION}"))["progress"] == progress
    row = await session.get(Attempt, uuid.UUID(attempt_id))
    assert row is not None and (row.release_id, row.user_id) == (content.release_id, learner.id)


async def test_an_answer_given_out_loud_needs_no_text(client: AsyncClient) -> None:
    for text in (None, "   "):
        saved = (await answer(client, answer_text=text)).json()["attempt"]
        assert (saved["answer_mode"], saved["answer_text"], saved["self_check"]) == (
            "spoken",
            None,
            {"covered": {}, "total": 3},
        )


async def test_sending_the_same_attempt_again_changes_nothing(client: AsyncClient, session: AsyncSession) -> None:
    attempt_id = str(uuid.uuid4())
    first = await answer(client, id=attempt_id, duration_ms=60_000)
    again = await answer(client, id=attempt_id, duration_ms=60_000)
    assert (first.status_code, again.status_code) == (201, 200)
    assert again.json() == first.json()
    assert await session.scalar(select(func.count()).select_from(Attempt)) == 1
    day = (await session.scalars(select(DailyActivity))).one()
    assert (day.attempts, day.minutes) == (1, 1)


async def test_an_attempt_id_belongs_to_one_learner_and_one_question(client: AsyncClient, other: AsyncClient) -> None:
    attempt_id = str(uuid.uuid4())
    await answer(client, id=attempt_id)
    for response in (
        await answer(other, id=attempt_id),
        await answer(client, "resume/items/resume-project", id=attempt_id),
    ):
        assert (response.status_code, response.json()["error"]["code"]) == (409, "attempt_id_in_use")


async def test_the_review_moves_on_only_when_it_is_due(client: AsyncClient, session: AsyncSession) -> None:
    first = (await answer(client, rating=2)).json()["progress"]
    extra = (await answer(client, rating=3)).json()["progress"]
    assert extra["next_review_at"] == first["next_review_at"]
    assert (extra["attempts_count"], extra["status"]) == (2, "confident")

    await make_due(session, QUESTION)
    reviewed = (await answer(client, rating=2)).json()["progress"]
    later = datetime.fromisoformat(reviewed["next_review_at"]) - datetime.now(UTC)
    assert timedelta(days=5) < later <= timedelta(days=6)

    failed = (await answer(client, rating=0)).json()["progress"]
    assert datetime.fromisoformat(failed["next_review_at"]) - datetime.now(UTC) <= timedelta(days=1)
    assert (failed["status"], failed["best_rating"]) == ("seen", 3)


async def test_the_day_adds_up_short_answers(client: AsyncClient, session: AsyncSession, learner: User) -> None:
    await f.add(session, UserSettings(user_id=learner.id, timezone="Pacific/Auckland"))
    for _ in range(4):
        await answer(client, duration_ms=40_000)
    await answer(client)  # no time given
    day = (await session.scalars(select(DailyActivity))).one()
    assert (day.attempts, day.minutes, day.sessions) == (5, 2, 0)
    assert day.day == local_day(datetime.now(UTC), ZoneInfo("Pacific/Auckland"))


async def test_a_topic_checks_several_lists(client: AsyncClient) -> None:
    response = await answer(client, "system-design/items/sd-links", covered={"components": [1], "trade_offs": [0]})
    assert response.json()["attempt"]["self_check"] == {"covered": {"components": [1], "trade_offs": [0]}, "total": 4}


@pytest.mark.parametrize(
    ("item", "body", "code"),
    [
        (f"os/items/{QUESTION}", {"covered": {"key_points": [3]}}, "unknown_point"),
        (f"os/items/{QUESTION}", {"covered": {"include": [0]}}, "unknown_point"),
        ("course/items/course-01", {}, "attempts_not_supported"),
        (f"os/items/{QUESTION}", {"rating": 4}, "validation_error"),
        (f"os/items/{QUESTION}", {"rating": None}, "validation_error"),
        (f"os/items/{QUESTION}", {"answer_text": "x" * 20_001}, "validation_error"),
        (f"os/items/{QUESTION}", {"duration_ms": -1}, "validation_error"),
        (f"os/items/{QUESTION}", {"id": "not-an-id"}, "validation_error"),
        (f"os/items/{QUESTION}", {"auto_check": {}}, "validation_error"),
    ],
)
async def test_bad_attempts_are_refused(
    client: AsyncClient, session: AsyncSession, item: str, body: dict[str, Any], code: str
) -> None:
    response = await answer(client, item, **body)
    assert (response.status_code, response.json()["error"]["code"]) == (422, code)
    assert await session.scalar(select(func.count()).select_from(Attempt)) == 0


async def test_attempts_need_a_question_a_sign_in_and_a_token(client: AsyncClient, anonymous: AsyncClient) -> None:
    assert (await answer(client, "os/items/nothing")).status_code == 404
    assert (await answer(client, "coaching/items/coach-deadlock")).status_code == 404
    assert (await answer(anonymous)).status_code == 401
    body = {"id": str(uuid.uuid4()), "rating": 1}
    assert (await send(client, "POST", f"/modules/os/items/{QUESTION}/attempts", body, csrf=False)).status_code == 403


async def test_earlier_answers_are_listed_newest_first_and_only_to_their_owner(
    client: AsyncClient, other: AsyncClient, anonymous: AsyncClient
) -> None:
    ids = [(await answer(client, answer_text=text)).json()["attempt"]["id"] for text in ("one", "two", "three")]
    path = f"/modules/os/items/{QUESTION}/attempts"
    page = await get_json(client, f"{path}?page_size=2")
    assert ([row["answer_text"] for row in page["items"]], page["total"]) == (["three", "two"], 3)
    assert (await get_json(client, f"/attempts/{ids[0]}"))["answer_text"] == "one"
    assert (await get_json(other, path))["total"] == 0
    assert (await other.get(f"{V1}/attempts/{ids[0]}")).status_code == 404
    assert (await anonymous.get(V1 + path)).status_code == 401
    assert (await client.get(V1 + path)).headers["cache-control"] == "private, no-store"


# --- bookmarks, filters, progress and sets --------------------------------------------------


async def test_bookmarks(client: AsyncClient, other: AsyncClient, session: AsyncSession) -> None:
    path = "/modules/os/items/os-deadlock/bookmark"
    for _ in range(2):
        assert (await send(client, "PUT", path)).status_code == 204
    assert await session.scalar(select(func.count()).select_from(Bookmark)) == 1
    listed = await get_json(client, "/modules/os/items?show=bookmarked")
    assert [(row["id"], row["bookmarked"]) for row in listed["items"]] == [("os-deadlock", True)]
    assert (await get_json(client, "/questions/os-deadlock"))["bookmarked"] is True
    assert (await get_json(other, "/modules/os/items?show=bookmarked"))["total"] == 0
    for _ in range(2):
        assert (await send(client, "DELETE", path)).status_code == 204
    assert (await get_json(client, "/questions/os-deadlock"))["bookmarked"] is False


async def test_bookmarks_need_an_item_a_sign_in_and_a_token(client: AsyncClient, anonymous: AsyncClient) -> None:
    path = "/modules/os/items/os-deadlock/bookmark"
    assert (await send(client, "PUT", "/modules/os/items/nothing/bookmark")).status_code == 404
    assert (await send(client, "PUT", path, csrf=False)).status_code == 403
    assert (await send(anonymous, "PUT", path)).status_code == 401
    assert (await send(anonymous, "DELETE", path)).status_code == 401


async def test_the_list_can_show_new_and_due_questions(
    client: AsyncClient, anonymous: AsyncClient, session: AsyncSession
) -> None:
    await answer(client)
    await answer(client, "os/items/os-deadlock")
    await make_due(session, "os-deadlock")

    async def shown(query: str) -> list[str]:
        return [row["id"] for row in (await get_json(client, f"/modules/os/items?{query}"))["items"]]

    assert await shown("show=new") == ["os-processes", "os-scheduling"]
    assert await shown("show=new&level=core") == ["os-scheduling"]
    assert await shown("show=due") == ["os-deadlock"]
    assert (await anonymous.get(f"{V1}/modules/os/items?show=due")).status_code == 401
    assert (await client.get(f"{V1}/modules/os/items?show=old")).status_code == 422


async def test_progress_counts_each_module(
    client: AsyncClient, other: AsyncClient, anonymous: AsyncClient, session: AsyncSession, learner: User
) -> None:
    assert await get_json(client, "/progress/modules") == []
    await answer(client, rating=3)
    await answer(client, "os/items/os-deadlock")
    await make_due(session, "os-deadlock")
    await send(client, "PUT", f"/modules/os/items/{QUESTION}/bookmark")
    await send(client, "PUT", "/modules/resume/items/resume-project/bookmark")
    # Answered in an earlier release, and since removed from the content.
    await f.add(session, ItemProgress(user_id=learner.id, module_id="os", item_id="os-old", attempts_count=1))
    assert await get_json(client, "/progress/modules") == [
        {"module_id": "os", "answered": 2, "confident": 1, "due": 1, "bookmarked": 1},
        {"module_id": "resume", "answered": 0, "confident": 0, "due": 0, "bookmarked": 1},
    ]
    assert await get_json(other, "/progress/modules") == []
    assert (await anonymous.get(f"{V1}/progress/modules")).status_code == 401


async def test_a_random_set_has_different_questions_only(client: AsyncClient, anonymous: AsyncClient) -> None:
    all_ids = {"os-processes", "os-deadlock", "os-scheduling", QUESTION, "resume-project", "sd-links"}
    assert set((await get_json(client, "/question-sets?pick=random&count=20"))["ids"]) == all_ids
    three = (await get_json(client, "/question-sets?pick=random&count=3&module=os"))["ids"]
    assert len(set(three)) == 3 and set(three) < all_ids
    intro = await get_json(client, "/question-sets?pick=random&module=os&level=intro")
    assert intro["ids"] == ["os-processes"]
    assert (await client.get(f"{V1}/question-sets?pick=random&count=21")).status_code == 422
    assert (await anonymous.get(f"{V1}/question-sets?pick=random")).status_code == 401


async def test_a_review_set_starts_with_the_longest_wait(client: AsyncClient, session: AsyncSession) -> None:
    assert (await get_json(client, "/question-sets?pick=due"))["ids"] == []
    for item in (f"os/items/{QUESTION}", "os/items/os-deadlock", "resume/items/resume-project"):
        await answer(client, item)
    await make_due(session, "resume-project", days_ago=5)
    await make_due(session, QUESTION, days_ago=2)
    assert (await get_json(client, "/question-sets?pick=due"))["ids"] == ["resume-project", QUESTION]
    assert (await get_json(client, "/question-sets?pick=due&module=os"))["ids"] == [QUESTION]
