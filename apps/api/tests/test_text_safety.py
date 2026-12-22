"""Text that PostgreSQL cannot store (TT-01): null characters and halves of surrogate pairs, at
every place where a learner's words, code or program output come in."""

from __future__ import annotations

import json
import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI, Request
from httpx import AsyncClient, Response
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from tests import factories as f
from tests.conftest import client_for, make_settings
from tests.content_seed import V1, build_app, seed_content
from tests.test_sessions_api import SOLVED, Learner, case, completed, event, note, sha, snapshot, started
from thinktrace_api.db import DbSession
from thinktrace_api.main import create_app
from thinktrace_api.models import Attempt, CodeSnapshot, Run, SessionEvent
from thinktrace_api.text_safety import storable, storable_code, storable_json
from thinktrace_api.viewer import Viewer

pytestmark = pytest.mark.anyio

NUL, HALF, OTHER_HALF, BAD = "\x00", "\ud83d", "\ude00", "\ufffd"
EVIL = f"a{NUL}b{HALF}c{OTHER_HALF}d"
CLEAN = f"a{BAD}b{BAD}c{BAD}d"


def test_only_what_cannot_be_stored_is_replaced() -> None:
    fine = "tab\t line\n caf\u00e9 \U0001f600 \u202e \u0001 \uffff"
    assert storable(fine) == fine
    assert storable(EVIL) == CLEAN
    assert storable_json({EVIL: [EVIL, 1, None, True, {"k": EVIL}]}) == {CLEAN: [CLEAN, 1, None, True, {"k": CLEAN}]}
    assert storable_code(EVIL) == f"ab{BAD}c{BAD}d"


# --- the middleware, on a route of its own ----------------------------------------------------


@pytest.fixture
async def echo() -> AsyncIterator[AsyncClient]:
    app: FastAPI = create_app(make_settings())

    @app.post("/echo")
    async def _echo(request: Request) -> Any:
        return {"body": await request.json(), "length": request.headers["content-length"]}

    async with client_for(app) as client:
        yield client


async def post(client: AsyncClient, content: bytes, kind: str = "application/json") -> Response:
    return await client.post("/echo", content=content, headers={"Content-Type": kind})


@pytest.mark.parametrize(
    "content",
    [
        json.dumps({"t": EVIL}).encode(),
        json.dumps({"t": EVIL}).encode().replace(b"ud83d", b"uD83D").replace(b"ude00", b"uDE00"),
        json.dumps({"t": EVIL}, ensure_ascii=False).replace(NUL, "\\u0000").encode("utf-8", "surrogatepass"),
        json.dumps({"t": EVIL}).encode("utf-16"),
    ],
    ids=["escaped", "escaped in capitals", "raw surrogates", "utf-16"],
)
async def test_a_json_body_is_cleaned_however_it_is_written(echo: AsyncClient, content: bytes) -> None:
    response = await post(echo, content)
    assert response.status_code == 200, response.text
    assert response.json()["body"]["t"].lower() == CLEAN


async def test_other_bodies_arrive_as_they_were_sent(echo: AsyncClient) -> None:
    for content in (b'{"t": "\\ud83d\\ude00 \\\\u0000"}', b"[1,2]", b'"plain"'):
        response = await post(echo, content)
        assert response.json()["body"] == json.loads(content)


async def test_a_hopelessly_nested_body_is_refused_not_crashed_on(echo: AsyncClient) -> None:
    content = b'["\\u0000",' + b"[" * 100_000 + b"]" * 100_000 + b"]"
    assert (await post(echo, content)).status_code == 400


async def test_a_null_character_in_an_address_is_refused(client: AsyncClient) -> None:
    for url in ("/api/v1/search?q=a%00b", "/api/v1/problems?q=%00", "/api/v1/problems/pair%00sum"):
        response = await client.get(url)
        assert (response.status_code, response.json()["error"]["code"]) == (422, "validation_error"), url


# --- sessions and answers ---------------------------------------------------------------------


@pytest.fixture
async def learner(connection: AsyncConnection, session: AsyncSession) -> AsyncIterator[Learner]:
    await seed_content(session)
    user = f.user()
    await f.add(session, user)
    async with client_for(build_app(connection, viewer=Viewer(user_id=user.id, role="learner"))) as client:
        yield Learner(client, user)


async def send_raw(learner: Learner, path: str, body: Any) -> Response:
    """As a browser does it: JSON.stringify escapes lone surrogates, and so does json.dumps."""
    await learner.send("GET", "/auth/csrf")
    return await learner.client.post(
        V1 + path,
        content=json.dumps(body).encode(),
        headers={"X-CSRF-Token": learner.token, "Content-Type": "application/json"},
    )


