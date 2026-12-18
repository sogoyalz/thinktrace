"""Read every content file into validated rows, ready to insert. No database access here.

Rows are plain dicts keyed by column name (without release_id). Each item's `body` is the
source object from its file, unchanged, plus a few derived keys the website needs and the
file does not spell out:

- script-based items (course, AlgoHear, interviews): each turn gets `clip_id`, the clip that
  plays for it (the turn's own clip, or the one it reuses);
- exercises: `set` (the bank groups them by set) and `audio` (the prompt's clip);
- coaching lines: `audio`, the clip that speaks the line;
- debugging challenges: `buggy_code`, `fixed_code` and `audio_clips` (question, hint and
  explanation clip ids);
- consistency scenarios: `code_source`, the code file the scenario points at.

problems/*/reference.py is never read.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from thinktrace_api.content_import import schemas as s
from thinktrace_api.content_import.source import ContentSource
from thinktrace_api.models.content import STT_STATUSES

Row = dict[str, Any]

MANIFEST = "content/audio/manifest.json"
TRANSCRIPT_CHECKS = "docs/automation/TRANSCRIPT_VERIFICATION.json"
INTERVIEW_CATEGORIES = frozenset(
    {"worked-interview", "contrast-interview", "full-interview", "recovery-interview", "weak-variant"}
)

# Insert order: parents before the rows that point at them.
TABLES = (
    "problems",
    "problem_tests",
    "rubrics",
    "modules",
    "audio_groups",
    "audio_clips",
    "content_items",
    "replay_demos",
    "simulator_policies",
)


def storage_key(asset_id: str, sha256: str) -> str:
    """Where a clip's MP3 lives in storage. The digest makes a re-recorded clip a new object."""
    return f"audio/{asset_id}.{sha256}.mp3"


@dataclass(frozen=True)
class ContentBundle:
    content_hash: str
    files_read: list[str]  # paths relative to the repo root
    tables: dict[str, list[Row]]
    # (module_id, item_id) -> (title text, other searchable text); weights A and B.
    search: dict[tuple[str, str], tuple[str, str]]

    def counts(self) -> dict[str, Any]:
        tests = self.tables["problem_tests"]
        clips = self.tables["audio_clips"]
        return {
            "tables": {name: len(self.tables[name]) for name in TABLES},
            "modules": dict(Counter(item["module_id"] for item in self.tables["content_items"])),
            "tests": {
                "visible": sum(1 for t in tests if t["visible"]),
                "hidden": sum(1 for t in tests if not t["visible"]),
            },
            "clips": {"transcript_checked": sum(1 for c in clips if c["stt_status"] is not None)},
        }


@dataclass(frozen=True)
class _ModuleSpec:
    id: str
    kind: str
    title: str
    source: str | None = None  # the module's file; None for modules built from audio scripts
    about: str | None = None  # for modules without a file of their own


# Learner-facing order: the course, then lessons and model interviews, then question banks,
# then drills. Titles are the website's names for each area.
MODULES: tuple[_ModuleSpec, ...] = (
    _ModuleSpec(
        "course", "course", "Interview course", about="A spoken course on how technical interviews work, in chapters."
    ),
    _ModuleSpec(
        "algohear", "algohear", "AlgoHear", about="Short audio lessons on data structures and algorithm patterns."
    ),
    _ModuleSpec(
        "interviews",
        "interviews",
        "Model interviews",
        about="Complete mock interviews to listen to: strong, weak, contrasting and recovering candidates.",
    ),
    _ModuleSpec("os", "knowledge", "Operating systems", "content/knowledge/os.json"),
    _ModuleSpec("concurrency", "knowledge", "Concurrency", "content/knowledge/concurrency.json"),
    _ModuleSpec("databases", "knowledge", "Databases", "content/knowledge/databases.json"),
    _ModuleSpec("networking", "knowledge", "Networking", "content/knowledge/networking.json"),
    _ModuleSpec("oop", "knowledge", "Object-oriented programming", "content/knowledge/oop.json"),
    _ModuleSpec("testing", "knowledge", "Software engineering and testing", "content/knowledge/testing.json"),
    _ModuleSpec("resume", "resume", "Projects and resume", "content/resume/prompts.json"),
    _ModuleSpec("behavioral", "behavioral", "Behavioural questions", "content/behavioral/prompts.json"),
    _ModuleSpec("system-design", "system_design", "System design", "content/system_design/topics.json"),
    _ModuleSpec("exercises", "exercises", "Spoken exercises", "content/exercises/bank.json"),
    _ModuleSpec("gym", "gym", "Communication gym", "content/gym/exercises.json"),
    _ModuleSpec("interruptions", "interruptions", "Interruptions and recovery", "content/interruptions/drills.json"),
    _ModuleSpec("pressure", "pressure", "Interview under pressure", "content/pressure/scenarios.json"),
    _ModuleSpec("debugging", "debugging", "Spoken debugging", "content/debugging/challenges.json"),
    _ModuleSpec("code-review", "code_review", "Code review", "content/code_review/reviews.json"),
    _ModuleSpec("consistency", "consistency", "Speech and code consistency", "content/consistency/scenarios.json"),
    _ModuleSpec("studio", "studio", "Solution studio", "content/studio/comparisons.json"),
    _ModuleSpec("coaching", "coaching", "Coaching lines", "content/coaching/feedback.json"),
)

