"""What the rules look at in a session, and the proof a finding must point at."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict, dataclass, replace
from typing import Any

NOTE = "note"
TRANSCRIPT = "transcript"
CODE = "code"
RUN = "run"


@dataclass(frozen=True)
class Statement:
    """One sentence the learner wrote or said, word for word."""

    text: str
    t_ms: int
    # "note" or "transcript"
    source: str
    # The candidate.note event, or the transcript segment, that holds it.
    source_id: str


@dataclass(frozen=True)
class CodeVersion:
    revision: int
    t_ms: int


@dataclass(frozen=True)
class RunFact:
    run_id: str
    t_ms: int
    revision: int
    # "run" or "submit"
    kind: str
    status: str
    passed: int
    total: int


@dataclass(frozen=True)
class HintFact:
    hint_id: str
    t_ms: int


@dataclass(frozen=True)
class Evidence:
    kind: str
    t_ms: int
    quote: str | None = None
    # The code as it was then.
    revision: int | None = None
    run_id: str | None = None
    source_id: str | None = None
    # What a quote was matched with: a point of the rubric, or an approach.
    concept: str | None = None

    def to_json(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class Record:
    """Everything stored about a session that a finding may point at."""

    statements: Sequence[Statement]
    code: Sequence[CodeVersion]
    runs: Sequence[RunFact]
    # The hints that were shown, each once.
    hints: Sequence[HintFact] = ()
    # When an interview noticed code being written before any approach was given.
    rushed_t_ms: int | None = None
    # The code as it was at the last submit, or else at the end.
    final_code: str | None = None

    def revision_at(self, t_ms: int) -> int | None:
        return max((c.revision for c in self.code if c.t_ms <= t_ms), default=None)

    def quote(self, statement: Statement) -> Evidence:
        return Evidence(
            kind=statement.source,
            t_ms=statement.t_ms,
            quote=statement.text,
            revision=self.revision_at(statement.t_ms),
            source_id=statement.source_id,
        )

    def run(self, run: RunFact) -> Evidence:
        return Evidence(kind=RUN, t_ms=run.t_ms, revision=run.revision, run_id=run.run_id)

    def holds(self, evidence: Evidence) -> bool:
        """The evidence is in this record, exactly."""
        if evidence.revision is not None and all(c.revision != evidence.revision for c in self.code):
            return False
        if evidence.kind in (NOTE, TRANSCRIPT):
            return bool(evidence.quote) and any(
                replace(evidence, concept=None) == self.quote(s) for s in self.statements
            )
        if evidence.kind == RUN:
            return any(evidence == self.run(r) for r in self.runs)
        return evidence.kind == CODE and any(
            (c.revision, c.t_ms) == (evidence.revision, evidence.t_ms) for c in self.code
        )
