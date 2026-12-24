"""Feedback through the API: the job, the stored result, what it points at, and disputes."""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from tests import factories as f
from tests.conftest import ConnectionDatabase
from tests.content_seed import Seeded
from tests.test_sessions_api import (
    SOLVED,
    Learner,
    ada,
    case,
    completed,
    content,
    event,
    learners,
    note,
    snapshot,
    started,
)
from thinktrace_api.feedback import ENGINE
from thinktrace_api.jobs.queue import EVALUATE_SESSION, JobContext
from thinktrace_api.jobs.worker import Worker
from thinktrace_api.models import (
    Evaluation,
    Finding,
    Job,
    Problem,
    ProblemTest,
    Recording,
    Rubric,
    SessionEvent,
    Transcript,
    TranscriptSegment,
)

__all__ = ["ada", "content", "learners"]  # fixtures, used by name
pytestmark = pytest.mark.anyio

NOTES = (
    "Can the list contain negative numbers?\n"
    "I'll keep earlier values in a map, because each value needs one partner.\n"
    "Each value is visited once, so it is linear time and linear space."
)


@pytest.fixture(autouse=True)
async def library(session: AsyncSession, content: Seeded) -> None:
    """A full rubric, a drill and two coaching lines for pair-sum."""
    r = content.release_id
    rubric = await session.get_one(Rubric, (r, "pair-sum"))
    rubric.criteria = [
        {"id": "assumptions", "name": "Understanding the problem", "expected_facts": ["negative numbers allowed"]},
        {"id": "approach", "name": "Approach", "expected_facts": ["hash map of earlier values gives one pass"]},
        {"id": "testing", "name": "Testing", "expected_facts": ["empty list", "equal values"]},
        {"id": "new-idea", "name": "Something the rules do not know"},
    ]
    await f.add(session, f.module(r, "gym", kind="gym", title="Gym", position=8))
    await f.add(session, f.module(r, "exercises", kind="exercises", title="Exercises", position=9))
    await f.add(
        session,
        f.item(
            r,
            "ex-edge-1",
            "exercises",
            kind="exercise",
            title="Which inputs would you try?",
            problem_id="pair-sum",
            body={"kind": "edge"},
        ),
        *(
            f.item(
                r,
                f"line-{at}",
                "coaching",
                kind="feedback_line",
                title="A coaching line",
                position=at,
                problem_id=problem,
                body={
                    "criterion": "testing",
                    "kind": "unobserved",
                    "segment": None,
                    "line": f"I didn't hear a test for {problem}.",
                },
            )
            for at, problem in enumerate(("all-subsets", "pair-sum"))
        ),
    )


async def work(connection: AsyncConnection) -> None:
    worker = Worker(JobContext(ConnectionDatabase(connection), None))
    while await worker.run_one():
        pass


async def finished(ada: Learner, *events: dict[str, Any]) -> str:
    session_id: str = (await ada.start())["id"]
    every = [started(), *events]
    await ada.post_events(session_id, every)
    response = await ada.send("POST", f"/sessions/{session_id}/finish", {"last_seq": len(every)})
    assert response.status_code == 200, response.text
    return session_id


