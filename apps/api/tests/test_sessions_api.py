"""The Sessions API (Step 9): create, list, read, record events, finish and delete, plus the
learner's progress in the problem catalog.

The seeded release has pair-sum with one visible test (example-1) and one hidden test
(edge-1); each test adds a debugging challenge for pair-sum where it needs one.
"""

from __future__ import annotations

import hashlib
import uuid
import zoneinfo
from collections import Counter
from collections.abc import AsyncIterator, Callable
from typing import Any

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from tests import factories as f
from tests.conftest import client_for
from tests.content_seed import V1, Seeded, build_app, seed_content
from thinktrace_api.models import CodeSnapshot, DailyActivity, PracticeSession, Run, SessionEvent, User, UserSettings
from thinktrace_api.viewer import Viewer

pytestmark = pytest.mark.anyio

STARTER = "def pair_sum(nums, target):\n    pass\n"
SOLVED = "def pair_sum(values, target):\n    return [0, 1]\n"


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


class Learner:
    """A signed-in learner's browser: a client, its CSRF token, and an event numbering."""

    def __init__(self, client: AsyncClient, user: User) -> None:
        self.client = client
        self.user = user
        self.token = ""

    async def send(self, method: str, path: str, body: Any = None) -> Response:
        if not self.token:
            self.token = (await self.client.get(f"{V1}/auth/csrf")).json()["csrf_token"]
        return await self.client.request(method, V1 + path, json=body, headers={"X-CSRF-Token": self.token})

    async def get(self, path: str, status: int = 200) -> Any:
        response = await self.client.get(V1 + path)
        assert response.status_code == status, response.text
        return response.json()

    async def start(self, problem_id: str = "pair-sum", mode: str = "practice", **settings: Any) -> dict[str, Any]:
        response = await self.send("POST", "/sessions", {"problem_id": problem_id, "mode": mode, "settings": settings})
        assert response.status_code == 201, response.text
        session: dict[str, Any] = response.json()
        return session

    async def post_events(self, session_id: str, events: list[dict[str, Any]], status: int = 200) -> Any:
        response = await self.send("POST", f"/sessions/{session_id}/events", {"events": events})
        assert response.status_code == status, response.text
        return response.json()


def event(seq: int, event_type: str, payload: dict[str, Any], t_ms: int | None = None) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "event_id": str(uuid.uuid4()),
        "seq": seq,
        "t_ms": seq * 1000 if t_ms is None else t_ms,
        "type": event_type,
        "payload": payload,
    }


def started(seq: int = 1, mode: str = "practice", problem_id: str = "pair-sum") -> dict[str, Any]:
    payload = {"mode": mode, "problem_id": problem_id, "problem_version": 1, "language": "python"}
    return event(seq, "session.started", payload, t_ms=0)


def snapshot(seq: int, revision: int, source: str, reason: str = "edit") -> dict[str, Any]:
    payload = {"language": "python", "source": source, "revision": revision, "sha256": sha(source), "reason": reason}
    return event(seq, "code.snapshot", payload)


def case(case_id: str, status: str = "pass") -> dict[str, Any]:
    return {
        "case_id": case_id,
        "status": status,
        "got": "[0, 1]",
        "expected": "[0, 1]",
        "stdout": "",
        "error": None,
        "note": None,
        "elapsed_ms": 1,
    }


def completed(seq: int, run_id: str, kind: str, cases: list[dict[str, Any]], revision: int = 1) -> dict[str, Any]:
    passed = sum(1 for c in cases if c["status"] == "pass")
    payload = {
        "run_id": run_id,
        "kind": kind,
        "revision": revision,
        "status": "pass" if passed == len(cases) else "fail",
        "passed": passed,
        "total": len(cases),
        "cases": cases,
        "stdout": "",
        "error": None,
        "output_truncated": False,
        "elapsed_ms": 12,
        "runner_version": "1+pyodide.314.0.8",
    }
    return event(seq, "run.completed", payload)


def note(seq: int, text: str, note_id: str = "notes", t_ms: int | None = None) -> dict[str, Any]:
    return event(seq, "candidate.note", {"note_id": note_id, "text": text, "source": "typed"}, t_ms)


def hint(seq: int, hint_id: str, level: int) -> dict[str, Any]:
    return event(seq, "hint.revealed", {"hint_id": hint_id, "level": level})


