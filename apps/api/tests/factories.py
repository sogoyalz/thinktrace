"""Small helpers that insert valid rows, so each test states only what it is about."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.ids import uuid7
from thinktrace_api.models import ContentItem, ContentRelease, Module, PracticeSession, Problem, User


async def add(session: AsyncSession, *rows: Any) -> None:
    session.add_all(rows)
    await session.flush()


def user(**overrides: Any) -> User:
    values: dict[str, Any] = {
        "email": f"learner-{uuid.uuid4().hex[:8]}@example.com",
        "password_hash": "argon2id$not-a-real-hash",
        "display_name": "Test Learner",
        **overrides,
    }
    return User(**values)


def release(**overrides: Any) -> ContentRelease:
    values: dict[str, Any] = {"content_hash": uuid.uuid4().hex, "git_commit": None, **overrides}
    return ContentRelease(**values)


def problem(release_id: uuid.UUID, problem_id: str = "pair-sum", **overrides: Any) -> Problem:
    values: dict[str, Any] = {
        "release_id": release_id,
        "id": problem_id,
        "version": 1,
        "title": "Pair Sum",
        "topic": "hashing",
        "topics": ["hashing", "arrays"],
        "difficulty": "easy",
        "function_name": "pair_sum",
        "signature": "def pair_sum(values: list[int], target: int) -> list[int]:",
        "statement": "Return two indices whose values add up to the target.",
        "input_spec": {"values": "list of integers"},
        "output_spec": "two indices",
        "constraints": [],
        "starter_code": "def pair_sum(values, target):\n    pass\n",
        "hints": [],
        "approaches": [],
        "edge_cases": [],
        "follow_ups": [],
        "learning_objectives": [],
        "check_mode": "valid-pair",
        "review_status": "draft",
        "body": {},
        **overrides,
    }
    return Problem(**values)


def module(release_id: uuid.UUID, module_id: str = "os", **overrides: Any) -> Module:
    values: dict[str, Any] = {
        "release_id": release_id,
        "id": module_id,
        "kind": "knowledge",
        "title": "Operating systems",
        "position": 0,
    }
    return Module(**{**values, **overrides})


def item(release_id: uuid.UUID, item_id: str = "os-processes", module_id: str = "os", **overrides: Any) -> ContentItem:
    values: dict[str, Any] = {
        "release_id": release_id,
        "id": item_id,
        "module_id": module_id,
        "kind": "question",
        "position": 0,
        "title": "Processes and threads",
        "body": {"question": "What is the difference between a process and a thread?"},
    }
    return ContentItem(**{**values, **overrides})


def practice_session(
    user_id: uuid.UUID, release_id: uuid.UUID, problem_id: str = "pair-sum", **overrides: Any
) -> PracticeSession:
    values: dict[str, Any] = {
        "id": uuid7(),
        "user_id": user_id,
        "mode": "practice",
        "release_id": release_id,
        "problem_id": problem_id,
        "problem_version": 1,
    }
    return PracticeSession(**{**values, **overrides})
