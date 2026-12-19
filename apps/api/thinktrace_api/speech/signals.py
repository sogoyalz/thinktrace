"""What the interviewer in a mock interview may react to in the learner's words (Step 13's
policy): naming an algorithm without a reason, an unexpected cost, and saying sorry for a pause.

There are only words once a recording has been stopped and turned into text, so these come late
or not at all. The interview works without them.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from thinktrace_api.feedback import session_rules
from thinktrace_api.feedback.evidence import TRANSCRIPT, Statement
from thinktrace_api.feedback.matching import sentences
from thinktrace_api.feedback.service import problem_facts
from thinktrace_api.models import PracticeSession, Problem, Recording, Rubric, TranscriptSegment

SIMULATOR = "simulator"
_SORRY = re.compile(
    r"\b(?:sorry|apologi[sz]e|excuse me)\b.{0,40}\b(?:pause|paused|silen\w+|quiet|thinking|moment|second|slow|long)\b"
    r"|\b(?:pause|silence|quiet)\b.{0,20}\bsorry\b",
    re.IGNORECASE,
)


def signals_in(facts: session_rules.ProblemFacts, statements: Sequence[Statement]) -> list[str]:
    found = []
    if session_rules.names_without_reason(facts, statements):
        found.append("names_without_reason")
    if session_rules.unexpected_times(facts, statements):
        found.append("complexity_wrong")
    if any(_SORRY.search(s.text) for s in statements):
        found.append("apologizes_for_pause")
    return found


async def signals_for(db: AsyncSession, recording: Recording, segments: Sequence[TranscriptSegment]) -> list[str]:
    if recording.session_id is None or not segments:
        return []
    session = await db.get(PracticeSession, recording.session_id)
    if session is None or session.mode != SIMULATOR or session.status != "active":
        return []
    problem = await db.get_one(Problem, (session.release_id, session.problem_id))
    rubric = await db.get(Rubric, (session.release_id, session.problem_id))
    statements = [
        Statement(sentence, s.start_ms, TRANSCRIPT, str(s.id))
        for s in segments
        for sentence in sentences(s.text if s.corrected_text is None else s.corrected_text)
    ]
    return signals_in(problem_facts(problem, rubric), statements)