_MODULE_FILE_MODELS: dict[str, tuple[type[s.ModuleFile], str]] = {
    "knowledge": (s.KnowledgeFile, "questions"),
    "resume": (s.PromptFile, "prompts"),
    "behavioral": (s.PromptFile, "prompts"),
    "system_design": (s.SystemDesignFile, "topics"),
    "exercises": (s.ExerciseBank, "sets"),
    "gym": (s.GymFile, "exercises"),
    "interruptions": (s.InterruptionFile, "drills"),
    "pressure": (s.PressureFile, "scenarios"),
    "debugging": (s.DebugFile, "challenges"),
    "code_review": (s.CodeReviewFile, "reviews"),
    "consistency": (s.ConsistencyFile, "scenarios"),
    "studio": (s.StudioFile, "comparisons"),
    "coaching": (s.CoachingFile, "items"),
}
_NOT_SETTINGS = {"schema_version", "module", "about"}


def load_content(repo_root: Path) -> ContentBundle:
    """Read and validate everything under `repo_root`/content (and the transcript checks).
    Raises ContentError listing every problem found."""
    loader = _Loader(ContentSource(repo_root))
    loader.load_problems()
    loader.load_audio()
    loader.load_modules()
    loader.load_replay_demos()
    loader.load_simulator_policy()
    loader.src.raise_if_problems()
    return ContentBundle(
        content_hash=loader.src.content_hash(),
        files_read=loader.src.paths_read,
        tables=loader.tables,
        search=loader.search,
    )


def _text(*parts: object) -> str:
    """Join strings and lists of strings (one level deep) into one searchable text."""
    out: list[str] = []
    for part in parts:
        if isinstance(part, str):
            out.append(part)
        elif isinstance(part, Iterable):
            out.extend(p for p in part if isinstance(p, str))
    return "\n".join(out)


