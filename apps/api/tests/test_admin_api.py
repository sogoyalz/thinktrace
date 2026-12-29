"""The Admin API (Step 18): who may use it, what it may never show, and what each change does."""

from __future__ import annotations

import json
import re
import uuid
from collections.abc import AsyncIterator
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from tests import factories as f
from tests.conftest import client_for
from tests.content_seed import V1, Seeded, build_app, seed_content
from tests.test_sessions_api import Learner, ada, content, learners
from thinktrace_api import maintenance
from thinktrace_api.auth.sessions import now
from thinktrace_api.content_import import activate_release
from thinktrace_api.content_import.budget import read_budget
from thinktrace_api.feedback import ENGINE
from thinktrace_api.jobs.queue import DELETE_FILES, EVALUATE_SESSION, FINALIZE_RECORDING
from thinktrace_api.models import (
    Attempt,
    AudioClip,
    AuditEntry,
    ClipReport,
    ClipReview,
    CodeSnapshot,
    ContentRelease,
    DailyActivity,
    Evaluation,
    FeatureFlag,
    Finding,
    Job,
    Recording,
    SessionEvent,
    Transcript,
    TranscriptSegment,
    User,
)
from thinktrace_api.viewer import Viewer

__all__ = ["ada", "content", "learners"]  # fixtures, used by name
pytestmark = pytest.mark.anyio

REPO_ROOT = Path(__file__).resolve().parents[3]
SECRET = "PRIVATE-WORDS"


@pytest.fixture
async def owner(connection: AsyncConnection, session: AsyncSession, content: Seeded) -> AsyncIterator[Learner]:
    admin = f.user(role="admin", email="owner@example.com")
    await f.add(session, admin)
    viewer = Viewer(user_id=admin.id, email=admin.email, role="admin")
    async with client_for(build_app(connection, viewer=viewer)) as client:
        yield Learner(client, admin)


async def actions(session: AsyncSession) -> list[str]:
    return list(await session.scalars(select(AuditEntry.action).order_by(AuditEntry.created_at, AuditEntry.id)))


def admin_routes(app: FastAPI) -> list[tuple[str, str]]:
    return [
        (method.upper(), path)
        for path, methods in app.openapi()["paths"].items()
        if path.startswith(f"{V1}/admin/")
        for method in methods
    ]


def filled(path: str, release_id: uuid.UUID) -> str:
    """A path with ids that exist where a page could have them."""
    known = {
        "release_id": str(release_id),
        "module_id": "os",
        "item_id": "os-deadlock",
        "problem_id": "pair-sum",
        "asset_id": "course-01-01",
    }
    return re.sub(r"\{(\w+)\}", lambda m: known.get(m[1], str(uuid.uuid4())), path)


# --- who may use it, and what it never shows ------------------------------------------------


async def test_every_admin_route_is_for_admins_only(connection: AsyncConnection, ada: Learner, content: Seeded) -> None:
    app = build_app(connection)
    routes = admin_routes(app)
    assert len(routes) >= 24
    async with client_for(app) as stranger:
        visitor = Learner(stranger, ada.user)
        for method, path in routes:
            url = filled(path, content.release_id).removeprefix(V1)
            assert (await visitor.send(method, url, {})).status_code == 401, (method, path)
            refused = await ada.send(method, url, {})
            assert (refused.status_code, refused.json()["error"]["code"]) == (403, "admin_only"), (method, path)


async def test_every_admin_route_waits_for_the_second_step(
    connection: AsyncConnection, owner: Learner, content: Seeded
) -> None:
    waiting = Viewer(user_id=owner.user.id, email=owner.user.email, role="admin", second_step="needed")
    app = build_app(connection, viewer=waiting)
    async with client_for(app) as client:
        for method, path in admin_routes(app):
            url = filled(path, content.release_id).removeprefix(V1)
            refused = await Learner(client, owner.user).send(method, url, {})
            assert (refused.status_code, refused.json()["error"]["code"]) == (403, "second_step_needed"), (method, path)


