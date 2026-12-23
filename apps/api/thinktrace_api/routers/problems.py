"""Coding problems: the catalog, one problem's brief, its rubric, and the judge bundle.

GET /problems/{id} gives what a learner sees before solving: the statement, signature,
starter code, the visible example tests and the hints in order (the client reveals them one at
a time). Approaches, the correctness argument, edge cases and common mistakes stay out of it;
the review step decides when to show them. Hidden tests are only in the judge bundle, which
needs an active practice session for the problem. Reference solutions are never imported.

Signed-in learners also get their progress on each problem. The estimated time comes from the
difficulty alone (ESTIMATED_MINUTES): the content has no timing data yet.
"""

from __future__ import annotations

import uuid
from typing import Annotated, Any, Literal, get_args

from fastapi import APIRouter, Query, Response
from pydantic import BaseModel
from sqlalchemy import ColumnElement, any_, case, func, literal, or_, select

from thinktrace_api.content_release import ActiveRelease
from thinktrace_api.db import DbSession
from thinktrace_api.errors import AppError
from thinktrace_api.models import PracticeSession, Problem, ProblemTest, Rubric, Run
from thinktrace_api.pagination import Page, Paging
from thinktrace_api.routers.common import NOT_FOUND_ERRORS, SearchText, Slug, not_found
from thinktrace_api.sessions import lifecycle
from thinktrace_api.text_search import like_pattern, ts_query, ts_vector
from thinktrace_api.viewer import CurrentViewer, require_user_id

router = APIRouter(tags=["problems"])

_DIFFICULTY_ORDER = case((Problem.difficulty == "easy", 0), (Problem.difficulty == "medium", 1), else_=2)
ESTIMATED_MINUTES = {"easy": 15, "medium": 25, "hard": 40}
# Session modes a problem can be practised in now; "debug" only with a debugging challenge.
PracticeMode = Literal["practice", "explain_only", "debug"]
Difficulty = Literal["easy", "medium", "hard"]


class ProblemProgress(BaseModel):
    # solved: a submission passed every test. attempted: sessions, none solved. in_progress: only
    # an open session.
    status: Literal["solved", "attempted", "in_progress"]
    # The newest session still open on this problem, to resume.
    active_session_id: uuid.UUID | None
    sessions: int


class ProblemSummary(BaseModel):
    id: str
    title: str
    topic: str
    topics: list[str]
    difficulty: str
    review_status: str
    estimated_minutes: int
    modes: list[PracticeMode]
    # None when signed out, or when you have not practised the problem.
    progress: ProblemProgress | None


class ProblemPage(Page[ProblemSummary]):
    # The topics that at least two problems list, for a topic filter: one that finds a single problem
    # only makes the list longer, and the search finds it too. The filters do not change it.
    topics: list[str]
    # The difficulties the release has problems of, easiest first. The filters do not change it.
    difficulties: list[Difficulty]


class ExampleTest(BaseModel):
    case_id: str
    input: dict[str, Any]
    expected: Any
    position: int


class DebugChallenge(BaseModel):
    id: str
    title: str


class ProblemDetail(BaseModel):
    id: str
    version: int
    title: str
    topic: str
    topics: list[str]
    difficulty: str
    estimated_minutes: int
    modes: list[PracticeMode]
    # The buggy versions a debug session can start from.
    debug_challenges: list[DebugChallenge]
    function_name: str
    signature: str
    statement: str
    input_spec: dict[str, Any]
    output_spec: str
    constraints: list[Any]
    assumptions: list[Any]
    starter_code: str
    # In order of level; the client shows one at a time.
    hints: list[Any]
    learning_objectives: list[Any]
    check_mode: str
    review_status: str
    examples: list[ExampleTest]
    hidden_test_count: int


class RubricOut(BaseModel):
    problem_id: str
    version: int
    levels: dict[str, Any]
    criteria: list[Any]
    common_mistakes: list[Any]
    review_status: str


class JudgeTest(BaseModel):
    case_id: str
    kind: str
    input: dict[str, Any]
    expected: Any
    visible: bool
    position: int


class JudgeBundle(BaseModel):
    problem_id: str
    # The release the session started on; the tests come from it, not from the active release.
    release_id: uuid.UUID
    version: int
    function_name: str
    check_mode: str
    tests: list[JudgeTest]


def _modes(has_debugging: bool) -> list[PracticeMode]:
    return ["practice", "explain_only", "debug"] if has_debugging else ["practice", "explain_only"]


