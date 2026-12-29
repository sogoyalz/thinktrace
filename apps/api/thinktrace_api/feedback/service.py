"""Reading what the rules need from the database, and storing what they find.

The same input is never evaluated twice: its digest is stored with the result, and a result
with the same digest is used again, with any dispute still on it.
"""

from __future__ import annotations

import asyncio
import uuid
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from typing import Any, Literal

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import distinct_on, insert
from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.auth.sessions import now
from thinktrace_api.feedback import ENGINE, answer_rules, digest, session_rules
from thinktrace_api.feedback.evidence import NOTE, TRANSCRIPT, CodeVersion, HintFact, Record, RunFact, Statement
from thinktrace_api.feedback.matching import sentences
from thinktrace_api.feedback.sense import Library
from thinktrace_api.feedback.telling_cases import known_mistakes
from thinktrace_api.ids import uuid7
from thinktrace_api.jobs.queue import EVALUATE_SESSION, JobContext, Payload, enqueue
from thinktrace_api.models import (
    Attempt,
    CodeSnapshot,
    ContentItem,
    Evaluation,
    Finding,
    Job,
    Module,
    PracticeSession,
    Problem,
    Recording,
    Rubric,
    Run,
    SessionEvent,
    Transcript,
    TranscriptSegment,
)
from thinktrace_api.simulator.script import STEP_EVENT

COACHING = "coaching"
# Where to practise a criterion, best first: the module's kind, and which of its items.
_DRILLS: Mapping[str, Sequence[tuple[str, str | None]]] = {
    "assumptions": (("pressure", "changed-input"), ("pressure", None)),
    "approach": (("studio", None),),
    "correctness": (("gym", "correctness"), ("consistency", None)),
    "complexity": (("exercises", "complexity"), ("gym", "complexity")),
    "testing": (("exercises", "edge"), ("debugging", None)),
    "communication": (("gym", "explain-60"), ("gym", "explain-30"), ("gym", None)),
}
# For a problem with no drill of its own.
_ANY_PROBLEM = {"communication": ("gym", "explain-30")}
# The bank's exercises on costs name no problem. This one asks about the same kind of work.
COST_EXERCISES: Mapping[str, str] = {
    "anagram-check": "ex-complexity-3-07",
    "anagram-groups": "ex-complexity-3-07",
    "balanced-delimiters": "ex-complexity-1-09",
    "cycle-check": "ex-complexity-3-07",
    "duplicate-check": "ex-complexity-1-05",
    "island-count": "ex-complexity-2-04",
    "level-order": "ex-complexity-2-04",
    "lru-cache": "ex-complexity-3-07",
    "merge-intervals": "ex-complexity-1-04",
    "merge-sorted-lists": "ex-complexity-1-08",
    "min-stack": "ex-complexity-1-09",
    "non-adjacent-sum": "ex-complexity-3-04",
    "pair-sum": "ex-complexity-3-07",
    "product-of-others": "ex-complexity-1-01",
    "recent-requests": "ex-complexity-1-09",
    "reverse-list": "ex-complexity-1-06",
    "rotated-search": "ex-complexity-3-06",
    "shortest-grid-route": "ex-complexity-2-04",
    "sorted-first-match": "ex-complexity-3-06",
    "sorted-pair-sum": "ex-complexity-3-08",
    "sorted-search": "ex-complexity-3-06",
    "tree-inorder": "ex-complexity-1-06",
    "valid-search-tree": "ex-complexity-3-05",
}

# outdated: there is only feedback from earlier rules, which is not shown.
ReviewStatus = Literal["none", "working", "ready", "failed", "outdated"]


# --- reading a session ----------------------------------------------------------------------


def note_statements(events: Sequence[SessionEvent]) -> list[Statement]:
    """The sentences in the learner's final notes, each at the moment it was first saved whole."""
    first: dict[tuple[str, str], SessionEvent] = {}
    final: dict[str, list[str]] = {}
    for event in events:
        note_id = event.payload["note_id"]
        final[note_id] = sentences(event.payload["text"])
        for sentence in final[note_id]:
            first.setdefault((note_id, sentence), event)
    return [
        Statement(sentence, first[note_id, sentence].t_ms, NOTE, str(first[note_id, sentence].id))
        for note_id, kept in final.items()
        for sentence in dict.fromkeys(kept)
    ]


