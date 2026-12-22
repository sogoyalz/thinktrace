# Phase and module completion matrix

> **Out of date.** From 15 December 2026, kept as a record and not updated. What is true now is in [STATUS.md](../../STATUS.md).

Audit of 2026-12-15. Each status was judged from code, content and test runs. Documentation alone does not count toward a status. Neither does generated educational audio.

## What exists today

- **Built and tested:**
  - Python content and tooling: the audio pipeline, problem packs, content files and simulator policy, with 845 passing tests;
  - a private audio library of 1,521 clips.
- **Not built:**
  - The **application** does not exist yet. `apps/web` is a scaffold whose only page is a health check.
  - Its dependencies are not installed and it has no lockfile.
  - `apps/api` holds only empty folders.
  - No feature a user could run has been built.

## Phases

| Phase | Status | Evidence |
|---|---|---|
| 0 Project audit and requirements | COMPLETE | PROJECT_PLAN.md, AGENTS.md, ADR 0000–0001, audience and plan documents. This phase's deliverable is documents. |
| 1 Speech asset authoring | NEEDS_REVIEW | 225 script groups (1,892 clips) pass the validator. The script review found 5 major and 28 minor issues; see TECHNICAL_CONTENT_AUDIT.md. |
| 2 Audio generation pipeline | TESTED | Pipeline, ledger, health and transcript tools all have tests. 1,521 of 1,892 clips are generated and verified, and 371 are queued. |
| 3 Repository bootstrap | PARTIALLY_IMPLEMENTED | The Python side works: uv.lock, ruff, mypy, pytest. The web scaffold fails every check because nothing is installed and there is no pnpm lockfile. The API folder is empty. |
| 4 Content schemas and first problem | PARTIALLY_IMPLEMENTED | 30 problem packs in JSON and Python, tested. There are no TypeScript schemas and no rendering. |
| 5 Local API, storage, session state | NOT_STARTED | `apps/api` is empty. |
| 6 Editor, problem view, runner | NOT_STARTED | Reference code runs only in tests and audit scripts. There is no in-app editor or runner. |
| 7 Event recorder and outbox | NOT_STARTED | |
| 8 Microphone capture | NOT_STARTED | |
| 9 Scripted interviewer, first vertical slice | PARTIALLY_IMPLEMENTED | Content and an offline policy exist: `tools/simulator.py` with 60 golden fixtures, plus the interviewer audio. There is no app. |
| 10 Replay projector and review UI | PARTIALLY_IMPLEMENTED | `tools/replay.py` builds `content/replay/demos.json`: 35 demos, 1,083 events, all references valid. There is no player or UI. |
| 11 Local transcription (in app) | NOT_STARTED | The local recognizer is used only to check assets, not inside the app. |
| 12 Evidence and rule-based coaching | PARTIALLY_IMPLEMENTED | Content only: 25 coaching items and 60 consistency scenarios, tested. No engine. |
| 13 Learning module (AlgoHear) | PARTIALLY_IMPLEMENTED | 30 lessons and 16 course chapters, written and recorded. Not in any app. |
| 14 Optional structured model-based evaluation | NOT_STARTED | |
| 15 Speech/code consistency | PARTIALLY_IMPLEMENTED | Content only: 60 scenarios, with labels confirmed by running the code. |
| 16 Adaptive interviewer policy | PARTIALLY_IMPLEMENTED | Policy file and simulator with fixtures. Not integrated. |
| 17 Communication drills | PARTIALLY_IMPLEMENTED | 30 drills and 30 gym exercises as content. The gym audio is queued. |
| 18 Algorithm trace and sonification | NOT_STARTED | |
| 19 Content expansion and review | PARTIALLY_IMPLEMENTED | Underway: 80% of planned clips generated. No one has listened to any clip yet. |
| 20 Session library, progress, export | NOT_STARTED | |
| 21 Resilience and performance | NOT_STARTED | |
| 22 Accessibility and UI polish | NOT_STARTED | |
| 23 Privacy and security hardening | NOT_STARTED (app) | The asset pipeline handles secrets correctly; see FULL_PROJECT_AUDIT.md §6. |
| 24 End-to-end and regression suite | NOT_STARTED | Only Python unit and contract tests exist. |
| 25 Evaluation harness | NOT_STARTED | |
| 26 Documentation and developer experience | PARTIALLY_IMPLEMENTED | Plans, ADRs and AGENTS.md exist. The web setup instructions cannot be followed yet because there is no lockfile. |
| 27 Release and deployment | NOT_STARTED | |
| 28 Research preparation | NOT_STARTED | |
| 29 Portfolio and handoff | NOT_STARTED | |
| 30+ Extensions | NOT_STARTED | |