class _Loader:
    def __init__(self, src: ContentSource) -> None:
        self.src = src
        self.tables: dict[str, list[Row]] = {name: [] for name in TABLES}
        self.search: dict[tuple[str, str], tuple[str, str]] = {}
        self.problems: dict[str, s.ProblemFile] = {}
        self.groups: dict[str, tuple[s.ScriptGroup, dict[str, Any]]] = {}
        self.clips: dict[str, s.ManifestAsset] = {}
        self.debug_challenges: set[str] = set()
        self.module_sizes: Counter[str] = Counter()

    # --- problems ---------------------------------------------------------------------------

    def load_problems(self) -> None:
        folder = self.src.path("content/problems")
        names = sorted(p.name for p in folder.iterdir() if p.is_dir()) if folder.is_dir() else []
        if not names:
            self.src.problem("content/problems", "no problem folders found")
        for name in names:
            self._load_problem(f"content/problems/{name}", name)

    def _load_problem(self, base: str, folder: str) -> None:
        problem_file = self.src.load(f"{base}/problem.json", s.ProblemFile)
        tests_file = self.src.load(f"{base}/tests.json", s.TestsFile)
        rubric_file = self.src.load(f"{base}/rubric.json", s.RubricFile)
        if problem_file is None or tests_file is None or rubric_file is None:
            return
        (problem, raw), (tests, raw_tests), (rubric, raw_rubric) = problem_file, tests_file, rubric_file
        ok = True
        if problem.id != folder:
            self.src.problem(f"{base}/problem.json", f"id {problem.id!r} does not match the folder name")
            ok = False
        for label, other in (("tests.json", tests.problem_id), ("rubric.json", rubric.problem_id)):
            if other != problem.id:
                self.src.problem(f"{base}/{label}", f"problem_id {other!r} should be {problem.id!r}")
                ok = False
        duplicates = [case for case, n in Counter(c.id for c in tests.cases).items() if n > 1]
        if duplicates:
            self.src.problem(f"{base}/tests.json", f"duplicate case ids: {', '.join(duplicates)}")
            ok = False
        weight = sum(c.weight for c in rubric.criteria)
        if weight != 100:
            self.src.problem(f"{base}/rubric.json", f"criteria weights add up to {weight}, not 100")
            ok = False
        if not ok:
            return

        self.problems[problem.id] = problem
        self.tables["problems"].append(
            {
                "id": problem.id,
                "version": problem.version,
                "title": problem.title,
                "topic": problem.topic,
                "topics": list(problem.topics),
                "difficulty": problem.difficulty,
                "function_name": problem.function,
                "signature": problem.signature,
                "statement": problem.statement,
                "input_spec": raw["input"],
                "output_spec": problem.output,
                "constraints": raw["constraints"],
                "starter_code": problem.starter_code,
                "hints": raw["hints"],
                "approaches": raw["approaches"],
                "edge_cases": raw["edge_cases"],
                "follow_ups": raw["follow_ups"],
                "learning_objectives": raw["learning_objectives"],
                "check_mode": tests.check,
                "review_status": problem.review_status,
                "body": raw,
            }
        )
        for position, (case, raw_case) in enumerate(zip(tests.cases, raw_tests["cases"], strict=True)):
            self.tables["problem_tests"].append(
                {
                    "problem_id": problem.id,
                    "case_id": case.id,
                    "kind": case.kind,
                    "input": raw_case["input"],
                    "expected": raw_case["expected"],
                    "visible": case.kind == "example",
                    "position": position,
                }
            )
        self.tables["rubrics"].append(
            {
                "problem_id": problem.id,
                "version": rubric.version,
                "levels": raw_rubric["levels"],
                "criteria": raw_rubric["criteria"],
                "common_mistakes": raw_rubric["common_mistakes"],
                "review_status": rubric.review_status,
            }
        )

    # --- audio scripts, clips and transcript checks -------------------------------------------

    def load_audio(self) -> None:
        folder = self.src.path("content/audio/scripts")
        for path in sorted(folder.glob("*.json")) if folder.is_dir() else []:
            relative = f"content/audio/scripts/{path.name}"
            loaded = self.src.load(relative, s.ScriptGroup)
            if loaded is None:
                continue
            group, raw = loaded
            if group.group_id != path.stem:
                self.src.problem(relative, f"group_id {group.group_id!r} does not match the file name")
                continue
            duplicates = [t for t, n in Counter(t.id for t in group.turns).items() if n > 1]
            if duplicates:
                self.src.problem(relative, f"duplicate turn ids: {', '.join(duplicates)}")
                continue
            self.groups[group.group_id] = (group, raw)
        if not self.groups:
            self.src.problem("content/audio/scripts", "no script groups found")

        manifest = self.src.load(MANIFEST, s.Manifest)
        checks = self.src.load(TRANSCRIPT_CHECKS, s.TranscriptVerification)
        if manifest is None or checks is None:
            return
        checked = checks[0].clips

        for asset in manifest[0].assets:
            where = f"{MANIFEST}: {asset.asset_id}"
            if asset.asset_id in self.clips:
                self.src.problem(where, "duplicate asset_id")
                continue
            entry = self.groups.get(asset.lesson_id)
            if entry is None:
                self.src.problem(where, f"lesson_id {asset.lesson_id!r} is not a script group")
                continue
            if not any(t.id == asset.asset_id and t.reuse is None for t in entry[0].turns):
                self.src.problem(where, f"not a turn of script group {asset.lesson_id!r}")
                continue
            self.clips[asset.asset_id] = asset
            check = checked.get(asset.asset_id)
            # A check is only for the file it heard: a clip re-recorded since has none.
            stt_status = check.status if check is not None and check.path == asset.path else None
            if stt_status is not None and stt_status not in STT_STATUSES:
                self.src.problem(f"{TRANSCRIPT_CHECKS}: {asset.asset_id}", f"unknown status {stt_status!r}")
                continue
            self.tables["audio_clips"].append(
                {
                    "asset_id": asset.asset_id,
                    "group_id": asset.lesson_id,
                    "position": asset.order,
                    "speaker_role": asset.speaker_role,
                    "display_text": asset.display_text,
                    "duration_ms": asset.duration_ms,
                    "sha256": asset.file_sha256,
                    "storage_key": storage_key(asset.asset_id, asset.file_sha256) if asset.file_sha256 else None,
                    "rights_status": asset.rights_status,
                    "stt_status": stt_status,
                }
            )

        for group, _ in self.groups.values():
            for turn in group.turns:
                if turn.reuse is not None and turn.reuse not in self.clips:
                    self.src.problem(
                        f"content/audio/scripts/{group.group_id}.json", f"{turn.id} reuses unknown clip {turn.reuse!r}"
                    )
                elif turn.reuse is None and turn.id not in self.clips and not group.allow_partial:
                    self.src.problem(
                        f"content/audio/scripts/{group.group_id}.json", f"{turn.id} has no clip in the manifest"
                    )

        for group, _ in sorted(self.groups.values(), key=lambda g: (g[0].sequence, g[0].group_id)):
            self.tables["audio_groups"].append(
                {
                    "group_id": group.group_id,
                    "title": group.title,
                    "category": group.category,
                    "sequence": group.sequence,
                    "objective": group.objective,
                    "disclosure": group.disclosure,
                    "review_status": group.review_status,
                }
            )

    # --- modules and items -----------------------------------------------------------------

    def load_modules(self) -> None:
        for position, spec in enumerate(MODULES):
            if spec.source is None:
                self._add_module(spec, position, about=spec.about, settings={})
                self._script_items(spec)
                continue
            model, items_key = _MODULE_FILE_MODELS[spec.kind]
            loaded = self.src.load(spec.source, model)
            if loaded is None:
                continue
            parsed, raw = loaded
            settings = {k: v for k, v in raw.items() if k not in _NOT_SETTINGS and k != items_key}
            self._add_module(spec, position, about=parsed.about, settings=settings)
            getattr(self, f"_{spec.kind}_items")(spec, parsed, raw)

    def _add_module(self, spec: _ModuleSpec, position: int, *, about: str | None, settings: dict[str, Any]) -> None:
        self.tables["modules"].append(
            {
                "id": spec.id,
                "kind": spec.kind,
                "title": spec.title,
                "about": about,
                "position": position,
                "settings": settings,
            }
        )

    def _add_item(
        self,
        spec: _ModuleSpec,
        kind: str,
        body: dict[str, Any],
        *,
        item_id: str,
        title: str,
        search: str,
        level: str | None = None,
        problem_id: str | None = None,
        audio: str | Sequence[str] = (),
        group_id: str | None = None,
    ) -> None:
        where = f"{spec.source or 'content/audio/scripts'}: {item_id}"
        if (spec.id, item_id) in self.search:
            self.src.problem(where, f"duplicate id in module {spec.id!r}")
            return
        if problem_id is not None and problem_id not in self.problems:
            self.src.problem(where, f"unknown problem_id {problem_id!r}")
            return
        for clip in [audio] if isinstance(audio, str) else audio:
            if clip not in self.clips:
                self.src.problem(where, f"unknown audio clip {clip!r}")
                return
            group_id = group_id or self.clips[clip].lesson_id
        if group_id is not None and group_id not in self.groups:
            self.src.problem(where, f"unknown audio group {group_id!r}")
            return
        position = self.module_sizes[spec.id]
        self.module_sizes[spec.id] += 1
        self.tables["content_items"].append(
            {
                "module_id": spec.id,
                "id": item_id,
                "kind": kind,
                "position": position,
                "title": title,
                "level": level,
                "problem_id": problem_id,
                "body": body,
                "audio_group_id": group_id,
            }
        )
        self.search[(spec.id, item_id)] = (title, search)

    def _script_items(self, spec: _ModuleSpec) -> None:
        if spec.kind == "interviews":
            kind, wanted = "interview", INTERVIEW_CATEGORIES
        else:
            kind, wanted = ("chapter" if spec.kind == "course" else "lesson"), frozenset({spec.kind})
        groups = sorted(
            (g for g in self.groups.values() if g[0].category in wanted), key=lambda g: (g[0].sequence, g[0].group_id)
        )
        if not groups:
            self.src.problem("content/audio/scripts", f"no script groups for module {spec.id!r}")
        for group, raw in groups:
            turns = [{**t, "clip_id": t.get("reuse") or t["id"]} for t in raw["turns"]]
            texts = [t.text for t in group.turns] if spec.kind != "interviews" else []
            self._add_item(
                spec,
                kind,
                {**raw, "turns": turns},
                item_id=group.group_id,
                title=group.title,
                search=_text(group.objective or "", texts),
                problem_id=group.problem_id,
                group_id=group.group_id,
            )

    def _knowledge_items(self, spec: _ModuleSpec, parsed: s.KnowledgeFile, raw: dict[str, Any]) -> None:
        for q, body in zip(parsed.questions, raw["questions"], strict=True):
            self._add_item(
                spec,
                "question",
                body,
                item_id=q.id,
                title=q.question,
                level=q.level,
                search=_text(q.key_points),
                audio=q.audio,
            )

    def _prompts(self, spec: _ModuleSpec, parsed: s.PromptFile, raw: dict[str, Any]) -> None:
        for p, body in zip(parsed.prompts, raw["prompts"], strict=True):
            self._add_item(
                spec, "prompt", body, item_id=p.id, title=p.prompt, search=_text(p.assesses, p.include), audio=p.audio
            )

    _resume_items = _prompts
    _behavioral_items = _prompts

    def _system_design_items(self, spec: _ModuleSpec, parsed: s.SystemDesignFile, raw: dict[str, Any]) -> None:
        for t, body in zip(parsed.topics, raw["topics"], strict=True):
            self._add_item(
                spec,
                "topic",
                body,
                item_id=t.id,
                title=t.title,
                search=_text(t.intro, t.components),
                audio=(t.audio, t.walkthrough_audio),
            )

    def _exercises_items(self, spec: _ModuleSpec, parsed: s.ExerciseBank, raw: dict[str, Any]) -> None:
        for set_id, exercises in parsed.sets.items():
            for e, source in zip(exercises, raw["sets"][set_id], strict=True):
                clip = e.id if e.id in self.clips else None
                self._add_item(
                    spec,
                    "exercise",
                    {**source, "set": set_id, "audio": clip},
                    item_id=e.id,
                    title=e.prompt,
                    level=e.difficulty,
                    problem_id=e.problem_id,
                    search=_text(e.topic, e.required_concepts),
                    audio=clip or (),
                )

    def _gym_items(self, spec: _ModuleSpec, parsed: s.GymFile, raw: dict[str, Any]) -> None:
        for g, body in zip(parsed.exercises, raw["exercises"], strict=True):
            self._add_item(
                spec,
                "gym_exercise",
                body,
                item_id=g.id,
                title=g.prompt,
                problem_id=g.problem_id,
                search=_text(g.kind, g.focus),
                audio=g.audio,
            )

    def _interruptions_items(self, spec: _ModuleSpec, parsed: s.InterruptionFile, raw: dict[str, Any]) -> None:
        for d, body in zip(parsed.drills, raw["drills"], strict=True):
            self._add_item(
                spec, "drill", body, item_id=d.id, title=d.interviewer, search=_text(d.when, d.principle), audio=d.audio
            )

    def _pressure_items(self, spec: _ModuleSpec, parsed: s.PressureFile, raw: dict[str, Any]) -> None:
        for p, body in zip(parsed.scenarios, raw["scenarios"], strict=True):
            self._add_item(
                spec,
                "scenario",
                body,
                item_id=p.id,
                title=p.interviewer,
                problem_id=p.problem_id,
                search=_text(p.what_changes, p.coaching),
                audio=p.audio,
            )

    def _debugging_items(self, spec: _ModuleSpec, parsed: s.DebugFile, raw: dict[str, Any]) -> None:
        for c, source in zip(parsed.challenges, raw["challenges"], strict=True):
            base = f"content/debugging/{c.id}"
            buggy, fixed = self.src.read_text(f"{base}/buggy.py"), self.src.read_text(f"{base}/fixed.py")
            group = self.groups.get(c.set)
            if buggy is None or fixed is None or group is None:
                if group is None:
                    self.src.problem(f"{spec.source}: {c.id}", f"no audio script group for set {c.set!r}")
                continue
            # Turns are noted "<challenge id>: question" (or hint, explanation).
            clips = {
                t.note.split(": ", 1)[1]: t.id
                for t in group[0].turns
                if isinstance(t.note, str) and t.note.startswith(f"{c.id}: ") and t.id in self.clips
            }
            if not clips:
                self.src.problem(f"{spec.source}: {c.id}", f"no clips in group {c.set!r} are noted for this challenge")
                continue
            self.debug_challenges.add(c.id)
            self._add_item(
                spec,
                "challenge",
                {**source, "buggy_code": buggy, "fixed_code": fixed, "audio_clips": clips},
                item_id=c.id,
                title=c.title,
                problem_id=c.problem_id,
                search=_text(c.question, c.bug_kind),
                audio=sorted(clips.values()),
                group_id=c.set,
            )

    def _code_review_items(self, spec: _ModuleSpec, parsed: s.CodeReviewFile, raw: dict[str, Any]) -> None:
        for r, body in zip(parsed.reviews, raw["reviews"], strict=True):
            self._add_item(
                spec,
                "review",
                body,
                item_id=r.id,
                title=r.intro,
                problem_id=r.problem_id,
                search=_text(r.function, [f.get("comment") for f in r.findings]),
                audio=r.audio,
            )

    def _consistency_items(self, spec: _ModuleSpec, parsed: s.ConsistencyFile, raw: dict[str, Any]) -> None:
        for c, source in zip(parsed.scenarios, raw["scenarios"], strict=True):
            where = f"{spec.source}: {c.id}"
            if c.challenge not in self.debug_challenges:
                self.src.problem(where, f"unknown debugging challenge {c.challenge!r}")
                continue
            if not c.code.startswith("content/"):
                self.src.problem(where, f"code path {c.code!r} is not under content/")
                continue
            code = self.src.read_text(c.code)
            if code is None:
                continue
            self._add_item(
                spec,
                "scenario",
                {**source, "code_source": code},
                item_id=c.id,
                title=c.claim,
                problem_id=c.problem_id,
                search=_text(c.explanation),
                audio=c.reveal_audio,
            )

    def _studio_items(self, spec: _ModuleSpec, parsed: s.StudioFile, raw: dict[str, Any]) -> None:
        for c, body in zip(parsed.comparisons, raw["comparisons"], strict=True):
            problem = self.problems.get(c.problem_id)
            title = f"{problem.title}: choosing an approach" if problem else c.deciding_question
            self._add_item(
                spec,
                "comparison",
                body,
                item_id=c.id,
                title=title,
                problem_id=c.problem_id,
                search=_text(c.deciding_question, c.summary),
                audio=c.audio,
            )

    def _coaching_items(self, spec: _ModuleSpec, parsed: s.CoachingFile, raw: dict[str, Any]) -> None:
        for c, source in zip(parsed.items, raw["items"], strict=True):
            clip = f"{c.id}-feedback"
            clip_or_none = clip if clip in self.clips else None
            self._add_item(
                spec,
                "feedback_line",
                {**source, "audio": clip_or_none},
                item_id=c.id,
                title=c.line,
                problem_id=c.problem_id,
                search=_text(c.criterion, c.kind),
                audio=clip_or_none or (),
                group_id=c.set if c.set in self.groups else None,
            )

    # --- replay demos and the simulator ------------------------------------------------------

    def load_replay_demos(self) -> None:
        relative = "content/replay/demos.json"
        loaded = self.src.load(relative, s.ReplayFile)
        if loaded is None:
            return
        parsed, raw = loaded
        seen: set[str] = set()
        for demo, body in zip(parsed.demos, raw["demos"], strict=True):
            where = f"{relative}: {demo.id}"
            if demo.id in seen:
                self.src.problem(where, "duplicate id")
                continue
            seen.add(demo.id)
            if demo.group_id is not None and demo.group_id not in self.groups:
                self.src.problem(where, f"unknown group_id {demo.group_id!r}")
                continue
            if demo.problem_id is not None and demo.problem_id not in self.problems:
                self.src.problem(where, f"unknown problem_id {demo.problem_id!r}")
                continue
            turns = {t.id for t in self.groups[demo.group_id][0].turns} if demo.group_id else set()
            unknown = sorted({e["turn"] for e in demo.events if "turn" in e} - turns)
            if unknown:
                self.src.problem(where, f"events name turns not in group {demo.group_id!r}: {', '.join(unknown[:5])}")
                continue
            self.tables["replay_demos"].append(
                {
                    "id": demo.id,
                    "group_id": demo.group_id,
                    "problem_id": demo.problem_id,
                    "category": demo.category,
                    "title": demo.title,
                    "duration_ms": demo.duration_ms,
                    "events": body["events"],
                    "feedback": body["feedback"],
                }
            )

    def load_simulator_policy(self) -> None:
        loaded = self.src.load("content/simulator/policy.json", s.SimulatorPolicyFile)
        if loaded is not None:
            self.tables["simulator_policies"].append({"id": "default", "body": loaded[1]})