@pytest.fixture
async def content(session: AsyncSession) -> Seeded:
    return await seed_content(session)


@pytest.fixture
async def debuggable(session: AsyncSession, content: Seeded) -> None:
    await f.add(
        session,
        f.item(
            content.release_id,
            "self-pair",
            "debugging",
            kind="challenge",
            position=1,
            title="Pair sum that pairs a value with itself",
            problem_id="pair-sum",
            body={"buggy_code": "def pair_sum(nums, target):\n    return [0, 0]\n", "fixed_code": "SECRET-FIX"},
        ),
    )


@pytest.fixture
async def learners(
    connection: AsyncConnection, session: AsyncSession, content: Seeded
) -> AsyncIterator[Callable[[], Any]]:
    clients: list[AsyncClient] = []

    async def make() -> Learner:
        user = f.user()
        await f.add(session, user)
        await f.add(session, UserSettings(user_id=user.id, timezone="Asia/Tokyo"))
        viewer = Viewer(user_id=user.id, email=user.email, role="learner")
        client = client_for(build_app(connection, viewer=viewer))
        await client.__aenter__()
        clients.append(client)
        return Learner(client, user)

    yield make
    for client in clients:
        await client.__aexit__(None, None, None)


@pytest.fixture
async def ada(learners: Callable[[], Any]) -> Learner:
    learner: Learner = await learners()
    return learner


# --- creating and reading -------------------------------------------------------------------


async def test_starting_a_session_needs_sign_in(connection: AsyncConnection, content: Seeded) -> None:
    async with client_for(build_app(connection)) as client:
        token = (await client.get(f"{V1}/auth/csrf")).json()["csrf_token"]
        response = await client.post(
            f"{V1}/sessions", json={"problem_id": "pair-sum", "mode": "practice"}, headers={"X-CSRF-Token": token}
        )
    assert response.status_code == 401


async def test_starting_a_session_needs_the_csrf_token(ada: Learner) -> None:
    response = await ada.client.post(f"{V1}/sessions", json={"problem_id": "pair-sum", "mode": "practice"})
    assert response.status_code == 403


@pytest.mark.parametrize("mode", ["text", "mic", "both"])
async def test_a_session_keeps_how_the_learner_answers(ada: Learner, mode: str) -> None:
    created = await ada.start(answer_mode=mode)
    assert (await ada.get(f"/sessions/{created['id']}"))["settings"]["answer_mode"] == mode


async def test_stored_settings_can_be_read_by_the_version_before_and_after(ada: Learner, session: AsyncSession) -> None:
    created = await ada.start(follow_ups="deep")
    stored = await session.get_one(PracticeSession, uuid.UUID(created["id"]))
    # Versions up to 0.9.0 refuse any other key, and with it the learner's whole list of sessions.
    assert set(stored.settings) == {"answer_mode", "timer_minutes", "max_hint_level", "challenge_id"}
    assert stored.follow_ups == "deep"
    stored.settings = {**stored.settings, "something_newer": True}
    await session.flush()
    assert (await ada.get(f"/sessions/{created['id']}"))["settings"]["follow_ups"] == "deep"


async def test_a_new_session_is_active_with_its_settings(ada: Learner) -> None:
    created = await ada.start(timer_minutes=25, max_hint_level=1)
    assert created["status"] == "active"
    assert created["problem_title"] == "Pair Sum"
    assert created["started_at"] is not None
    assert created["settings"] == {
        "answer_mode": "text",
        "timer_minutes": 25,
        "max_hint_level": 1,
        "follow_ups": None,
        "challenge_id": None,
    }
    detail = await ada.get(f"/sessions/{created['id']}")
    assert detail["starting_code"] == f.problem(uuid.uuid4()).starter_code
    assert detail["function_name"] == "pair_sum"
    assert detail["resume"] == {
        "last_seq": 0,
        "last_t_ms": 0,
        "code": None,
        "notes": {},
        "hints_revealed": [],
        "interview_steps": [],
        "mic": {"last_segment_no": 0, "open": None},
    }


