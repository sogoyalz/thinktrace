"""Pydantic models for every content file, using the field names already in the JSON.

Models check the fields the website relies on and allow extra fields: the importer stores each
source object whole (`body`), so a new optional field in the content needs no code change.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Slug = Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9._-]*$", max_length=120)]
Text = Annotated[str, StringConstraints(min_length=1)]
TextList = list[Text]


class Open(BaseModel):
    model_config = ConfigDict(extra="allow", frozen=True)


# --- problems ------------------------------------------------------------------------------


class ProblemFile(Open):
    id: Slug
    version: int
    title: Text
    topic: Text
    topics: TextList
    difficulty: Literal["easy", "medium", "hard"]
    language: Literal["python"]
    function: Text
    signature: Text
    statement: Text
    input: dict[str, Any]
    output: Text
    constraints: list[Any]
    starter_code: Text
    hints: list[Any]
    approaches: list[Any]
    edge_cases: list[Any]
    follow_ups: list[Any]
    learning_objectives: list[Any]
    review_status: Text
    lessons: list[Slug] = []


class TestCase(Open):
    id: Slug
    kind: Literal["example", "edge"]
    input: dict[str, Any]
    expected: Any


class TestsFile(Open):
    problem_id: Slug
    version: int
    check: Literal["exact", "unordered", "sorted-groups", "valid-pair", "valid-topo", "linked-list", "linked-cycle"]
    cases: Annotated[list[TestCase], Field(min_length=1)]


class Criterion(Open):
    id: Slug
    name: Text
    weight: int


class RubricFile(Open):
    problem_id: Slug
    version: int
    levels: dict[str, Any]
    criteria: Annotated[list[Criterion], Field(min_length=1)]
    common_mistakes: list[str]
    review_status: Text


# --- question modules ----------------------------------------------------------------------


class ModuleFile(Open):
    about: Text


class KnowledgeQuestion(Open):
    id: Slug
    level: Literal["intro", "core", "deeper"]
    question: Text
    key_points: Annotated[TextList, Field(min_length=1)]
    follow_ups: TextList
    common_mistakes: TextList
    audio: Slug


class KnowledgeFile(ModuleFile):
    questions: Annotated[list[KnowledgeQuestion], Field(min_length=1)]


class Prompt(Open):
    id: Slug
    prompt: Text
    assesses: Text
    include: TextList
    avoid: TextList
    audio: Slug


class PromptFile(ModuleFile):
    structure: TextList
    prompts: Annotated[list[Prompt], Field(min_length=1)]


class SystemDesignTopic(Open):
    id: Slug
    title: Text
    intro: Text
    clarify: TextList
    components: TextList
    trade_offs: TextList
    common_mistakes: TextList
    audio: Slug
    walkthrough: Text
    walkthrough_audio: Slug


class SystemDesignFile(ModuleFile):
    topics: Annotated[list[SystemDesignTopic], Field(min_length=1)]


# --- drills --------------------------------------------------------------------------------


class Exercise(Open):
    id: Slug
    kind: Text
    topic: Text
    difficulty: Text
    problem_id: Slug | None = None
    prompt: Text
    required_concepts: list[Any]
    model_answer: Text


class ExerciseBank(ModuleFile):
    sets: dict[Slug, Annotated[list[Exercise], Field(min_length=1)]]


class GymExercise(Open):
    id: Slug
    kind: Text
    problem_id: Slug | None = None
    time_limit_s: Annotated[int, Field(gt=0)]
    prompt: Text
    focus: TextList
    model_answer: Text
    audio: Slug


class GymFile(ModuleFile):
    criteria: dict[str, Text]
    exercises: Annotated[list[GymExercise], Field(min_length=1)]


class InterruptionDrill(Open):
    id: Slug
    when: Text
    interviewer: Text
    model_recovery: Text
    principle: Text
    audio: Slug


class InterruptionFile(ModuleFile):
    drills: Annotated[list[InterruptionDrill], Field(min_length=1)]


class PressureScenario(Open):
    id: Slug
    problem_id: Slug
    kind: Text
    interviewer: Text
    what_changes: Text
    expected_reasoning: TextList
    model_response: Text
    coaching: Text
    audio: Slug


class PressureFile(ModuleFile):
    scenarios: Annotated[list[PressureScenario], Field(min_length=1)]


class DebugChallenge(Open):
    id: Slug
    set: Slug
    title: Text
    problem_id: Slug | None = None  # some bugs are standalone functions, not from a problem
    function: Text
    bug_kind: Text
    question: Text
    hint: Text
    explanation: Text
    root_cause: Text
    fix: Text
    cases: Annotated[list[Any], Field(min_length=1)]


class DebugFile(ModuleFile):
    challenges: Annotated[list[DebugChallenge], Field(min_length=1)]


class CodeReview(Open):
    id: Slug
    problem_id: Slug
    function: Text
    intro: Text
    submission: Text
    findings: Annotated[list[dict[str, Any]], Field(min_length=1)]
    improved: Text
    audio: Slug


class CodeReviewFile(ModuleFile):
    finding_kinds: TextList
    reviews: Annotated[list[CodeReview], Field(min_length=1)]


class ConsistencyScenario(Open):
    id: Slug
    challenge: Slug
    problem_id: Slug | None = None
    function: Text
    claim: Text
    code: Text
    label: Literal["consistent", "inconsistent"]
    explanation: Text
    reveal_audio: Slug


class ConsistencyFile(ModuleFile):
    scenarios: Annotated[list[ConsistencyScenario], Field(min_length=1)]


class StudioComparison(Open):
    id: Slug
    problem_id: Slug
    default_approach: Text
    deciding_question: Text
    approaches: Annotated[list[dict[str, Any]], Field(min_length=1)]
    summary: Text
    audio: Slug


class StudioFile(ModuleFile):
    comparisons: Annotated[list[StudioComparison], Field(min_length=1)]


class CoachingLine(Open):
    id: Slug
    set: Slug
    problem_id: Slug | None = None
    criterion: Text
    kind: Text
    line: Text


class CoachingFile(ModuleFile):
    items: Annotated[list[CoachingLine], Field(min_length=1)]


# --- audio, replay and simulator -----------------------------------------------------------


class Turn(Open):
    id: Slug
    speaker: Text
    text: Text
    note: str | None = None
    reuse: Slug | None = None


class ScriptGroup(Open):
    group_id: Slug
    title: Text
    sequence: int
    category: Slug
    problem_id: Slug | None = None
    objective: str | None = None
    review_status: Text
    disclosure: str | None = None
    allow_partial: bool = False
    turns: Annotated[list[Turn], Field(min_length=1)]


class ManifestAsset(Open):
    asset_id: Slug
    lesson_id: Slug
    order: Annotated[int, Field(ge=0)]
    speaker_role: Text
    display_text: Text
    path: str | None = None
    file_sha256: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")] | None = None
    duration_ms: Annotated[int, Field(ge=0)] | None = None
    status: Text
    rights_status: str | None = None


class Manifest(Open):
    assets: Annotated[list[ManifestAsset], Field(min_length=1)]


class TranscriptClip(Open):
    status: Text
    path: str | None = None


class TranscriptVerification(Open):
    clips: dict[str, TranscriptClip]


class ReplayDemo(Open):
    id: Slug
    group_id: Slug | None = None
    problem_id: Slug | None = None
    category: Text
    title: Text
    duration_ms: Annotated[int, Field(ge=0)]
    events: Annotated[list[dict[str, Any]], Field(min_length=1)]
    feedback: list[Any]


class ReplayFile(Open):
    demos: Annotated[list[ReplayDemo], Field(min_length=1)]


class SimulatorProbes(Open):
    signals: TextList
    holds: TextList
    uncounted: TextList
    max_per_stage: dict[Literal["light", "standard", "deep"], Annotated[int, Field(ge=0, le=5)]]


class SimulatorPolicyFile(Open):
    start_stage: Text
    stages: TextList
    events: dict[str, Any]
    hint_ladder: dict[str, Any]
    rules: Annotated[list[Any], Field(min_length=1)]
    probes: SimulatorProbes | None = None
