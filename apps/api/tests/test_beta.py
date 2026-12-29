"""The counts for a beta (beta.py)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from tests import factories as f
from thinktrace_api import beta
from thinktrace_api.models import DailyActivity, Evaluation, Finding, UserSettings

pytestmark = pytest.mark.anyio
NOW = datetime(2027, 1, 20, tzinfo=UTC)
START = datetime(2027, 1, 10, tzinfo=UTC)


async def test_it_counts_the_group_and_names_nobody(session: AsyncSession) -> None:
    joined = START + timedelta(days=1)
    ann, ben = (f.user(display_name=name, created_at=joined) for name in ("Ann", "Ben"))
    before, admin = f.user(created_at=START - timedelta(days=1)), f.user(role="admin", created_at=joined)
    release = f.release()
    await f.add(session, ann, ben, before, admin, release)
    await f.add(session, f.problem(release.id))
    done = f.practice_session(ann.id, release.id, mode="simulator", status="complete")
    old = NOW - timedelta(days=3)
    await f.add(
        session,
        UserSettings(user_id=ann.id, onboarded_at=joined),
        DailyActivity(user_id=ann.id, day=date(2027, 1, 11)),
        DailyActivity(user_id=ann.id, day=date(2027, 1, 12)),
        DailyActivity(user_id=ben.id, day=date(2027, 1, 11)),
        done,
        f.practice_session(ben.id, release.id, status="active", updated_at=old),
        f.practice_session(ben.id, release.id, status="active", updated_at=NOW),
        f.practice_session(before.id, release.id, status="complete"),
        f.practice_session(admin.id, release.id, status="complete"),
    )
    for digest in ("first", "again"):  # asked for twice: the same part
        evaluation = Evaluation(session_id=done.id, engine="rules-v4", input_digest=digest, output={})
        await f.add(session, evaluation)
        finding = {"kind": "observed-gap", "level": "partly", "explanation": "e", "dispute_status": "open"}
        await f.add(session, Finding(evaluation_id=evaluation.id, position=0, criterion_id="approach", **finding))

    found = await beta.report(session, START, NOW)
    counts = {line.what: (line.count, line.of) for lines in found.values() for line in lines}
    assert counts == {
        "signed up": (2, None),
        "finished the welcome questions": (1, 2),
        "finished a lesson": (0, 2),
        "answered a question or a drill": (0, 2),
        "started a practice session": (1, 2),
        "finished a practice session": (0, 1),
        "started a mock interview": (1, 2),
        "finished a mock interview": (1, 1),
        "recorded their voice": (0, 2),
        "came back on another day": (1, 2),
        "started": (3, None),
        "finished": (1, 3),
        "left unfinished for more than a day": (1, 3),
        "parts given": (1, None),
        "called wrong by the learner": (1, 1),
        "problems with a lesson's sound": (0, None),
    }
    text = beta.as_text(found)
    assert "1 of 2     came back on another day" in text
    assert "Keep them to yourself" in text
    assert "Ann" not in text
