# 00 Checklist and log

Start: `d4b4e76`, 30 December 2026. Branch: `audit/2026-12-30`, local only.

| Phase | Status | Report |
|---|---|---|
| 1, 2 Repository, installation, baseline | FIXED AND VERIFIED | [02](02_REPOSITORY_AND_ARCHITECTURE.md), [03](03_INSTALLATION_AND_ENVIRONMENT.md) |
| 3 Code quality | PASSED | [04](04_CODE_QUALITY_AND_TECHNICAL_DEBT.md) |
| Backend, database | FIXED AND VERIFIED | [05](05_BACKEND_AND_API.md), [06](06_DATABASE_AND_MIGRATIONS.md) |
| Interface | FIXED AND VERIFIED | [07](07_FRONTEND_AND_USER_INTERFACE.md) |
| Python execution | PASSED | [08](08_PYTHON_EXECUTION_ENGINE.md) |
| Events, offline, replay | FIXED AND VERIFIED | [09](09_EVENT_SYSTEM_AND_REPLAY.md) |
| Audio | PARTIALLY VERIFIED | [10](10_AUDIO_PIPELINE.md) |
| Interviewer | PARTIALLY VERIFIED | [11](11_MOCK_INTERVIEW_ENGINE.md) |
| Feedback | PARTIALLY VERIFIED | [12](12_FEEDBACK_ENGINE_EVALUATION.md) |
| Content | PARTIALLY VERIFIED | [13](13_EDUCATIONAL_CONTENT.md) |
| Plan and review dates | PASSED | [14](14_STUDY_PLAN_AND_SCHEDULING.md) |
| Privacy | PASSED | [15](15_PRIVACY_AND_DATA_HANDLING.md) |
| Performance | PASSED | [16](16_PERFORMANCE_BENCHMARKS.md) |
| Accessibility, sizes | PARTIALLY VERIFIED | [17](17_ACCESSIBILITY_AND_RESPONSIVENESS.md) |
| Tests | FIXED AND VERIFIED | [18](18_AUTOMATED_TESTING.md) |
| Ten journeys | PASSED | [19](19_END_TO_END_USER_JOURNEYS.md) |
| Docker, release | PASSED | [20](20_DOCKER_AND_DEPLOYMENT.md) |
| Documents | FIXED AND VERIFIED | [21](21_DOCUMENTATION_VERIFICATION.md) |
| Repairs, second pass | FIXED AND VERIFIED | [23](23_REPAIRS_AND_REGRESSION_RESULTS.md), [24](24_SECOND_PASS_VERIFICATION.md) |
| Portfolio, version 1.0 | PASSED (done) | [25](25_INTERNSHIP_PORTFOLIO_REVIEW.md), [26](26_VERSION_1_0_READINESS.md) |

## BLOCKED or NOT TESTED

| What | Why |
|---|---|
| Real iPhone or Android phone | No device here. A narrow window is not a phone |
| Real microphone and voice | Not allowed to record; made-up sound was used |
| Screen readers | Need a person who listens |
| Human review of content and feedback | Needs people |
| Speech to text | The optional model is not installed |
| `shellcheck`, coverage of the website | Not installed; no new package was added for the audit |

Real hosting was not touched. The checks on GitHub were read, not run.

## Log

1. Baseline on an untouched copy: everything passed, one API test failed once.
2. API, database, privacy, planner probed. A-04 found and repaired.
3. Content counted and read; 215 feedback cases written, labelled, committed, then run. A-02 and A-03 repaired.
4. Session storms, sound, ten set-up situations. A-01 and A-06 repaired.
5. Pages in all sizes, load, repeated runs. A-05 repaired.
6. Docker rehearsal in a machine of its own. Documents compared with all of it. A-08 and A-09 corrected.
7. The random failure from step 1 explained and repaired (A-07).
8. Everything again from a new clone.

Mistakes of the audit itself, found and mended: a storm checker that called a marker a loss, a load test with a wrong field (its first numbers were thrown away), a first coverage count that was too low, a paste that the editor indented.