@pytest.mark.parametrize(
    ("body", "status", "code"),
    [
        ({"problem_id": "no-such-problem", "mode": "practice"}, 404, "problem_not_found"),
        ({"problem_id": "pair-sum", "mode": "simulator"}, 422, "no_simulator"),
        ({"problem_id": "pair-sum", "mode": "practice", "settings": {"answer_mode": "video"}}, 422, "validation_error"),
        ({"problem_id": "pair-sum", "mode": "practice", "settings": {"timer_minutes": 2}}, 422, "validation_error"),
        ({"problem_id": "pair-sum", "mode": "practice", "settings": {"surprise": True}}, 422, "validation_error"),
        ({"problem_id": "pair-sum", "mode": "debug"}, 422, "no_debug_version"),
    ],
)
async def test_bad_session_requests_are_refused(ada: Learner, body: dict[str, Any], status: int, code: str) -> None:
    response = await ada.send("POST", "/sessions", body)
    assert response.status_code == status, response.text
    assert response.json()["error"]["code"] == code


async def test_a_debug_session_starts_from_the_buggy_code(ada: Learner, debuggable: None) -> None:
    created = await ada.start(mode="debug")
    assert created["settings"]["challenge_id"] == "self-pair"
    detail = await ada.get(f"/sessions/{created['id']}")
    assert detail["starting_code"] == "def pair_sum(nums, target):\n    return [0, 0]\n"
    assert "SECRET-FIX" not in str(detail)
    refused = await ada.send(
        "POST", "/sessions", {"problem_id": "pair-sum", "mode": "debug", "settings": {"challenge_id": "greedy-coins"}}
    )
    assert refused.json()["error"]["code"] == "unknown_challenge"


async def test_a_challenge_is_ignored_outside_debug_mode(ada: Learner, debuggable: None) -> None:
    created = await ada.start(challenge_id="self-pair")
    assert created["settings"]["challenge_id"] is None


async def test_other_learners_sessions_are_not_found(learners: Callable[[], Any]) -> None:
    ada, bo = await learners(), await learners()
    created = await ada.start()
    sid = created["id"]
    for path in (f"/sessions/{sid}", f"/sessions/{sid}/events"):
        body = await bo.get(path, 404)
        assert body["error"]["code"] == "session_not_found"
    assert (await bo.send("POST", f"/sessions/{sid}/events", {"events": [started()]})).status_code == 404
    assert (await bo.send("POST", f"/sessions/{sid}/finish", {"last_seq": 0})).status_code == 404
    assert (await bo.send("DELETE", f"/sessions/{sid}")).status_code == 404
    assert (await bo.get("/sessions"))["total"] == 0


async def test_sessions_are_listed_newest_first_and_can_be_filtered(ada: Learner) -> None:
    first = await ada.start()
    second = await ada.start(problem_id="all-subsets")
    await ada.post_events(first["id"], [started()])
    assert (await ada.send("POST", f"/sessions/{first['id']}/finish", {"last_seq": 1})).status_code == 200
    everything = await ada.get("/sessions")
    assert [s["id"] for s in everything["items"]] == [second["id"], first["id"]]
    assert everything["total"] == 2
    assert [s["id"] for s in (await ada.get("/sessions?status=active"))["items"]] == [second["id"]]
    assert [s["id"] for s in (await ada.get("/sessions?status=finished"))["items"]] == [first["id"]]
    assert [s["id"] for s in (await ada.get("/sessions?problem_id=all-subsets"))["items"]] == [second["id"]]
    paged = await ada.get("/sessions?page=2&page_size=1")
    assert [s["id"] for s in paged["items"]] == [first["id"]]


# --- recording events -----------------------------------------------------------------------


async def test_a_batch_is_stored_and_sending_it_again_is_safe(ada: Learner, session: AsyncSession) -> None:
    sid = (await ada.start())["id"]
    batch = [started(), snapshot(2, 1, STARTER, "start"), note(3, "map value to index")]
    result = await ada.post_events(sid, batch)
    assert result == {"stored": [1, 2, 3], "duplicates": [], "last_seq": 3, "gaps": []}
    again = await ada.post_events(sid, batch)
    assert again == {"stored": [], "duplicates": [1, 2, 3], "last_seq": 3, "gaps": []}
    count = await session.scalar(select(func.count()).where(SessionEvent.session_id == uuid.UUID(sid)))
    assert count == 3