async def _private_work(session: AsyncSession, user: User, release_id: uuid.UUID) -> None:
    """A learner's work with the same words wherever words can be."""
    practice = f.practice_session(user.id, release_id, status="review_ready", duration_ms=60_000)
    answer = Attempt(
        user_id=user.id,
        release_id=release_id,
        module_id="os",
        item_id="os-deadlock",
        answer_mode="typed",
        answer_text=SECRET,
        response={"code": SECRET},
        rating=2,
    )
    await f.add(session, practice, answer, DailyActivity(user_id=user.id, day=now().date(), minutes=5))
    recording = Recording(
        user_id=user.id, session_id=practice.id, mime="audio/webm", status="final", storage_key=f"recordings/{SECRET}"
    )
    evaluation = Evaluation(session_id=practice.id, engine=ENGINE, input_digest="d", output={"text": SECRET})
    await f.add(
        session,
        recording,
        evaluation,
        CodeSnapshot(session_id=practice.id, revision=1, source=SECRET, sha256="0" * 64, t_ms=1),
        SessionEvent(
            id=uuid.uuid4(),
            session_id=practice.id,
            digest="d",
            seq=1,
            t_ms=1,
            type="candidate.note",
            payload={"text": SECRET},
        ),
        Job(
            kind=EVALUATE_SESSION,
            status="failed",
            user_id=user.id,
            payload={"session_id": SECRET},
            result={"x": SECRET},
        ),
    )
    transcript = Transcript(recording_id=recording.id, revision=1, source="asr")
    await f.add(
        session,
        transcript,
        Finding(
            evaluation_id=evaluation.id,
            position=0,
            criterion_id="testing",
            kind="observed-gap",
            level="partly",
            evidence=[{"kind": "quote", "quote": SECRET}],
            explanation=f"You said {SECRET}",
            dispute_status="open",
            dispute_reason="I did test it.",
        ),
    )
    await f.add(
        session,
        TranscriptSegment(transcript_id=transcript.id, start_ms=0, end_ms=1, text=SECRET),
    )


async def test_no_admin_page_shows_a_learners_work(
    owner: Learner, ada: Learner, session: AsyncSession, content: Seeded, connection: AsyncConnection
) -> None:
    await _private_work(session, ada.user, content.release_id)
    seen = 0
    for method, path in admin_routes(build_app(connection)):
        if method != "GET":
            continue
        response = await owner.client.get(filled(path, content.release_id))
        assert response.status_code == 200, (path, response.text)
        assert SECRET not in response.text, path
        # Only the list of accounts says who somebody is.
        if not path.endswith("/users"):
            assert ada.user.email not in response.text, path
            assert str(ada.user.id) not in response.text, path
        seen += 1
    assert seen >= 15


# --- overview and numbers -------------------------------------------------------------------


async def test_overview_and_statistics_count_the_work(
    owner: Learner, ada: Learner, session: AsyncSession, content: Seeded
) -> None:
    await _private_work(session, ada.user, content.release_id)
    found = await owner.get("/admin/overview")
    assert (found["users"], found["new_users"], found["active_users"]) == (2, 2, 1)
    assert (found["failed_jobs"], found["open_disputes"], found["reported_clips"]) == (1, 1, 0)
    assert (found["worker"], found["worker_seen_at"]) == ("stopped", None)
    assert found["release"]["id"] == str(content.release_id)
    assert len(found["days"]) == 14
    server = (await owner.get("/admin/overview"))["server"]  # the first answer is now counted
    assert server["answers"] >= 1 and server["failed"] == 0 and server["memory_mb"] > 0
    assert server["p50_ms"] <= server["p95_ms"] <= server["slowest_ms"]
    assert (found["days"][-1]["sessions"], found["days"][-1]["attempts"]) == (1, 1)

    stats = await owner.get("/admin/sessions/stats?days=7")
    assert stats["modes"] == [{"mode": "practice", "started": 1, "finished": 1, "solved": 0, "average_minutes": 1.0}]
    assert [(m["module_id"], m["attempts"], m["average_rating"]) for m in stats["modules"]] == [("os", 1, 2.0)]
    assert [
        (c["criterion_id"], c["found"], c["partly"], c["conflict"], c["not_observed"]) for c in stats["feedback"]
    ] == [("testing", 0, 1, 0, 0)]


# --- content --------------------------------------------------------------------------------


