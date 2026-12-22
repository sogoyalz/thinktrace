"""Storing a batch of practice session events (docs/WEBSITE_BUILD_PLAN.md, 5.3).

The browser numbers its events (seq, from 1) and keeps each one until the API has stored it,
so the same batch may arrive more than once:
- an event already stored with the same id, seq and content is a duplicate, and counts as
  stored;
- an event that reuses a stored seq or id with different content is a conflict (409), and
  nothing in its batch is stored;
- a missing seq is a gap: the events after it are kept, and the gap is reported until the
  missing events arrive. Gaps are never filled in or skipped.

`code.snapshot` events are also written to `code_snapshots`, and `run.completed` events to
`runs`, so replay and the history page need not read the whole log. A `session.submitted` event
marks the session as submitted straight away.

Text the database cannot store (text_safety.py) is replaced rather than refused. Work that still
cannot be stored must not keep a session open for ever: the learner may leave it out, and the
browser then sends a `session.events_lost` event in its place.
"""

from __future__ import annotations

import hashlib
import json
import re
import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.config import Settings
from thinktrace_api.errors import AppError
from thinktrace_api.models import CodeSnapshot, PracticeSession, ProblemTest, Run, SessionEvent
from thinktrace_api.models.practice import MAX_SNAPSHOT_BYTES
from thinktrace_api.sessions.contracts import event_problem
from thinktrace_api.text_safety import REPLACEMENT, storable_code, storable_json

MAX_BATCH_EVENTS = 200
# One event as canonical JSON. A 64 KiB snapshot fits even when JSON escaping doubles it.
MAX_EVENT_BYTES = 256 * 1024
# A full session can still be ended: the batch that ends it may go this far over the limits.
ENDING_EVENTS = 400
ENDING_BYTES = 2 * 1024 * 1024
ENDED = "session.ended"
MAX_GAPS_REPORTED = 50
_LONE_SURROGATE = re.compile("[\ud800-\udfff]")
ENVELOPE = ("schema_version", "event_id", "seq", "t_ms", "type", "payload")