def _minutes(difficulty: str) -> int:
    return ESTIMATED_MINUTES.get(difficulty, ESTIMATED_MINUTES["medium"])


async def _progress(db: DbSession, user_id: uuid.UUID, problem_ids: list[str]) -> dict[str, ProblemProgress]:
    """The viewer's progress on each problem they have practised (any release)."""
    sessions = (
        await db.execute(
            select(PracticeSession.problem_id, PracticeSession.id, PracticeSession.status)
            .where(PracticeSession.user_id == user_id, PracticeSession.problem_id.in_(problem_ids))
            .order_by(PracticeSession.created_at.desc())
        )
    ).all()
    solved = set(
        (
            await db.scalars(
                select(PracticeSession.problem_id)
                .join(Run, Run.session_id == PracticeSession.id)
                .where(
                    PracticeSession.user_id == user_id,
                    PracticeSession.problem_id.in_(problem_ids),
                    Run.kind == "submit",
                    Run.status == "pass",
                )
                .distinct()
            )
        ).all()
    )
    progress: dict[str, ProblemProgress] = {}
    for problem_id in dict.fromkeys(row.problem_id for row in sessions):
        mine = [row for row in sessions if row.problem_id == problem_id]
        active = next((row.id for row in mine if row.status == lifecycle.ACTIVE), None)
        finished = any(row.status != lifecycle.ACTIVE for row in mine)
        status: Literal["solved", "attempted", "in_progress"] = (
            "solved" if problem_id in solved else "attempted" if finished else "in_progress"
        )
        progress[problem_id] = ProblemProgress(status=status, active_session_id=active, sessions=len(mine))
    return progress


def _hint_level(hint: Any) -> int:
    level = hint.get("level") if isinstance(hint, dict) else None
    return level if isinstance(level, int) else 0


async def _problem(db: DbSession, release_id: uuid.UUID, problem_id: str) -> Problem:
    problem = await db.get(Problem, (release_id, problem_id))
    if problem is None:
        raise not_found("problem", "problem_not_found")
    return problem


@router.get("/problems", response_model=ProblemPage)
async def list_problems(
    db: DbSession,
    release_id: ActiveRelease,
    paging: Paging,
    viewer: CurrentViewer,
    topic: Annotated[str | None, Query(min_length=1, max_length=60)] = None,
    difficulty: Difficulty | None = None,
    mode: PracticeMode | None = None,
    q: SearchText = None,
) -> ProblemPage:
    """Problems from easy to hard. `topic` matches the main topic or any listed topic; `mode`
    keeps problems that can be practised that way; `q` matches words in the title, statement or
    topics, or part of the title."""
    debuggable = await lifecycle.problems_with_debugging(db, release_id)
    where: list[ColumnElement[bool]] = [Problem.release_id == release_id]
    if mode == "debug":
        where.append(Problem.id.in_(debuggable))
    if topic is not None:
        where.append(or_(Problem.topic == topic, literal(topic) == any_(Problem.topics)))
    if difficulty is not None:
        where.append(Problem.difficulty == difficulty)
    if q is not None:
        document = ts_vector(Problem.title + " " + Problem.statement + " " + func.array_to_string(Problem.topics, " "))
        where.append(or_(document.bool_op("@@")(ts_query(q)), Problem.title.ilike(like_pattern(q), escape="\\")))
    total = int(await db.scalar(select(func.count()).select_from(Problem).where(*where)) or 0)
    rows = (
        await db.execute(
            select(Problem.id, Problem.title, Problem.topic, Problem.topics, Problem.difficulty, Problem.review_status)
            .where(*where)
            .order_by(_DIFFICULTY_ORDER, Problem.title)
            .offset(paging.offset)
            .limit(paging.page_size)
        )
    ).all()
    progress = (
        await _progress(db, viewer.user_id, [row.id for row in rows]) if viewer.user_id is not None and rows else {}
    )
    items = [
        ProblemSummary(
            id=row.id,
            title=row.title,
            topic=row.topic,
            topics=list(row.topics),
            difficulty=row.difficulty,
            review_status=row.review_status,
            estimated_minutes=_minutes(row.difficulty),
            modes=_modes(row.id in debuggable),
            progress=progress.get(row.id),
        )
        for row in rows
    ]
    listed = (
        select(Problem.id, func.unnest(Problem.topics).label("name")).where(Problem.release_id == release_id).subquery()
    )
    shared = select(listed.c.name).group_by(listed.c.name).having(func.count(listed.c.id.distinct()) > 1)
    topics = sorted((await db.scalars(shared)).all(), key=str.casefold)
    present = set(await db.scalars(select(Problem.difficulty).where(Problem.release_id == release_id).distinct()))
    return ProblemPage(
        items=items,
        page=paging.page,
        page_size=paging.page_size,
        total=total,
        topics=topics,
        difficulties=[d for d in get_args(Difficulty) if d in present],
    )