async def test_a_conflicting_duplicate_is_409_and_stores_nothing_from_its_batch(ada: Learner) -> None:
    sid = (await ada.start())["id"]
    first = note(2, "first text")
    await ada.post_events(sid, [started(), first])
    changed = {**first, "payload": {**first["payload"], "text": "other text"}}
    body = await ada.post_events(sid, [note(3, "never stored"), changed], status=409)
    assert body["error"]["code"] == "event_conflict"
    assert body["error"]["details"] == {"conflicting_seqs": [2]}
    events = (await ada.get(f"/sessions/{sid}/events"))["events"]
    assert [e["seq"] for e in events] == [1, 2]
    assert events[1]["payload"]["text"] == "first text"


async def test_reusing_an_event_id_for_another_seq_is_a_conflict(ada: Learner) -> None:
    sid = (await ada.start())["id"]
    first = started()
    await ada.post_events(sid, [first])
    copy = {**note(2, "x"), "event_id": first["event_id"]}
    body = await ada.post_events(sid, [copy], status=409)
    assert body["error"]["details"] == {"conflicting_seqs": [2]}


async def test_an_event_id_from_another_session_is_a_conflict(ada: Learner) -> None:
    one, two = (await ada.start())["id"], (await ada.start())["id"]
    shared = started()
    await ada.post_events(one, [shared])
    body = await ada.post_events(two, [shared], status=409)
    assert body["error"]["code"] == "event_conflict"


async def test_gaps_are_reported_until_the_missing_events_arrive(ada: Learner) -> None:
    sid = (await ada.start())["id"]
    early = await ada.post_events(sid, [started(), note(4, "a"), note(5, "b"), note(8, "c")])
    assert early["gaps"] == [[2, 3], [6, 7]]
    assert early["last_seq"] == 8
    later = await ada.post_events(sid, [note(2, "d"), note(3, "e"), note(6, "f")])
    assert later["gaps"] == [[7, 7]]
    done = await ada.post_events(sid, [note(7, "g")])
    assert done["gaps"] == []


async def test_events_are_checked_against_the_contract(ada: Learner) -> None:
    sid = (await ada.start())["id"]
    bad = note(1, "x")
    bad["type"] = "note.added"
    body = await ada.post_events(sid, [bad], status=422)
    assert body["error"]["code"] == "invalid_event"
    assert body["error"]["message"] == "Event 1 (seq 1): Unknown event type 'note.added'."
    too_many = await ada.send("POST", f"/sessions/{sid}/events", {"events": [note(i, "x") for i in range(1, 202)]})
    assert too_many.status_code == 422
    empty = await ada.send("POST", f"/sessions/{sid}/events", {"events": []})
    assert empty.status_code == 422


async def test_session_started_must_match_the_session(ada: Learner) -> None:
    sid = (await ada.start())["id"]
    body = await ada.post_events(sid, [started(mode="explain_only")], status=422)
    assert body["error"]["code"] == "session_mismatch"