async def test_activate_and_go_back(owner: Learner, session: AsyncSession, content: Seeded) -> None:
    staged = await seed_content(session, status="staged", title_suffix=" (new)")
    for target, title in ((staged, "Pair Sum (new)"), (content, "Pair Sum")):
        done = await owner.send("POST", f"/admin/content/releases/{target.release_id}/activate")
        assert (done.status_code, done.json()["status"]) == (200, "active")
        assert (await owner.get("/problems/pair-sum"))["title"] == title
    # Again changes nothing, and is not written down as a change.
    await owner.send("POST", f"/admin/content/releases/{content.release_id}/activate")
    releases = {r["id"]: r["status"] for r in await owner.get("/admin/content/releases")}
    assert releases == {str(content.release_id): "active", str(staged.release_id): "retired"}
    assert await actions(session) == ["admin.release_activated"] * 2
    assert (await owner.send("POST", f"/admin/content/releases/{uuid.uuid4()}/activate")).status_code == 404


async def test_browse_what_a_release_holds(owner: Learner, content: Seeded) -> None:
    root = f"/admin/content/releases/{content.release_id}"
    assert {m["id"]: m["item_count"] for m in await owner.get(f"{root}/modules")}["os"] == 3
    page = await owner.get(f"{root}/items?module=os&q=deadlock")
    assert [i["id"] for i in page["items"]] == ["os-deadlock"]
    assert (await owner.get(f"{root}/modules/os/items/os-deadlock"))["body"] != {}
    problems = {p["id"]: p for p in await owner.get(f"{root}/problems")}
    assert (problems["pair-sum"]["visible_tests"], problems["pair-sum"]["hidden_tests"]) == (1, 1)
    detail = await owner.get(f"{root}/problems/pair-sum")
    assert [t["visible"] for t in detail["tests"]] == [True, False]
    assert detail["rubric"] is not None
    for missing in ("modules/os/items/nothing", "problems/nothing"):
        await owner.get(f"{root}/{missing}", 404)
    await owner.get(f"/admin/content/releases/{uuid.uuid4()}/items", 404)


# --- clips ----------------------------------------------------------------------------------


async def test_a_review_survives_a_new_release(owner: Learner, session: AsyncSession) -> None:
    body = {"status": "retake_wanted", "note": "  Says 'and' twice.  "}
    saved = (await owner.send("PATCH", "/admin/clips/course-01-01", body)).json()
    assert (saved["review"]["status"], saved["review"]["note"]) == ("retake_wanted", "Says 'and' twice.")
    newer = await seed_content(session, status="staged")
    await activate_release(session, newer.release_id)
    page = await owner.get("/admin/clips?review=retake_wanted")
    assert [(c["asset_id"], c["review"]["note"]) for c in page["items"]] == [("course-01-01", "Says 'and' twice.")]
    exported = await owner.get("/admin/clips/export?review=retake_wanted")
    assert [(c["asset_id"], c["sha256"], c["display_text"]) for c in exported["clips"]] == [
        ("course-01-01", "ab" * 32, "Welcome to the first chapter.")
    ]
    assert await actions(session) == ["admin.clip_reviewed"]
    assert (await owner.send("PATCH", "/admin/clips/nothing", body)).status_code == 404
    assert (await owner.send("PATCH", "/admin/clips/course-01-01", {"status": "great"})).status_code == 422


async def test_what_needs_listening(owner: Learner, ada: Learner, session: AsyncSession, content: Seeded) -> None:
    async def waiting() -> list[str]:
        page = await owner.get("/admin/clips?needs_listening=true")
        assert (await owner.get("/admin/clips/filters"))["needs_listening"] == page["total"]
        return [c["asset_id"] for c in page["items"]]

    assert await waiting() == []
    clip = await session.get_one(AudioClip, (content.release_id, "course-01-02"))
    clip.stt_status = "REVIEW_REQUIRED"
    await session.flush()
    assert await waiting() == ["course-01-02"]
    await ada.send("POST", "/audio/course-01-01/report", {"reason": "quality"})
    assert await waiting() == ["course-01-01", "course-01-02"]
    # The clips the owner asked for come first in any list.
    named = AudioClip(
        release_id=content.release_id,
        asset_id="cc-events",
        group_id="course-01",
        position=9,
        speaker_role="candidate",
        display_text="An event loop.",
    )
    await f.add(session, named)
    assert await waiting() == ["cc-events", "course-01-01", "course-01-02"]
    # Heard, whatever was decided.
    await owner.send("PATCH", "/admin/clips/cc-events", {"status": "ok"})
    for asset_id, status in (("course-01-01", "ok"), ("course-01-02", "retake_wanted")):
        await owner.send("PATCH", f"/admin/clips/{asset_id}", {"status": status})
    assert await waiting() == []