def by_criterion(review: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {finding["criterion_id"]: finding for finding in review["findings"]}


async def test_finishing_a_session_prepares_feedback_that_points_at_it(
    ada: Learner, connection: AsyncConnection
) -> None:
    run_id = str(uuid.uuid4())
    session_id = await finished(
        ada,
        note(2, "Can the list contain negative numbers?\nI'll kee"),
        snapshot(3, 1, SOLVED),
        note(4, NOTES),
        completed(5, run_id, "submit", [case("example-1"), case("edge-1")]),
    )
    waiting = await ada.get(f"/sessions/{session_id}/review")
    assert (waiting["status"], waiting["findings"]) == ("working", [])
    await work(connection)
    review = await ada.get(f"/sessions/{session_id}/review")
    assert (review["status"], review["engine"]) == ("ready", ENGINE)
    found = by_criterion(review)
    assert list(found) == ["assumptions", "approach", "testing"]
    assert found["assumptions"]["criterion_name"] == "Understanding the problem"

    events = {e["event_id"]: e for e in (await ada.get(f"/sessions/{session_id}/events"))["events"]}
    quotes = [e for finding in found.values() for e in finding["evidence"] if e["kind"] == "note"]
    assert quotes
    for evidence in quotes:
        source = events[evidence["source_id"]]
        assert evidence["quote"] in source["payload"]["text"]
        assert evidence["t_ms"] == source["t_ms"]
    # A sentence counts from when it was first saved whole, with the code there was then.
    question = next(e for e in quotes if e["quote"].startswith("Can the list"))
    assert (question["t_ms"], question["revision"]) == (2000, None)
    plan = next(e for e in quotes if e["quote"].startswith("I'll keep"))
    assert (plan["t_ms"], plan["revision"]) == (4000, 1)

    testing = found["testing"]
    assert [(e["kind"], e["run_id"], e["t_ms"]) for e in testing["evidence"]] == [("run", run_id, 5000)]
    assert testing["suggested_drill"] == {
        "module_id": "exercises",
        "item_id": "ex-edge-1",
        "position": 0,
        "title": "Which inputs would you try?",
    }
    assert (await ada.get(f"/sessions/{session_id}"))["status"] == "review_ready"


async def test_an_empty_session_has_feedback_with_nothing_observed(ada: Learner, connection: AsyncConnection) -> None:
    session_id = await finished(ada)
    await work(connection)
    review = await ada.get(f"/sessions/{session_id}/review")
    assert review["status"] == "ready"
    assert [(x["level"], x["kind"], x["evidence"]) for x in review["findings"]] == [
        ("not_observed", "unobserved", [])
    ] * 3
    # An example of the same kind of feedback, for the same problem when there is one.
    assert by_criterion(review)["testing"]["example"] == {
        "quote": None,
        "line": "I didn't hear a test for pair-sum.",
    }


async def test_a_reason_is_quoted_and_not_praised_with_an_input_to_test_it_on(
    ada: Learner, connection: AsyncConnection, session: AsyncSession, content: Seeded
) -> None:
    rubric = await session.get_one(Rubric, (content.release_id, "pair-sum"))
    rubric.criteria = [{"id": "correctness", "name": "Correctness", "expected_facts": ["earlier values are stored"]}]
    problem = await session.get_one(Problem, (content.release_id, "pair-sum"))
    problem.body = {**problem.body, "correctness": "Every earlier value is in the map when its partner is reached."}
    session.add(
        ProblemTest(
            release_id=content.release_id,
            problem_id="pair-sum",
            case_id="single-no-reuse",
            kind="edge",
            input={"nums": [3], "target": 6},
            expected=[],
            visible=False,
            position=9,
        )
    )
    await session.flush()
    # It is wrong: with the value stored first, 3 pairs with itself.
    reason = "I store each value in the map first, because then every pair of values is always found."
    session_id = await finished(ada, note(2, reason))
    waiting = await ada.get(f"/sessions/{session_id}/review")
    # Nothing is given away before there is feedback.
    assert waiting["compare"] is None
    await work(connection)
    review = await ada.get(f"/sessions/{session_id}/review")
    (finding,) = review["findings"]
    assert (finding["level"], [e["quote"] for e in finding["evidence"]]) == ("unchecked", [reason])
    assert "can't tell whether the reason holds" in finding["explanation"]
    # An example of praise beside it would say what the rules do not.
    assert finding["example"] is None
    assert review["compare"] == {
        "reason": "Every earlier value is in the map when its partner is reached.",
        "idea": "storing a value before looking for its partner",
        "input": {"nums": [3], "target": 6},
        "expected": [],
    }


async def test_the_same_session_is_not_evaluated_twice_and_keeps_its_disputes(
    ada: Learner, connection: AsyncConnection, session: AsyncSession
) -> None:
    session_id = await finished(ada, note(2, NOTES))
    await work(connection)
    first = await ada.get(f"/sessions/{session_id}/review")
    finding = first["findings"][0]["id"]
    for reason in ("  I did ask.  ", "I asked at the start."):
        response = await ada.send("POST", f"/findings/{finding}/dispute", {"reason": reason})
        assert response.status_code == 200, response.text
        assert response.json() == {"id": finding, "dispute_status": "open", "dispute_reason": reason.strip()}

    asked = await ada.send("POST", f"/sessions/{session_id}/evaluate")
    assert (asked.status_code, asked.json()["status"]) == (202, "working")
    # The feedback there is stays in view meanwhile, and asking twice queues one job.
    assert asked.json()["findings"][0]["id"] == finding
    await ada.send("POST", f"/sessions/{session_id}/evaluate")
    waiting = select(func.count()).select_from(Job).where(Job.kind == EVALUATE_SESSION, Job.status == "queued")
    assert await session.scalar(waiting) == 1
    await work(connection)
    again = await ada.get(f"/sessions/{session_id}/review")
    assert [x["id"] for x in again["findings"]] == [x["id"] for x in first["findings"]]
    assert again["findings"][0]["dispute_reason"] == "I asked at the start."
    assert await session.scalar(select(func.count()).select_from(Evaluation)) == 1


async def test_a_transcript_changes_the_feedback(
    ada: Learner, connection: AsyncConnection, session: AsyncSession
) -> None:
    recording_id = str(uuid.uuid4())
    mic = {"recording_id": recording_id, "segment_no": 1, "mime": "audio/webm"}
    session_id = await finished(ada, event(2, "mic.segment.started", mic))
    await work(connection)
    assert all(x["level"] == "not_observed" for x in (await ada.get(f"/sessions/{session_id}/review"))["findings"])

    key = uuid.UUID(recording_id)
    await f.add(
        session,
        Recording(
            id=key,
            user_id=ada.user.id,
            session_id=uuid.UUID(session_id),
            segment_no=1,
            mime="audio/webm",
            status="final",
        ),
    )
    old, new = (Transcript(recording_id=key, revision=n, source="asr") for n in (1, 2))
    await f.add(session, old, new)
    segments = [
        TranscriptSegment(transcript_id=old.id, start_ms=0, end_ms=900, text="Can it be empty, or not?"),
        TranscriptSegment(
            transcript_id=new.id,
            start_ms=500,
            end_ms=900,
            text="Can the lisp hold negatives?",
            corrected_text="Can the list hold negative numbers?",
        ),
    ]
    await f.add(session, *segments)
    await session.commit()
    await ada.send("POST", f"/sessions/{session_id}/evaluate")
    await work(connection)
    evidence = by_criterion(await ada.get(f"/sessions/{session_id}/review"))["assumptions"]["evidence"]
    assert evidence == [
        {
            "kind": "transcript",
            "t_ms": 2500,
            "quote": "Can the list hold negative numbers?",
            "revision": None,
            "run_id": None,
            "source_id": str(segments[1].id),
            "concept": "negative numbers allowed",
        }
    ]


async def test_feedback_needs_a_finished_session(ada: Learner) -> None:
    session_id = (await ada.start())["id"]
    response = await ada.send("POST", f"/sessions/{session_id}/evaluate")
    assert (response.status_code, response.json()["error"]["code"]) == (409, "session_not_finished")
    assert (await ada.get(f"/sessions/{session_id}/review"))["status"] == "none"


async def test_a_job_that_gave_up_is_shown_and_can_be_asked_for_again(
    ada: Learner, connection: AsyncConnection, session: AsyncSession
) -> None:
    session_id = await finished(ada)
    job = await session.scalar(select(Job).where(Job.kind == EVALUATE_SESSION))
    assert job is not None
    job.status = "failed"
    await session.commit()
    assert (await ada.get(f"/sessions/{session_id}/review"))["status"] == "failed"
    await ada.send("POST", f"/sessions/{session_id}/evaluate")
    await work(connection)
    assert (await ada.get(f"/sessions/{session_id}/review"))["status"] == "ready"


async def test_feedback_belongs_to_its_learner(ada: Learner, learners: Any, connection: AsyncConnection) -> None:
    session_id = await finished(ada)
    await work(connection)
    finding = (await ada.get(f"/sessions/{session_id}/review"))["findings"][0]["id"]
    eve = await learners()
    await eve.get(f"/sessions/{session_id}/review", 404)
    assert (await eve.send("POST", f"/sessions/{session_id}/evaluate")).status_code == 404
    assert (await eve.send("POST", f"/findings/{finding}/dispute", {"reason": "mine"})).status_code == 404
    assert (await ada.send("POST", f"/findings/{finding}/dispute", {"reason": "  "})).status_code == 422


async def test_an_answered_dispute_is_closed(ada: Learner, connection: AsyncConnection, session: AsyncSession) -> None:
    session_id = await finished(ada)
    await work(connection)
    finding_id = (await ada.get(f"/sessions/{session_id}/review"))["findings"][0]["id"]
    finding = await session.get_one(Finding, uuid.UUID(finding_id))
    finding.dispute_status = "rejected"
    await session.commit()
    response = await ada.send("POST", f"/findings/{finding_id}/dispute", {"reason": "again"})
    assert (response.status_code, response.json()["error"]["code"]) == (409, "dispute_answered")


async def test_deleting_a_session_deletes_its_feedback(
    ada: Learner, connection: AsyncConnection, session: AsyncSession
) -> None:
    session_id = await finished(ada, note(2, NOTES))
    asked_again = await ada.send("POST", f"/sessions/{session_id}/evaluate")
    assert asked_again.status_code == 202
    await work(connection)
    await ada.send("POST", f"/sessions/{session_id}/evaluate")
    assert (await ada.send("DELETE", f"/sessions/{session_id}")).status_code == 204
    await work(connection)  # the job finds no session, and does nothing
    for table in (Evaluation, Finding, SessionEvent):
        assert await session.scalar(select(func.count()).select_from(table)) == 0


# --- answers --------------------------------------------------------------------------------


async def test_an_answer_is_checked_as_it_is_saved(ada: Learner, session: AsyncSession, content: Seeded) -> None:
    points = ["a process has its own memory", "a context switch costs time", "threads can deadlock"]
    body = {"question": "Processes?", "key_points": points, "common_mistakes": []}
    await f.add(session, f.item(content.release_id, "os-checked", body=body))
    path = "/modules/os/items/os-checked/attempts"
    answer = "A process has its own memory. Switching context takes time."
    attempt = {"id": str(uuid.uuid4()), "answer_text": answer, "covered": {"key_points": [0]}, "rating": 2}
    saved = (await ada.send("POST", path, attempt)).json()["attempt"]
    assert saved["auto_check"]["points"]["key_points"] == [
        {"point": 0, "quote": "A process has its own memory."},
        {"point": 1, "quote": "Switching context takes time."},
    ]
    # What the learner ticked is theirs, and stays as it was.
    assert saved["self_check"] == {"covered": {"key_points": [0]}, "total": 3}
    assert (await ada.send("POST", path, attempt)).json()["attempt"] == saved
    evaluation = (await session.scalars(select(Evaluation))).one()
    assert (str(evaluation.attempt_id), evaluation.engine) == (saved["id"], ENGINE)
    finding = (await session.scalars(select(Finding))).one()
    assert (finding.criterion_id, finding.level, len(finding.evidence)) == ("key_points", "found", 2)


async def test_an_answer_said_out_loud_has_nothing_to_check(
    ada: Learner, session: AsyncSession, content: Seeded
) -> None:
    body = {"question": "Processes?", "key_points": ["a process has its own memory"]}
    await f.add(session, f.item(content.release_id, "os-checked", body=body))
    attempt = {"id": str(uuid.uuid4()), "covered": {}, "rating": 1}
    saved = (await ada.send("POST", "/modules/os/items/os-checked/attempts", attempt)).json()["attempt"]
    assert saved["auto_check"] is None
    assert await session.scalar(select(func.count()).select_from(Evaluation)) == 0
