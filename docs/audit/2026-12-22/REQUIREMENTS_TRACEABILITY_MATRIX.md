# Requirements traceability

**Status:** Met, Partly, Not built, or Owner (waits for a decision or a person). Phases: [PHASE_COMPLETION_REPORT.md](PHASE_COMPLETION_REPORT.md).

## Which document counts

`PROJECT_PLAN.md` described a local program for one person. `WEBSITE_BUILD_PLAN.md` (17 December) replaced that with a hosted site with accounts. The website plan wins where they differ.

| Conflict | First plan | Now |
|---|---|---|
| Users | One, local | Many, with accounts |
| Runner | Separate origin | Worker with its own policy |
| Speech to text | whisper.cpp | faster-whisper, off by default |
| Language model feedback | Optional phase 14 | Left out |
| Database | Local file | PostgreSQL |
| "Never expose the API publicly" | Phase 23 | Replaced by the hosted design |

## Product

| Requirement | Where | Proof | Status |
|---|---|---|---|
| 30 original problems | `content/problems` | `tests/test_problems.py`, 64,000 comparisons | Met |
| Write and run Python in the browser | `lib/runner` | `runner.spec.ts`, tried by hand | Met |
| Learner code never on the server | `lib/runner`, worker policy | `security.spec.ts` | Met |
| Reliable session log | `sessions/events.py`, `lib/recorder` | API and unit tests | Partly: TT-01 |
| Record speech | `recordings/`, `lib/recorder` | `recording.spec.ts` with a fake microphone | Partly: no real one tried |
| Speech to text | `speech/` | `transcript.spec.ts` | Partly: a computer voice only |
| Replay by moment | `features/replay` | 6,000 random seeks | Met |
| Interviewer that adapts | `features/simulator`, `content/simulator` | 20,000 random interviews | Partly: TT-03 |
| Feedback with evidence | `feedback/` | Unit tests, measured here | Partly: TT-02 |
| No score for hiring, accent or character | texts, rules | Read | Met |
| Course 16, AlgoHear 30, interviews 90 | `content/` | `learn.spec.ts` opens every lesson | Met |
| 300 questions and exercises | `content/` | 379 questions and 350 drills; `questions.spec.ts`, `drills.spec.ts` | Met |
| Debugging and code review | `content/debugging`, `content/code_review` | 30 and 8; tests run every challenge | Met |
| Works without sound or microphone | text mode | `learn.spec.ts` | Met |
| Dashboard and review dates | `dashboard/`, `spaced_review.py` | `dashboard.spec.ts` | Met |
| Admin pages | `routers/admin*.py` | `admin.spec.ts` | Met |
| Export and deletion | `privacy/` | API tests, tried by hand | Met |
| Import, tags | none | none | Not built |
| Algorithm traces with sound | none | none | Not built |
| Evaluation against people | none | none | Not built: TT-14 |
| Public demo and hosting | `infra/`, rehearsal | Rehearsal only | Owner: TT-21 |

## Rules for the project

| Rule | Proof | Status |
|---|---|---|
| No paid service while running | No provider call in the site or the API | Met |
| Recordings private | Ignored by Git, never committed, off by default | Met |
| No secrets in Git | History scan | Met |
| Never spend without approval | Ledger and caps in `tools/audio`; nothing spent in this audit | Met |
| WCAG 2.2 AA as a goal | Automatic checks pass | Partly: TT-22 |
| Content reviewed by a person | No record | Owner: TT-15 |
| Recordings heard | No record | Owner: TT-16 |
| Rights confirmed before publishing sound | Open | Owner: TT-17 |