async def spoken_statements(db: AsyncSession, session_id: uuid.UUID) -> list[Statement]:
    """What was said, from the newest transcript of each recording, on the session's timeline."""
    newest = (
        select(Transcript.id, Transcript.recording_id)
        .join(Recording, Recording.id == Transcript.recording_id)
        .where(Recording.session_id == session_id)
        .order_by(Transcript.recording_id, Transcript.revision.desc())
        .ext(distinct_on(Transcript.recording_id))
        .subquery()
    )
    segments = (
        await db.execute(
            select(newest.c.recording_id, TranscriptSegment)
            .join(TranscriptSegment, TranscriptSegment.transcript_id == newest.c.id)
            .order_by(TranscriptSegment.start_ms, TranscriptSegment.id)
            # A correction made since they were last read here counts.
            .execution_options(populate_existing=True)
        )
    ).all()
    if not segments:
        return []
    starts = {
        event.payload["recording_id"]: event.t_ms
        for event in await db.scalars(
            select(SessionEvent).where(
                SessionEvent.session_id == session_id, SessionEvent.type == "mic.segment.started"
            )
        )
    }
    return [
        Statement(sentence, starts.get(str(recording_id), 0) + segment.start_ms, TRANSCRIPT, str(segment.id))
        for recording_id, segment in segments
        for sentence in sentences(segment.text if segment.corrected_text is None else segment.corrected_text)
    ]


async def load_record(db: AsyncSession, session_id: uuid.UUID) -> Record:
    notes = (
        await db.scalars(
            select(SessionEvent)
            .where(SessionEvent.session_id == session_id, SessionEvent.type == "candidate.note")
            .order_by(SessionEvent.seq)
        )
    ).all()
    code = await db.execute(
        select(CodeSnapshot.revision, CodeSnapshot.t_ms)
        .where(CodeSnapshot.session_id == session_id)
        .order_by(CodeSnapshot.revision)
    )
    runs = (
        await db.scalars(select(Run).where(Run.session_id == session_id).order_by(Run.t_ms, Run.client_run_id))
    ).all()
    shown: dict[str, HintFact] = {}
    for event in await db.scalars(
        select(SessionEvent)
        .where(SessionEvent.session_id == session_id, SessionEvent.type == "hint.revealed")
        .order_by(SessionEvent.seq)
    ):
        shown.setdefault(event.payload["hint_id"], HintFact(event.payload["hint_id"], event.t_ms))
    rushed = await db.scalar(
        select(func.min(SessionEvent.t_ms)).where(
            SessionEvent.session_id == session_id,
            SessionEvent.type == STEP_EVENT,
            SessionEvent.payload["signal"].astext == session_rules.RUSHED,
        )
    )
    statements = [*note_statements(notes), *await spoken_statements(db, session_id)]
    return Record(
        statements=sorted(statements, key=lambda s: s.t_ms),
        code=[CodeVersion(row.revision, row.t_ms) for row in code],
        runs=[RunFact(r.client_run_id, r.t_ms, r.revision, r.kind, r.status, r.passed, r.total) for r in runs],
        hints=list(shown.values()),
        rushed_t_ms=rushed,
        final_code=await _final_code(db, session_id, runs),
    )


async def _final_code(db: AsyncSession, session_id: uuid.UUID, runs: Sequence[Run]) -> str | None:
    """The code of the last submit, or else the newest."""
    submitted = [run.revision for run in runs if run.kind == "submit"]
    query = select(CodeSnapshot.source).where(CodeSnapshot.session_id == session_id)
    if submitted:
        query = query.where(CodeSnapshot.revision == submitted[-1])
    source: str | None = await db.scalar(query.order_by(CodeSnapshot.revision.desc()).limit(1))
    return source


def problem_facts(problem: Problem, rubric: Rubric | None) -> session_rules.ProblemFacts:
    return session_rules.ProblemFacts(
        criteria=[
            session_rules.Criterion(c["id"], c.get("name", c["id"]), c.get("expected_facts") or [])
            for c in (rubric.criteria if rubric else [])
        ],
        approaches=[
            session_rules.Approach(a.get("name", ""), a.get("idea", ""), a.get("time", ""), a.get("space", ""))
            for a in problem.approaches
        ],
        assumptions=problem.body.get("assumptions") or [],
        edge_cases=problem.edge_cases,
        correctness=problem.body.get("correctness") or "",
        common_mistakes=known_mistakes(problem.id, problem.body.get("common_mistakes") or []),
        id=problem.id,
        title=problem.title,
        statement=problem.body.get("statement") or "",
    )


async def _all_problems(db: AsyncSession, release_id: uuid.UUID) -> Library:
    """The words of every problem in the release, to see which of them the learner's words fit."""
    rows = await db.execute(
        select(Problem, Rubric)
        .outerjoin(Rubric, (Rubric.release_id == Problem.release_id) & (Rubric.problem_id == Problem.id))
        .where(Problem.release_id == release_id)
        .order_by(Problem.id)
    )
    every = [problem_facts(problem, rubric) for problem, rubric in rows]
    return Library({f.id: f.title for f in every}, {f.id: f.words() for f in every})


