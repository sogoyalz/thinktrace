"""Who may use each route, asked of the whole API at once. A new route that is open to visitors, or
that takes the id of something a learner owns, fails here until somebody has thought about it."""

from __future__ import annotations

import hashlib
import re
import uuid
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from tests import factories as f
from tests.conftest import client_for
from tests.content_seed import V1, Seeded, build_app
from tests.test_sessions_api import Learner, ada, content, learners, started
from thinktrace_api.auth.sessions import now
from thinktrace_api.feedback import ENGINE
from thinktrace_api.models import (
    Attempt,
    AuthSession,
    DataExport,
    Evaluation,
    Finding,
    Recording,
    Transcript,
    TranscriptSegment,
    User,
)
from thinktrace_api.routers.recordings import CHUNK_SHA_HEADER
from thinktrace_api.viewer import Viewer

__all__ = ["ada", "content", "learners"]  # fixtures, used by name
pytestmark = pytest.mark.anyio

# Open to visitors: the site's content, and what signing in needs.
FOR_VISITORS = {
    "GET /health",
    "GET /health/ready",
    "GET /health/worker",
    "GET /api/v1/audio/{asset_id}",
    "GET /api/v1/auth/csrf",
    "GET /api/v1/auth/google/pending",
    "GET /api/v1/demos",
    "GET /api/v1/demos/{demo_id}",
    "GET /api/v1/lessons",
    "GET /api/v1/lessons/{lesson_id}",
    "GET /api/v1/modules",
    "GET /api/v1/modules/{module_id}",
    "GET /api/v1/modules/{module_id}/items",
    "GET /api/v1/modules/{module_id}/items/{item_id}",
    "GET /api/v1/problems",
    "GET /api/v1/problems/{problem_id}",
    "GET /api/v1/problems/{problem_id}/rubric",
    "GET /api/v1/questions/{item_id}",
    "GET /api/v1/drills/{module_id}/{ref}",
    "GET /api/v1/search",
    "POST /api/v1/auth/confirm-email-change",
    "POST /api/v1/auth/google/link",
    "POST /api/v1/auth/google/signup",
    "POST /api/v1/auth/google/start",
    "POST /api/v1/auth/login",
    "POST /api/v1/auth/logout",
    "POST /api/v1/auth/register",
    "POST /api/v1/auth/request-reset",
    "POST /api/v1/auth/reset-password",
    "POST /api/v1/auth/verify-email",
}

# What a learner owns, by the name of its id in an address. An admin has no way to these either.
OWNED = {"attempt_id", "export_id", "finding_id", "recording_id", "segment_id", "session_id"}


def routes(app: FastAPI) -> list[tuple[str, str]]:
    return [(method.upper(), path) for path, methods in app.openapi()["paths"].items() for method in methods]


async def test_everything_but_the_open_routes_needs_a_sign_in(connection: AsyncConnection, ada: Learner) -> None:
    app = build_app(connection)
    async with client_for(app) as client:
        visitor = Learner(client, ada.user)
        await visitor.send("GET", "/modules")  # fetches a CSRF token, so that this is not what refuses
        open_routes = set()
        for method, path in routes(app):
            url = re.sub(r"\{\w+\}", lambda _: str(uuid.uuid4()), path)
            asked = {"session_id": str(uuid.uuid4())} if path.endswith("/judge-bundle") else None
            answer = await client.request(method, url, params=asked, json={}, headers={"X-CSRF-Token": visitor.token})
            if answer.status_code != 401:
                open_routes.add(f"{method} {path}")
    # Some of the open ones answer 401 as well, such as signing in with nothing.
    assert open_routes <= FOR_VISITORS