@pytest.mark.parametrize(
    ("query", "found"),
    [
        ("speaker=candidate", ["course-01-02"]),
        ("q=think+out+loud", ["course-01-02"]),
        ("group=course-01&review=unheard", ["course-01-01", "course-01-02"]),
        ("category=course&stt=PASS", []),
    ],
)
async def test_clip_filters(owner: Learner, query: str, found: list[str]) -> None:
    assert [c["asset_id"] for c in (await owner.get(f"/admin/clips?{query}"))["items"]] == found


async def test_reports_are_grouped_by_clip_and_answered_together(
    owner: Learner, learners: Any, session: AsyncSession
) -> None:
    first, second = await learners(), await learners()
    report = "/audio/course-01-01/report"
    assert (await first.send("POST", report, {"reason": "quality"})).status_code == 201
    assert (await first.send("POST", report, {"reason": "wrong_word", "note": "Says 'fist'."})).status_code == 201
    assert (await second.send("POST", report, {"reason": "other"})).status_code == 201
    assert (await second.send("POST", "/audio/nothing/report", {"reason": "other"})).status_code == 404
    assert (await second.send("POST", report, {"reason": "boring"})).status_code == 422

    (clip,) = (await owner.get("/admin/clip-reports"))["items"]
    assert (clip["asset_id"], clip["display_text"]) == ("course-01-01", "Welcome to the first chapter.")
    assert sorted((r["reason"], r["note"]) for r in clip["reports"]) == [
        ("other", None),
        ("wrong_word", "Says 'fist'."),
    ]
    done = await owner.send("PATCH", "/admin/clip-reports/course-01-01", {"status": "resolved"})
    assert done.json() == {"asset_id": "course-01-01", "answered": 2}
    assert (await owner.get("/admin/clip-reports"))["total"] == 0
    assert (await owner.get("/admin/clip-reports?status=resolved"))["total"] == 1
    assert (await owner.send("PATCH", "/admin/clip-reports/course-01-01", {"status": "resolved"})).status_code == 404
    # Someone can report it again later.
    assert (await first.send("POST", report, {"reason": "quality"})).status_code == 201
    assert len(list(await session.scalars(select(ClipReport)))) == 3
    assert await actions(session) == ["admin.clip_reports_answered"]


async def test_reporting_a_clip_needs_sign_in(connection: AsyncConnection, content: Seeded, ada: Learner) -> None:
    async with client_for(build_app(connection)) as client:
        answer = await Learner(client, ada.user).send("POST", "/audio/course-01-01/report", {"reason": "other"})
    assert answer.status_code == 401


# --- budget ---------------------------------------------------------------------------------


async def test_the_budget_is_what_the_files_said(owner: Learner, session: AsyncSession, content: Seeded) -> None:
    assert await owner.get("/admin/budget") == {"budget": None}
    release = await session.get_one(ContentRelease, content.release_id)
    release.audio_budget = read_budget(REPO_ROOT)
    await session.flush()
    budget = (await owner.get("/admin/budget"))["budget"]
    inventory = json.loads((REPO_ROOT / "content/audio/expansion/inventory.json").read_text())
    assert (budget["cap"], budget["reserve"]) == (inventory["approval"]["max_credits"], inventory["reserve_credits"])
    assert budget["categories"] == inventory["ceilings"]
    assert 0 < budget["used"] <= budget["cap"]
    assert budget["as_of"].startswith("Current state (")


def test_a_missing_or_broken_budget_is_not_a_budget(tmp_path: Path) -> None:
    assert read_budget(tmp_path) is None
    folder = tmp_path / "content/audio/expansion"
    folder.mkdir(parents=True)
    (folder / "inventory.json").write_text("[]")
    assert read_budget(tmp_path) is None
    (folder / "inventory.json").write_text(
        json.dumps({"ceilings": {"course": 5}, "approval": {"max_credits": 9}, "reserve_credits": 1})
    )
    assert read_budget(tmp_path) == {
        "cap": 9,
        "reserve": 1,
        "used": None,
        "categories": {"course": 5},
        "as_of": None,
        "status": [],
    }


# --- disputes, users ------------------------------------------------------------------------