| Status | Phases |
|---|---|
| Complete or tested | 2 (phases 0 and 2) |
| Needs review | 1 (phase 1) |
| Partially implemented | 11 (phases 3, 4, 9, 10, 12, 13, 15, 16, 17, 19, 26) |
| Not started | 17 (phases 5–8, 11, 14, 18, 20–25, 27–30) |

## Modules

Two columns are left out because they are the same for every module:
- **Backend:** none for all 27 modules.
- **Manual testing:** none; no one has listened to the audio or used a module.

Column definitions:
- *Validated* means checked against code, tests or the problem files.
- *Verified audio* means it passed integrity, quality and transcript checks; no one has listened to it.

| # | Module | Written content | Validated | Audio generated / verified | Schema | Frontend | Integrated | Automated tests | Remaining |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Interview Library | 30 problems, 25 strong, 30 weak, 25 recovery, 5 contrast and 5 worked interviews | yes | 936 / 936 | JSON | no | no | yes | app, library UI |
| 2 | Coding Practice | 30 packs, 64 approaches, 120 exercises | yes (run) | exercises 0 / 0 (120 queued) | JSON + Python | no | no | yes | editor, runner, UI |
| 3 | Offline Voice Interviewer | 292-clip bank, 40 prompts | yes | 332 / 332 | JSON | no | no | yes | playback engine, turn logic |
| 4 | Adaptive Interview Simulator | policy, 60 fixtures, 10 paths | yes | reuses the bank; 2 queued | JSON | no | no | yes | integration |
| 5 | Interview Under Pressure | 57 scenarios | yes | 0 / 0 (57 queued) | JSON | no | no | yes | audio, app |
| 6 | Multiple Solution Studio | 30 comparisons | yes (run) | 0 / 0 (30 queued) | JSON | no | no | yes | fix 1 script, audio, app |
| 7 | Code Review Simulator | **none** | – | – | – | no | no | no | everything |
| 8 | Debugging Challenges | 30 challenges | yes (run) | 17 / 17 (73 queued) | JSON + Python | no | no | yes | 3 script fixes, audio, app |
| 9 | Communication Gym | 30 exercises, 30 drills | yes | drills 30 / 30; gym 30 queued | JSON | no | no | yes | audio, app |
| 10 | Technical Communication Academy | 16 course chapters, 48 comparisons | yes | 128 / 128 | JSON | no | no | yes | 3 major fixes, app |
| 11 | AlgoHear | 30 lessons | yes | 60 / 60 | JSON | no | no | yes | 2 major fixes, app |
| 12 | Reasoning Replay | 35 demos, 1,083 events | yes | uses existing clips | JSON | no | no | yes | player, timeline UI |
| 13 | Speech–Code Consistency | 60 scenarios | yes (run) | reuses debugging clips | JSON | no | no | yes | analysis engine |
| 14 | Evidence-Based Feedback | 25 coaching items | partly | 0 / 0 (25 queued) | JSON | no | no | yes | engine, 1 script fix |
| 15 | Performance Review | **none** | – | – | – | no | no | no | everything |
| 16 | Personalized Recommendations | **none** | – | – | – | no | no | no | everything |
| 17 | Operating Systems | **none** | – | – | – | no | no | no | everything |
| 18 | Concurrency | **none** | – | – | – | no | no | no | everything |
| 19 | Databases | **none** | – | – | – | no | no | no | everything |
| 20 | Networking | **none** | – | – | – | no | no | no | everything |
| 21 | AI and Machine Learning | **none** | – | – | – | no | no | no | everything |
| 22 | Object-Oriented Programming | **none** | – | – | – | no | no | no | everything |
| 23 | System Design | 8 text-first topics | yes | 0 / 0 (8 queued) | JSON | no | no | yes | depth, audio, app |
| 24 | Behavioral | 10 questions, no model answers by design | yes | 0 / 0 (11 queued) | JSON | no | no | yes | audio, app |
| 25 | Project and Resume Communication | **none** | – | – | – | no | no | no | everything |
| 26 | Software Engineering and Testing | **none** (the exercise bank touches on testing) | – | – | – | no | no | no | everything |
| 27 | Later additions | interruptions (15 drills), onboarding (10 clips) | yes | onboarding 10 / 10; interruptions 15 queued | JSON | no | no | yes | audio, app |

**Summary:**
- 16 modules have written content.
- 11 modules have no content: 7, 15–22, 25 and 26.
- No module has a backend, frontend or integration.