async def test_a_session_whose_program_prints_a_null_can_be_finished_and_reviewed(
    learner: Learner, session: AsyncSession
) -> None:
    """The original failure: every later save answered 500, so the session could never end."""
    started_session = await learner.start()
    path = f"/sessions/{started_session['id']}"
    bad_case = {**case("example-1"), "got": EVIL, "stdout": EVIL}
    run = completed(4, str(uuid.uuid4()), "run", [bad_case])
    run["payload"]["stdout"] = EVIL
    batch = [started(), snapshot(2, 1, SOLVED), note(3, EVIL), run]
    failed = event(5, "run.failed", {"run_id": str(uuid.uuid4()), "message": EVIL})
    batch += [failed, event(6, "session.ended", {"reason": "finished"})]

    first = await send_raw(learner, f"{path}/events", {"events": batch})
    assert first.status_code == 200, first.text
    # The answer was lost, so the browser sends the very same batch again.
    again = await send_raw(learner, f"{path}/events", {"events": batch})
    assert (again.status_code, again.json()["duplicates"]) == (200, [1, 2, 3, 4, 5, 6])

    detail = await learner.get(path)
    assert detail["resume"]["notes"] == {"notes": CLEAN}
    finished = await learner.send("POST", f"{path}/finish", {"last_seq": 6})
    assert finished.status_code == 200, finished.text
    stored_run = await session.scalar(select(Run))
    assert stored_run is not None
    assert (stored_run.results[0]["got"], stored_run.results[0]["stdout"]) == (CLEAN, CLEAN)
    events = (await learner.get(f"{path}/events"))["events"]
    assert events[4]["payload"]["message"] == CLEAN
    assert (await learner.get(f"{path}/review"))["status"]


async def test_code_with_a_null_or_half_a_pair_keeps_everything_else(learner: Learner, session: AsyncSession) -> None:
    path = f"/sessions/{(await learner.start())['id']}/events"
    source = f"x = '{EVIL}'\n"
    sent = snapshot(2, 1, "")
    # What the browser's TextEncoder hashes: a lone half becomes U+FFFD, a null stays.
    sent["payload"] |= {"source": source, "sha256": sha(source.replace(HALF, BAD).replace(OTHER_HALF, BAD))}
    batch = [started(), sent]
    for _ in range(2):
        response = await send_raw(learner, path, {"events": batch})
        assert response.status_code == 200, response.text
    kept = await session.scalar(select(CodeSnapshot))
    assert kept is not None
    assert kept.source == f"x = 'ab{BAD}c{BAD}d'\n"
    assert kept.sha256 == sha(kept.source)


async def test_code_full_of_nulls_does_not_outgrow_the_limit(learner: Learner) -> None:
    source = NUL * 65_536
    path = f"/sessions/{(await learner.start())['id']}/events"
    response = await send_raw(learner, path, {"events": [started(), snapshot(2, 1, source)]})
    assert response.status_code == 200, response.text


async def test_an_answer_keeps_the_rest_of_its_words(learner: Learner, session: AsyncSession) -> None:
    body = {"id": str(uuid.uuid4()), "answer_text": EVIL, "rating": 1}
    response = await send_raw(learner, "/modules/os/items/os-processes/attempts", body)
    assert response.status_code == 201, response.text
    assert await session.scalar(select(Attempt.answer_text)) == CLEAN


async def test_a_name_or_password_with_such_text_is_refused_not_changed(learner: Learner) -> None:
    await learner.send("GET", "/auth/csrf")
    for method, path, body in (
        ("PATCH", "/me/profile", {"display_name": EVIL}),
        ("POST", "/auth/login", {"email": "ada@example.com", "password": EVIL}),
    ):
        response = await learner.client.request(
            method,
            V1 + path,
            content=json.dumps(body).encode(),
            headers={"X-CSRF-Token": learner.token, "Content-Type": "application/json"},
        )
        assert (response.status_code, response.json()["error"]["code"]) == (422, "validation_error"), path


async def test_a_value_the_database_refuses_is_not_called_a_server_error(learner: Learner) -> None:
    """The safety net: whatever is missed above must not look like something to send again."""
    learner_app = learner.client._transport.app  # type: ignore[attr-defined]

    async def refused(db: DbSession) -> None:
        await db.execute(text("SELECT convert_from('\\xff'::bytea, 'UTF8')"))

    learner_app.add_api_route("/refused", refused, methods=["GET"])
    response = await learner.client.get("/refused")
    assert (response.status_code, response.json()["error"]["code"]) == (422, "unstorable_value")
    assert response.json()["error"]["retryable"] is False


async def test_lost_work_can_be_left_out_so_the_session_ends(learner: Learner, session: AsyncSession) -> None:
    path = f"/sessions/{(await learner.start())['id']}"
    lost = event(2, "session.events_lost", {"count": 3, "types": ["run.completed", "candidate.note"]})
    await learner.post_events(
        path.removeprefix("/sessions/"), [started(), lost, event(3, "session.ended", {"reason": "finished"})]
    )
    assert (await learner.send("POST", f"{path}/finish", {"last_seq": 3})).status_code == 200
    assert await session.scalar(select(func.count()).select_from(SessionEvent)) == 3
    assert (await learner.get(f"{path}/review"))["status"]