async def test_answering_a_dispute(owner: Learner, ada: Learner, session: AsyncSession, content: Seeded) -> None:
    await _private_work(session, ada.user, content.release_id)
    (found,) = (await owner.get("/admin/disputes"))["items"]
    assert (found["problem_title"], found["level"], found["reason"]) == ("Pair Sum", "partly", "I did test it.")
    path = f"/admin/disputes/{found['finding_id']}"
    assert (await owner.send("PATCH", path, {"status": "accepted"})).json()["status"] == "accepted"
    assert (await owner.get("/admin/disputes"))["total"] == 0
    # The learner's dashboard no longer counts it, and they cannot open it again.
    assert (await ada.get("/dashboard/skills"))["skills"] == []
    again = await ada.send("POST", f"/findings/{found['finding_id']}/dispute", {"reason": "More"})
    assert again.status_code == 409
    assert await actions(session) == ["admin.dispute_answered"]
    assert (await owner.send("PATCH", f"/admin/disputes/{uuid.uuid4()}", {"status": "accepted"})).status_code == 404


async def test_resend_verification(owner: Learner, ada: Learner, session: AsyncSession) -> None:
    ada.user.email_verified_at = None
    await session.flush()
    path = f"/admin/users/{ada.user.id}/resend-verification"
    assert (await owner.send("POST", path)).status_code == 202
    ada.user.email_verified_at = now()
    await session.flush()
    assert (await owner.send("POST", path)).status_code == 409
    assert await actions(session) == ["admin.verification_resent"]


# --- jobs -----------------------------------------------------------------------------------


async def _recording_job(session: AsyncSession, user: User, release_id: uuid.UUID) -> tuple[Recording, Job]:
    practice = f.practice_session(user.id, release_id, status="recorded")
    await f.add(session, practice)
    recording = Recording(user_id=user.id, session_id=practice.id, mime="audio/webm", status="processing")
    await f.add(session, recording)
    job = Job(kind=FINALIZE_RECORDING, user_id=user.id, payload={"recording_id": str(recording.id)})
    await f.add(session, job)
    return recording, job


async def test_cancel_and_retry_a_job(owner: Learner, ada: Learner, session: AsyncSession, content: Seeded) -> None:
    recording, job = await _recording_job(session, ada.user, content.release_id)
    listed = await owner.get("/admin/jobs?kind=recording.finalize")
    assert (listed["total"], listed["counts"]["queued"]) == (1, 1)
    assert "payload" not in listed["items"][0]
    assert (await owner.send("POST", f"/admin/jobs/{job.id}/retry")).status_code == 409
    cancelled = (await owner.send("POST", f"/admin/jobs/{job.id}/cancel")).json()
    assert (cancelled["status"], cancelled["can_retry"], cancelled["can_cancel"]) == ("cancelled", True, False)
    await session.refresh(recording)
    assert (recording.status, recording.failure) == ("failed", "processing_failed")
    assert (await owner.send("POST", f"/admin/jobs/{job.id}/cancel")).status_code == 409
    queued = (await owner.send("POST", f"/admin/jobs/{job.id}/retry")).json()
    assert (queued["status"], queued["attempts"]) == ("queued", 0)
    await session.refresh(recording)
    assert (recording.status, recording.failure) == ("processing", None)
    assert await actions(session) == ["admin.job_cancelled", "admin.job_retried"]


async def test_deleting_files_cannot_be_cancelled(owner: Learner, session: AsyncSession) -> None:
    job = Job(kind=DELETE_FILES, payload={"prefix": "recordings/x/"})
    await f.add(session, job)
    refused = await owner.send("POST", f"/admin/jobs/{job.id}/cancel")
    assert (refused.status_code, refused.json()["error"]["code"]) == (409, "job_must_run")
    assert (await owner.get("/admin/jobs?status=queued"))["items"][0]["can_cancel"] is False


# --- switches -------------------------------------------------------------------------------


async def test_switches_apply_at_once(owner: Learner, ada: Learner, session: AsyncSession) -> None:
    for body in (
        {"key": "AUDIO_PUBLIC", "enabled": True},
        {"key": "SIGNUP_MODE", "value": "closed"},
        {"key": "AUDIO_TESTERS", "value": "Tester@Example.com, other@example.com"},
    ):
        answer = await owner.send("PATCH", "/admin/flags", body)
        assert answer.status_code == 200, answer.text
    flags = {x["key"]: x for x in answer.json()}
    assert (flags["AUDIO_PUBLIC"]["enabled"], flags["SIGNUP_MODE"]["value"]) == (True, "closed")
    assert flags["AUDIO_TESTERS"]["value"] == "other@example.com, tester@example.com"
    assert (flags["TRANSCRIPTION"]["changed_here"], flags["AUDIO_PUBLIC"]["changed_here"]) == (False, True)
    health = (await ada.client.get("/health")).json()["flags"]
    assert (health["audio_public"], health["signup_mode"]) == (True, "closed")
    entries = list(await session.scalars(select(AuditEntry.details).order_by(AuditEntry.created_at)))
    assert {"key": "AUDIO_PUBLIC", "from": False, "to": True} in entries
    assert "@" not in json.dumps(entries)