# --- what goes with a finding ---------------------------------------------------------------


@dataclass(frozen=True)
class _Drills:
    """The drills and coaching lines a finding may point to."""

    problem_id: str
    items: Sequence[tuple[ContentItem, str]]

    def drill(self, criterion_id: str) -> ContentItem | None:
        mine = [(item, kind) for item, kind in self.items if item.problem_id == self.problem_id]
        for wanted in _DRILLS.get(criterion_id, ()):
            if (item := self._first(mine, *wanted)) is not None:
                return item
        if criterion_id == "complexity":
            wanted_id = COST_EXERCISES.get(self.problem_id)
            return next((item for item, _ in self.items if item.id == wanted_id), None)
        anywhere = _ANY_PROBLEM.get(criterion_id)
        return self._first(self.items, *anywhere) if anywhere else None

    @staticmethod
    def _first(items: Sequence[tuple[ContentItem, str]], module: str, kind: str | None) -> ContentItem | None:
        return next(
            (i for i, module_kind in items if module_kind == module and kind in (None, i.body.get("kind"))), None
        )

    def coaching_line(self, criterion_id: str, kind: str) -> ContentItem | None:
        """An example of feedback like this: for the same problem if there is one."""
        lines = [
            item
            for item, module in self.items
            if module == COACHING and (item.body.get("criterion"), item.body.get("kind")) == (criterion_id, kind)
        ]
        return next((i for i in lines if i.problem_id == self.problem_id), lines[0] if lines else None)


async def _drills(db: AsyncSession, release_id: uuid.UUID, problem_id: str) -> _Drills:
    kinds = {module for wanted in _DRILLS.values() for module, _ in wanted}
    rows = await db.execute(
        select(ContentItem, Module.kind)
        .join(Module, (Module.release_id == ContentItem.release_id) & (Module.id == ContentItem.module_id))
        .where(
            ContentItem.release_id == release_id,
            Module.kind.in_((COACHING, "gym"))
            | (Module.kind.in_(kinds) & (ContentItem.problem_id == problem_id))
            | (ContentItem.id == COST_EXERCISES.get(problem_id)),
        )
        .order_by(Module.position, ContentItem.position, ContentItem.id)
    )
    return _Drills(problem_id, [(row[0], row[1]) for row in rows])


# --- storing --------------------------------------------------------------------------------


async def _store(db: AsyncSession, values: dict[str, Any], findings: Sequence[Finding]) -> uuid.UUID:
    """Save an evaluation, unless one with its digest was saved meanwhile. Returns its id.

    `created_at` is the time of this moment and not, as by default, of the transaction's start:
    words that arrived in between may be quoted, and forget_words (speech/service.py) finds what
    may quote them by comparing times."""
    made: uuid.UUID | None = await db.scalar(
        insert(Evaluation)
        .values(id=uuid7(), evaluated_at=now(), created_at=func.clock_timestamp(), **values)
        .on_conflict_do_nothing()
        .returning(Evaluation.id)
    )
    if made is None:
        saved = await _find(db, values)
        if saved is None:
            raise RuntimeError("an evaluation could not be stored")
        return saved
    for at, finding in enumerate(findings):
        finding.evaluation_id = made
        finding.position = at
        db.add(finding)
    await db.flush()
    return made


async def _find(db: AsyncSession, values: Mapping[str, Any]) -> uuid.UUID | None:
    """A stored evaluation of the same input, marked as the current one."""
    found = await db.scalar(
        select(Evaluation).where(
            Evaluation.session_id == values.get("session_id"),
            Evaluation.attempt_id == values.get("attempt_id"),
            Evaluation.engine == values["engine"],
            Evaluation.input_digest == values["input_digest"],
        )
    )
    if found is None:
        return None
    found.evaluated_at = now()
    return found.id