async def test_an_oversized_event_is_413(ada: Learner, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("thinktrace_api.sessions.events.MAX_EVENT_BYTES", 1_000)
    sid = (await ada.start())["id"]
    body = await ada.post_events(sid, [started(), note(2, "x" * 2_000)], status=413)
    assert body["error"]["code"] == "event_too_large"
    assert body["error"]["details"]["index"] == 1


async def test_snapshots_and_runs_are_stored_for_replay(ada: Learner, session: AsyncSession) -> None:
    sid = (await ada.start())["id"]
    run_id = str(uuid.uuid4())
    await ada.post_events(
        sid,
        [
            started(),
            snapshot(2, 1, STARTER, "start"),
            snapshot(3, 2, SOLVED, "run"),
            completed(4, run_id, "run", [case("example-1")], revision=2),
        ],
    )
    snapshots = (
        await session.scalars(
            select(CodeSnapshot).where(CodeSnapshot.session_id == uuid.UUID(sid)).order_by("revision")
        )
    ).all()
    assert [(s.revision, s.source, s.t_ms) for s in snapshots] == [(1, STARTER, 2000), (2, SOLVED, 3000)]
    run = await session.scalar(select(Run).where(Run.session_id == uuid.UUID(sid)))
    assert run is not None
    assert (run.client_run_id, run.kind, run.status, run.passed, run.total, run.revision) == (
        run_id,
        "run",
        "pass",
        1,
        1,
        2,
    )
    assert run.results[0]["case_id"] == "example-1"


async def test_a_submitted_run_needs_a_result_for_every_test(ada: Learner) -> None:
    sid = (await ada.start())["id"]
    await ada.post_events(sid, [started(), snapshot(2, 1, SOLVED)])
    partial = completed(3, str(uuid.uuid4()), "submit", [case("example-1")])
    body = await ada.post_events(sid, [partial], status=422)
    assert body["error"]["code"] == "incomplete_submit"
    whole = completed(3, str(uuid.uuid4()), "submit", [case("example-1"), case("edge-1", "fail")])
    await ada.post_events(sid, [whole])


async def test_two_versions_of_one_revision_conflict(ada: Learner) -> None:
    sid = (await ada.start())["id"]
    await ada.post_events(sid, [started(), snapshot(2, 1, STARTER)])
    body = await ada.post_events(sid, [snapshot(3, 1, SOLVED)], status=409)
    assert body["error"]["code"] == "revision_conflict"
    same_batch = await ada.post_events(sid, [snapshot(3, 2, SOLVED), snapshot(4, 2, STARTER)], status=409)
    assert same_batch["error"]["code"] == "revision_conflict"


async def test_one_run_cannot_be_saved_twice(ada: Learner) -> None:
    sid = (await ada.start())["id"]
    run_id = str(uuid.uuid4())
    await ada.post_events(sid, [started(), completed(2, run_id, "run", [case("example-1")])])
    body = await ada.post_events(sid, [completed(3, run_id, "run", [case("example-1")])], status=409)
    assert body["error"]["code"] == "run_conflict"


async def test_events_are_read_back_in_order_a_page_at_a_time(ada: Learner) -> None:
    sid = (await ada.start())["id"]
    sent = [started(), *(note(i, f"text {i}") for i in range(2, 6))]
    await ada.post_events(sid, list(reversed(sent)))
    first = await ada.get(f"/sessions/{sid}/events?limit=2")
    assert [e["seq"] for e in first["events"]] == [1, 2]
    assert first["next_after_seq"] == 2
    rest = await ada.get(f"/sessions/{sid}/events?after_seq=2&limit=10")
    assert [e["seq"] for e in rest["events"]] == [3, 4, 5]
    assert rest["next_after_seq"] is None
    assert rest["events"][0] == {
        **{k: sent[2][k] for k in ("event_id", "seq", "t_ms", "type", "payload")},
        "schema_version": 1,
    }


async def test_the_session_detail_has_what_a_reloaded_page_needs(ada: Learner) -> None:
    sid = (await ada.start())["id"]
    await ada.post_events(
        sid,
        [
            started(),
            snapshot(2, 1, STARTER),
            note(3, "first idea"),
            hint(4, "hint-1", 1),
            snapshot(5, 2, SOLVED),
            note(6, "second idea"),
            note(7, "a side note", note_id="aside"),
            hint(8, "hint-1", 1),
        ],
    )
    resume = (await ada.get(f"/sessions/{sid}"))["resume"]
    assert resume == {
        "last_seq": 8,
        "last_t_ms": 8000,
        "code": {"revision": 2, "source": SOLVED, "sha256": sha(SOLVED)},
        "notes": {"notes": "second idea", "aside": "a side note"},
        "hints_revealed": ["hint-1"],
        "interview_steps": [],
        "mic": {"last_segment_no": 0, "open": None},
    }


# --- finishing and deleting -----------------------------------------------------------------


async def test_finishing_needs_every_event(ada: Learner) -> None:
    sid = (await ada.start())["id"]
    await ada.post_events(sid, [started(), note(3, "x")])
    response = await ada.send("POST", f"/sessions/{sid}/finish", {"last_seq": 3})
    assert response.status_code == 409
    error = response.json()["error"]
    assert error["code"] == "events_missing"
    assert error["details"] == {"last_seq": 3, "gaps": [[2, 2]]}
    await ada.post_events(sid, [note(2, "y")])
    late = await ada.send("POST", f"/sessions/{sid}/finish", {"last_seq": 5})
    assert late.json()["error"]["details"] == {"last_seq": 3, "gaps": [[4, 5]]}
    stale = await ada.send("POST", f"/sessions/{sid}/finish", {"last_seq": 2})
    assert stale.status_code == 409


async def test_finishing_fills_in_the_summary_and_counts_the_day(ada: Learner, session: AsyncSession) -> None:
    sid = (await ada.start())["id"]
    run_id = str(uuid.uuid4())
    await ada.post_events(
        sid,
        [
            started(),
            snapshot(2, 1, STARTER),
            completed(3, str(uuid.uuid4()), "run", [case("example-1", "fail")]),
            hint(4, "hint-1", 1),
            snapshot(5, 2, SOLVED),
            completed(6, run_id, "submit", [case("example-1"), case("edge-1")], revision=2),
            event(7, "session.submitted", {"revision": 2, "sha256": sha(SOLVED), "run_id": run_id}),
            event(8, "session.ended", {"reason": "finished"}, t_ms=150_000),
        ],
    )
    response = await ada.send("POST", f"/sessions/{sid}/finish", {"last_seq": 8})
    assert response.status_code == 200, response.text
    finished = response.json()
    assert finished["status"] == "review_ready"
    assert finished["duration_ms"] == 150_000
    assert finished["submitted"] is True
    assert finished["ended_at"] is not None
    assert finished["result_summary"] == {
        "runs": 1,
        "submits": 1,
        "solved": True,
        "last_submit": {"status": "pass", "passed": 2, "total": 2, "revision": 2},
        "hints_revealed": 1,
        "interview": None,
    }
    row = await session.get(PracticeSession, uuid.UUID(sid))
    assert row is not None
    assert (row.final_revision, row.final_sha256) == (2, sha(SOLVED))
    activity = (await session.scalars(select(DailyActivity).where(DailyActivity.user_id == ada.user.id))).all()
    assert [(a.minutes, a.sessions) for a in activity] == [(2, 1)]
    # The day is the learner's own (Asia/Tokyo), not the server's.
    assert row.ended_at is not None
    assert activity[0].day == row.ended_at.astimezone(zoneinfo.ZoneInfo("Asia/Tokyo")).date()

    again = await ada.send("POST", f"/sessions/{sid}/finish", {"last_seq": 8})
    assert again.status_code == 200
    assert again.json() == finished
    activity = (await session.scalars(select(DailyActivity).where(DailyActivity.user_id == ada.user.id))).all()
    assert [(a.minutes, a.sessions) for a in activity] == [(2, 1)]


async def test_time_away_is_not_counted_as_practice(ada: Learner, session: AsyncSession) -> None:
    minute = 60_000
    sid = (await ada.start())["id"]
    await ada.post_events(
        sid,
        [
            started(),
            note(2, "first idea", t_ms=2 * minute),
            note(3, "still reading, four minutes later", t_ms=6 * minute),
            # The tab stays open overnight. Of the time away, five minutes count.
            event(4, "session.ended", {"reason": "finished"}, t_ms=606 * minute),
        ],
    )
    response = await ada.send("POST", f"/sessions/{sid}/finish", {"last_seq": 4})
    assert response.status_code == 200, response.text
    assert response.json()["duration_ms"] == 606 * minute  # the replay keeps its real length
    [activity] = (await session.scalars(select(DailyActivity).where(DailyActivity.user_id == ada.user.id))).all()
    assert (activity.minutes, activity.sessions) == (11, 1)


async def test_a_submission_shows_while_the_session_is_still_open(ada: Learner) -> None:
    sid = (await ada.start())["id"]
    run_id = str(uuid.uuid4())
    await ada.post_events(sid, [started(), snapshot(2, 1, SOLVED)])
    assert (await ada.send("GET", f"/sessions/{sid}")).json()["submitted"] is False
    await ada.post_events(
        sid,
        [
            completed(3, run_id, "submit", [case("example-1"), case("edge-1")]),
            event(4, "session.submitted", {"revision": 1, "sha256": sha(SOLVED), "run_id": run_id}),
        ],
    )
    detail = (await ada.send("GET", f"/sessions/{sid}")).json()
    assert detail["status"] == "active"
    assert detail["submitted"] is True


async def test_an_ended_session_takes_resent_events_but_no_new_ones(ada: Learner) -> None:
    sid = (await ada.start())["id"]
    batch = [started()]
    await ada.post_events(sid, batch)
    await ada.send("POST", f"/sessions/{sid}/finish", {"last_seq": 1})
    again = await ada.post_events(sid, batch)
    assert again["duplicates"] == [1]
    body = await ada.post_events(sid, [note(2, "late")], status=409)
    assert body["error"]["code"] == "session_not_active"


async def test_deleting_a_session_removes_everything_in_it(ada: Learner, session: AsyncSession) -> None:
    sid = (await ada.start())["id"]
    await ada.post_events(sid, [started(), snapshot(2, 1, STARTER)])
    response = await ada.send("DELETE", f"/sessions/{sid}")
    assert response.status_code == 204
    await ada.get(f"/sessions/{sid}", 404)
    remaining = await session.scalar(select(func.count()).where(SessionEvent.session_id == uuid.UUID(sid)))
    assert remaining == 0
    assert await session.scalar(select(func.count()).where(CodeSnapshot.session_id == uuid.UUID(sid))) == 0


async def test_the_judge_bundle_opens_for_a_session_started_here(ada: Learner) -> None:
    sid = (await ada.start())["id"]
    bundle = await ada.get(f"/problems/pair-sum/judge-bundle?session_id={sid}")
    assert [t["case_id"] for t in bundle["tests"]] == ["example-1", "edge-1"]
    await ada.post_events(sid, [started()])
    await ada.send("POST", f"/sessions/{sid}/finish", {"last_seq": 1})
    closed = await ada.get(f"/problems/pair-sum/judge-bundle?session_id={sid}", 403)
    assert closed["error"]["code"] == "no_active_session"


# --- the catalog ----------------------------------------------------------------------------


async def test_the_catalog_shows_modes_and_estimated_times(connection: AsyncConnection, debuggable: None) -> None:
    async with client_for(build_app(connection)) as client:
        items = (await client.get(f"{V1}/problems")).json()["items"]
        by_id = {item["id"]: item for item in items}
        assert by_id["pair-sum"]["modes"] == ["practice", "explain_only", "debug"]
        assert by_id["all-subsets"]["modes"] == ["practice", "explain_only"]
        assert [by_id[p]["estimated_minutes"] for p in ("pair-sum", "all-subsets", "word-ladder")] == [15, 25, 40]
        assert all(item["progress"] is None for item in items)
        listed = (await client.get(f"{V1}/problems?difficulty=easy")).json()
        by_topic = Counter(t for item in items for t in set(item["topics"]))
        shared = sorted((t for t, problems in by_topic.items() if problems > 1), key=str.casefold)
        assert listed["topics"] == shared
        assert 0 < len(shared) < len(by_topic)
        assert listed["difficulties"] == [
            d for d in ("easy", "medium", "hard") if d in {i["difficulty"] for i in items}
        ]
        debug_only = (await client.get(f"{V1}/problems?mode=debug")).json()
        assert [item["id"] for item in debug_only["items"]] == ["pair-sum"]
        assert debug_only["total"] == 1
        detail = (await client.get(f"{V1}/problems/pair-sum")).json()
        assert detail["debug_challenges"] == [{"id": "self-pair", "title": "Pair sum that pairs a value with itself"}]
        assert detail["estimated_minutes"] == 15


async def test_the_catalog_shows_your_progress(learners: Callable[[], Any]) -> None:
    ada, bo = await learners(), await learners()
    open_one = await ada.start()  # pair-sum: in progress
    tried = await ada.start(problem_id="all-subsets")  # all-subsets: finished, not solved
    await ada.post_events(tried["id"], [started(problem_id="all-subsets")])
    await ada.send("POST", f"/sessions/{tried['id']}/finish", {"last_seq": 1})

    def progress(items: list[dict[str, Any]]) -> dict[str, Any]:
        return {item["id"]: item["progress"] for item in items}

    mine = progress((await ada.get("/problems"))["items"])
    assert mine["pair-sum"] == {"status": "in_progress", "active_session_id": open_one["id"], "sessions": 1}
    assert mine["all-subsets"] == {"status": "attempted", "active_session_id": None, "sessions": 1}
    assert mine["word-ladder"] is None

    await ada.post_events(
        open_one["id"],
        [started(), completed(2, str(uuid.uuid4()), "submit", [case("example-1"), case("edge-1")])],
    )
    mine = progress((await ada.get("/problems"))["items"])
    assert mine["pair-sum"]["status"] == "solved"
    assert mine["pair-sum"]["active_session_id"] == open_one["id"]
    assert all(p is None for p in progress((await bo.get("/problems"))["items"]).values())