def canonical_json(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


@dataclass(frozen=True)
class CheckedEvent:
    event_id: uuid.UUID
    seq: int
    t_ms: int
    type: str
    payload: dict[str, Any]
    digest: str
    size: int


@dataclass(frozen=True)
class Limits:
    """How much may be stored, in events and bytes of canonical JSON."""

    session_events: int
    session_bytes: int
    account_bytes: int

    @classmethod
    def of(cls, settings: Settings) -> Limits:
        return cls(
            session_events=settings.session_max_events,
            session_bytes=settings.session_quota_mb * 1024 * 1024,
            account_bytes=settings.practice_quota_mb * 1024 * 1024,
        )


@dataclass(frozen=True)
class BatchResult:
    stored: list[int]
    duplicates: list[int]
    last_seq: int
    gaps: list[tuple[int, int]]


def _label(index: int, event: Any) -> str:
    seq = event.get("seq") if isinstance(event, dict) else None
    return f"Event {index + 1}" + (f" (seq {seq})" if isinstance(seq, int) else "")


def _storable(event: dict[str, Any]) -> dict[str, Any]:
    """The event without text that the database cannot store. The same event always gives the same
    result, so one that is sent twice is still recognised."""
    if event["type"] != "code.snapshot":
        cleaned: dict[str, Any] = storable_json(event)
        return cleaned
    payload = event["payload"]
    source = storable_code(payload["source"])
    if source == payload["source"]:
        return event
    sha256 = hashlib.sha256(source.encode()).hexdigest()
    return {**event, "payload": {**payload, "source": source, "sha256": sha256}}


def _check_payload(event_type: str, payload: dict[str, Any], label: str, index: int) -> None:
    if event_type == "code.snapshot":
        # As the browser hashes it: half a surrogate pair becomes U+FFFD.
        source = _LONE_SURROGATE.sub(REPLACEMENT, payload["source"]).encode()
        if len(source) > MAX_SNAPSHOT_BYTES:
            raise AppError(
                413,
                "snapshot_too_large",
                f"{label}: the code is larger than {MAX_SNAPSHOT_BYTES // 1024} KiB.",
                details={"index": index, "limit_bytes": MAX_SNAPSHOT_BYTES},
            )
        if hashlib.sha256(source).hexdigest() != payload["sha256"]:
            raise AppError(
                422, "snapshot_hash_mismatch", f"{label}: sha256 is not the code's hash.", details={"index": index}
            )
    elif event_type == "run.completed":
        cases = payload["cases"]
        passed = sum(1 for case in cases if case["status"] == "pass")
        if payload["total"] != len(cases) or payload["passed"] != passed:
            raise AppError(
                422,
                "inconsistent_run",
                f"{label}: passed and total must match the case results.",
                details={"index": index},
            )


def check_events(raw: list[Any]) -> list[CheckedEvent]:
    """Each event checked against the contract and the size limits, in seq order. Raises
    AppError (422 or 413) for the first problem, naming the event."""
    checked: list[CheckedEvent] = []
    seqs: set[int] = set()
    ids: set[uuid.UUID] = set()
    for index, event in enumerate(raw):
        label = _label(index, event)
        problem = event_problem(event)
        if problem is not None:
            raise AppError(422, "invalid_event", f"{label}: {problem}", details={"index": index})
        _check_payload(event["type"], event["payload"], label, index)
        event = _storable(event)
        body = canonical_json({key: event[key] for key in ENVELOPE})
        if len(body) > MAX_EVENT_BYTES:
            raise AppError(
                413,
                "event_too_large",
                f"{label} is larger than {MAX_EVENT_BYTES // 1024} KiB.",
                details={"index": index, "limit_bytes": MAX_EVENT_BYTES},
            )
        event_id = uuid.UUID(event["event_id"])
        if event["seq"] in seqs or event_id in ids:
            raise AppError(
                422, "duplicate_in_batch", f"{label} repeats a seq or event_id in this batch.", details={"index": index}
            )
        seqs.add(event["seq"])
        ids.add(event_id)
        checked.append(
            CheckedEvent(
                event_id=event_id,
                seq=event["seq"],
                t_ms=event["t_ms"],
                type=event["type"],
                payload=event["payload"],
                digest=hashlib.sha256(body).hexdigest(),
                size=len(body),
            )
        )
    return sorted(checked, key=lambda e: e.seq)


async def gaps(db: AsyncSession, session_id: uuid.UUID) -> tuple[int, list[tuple[int, int]]]:
    """The highest stored seq, and the missing seq ranges below it (at most 50, first first)."""
    count, last = (
        await db.execute(
            select(func.count(), func.coalesce(func.max(SessionEvent.seq), 0)).where(
                SessionEvent.session_id == session_id
            )
        )
    ).one()
    if count == last:
        return int(last), []
    stored = (
        await db.scalars(
            select(SessionEvent.seq).where(SessionEvent.session_id == session_id).order_by(SessionEvent.seq)
        )
    ).all()
    missing: list[tuple[int, int]] = []
    expected = 1
    for seq in stored:
        if seq > expected:
            missing.append((expected, seq - 1))
            if len(missing) == MAX_GAPS_REPORTED:
                break
        expected = seq + 1
    return int(last), missing


@dataclass
class _Pending:
    """Rows added in this batch but not yet flushed, which queries cannot see."""

    revisions: dict[int, str]
    run_ids: set[str]


async def _store_snapshot(db: AsyncSession, session: PracticeSession, event: CheckedEvent, pending: _Pending) -> None:
    payload = event.payload
    revision: int = payload["revision"]
    stored = await db.get(CodeSnapshot, (session.id, revision))
    saved_hash = pending.revisions.get(revision, stored.sha256 if stored is not None else None)
    if saved_hash is not None:
        if saved_hash != payload["sha256"]:
            raise AppError(
                409,
                "revision_conflict",
                f"Revision {payload['revision']} was already saved with different code.",
                details={"conflicting_seqs": [event.seq]},
            )
        return
    pending.revisions[revision] = payload["sha256"]
    db.add(
        CodeSnapshot(
            session_id=session.id,
            revision=payload["revision"],
            t_ms=event.t_ms,
            sha256=payload["sha256"],
            source=payload["source"],
        )
    )


async def _store_run(
    db: AsyncSession, session: PracticeSession, event: CheckedEvent, all_case_ids: set[str] | None, pending: _Pending
) -> None:
    payload = event.payload
    run_id: str = payload["run_id"]
    taken = (
        run_id in pending.run_ids
        or (await db.scalar(select(Run.id).where(Run.session_id == session.id, Run.client_run_id == run_id)))
        is not None
    )
    if taken:
        raise AppError(
            409,
            "run_conflict",
            "That run was already saved by another event.",
            details={"conflicting_seqs": [event.seq]},
        )
    if payload["kind"] == "submit" and {case["case_id"] for case in payload["cases"]} != all_case_ids:
        raise AppError(
            422,
            "incomplete_submit",
            f"Event seq {event.seq}: a submitted run must have a result for every test of the problem.",
        )
    pending.run_ids.add(run_id)
    db.add(
        Run(
            session_id=session.id,
            client_run_id=run_id,
            revision=payload["revision"],
            kind=payload["kind"],
            status=payload["status"],
            passed=payload["passed"],
            total=payload["total"],
            results=payload["cases"],
            elapsed_ms=payload["elapsed_ms"],
            runner_version=payload["runner_version"],
            t_ms=event.t_ms,
        )
    )


async def _case_ids(db: AsyncSession, session: PracticeSession) -> set[str]:
    rows = await db.scalars(
        select(ProblemTest.case_id).where(
            ProblemTest.release_id == session.release_id, ProblemTest.problem_id == session.problem_id
        )
    )
    return set(rows.all())


async def account_bytes(db: AsyncSession, user_id: uuid.UUID) -> int:
    """What all of a learner's sessions hold."""
    total = select(func.coalesce(func.sum(PracticeSession.event_bytes), 0)).where(PracticeSession.user_id == user_id)
    return int(await db.scalar(total) or 0)


async def _check_room(db: AsyncSession, session: PracticeSession, new: list[CheckedEvent], limits: Limits) -> int:
    """Refuse a batch that does not fit. Returns its size. A batch that ends the session may go
    a little over, or a full session could never be ended."""
    size = sum(e.size for e in new)
    ending = any(e.type == ENDED for e in new)
    spare_events, spare_bytes = (ENDING_EVENTS, ENDING_BYTES) if ending else (0, 0)
    if (
        session.event_count + len(new) > limits.session_events + spare_events
        or session.event_bytes + size > limits.session_bytes + spare_bytes
    ):
        raise AppError(
            413,
            "session_full",
            "This session holds as much as one session can. End it, and start a new one to go on.",
        )
    if not ending and await account_bytes(db, session.user_id) + size > limits.account_bytes:
        raise AppError(
            413,
            "practice_storage_full",
            "Your practice sessions use all the space you have. End this session, then delete old ones.",
        )
    return size


async def store_batch(
    db: AsyncSession, session: PracticeSession, events: list[CheckedEvent], limits: Limits
) -> BatchResult:
    """Store the new events of a checked batch. The caller holds locks on the learner's and the
    session's rows, so that no other batch is counted at the same time, and commits; any AppError
    means nothing should be committed."""
    seqs = [e.seq for e in events]
    ids = [e.event_id for e in events]
    rows = (
        await db.execute(
            select(SessionEvent.id, SessionEvent.session_id, SessionEvent.seq, SessionEvent.digest).where(
                or_(and_(SessionEvent.session_id == session.id, SessionEvent.seq.in_(seqs)), SessionEvent.id.in_(ids))
            )
        )
    ).all()
    by_seq = {row.seq: row for row in rows if row.session_id == session.id}
    by_id = {row.id: row for row in rows}
    new: list[CheckedEvent] = []
    duplicates: list[int] = []
    conflicts: list[int] = []
    for event in events:
        same_seq, same_id = by_seq.get(event.seq), by_id.get(event.event_id)
        if same_seq is None and same_id is None:
            new.append(event)
        elif same_seq is not None and same_seq.id == event.event_id and same_seq.digest == event.digest:
            duplicates.append(event.seq)
        else:
            conflicts.append(event.seq)
    if conflicts:
        raise AppError(
            409,
            "event_conflict",
            "Some events reuse a number or id that was already saved with different content.",
            details={"conflicting_seqs": conflicts},
        )
    if new and session.status != "active":
        raise AppError(409, "session_not_active", "This session has ended, so it cannot take new events.")
    if new:
        size = await _check_room(db, session, new, limits)
        session.event_count += len(new)
        session.event_bytes += size
        all_case_ids = (
            await _case_ids(db, session)
            if any(e.type == "run.completed" and e.payload["kind"] == "submit" for e in new)
            else None
        )
        pending = _Pending(revisions={}, run_ids=set())
        for event in new:
            db.add(
                SessionEvent(
                    id=event.event_id,
                    session_id=session.id,
                    seq=event.seq,
                    t_ms=event.t_ms,
                    type=event.type,
                    payload=event.payload,
                    digest=event.digest,
                )
            )
            if event.type == "code.snapshot":
                await _store_snapshot(db, session, event, pending)
            elif event.type == "run.completed":
                await _store_run(db, session, event, all_case_ids, pending)
            elif event.type == "session.submitted":
                # Shown while the session is still open (the practice room, the history page).
                session.submitted = True
        await db.flush()
    last_seq, missing = await gaps(db, session.id)
    return BatchResult(stored=[e.seq for e in new], duplicates=duplicates, last_seq=last_seq, gaps=missing)