async def evaluate_session(db: AsyncSession, session: PracticeSession) -> uuid.UUID | None:
    """Look at a finished session, or find the result already stored for the same input. None
    when the session was deleted meanwhile."""
    problem = await db.get_one(Problem, (session.release_id, session.problem_id))
    rubric = await db.get(Rubric, (session.release_id, session.problem_id))
    facts = problem_facts(problem, rubric)
    record = await load_record(db, session.id)
    values: dict[str, Any] = {
        "session_id": session.id,
        "engine": ENGINE,
        "input_digest": digest({"problem": asdict(facts), "record": asdict(record)}),
        "rubric_version": rubric.version if rubric else None,
    }
    found = await _find(db, values)
    if found is not None:
        return found
    # A long session takes a moment, and the worker may share its process with the API.
    every = await _all_problems(db, session.release_id)
    judged = await asyncio.to_thread(session_rules.evaluate, facts, record, every)
    # Whoever changes or deletes a session's words holds its row. If they changed while this
    # looked at them, look again: nothing may quote words that the learner deleted.
    held = await db.scalar(select(PracticeSession.id).where(PracticeSession.id == session.id).with_for_update())
    if held is None:
        return None
    if await load_record(db, session.id) != record:
        return await evaluate_session(db, session)
    drills = await _drills(db, session.release_id, session.problem_id)
    findings = []
    for finding in judged:
        drill = None if finding.level == session_rules.FOUND else drills.drill(finding.criterion_id)
        # The examples show praise or a gap, and this is neither.
        unchecked = finding.level == session_rules.UNCHECKED
        line = None if unchecked else drills.coaching_line(finding.criterion_id, finding.kind)
        findings.append(
            Finding(
                criterion_id=finding.criterion_id,
                kind=finding.kind,
                level=finding.level,
                evidence=[e.to_json() for e in finding.evidence],
                explanation=finding.explanation,
                suggested_module_id=drill.module_id if drill else None,
                suggested_item_id=drill.id if drill else None,
                coaching_id=line.id if line else None,
            )
        )
    output = {
        "statements": len(record.statements),
        "written": sum(s.source == NOTE for s in record.statements),
        "spoken": sum(s.source == TRANSCRIPT for s in record.statements),
        "code": record.final_code is not None,
        "runs": len(record.runs),
        "levels": dict(Counter(f.level for f in judged)),
    }
    return await _store(db, {**values, "output": output}, findings)


async def evaluate_attempt(db: AsyncSession, attempt: Attempt, item: ContentItem) -> None:
    """Compare an answer with its points and keep the result on the attempt. An answer with no
    words to look at gets no evaluation: nothing is known about it."""
    check = answer_rules.check_answer(item.kind, item.body, attempt.answer_text, attempt.response)
    if check is None:
        return
    output = check.to_json()
    attempt.auto_check = {**(attempt.auto_check or {}), **output}
    answer = {"text": attempt.answer_text, "response": attempt.response}
    values = {
        "attempt_id": attempt.id,
        "engine": ENGINE,
        "input_digest": digest({"item": [item.kind, item.body], "answer": answer}),
        "output": output,
    }
    findings = [
        Finding(criterion_id=f.list_id, kind=f.kind, level=f.level, evidence=f.evidence, explanation=f.explanation)
        for f in answer_rules.findings(check)
    ]
    await _store(db, values, findings)


# --- the job --------------------------------------------------------------------------------


def _jobs_for(session: PracticeSession) -> Any:
    return (
        select(Job)
        .where(
            Job.kind == EVALUATE_SESSION,
            Job.user_id == session.user_id,
            Job.payload["session_id"].astext == str(session.id),
        )
        .order_by(Job.created_at.desc(), Job.id.desc())
        .limit(1)
    )


async def ask_for_evaluation(db: AsyncSession, session: PracticeSession) -> None:
    """Queue an evaluation, unless one is waiting already. The caller holds the session's lock."""
    last = await db.scalar(_jobs_for(session))
    if last is None or last.status != "queued":
        enqueue(db, EVALUATE_SESSION, {"session_id": str(session.id)}, user_id=session.user_id)


async def run_evaluation(context: JobContext, payload: Payload) -> Payload | None:
    async with context.database.sessions() as db:
        session = await db.get(PracticeSession, uuid.UUID(payload["session_id"]))
        if session is None:
            return None  # deleted meanwhile
        evaluation_id = await evaluate_session(db, session)
        await db.commit()
        if evaluation_id is None:
            return None
        return {"evaluation_id": str(evaluation_id)}


async def review_state(db: AsyncSession, session: PracticeSession) -> tuple[ReviewStatus, Evaluation | None]:
    """How far the feedback is, and the newest there is."""
    evaluation = await db.scalar(
        select(Evaluation)
        .where(Evaluation.session_id == session.id, Evaluation.engine == ENGINE)
        .order_by(Evaluation.evaluated_at.desc(), Evaluation.id.desc())
        .limit(1)
    )
    job = await db.scalar(_jobs_for(session))
    if job is not None and job.status in ("queued", "running"):
        return "working", evaluation
    if evaluation is not None:
        return "ready", evaluation
    if job is not None and job.status != "done":
        return "failed", None
    earlier = await db.scalar(select(Evaluation.id).where(Evaluation.session_id == session.id).limit(1))
    return ("none" if earlier is None else "outdated"), None