async def _belongings(session: AsyncSession, user: User, release_id: uuid.UUID) -> dict[str, uuid.UUID]:
    """One of everything that a learner can own, by the name of its id."""
    practice = f.practice_session(user.id, release_id, status="review_ready", duration_ms=60_000)
    answer = Attempt(
        user_id=user.id,
        release_id=release_id,
        module_id="os",
        item_id="os-deadlock",
        answer_mode="typed",
        answer_text="Mine.",
        rating=2,
    )
    export = DataExport(user_id=user.id, status="ready", storage_key="exports/mine.zip", expires_at=now())
    sign_in = AuthSession(user_id=user.id, token_hash="h", expires_at=now())
    await f.add(session, practice, answer, export, sign_in)
    recording = Recording(
        user_id=user.id, session_id=practice.id, mime="audio/webm", status="final", storage_key="mine"
    )
    evaluation = Evaluation(session_id=practice.id, engine=ENGINE, input_digest="d", output={})
    await f.add(session, recording, evaluation)
    transcript = Transcript(recording_id=recording.id, revision=1, source="asr")
    finding = Finding(
        evaluation_id=evaluation.id,
        position=0,
        criterion_id="testing",
        kind="observed-gap",
        level="partly",
        evidence=[],
        explanation="Mine.",
    )
    await f.add(session, transcript, finding)
    segment = TranscriptSegment(transcript_id=transcript.id, start_ms=0, end_ms=1, text="Mine.")
    await f.add(session, segment)
    return {
        "attempt_id": answer.id,
        "export_id": export.id,
        "finding_id": finding.id,
        "recording_id": recording.id,
        "segment_id": segment.id,
        "session_id": practice.id,
        "sign_in": sign_in.id,
    }


# Bodies that would be accepted from the owner, so that it is not the body that is refused.
BODIES: dict[str, Any] = {
    "POST /api/v1/findings/{finding_id}/dispute": {"reason": "No."},
    "POST /api/v1/recordings/{recording_id}/finalize": {"chunks": 1},
    "POST /api/v1/sessions/{session_id}/events": {"events": [started()]},
    "POST /api/v1/sessions/{session_id}/finish": {"last_seq": 0},
    "POST /api/v1/sessions/{session_id}/interview/listen": {"stage": "approach", "signal": "answers"},
    "PATCH /api/v1/transcript-segments/{segment_id}": {"corrected_text": "Theirs."},
}


@pytest.mark.parametrize("role", ["learner", "admin"])
async def test_nobody_reaches_what_belongs_to_somebody_else(
    role: str,
    ada: Learner,
    session: AsyncSession,
    connection: AsyncConnection,
    content: Seeded,
) -> None:
    ids = await _belongings(session, ada.user, content.release_id)
    user = f.user(role=role)
    await f.add(session, user)
    app = build_app(connection, viewer=Viewer(user_id=user.id, email=user.email, role=role))
    async with client_for(app) as client:
        assert await _try_everything(Learner(client, user), routes(app), ids) >= 18
    # And all of it is still there for the one it belongs to.
    for path in (
        "attempts/{attempt_id}",
        "sessions/{session_id}",
        "recordings/{recording_id}",
        "me/exports/{export_id}",
    ):
        await ada.get("/" + path.format(**ids))
    segments = (await ada.get(f"/recordings/{ids['recording_id']}/transcript"))["segments"]
    assert [segment["corrected_text"] for segment in segments] == [None]


async def _try_everything(eve: Learner, found: list[tuple[str, str]], ids: dict[str, uuid.UUID]) -> int:
    tried = 0
    for method, path in found:
        names = set(re.findall(r"\{(\w+)\}", path)) & OWNED
        if not names or path.startswith(f"{V1}/admin/"):
            continue
        name = "sign_in" if path.startswith(f"{V1}/me/sessions/") else names.pop()
        url = re.sub(r"\{(\w+)\}", lambda m, id=ids[name]: "0" if m[1] == "idx" else str(id), path)  # type: ignore[misc]
        if path.endswith("/chunks/{idx}"):
            await eve.send("GET", "/modules")
            headers = {"X-CSRF-Token": eve.token, CHUNK_SHA_HEADER: hashlib.sha256(b"sound").hexdigest()}
            refused = await eve.client.put(url, content=b"sound", headers=headers)
        else:
            refused = await eve.send(method, url.removeprefix(V1), BODIES.get(f"{method} {path}"))
        assert refused.status_code == 404, (method, path, refused.text)
        assert "Mine" not in refused.text
        tried += 1
    return tried
