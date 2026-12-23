"""A small, hand-made content release for API tests, and an app that reads it.

`seed_content` writes through the test's session; `build_app` reads through the same
connection (ConnectionDatabase), so requests see the seeded rows and the test's rollback
removes them.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from tests import factories as f
from tests.conftest import ConnectionDatabase, make_settings
from thinktrace_api.main import create_app
from thinktrace_api.models import AudioClip, AudioGroup, ProblemTest, ReplayDemo, Rubric
from thinktrace_api.storage import LocalStorage, Storage
from thinktrace_api.viewer import Viewer, get_viewer

V1 = "/api/v1"
CLIP_SHA = "ab" * 32
CLIP_KEY = f"audio/course-01-01.{CLIP_SHA}.mp3"
CLIP_BYTES = b"ID3" + bytes(range(256)) * 4
HIDDEN_MARKER = 777_777  # only in a hidden test case


@dataclass(frozen=True)
class Seeded:
    release_id: uuid.UUID


async def seed_content(session: AsyncSession, *, status: str = "active", title_suffix: str = "") -> Seeded:
    rel = f.release(status=status, activated_at=datetime.now(UTC) if status == "active" else None)
    await f.add(session, rel)
    r = rel.id
    await f.add(
        session,
        f.problem(
            r,
            "pair-sum",
            title="Pair Sum" + title_suffix,
            hints=[
                {"id": "hint-2", "level": 2, "text": "Store what you have seen."},
                {"id": "hint-1", "level": 1, "text": "What value completes the pair?"},
            ],
            approaches=[{"id": "hash", "idea": "SECRET-APPROACH"}],
            edge_cases=["SECRET-EDGE"],
            body={"assumptions": ["the list fits in memory"], "correctness": "SECRET-CORRECTNESS"},
        ),
        f.problem(
            r,
            "all-subsets",
            title="All Subsets",
            topic="backtracking",
            topics=["backtracking", "recursion"],
            difficulty="medium",
            statement="Return every subset of the distinct values.",
            check_mode="sorted-groups",
        ),
        f.problem(
            r,
            "word-ladder",
            title="Word Ladder",
            topic="graphs",
            topics=["graphs", "breadth-first search", "hashing"],
            difficulty="hard",
            statement="Find the shortest transformation sequence.",
        ),
    )
    await f.add(
        session,
        ProblemTest(
            release_id=r,
            problem_id="pair-sum",
            case_id="example-1",
            kind="example",
            input={"values": [2, 7, 11], "target": 9},
            expected=[0, 1],
            visible=True,
            position=0,
        ),
        ProblemTest(
            release_id=r,
            problem_id="pair-sum",
            case_id="edge-1",
            kind="edge",
            input={"values": [-HIDDEN_MARKER, 1], "target": 2},
            expected=[],
            visible=False,
            position=1,
        ),
        Rubric(
            release_id=r,
            problem_id="pair-sum",
            version=1,
            levels={"0": "wrong", "3": "strong"},
            criteria=[{"id": "assumptions", "weight": 100}],
            common_mistakes=["reusing an index"],
            review_status="draft",
        ),
    )
    await f.add(
        session,
        f.module(r, "course", kind="course", title="Interview course", position=0),
        f.module(r, "os", kind="knowledge", title="Operating systems", position=1, settings={"answer_seconds": 90}),
        f.module(r, "pressure", kind="pressure", title="Pressure", position=2),
        f.module(r, "debugging", kind="debugging", title="Debugging", position=3),
        f.module(r, "coaching", kind="coaching", title="Coaching lines", position=4),
        AudioGroup(
            release_id=r,
            group_id="course-01",
            title="Course 1",
            category="course",
            sequence=1,
            objective="Why reasoning out loud matters",
            disclosure=None,
            review_status="draft",
        ),
    )
    await f.add(
        session,
        AudioClip(
            release_id=r,
            asset_id="course-01-01",
            group_id="course-01",
            position=0,
            speaker_role="instructor",
            display_text="Welcome to the first chapter.",
            duration_ms=2100,
            sha256=CLIP_SHA,
            storage_key=CLIP_KEY,
        ),
        AudioClip(
            release_id=r,
            asset_id="course-01-02",
            group_id="course-01",
            position=1,
            speaker_role="candidate",
            display_text="Let me think out loud.",
            duration_ms=1500,
            sha256=None,
            storage_key=None,
        ),
        f.item(
            r,
            "course-01",
            "course",
            kind="chapter",
            title="Course 1: technical interviews",
            audio_group_id="course-01",
            body={
                "turns": [{"id": "course-01-01", "clip_id": "course-01-01", "text": "Welcome to the first chapter."}]
            },
        ),
        f.item(
            r,
            "os-processes",
            "os",
            position=0,
            level="intro",
            title="What is a process?",
            body={"question": "What is a process?", "text": "A process owns memory; a scheduler picks threads."},
        ),
        f.item(
            r,
            "os-deadlock",
            "os",
            position=1,
            level="core",
            title="What is a deadlock?",
            body={"question": "What is a deadlock?", "text": "Two threads wait on each other's locks forever."},
        ),
        f.item(
            r,
            "os-scheduling",
            "os",
            position=2,
            level="core",
            title="How does 100%_fair scheduling work?",
            body={"question": "Scheduling", "text": "The scheduler shares the processor between threads."},
        ),
        f.item(
            r,
            "greedy-coins",
            "pressure",
            kind="scenario",
            title="Why not take the largest coin first?",
            body={"text": "The interviewer pushes back on a greedy coin choice."},
        ),
        f.item(
            r,
            "greedy-coins",
            "debugging",
            kind="challenge",
            title="Fewest coins by taking the largest coin",
            body={"text": "Find the bug in the greedy coin code.", "fixed_code": "def fewest_coins(): ..."},
        ),
        f.item(
            r,
            "coach-deadlock",
            "coaching",
            kind="feedback_line",
            title="You named the deadlock clearly",
            body={"text": "You named the deadlock clearly and early."},
        ),
        ReplayDemo(
            release_id=r,
            id="replay-pair-sum",
            group_id=None,
            problem_id="pair-sum",
            category="full-interview",
            title="Pair Sum: full interview",
            duration_ms=60_000,
            events=[{"t_ms": 0, "type": "speech", "turn": "t-1"}],
            feedback=[{"criterion": "assumptions"}],
        ),
        ReplayDemo(
            release_id=r,
            id="replay-word-ladder",
            group_id=None,
            problem_id="word-ladder",
            category="worked-interview",
            title="Word Ladder: worked interview",
            duration_ms=30_000,
            events=[],
            feedback=[],
        ),
    )
    # The importer's search document: the title (weight A) and the other text (weight B).
    await session.execute(
        text(
            "UPDATE content_items SET search ="
            " setweight(to_tsvector('english'::regconfig, title), 'A')"
            " || setweight(to_tsvector('english'::regconfig, coalesce(body->>'text', '')), 'B')"
            " WHERE release_id = :r"
        ),
        {"r": r},
    )
    return Seeded(r)


def build_app(
    connection: AsyncConnection, *, viewer: Viewer | None = None, storage: Storage | None = None, **settings: Any
) -> FastAPI:
    app = create_app(make_settings(**settings), database=ConnectionDatabase(connection), storage=storage)
    if viewer is not None:
        app.dependency_overrides[get_viewer] = lambda: viewer
    return app


def make_store(tmp_path: Path) -> LocalStorage:
    """Local storage holding the one seeded clip file."""
    storage = LocalStorage(tmp_path / "store", link_key=b"a test signing key, not a secret")
    path = storage.path_for(CLIP_KEY)
    path.parent.mkdir(parents=True)
    path.write_bytes(CLIP_BYTES)
    return storage