@router.get("/problems/{problem_id}", response_model=ProblemDetail, responses=NOT_FOUND_ERRORS)
async def get_problem(problem_id: Slug, db: DbSession, release_id: ActiveRelease) -> ProblemDetail:
    problem = await _problem(db, release_id, problem_id)
    tests = (
        await db.scalars(
            select(ProblemTest)
            .where(ProblemTest.release_id == release_id, ProblemTest.problem_id == problem_id)
            .order_by(ProblemTest.position)
        )
    ).all()
    assumptions = problem.body.get("assumptions")
    challenges = await lifecycle.debug_challenges(db, release_id, problem_id)
    return ProblemDetail(
        id=problem.id,
        version=problem.version,
        title=problem.title,
        topic=problem.topic,
        topics=list(problem.topics),
        difficulty=problem.difficulty,
        estimated_minutes=_minutes(problem.difficulty),
        modes=_modes(bool(challenges)),
        debug_challenges=[DebugChallenge(id=cid, title=title) for cid, title in challenges],
        function_name=problem.function_name,
        signature=problem.signature,
        statement=problem.statement,
        input_spec=problem.input_spec,
        output_spec=problem.output_spec,
        constraints=problem.constraints,
        assumptions=assumptions if isinstance(assumptions, list) else [],
        starter_code=problem.starter_code,
        hints=sorted(problem.hints, key=_hint_level),
        learning_objectives=problem.learning_objectives,
        check_mode=problem.check_mode,
        review_status=problem.review_status,
        examples=[
            ExampleTest(case_id=t.case_id, input=t.input, expected=t.expected, position=t.position)
            for t in tests
            if t.visible
        ],
        hidden_test_count=sum(1 for t in tests if not t.visible),
    )


@router.get("/problems/{problem_id}/rubric", response_model=RubricOut, responses=NOT_FOUND_ERRORS)
async def get_rubric(problem_id: Slug, db: DbSession, release_id: ActiveRelease) -> RubricOut:
    await _problem(db, release_id, problem_id)
    rubric = await db.get(Rubric, (release_id, problem_id))
    if rubric is None:
        raise not_found("rubric for this problem", "rubric_not_found")
    return RubricOut(
        problem_id=rubric.problem_id,
        version=rubric.version,
        levels=rubric.levels,
        criteria=rubric.criteria,
        common_mistakes=rubric.common_mistakes,
        review_status=rubric.review_status,
    )


@router.get(
    "/problems/{problem_id}/judge-bundle",
    response_model=JudgeBundle,
    responses={
        401: {"description": "Not signed in"},
        403: {"description": "No active practice session of yours for this problem"},
    },
)
async def get_judge_bundle(
    problem_id: Slug,
    session_id: Annotated[uuid.UUID, Query(description="The caller's active practice session for this problem.")],
    db: DbSession,
    viewer: CurrentViewer,
    response: Response,
) -> JudgeBundle:
    """Every test, hidden ones included, for the in-browser runner to check a submission."""
    user_id = require_user_id(viewer)
    session = await db.scalar(
        select(PracticeSession).where(
            PracticeSession.id == session_id,
            PracticeSession.user_id == user_id,
            PracticeSession.problem_id == problem_id,
            PracticeSession.status == "active",
        )
    )
    if session is None:
        raise AppError(403, "no_active_session", "Start a practice session for this problem to run all of its tests.")
    problem = await _problem(db, session.release_id, problem_id)
    tests = (
        await db.scalars(
            select(ProblemTest)
            .where(ProblemTest.release_id == session.release_id, ProblemTest.problem_id == problem_id)
            .order_by(ProblemTest.position)
        )
    ).all()
    response.headers["Cache-Control"] = "private, no-store"
    return JudgeBundle(
        problem_id=problem.id,
        release_id=session.release_id,
        version=problem.version,
        function_name=problem.function_name,
        check_mode=problem.check_mode,
        tests=[
            JudgeTest(
                case_id=t.case_id,
                kind=t.kind,
                input=t.input,
                expected=t.expected,
                visible=t.visible,
                position=t.position,
            )
            for t in tests
        ],
    )