@pytest.mark.parametrize(
    "body",
    [
        {"key": "SIGNUP_MODE", "value": "sometimes"},
        {"key": "SIGNUP_MODE", "enabled": True},
        {"key": "AUDIO_PUBLIC"},
        {"key": "AUDIO_TESTERS", "enabled": True},
        {"key": "PAYMENTS", "enabled": True},
    ],
)
async def test_a_switch_needs_the_right_kind_of_setting(owner: Learner, body: dict[str, Any]) -> None:
    assert (await owner.send("PATCH", "/admin/flags", body)).status_code == 422


async def test_maintenance_keeps_everyone_but_admins_out(
    connection: AsyncConnection, session: AsyncSession, content: Seeded, monkeypatch: pytest.MonkeyPatch
) -> None:
    password = "a long practice passphrase"
    app = build_app(connection)
    async with client_for(app) as first, client_for(app) as second:
        people = []
        for client, name in ((first, "Owner"), (second, "Learner")):
            person = Learner(client, f.user())
            joined = await person.send(
                "POST",
                "/auth/register",
                {
                    "email": f"{name}@example.com",
                    "password": password,
                    "display_name": name,
                    "terms_version": "2026-12-22",
                },
            )
            assert joined.status_code == 201, joined.text
            person.token = ""
            people.append(person)
        owner, learner = people
        account = await session.scalar(select(User).where(User.email == "owner@example.com"))
        assert account is not None
        account.role = "admin"
        await session.flush()

        assert (await learner.client.get(f"{V1}/problems")).status_code == 200
        switched = await owner.send("PATCH", "/admin/flags", {"key": "MAINTENANCE", "enabled": True})
        assert switched.status_code == 200, switched.text
        closed = await learner.client.get(f"{V1}/problems")
        assert (closed.status_code, closed.json()["error"]["code"]) == (503, "maintenance")
        assert closed.json()["error"]["retryable"] is True
        assert closed.headers["retry-after"] == "300"
        assert (await learner.client.get(f"{V1}/auth/me")).status_code == 200
        assert (await learner.client.get("/health")).json()["flags"]["maintenance"] is True
        assert (await owner.client.get(f"{V1}/problems")).status_code == 200
        await owner.send("PATCH", "/admin/flags", {"key": "MAINTENANCE", "enabled": False})
        assert (await learner.client.get(f"{V1}/problems")).status_code == 200

        # Another process notices by itself, soon.
        row = await session.get_one(FeatureFlag, "MAINTENANCE")
        await session.refresh(row)
        row.enabled = True
        await session.flush()
        assert (await learner.client.get(f"{V1}/problems")).status_code == 200
        later = maintenance.clock() + maintenance.CHECK_EVERY_SECONDS
        monkeypatch.setattr(maintenance, "clock", lambda: later)
        assert (await learner.client.get(f"{V1}/problems")).status_code == 503


async def test_the_audit_log_can_be_searched(owner: Learner, session: AsyncSession) -> None:
    await owner.send("PATCH", "/admin/clips/course-01-01", {"status": "ok"})
    await owner.send("PATCH", "/admin/flags", {"key": "AUDIO_PUBLIC", "enabled": False})
    await f.add(session, AuditEntry(action="auth.login_failed", created_at=now() - timedelta(days=1)))
    page = await owner.get("/admin/audit")
    assert [x["action"] for x in page["items"]] == ["admin.flag_changed", "admin.clip_reviewed", "auth.login_failed"]
    assert page["items"][0]["actor_email"] == "owner@example.com"
    assert (await owner.get("/admin/audit?action=auth."))["total"] == 1
    assert (await owner.get("/admin/audit?target_id=course-01-01"))["items"][0]["details"] == {
        "from": "unheard",
        "to": "ok",
    }
    assert await session.get(ClipReview, "course-01-01") is not None
