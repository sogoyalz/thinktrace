# Remediation report

What was done about the audit of 22 December 2026, from commit `28d9a47` on. It is a report of that day and is not kept up to date: [STATUS.md](STATUS.md) is.

> **Corrected since.** The checks on GitHub failed on the commit of this report, and TT-03 is mitigated, not resolved: [RELEASE_READINESS_REPORT.md](RELEASE_READINESS_REPORT.md).

## 1. The findings

| Status | Findings |
|---|---|
| Resolved (13) | TT-01, TT-03 to TT-13, TT-27 |
| Mitigated (4) | TT-02, TT-22, TT-23, TT-28 |
| Accepted (3) | TT-24, TT-25, TT-26 |
| Open, needs people or the owner (8) | TT-14 to TT-21 |

[REMEDIATION_TRACKER.md](REMEDIATION_TRACKER.md) has, for each one, the cause, the fix, the tests, the limits and what it blocks.

The audit read about 56 source files in depth. Neither it nor this work was a line-by-line review of everything.

## 2. Root causes that were fixed

- Text the database cannot store was accepted, and the browser tried for ever to save it.
- Word rules were shown as ratings, and the interviewer praised a button press.
- Nothing limited what sessions store, or how often a job that kills its worker is tried.
- Agreement to any made-up version of the terms was accepted.
- Security log rows had no end date, five foreign keys had no index, and large files were read whole.
- Tests that count reads were missing, so a slow search passed.
- Many documents disagreed about where the project stands.

Found by the checks themselves, after the audit: deep recursion was named wrongly in Safari's engine; the development server's policy was too wide; the deployment rehearsal still agreed to made-up terms; "Can the list be empty?" was not seen as a question about the input.

## 3. New test files

`test_text_safety.py`, `test_session_limits.py`, `test_legal.py`, `test_feedback_validity.py`, `storableText.test.ts`, `test_content_review.py`, `test_evaluation.py`. Many more cases were added to existing files. Since the audit: API tests 981 to 1,068, website 763 to 771, content and tools 1,377 to 1,404, browser journeys 59 to 61.

## 4. Results and speed

[STATUS.md](STATUS.md#checks) has them all. Against the audit: 95 of 100 API answers came within 21 ms (24 ms then). Pages did not get faster: 2.6 to 3.3 seconds (2.5 to 3.1 then).

## 5. Risks that stay

- Fluent false statements with the right words still count as signs in the feedback.
- Results come from the learner's browser and can be faked. The worker that runs code is separated by the browser and by its policy; it is not a hardened sandbox for many tenants.
- Creating an account says whether an address is taken. Admins have no second step at sign-in.
- Two advisories in the editor's copy of a library, in an option that is not used.
- No outside expert has tested the security, and nobody has run this on a real host.

## 6. Work for people, and decisions

[OWNER_DECISIONS.md](OWNER_DECISIONS.md) lists them. Approved so far: 0 of 966 content items, 0 of 2,282 clips, no comparison of the feedback with people, no licence.

## 7. Done and deferred

Done: storage limits, sessions that can always end, feedback without scores, neutral interviewer lines, tools for reviewing content and feedback, other browser engines in the tests, one status page, a list of third-party packages, material for a portfolio. Deferred, with reasons: [STATUS.md](STATUS.md#version-10-what-is-in-and-what-waits).

## 8. Is it ready?

| For | Answer | Missing |
|---|---|---|
| Publishing the source | No | A licence or the choice of none, a security address, a decision on provider details, the branch |
| A private beta | No | A host, a domain and mail. With sound also the right to use it |
| Public version 1.0 | No | The above, people's review of content, sound and feedback, and real devices |

## 9. Every file changed

256 files, not counting this one.

**.github/workflows**

- `.github/workflows/checks.yml` (changed)

**Top folder**

- `.dockerignore` (changed)
- `.env.example` (changed)
- `.gitignore` (changed)
- `AGENTS.md` (changed)
- `CONTRIBUTING.md` (changed)
- `PROJECT_PLAN.md` (changed)
- `README.md` (changed)
- `THIRD_PARTY_NOTICES.md` (new)

**apps/api**

- `apps/api/tests/test_admin_api.py` (changed)
- `apps/api/tests/test_auth_api.py` (changed)
- `apps/api/tests/test_config.py` (changed)
- `apps/api/tests/test_content_api_real.py` (changed)
- `apps/api/tests/test_content_import.py` (changed)
- `apps/api/tests/test_content_loaders.py` (changed)
- `apps/api/tests/test_dashboard_api.py` (changed)
- `apps/api/tests/test_db_schema.py` (changed)
- `apps/api/tests/test_drills_api.py` (changed)
- `apps/api/tests/test_feedback_api.py` (changed)
- `apps/api/tests/test_feedback_rules.py` (changed)
- `apps/api/tests/test_feedback_validity.py` (new)
- `apps/api/tests/test_health.py` (changed)
- `apps/api/tests/test_ids.py` (changed)
- `apps/api/tests/test_jobs.py` (changed)
- `apps/api/tests/test_legal.py` (new)
- `apps/api/tests/test_privacy_api.py` (changed)
- `apps/api/tests/test_questions_api.py` (changed)
- `apps/api/tests/test_recommendations.py` (changed)
- `apps/api/tests/test_recordings_api.py` (changed)
- `apps/api/tests/test_session_limits.py` (new)
- `apps/api/tests/test_sessions_api.py` (changed)
- `apps/api/tests/test_simulator_api.py` (changed)
- `apps/api/tests/test_simulator_engine.py` (changed)
- `apps/api/tests/test_storage.py` (changed)
- `apps/api/tests/test_text_safety.py` (new)
- `apps/api/tests/test_transcripts_api.py` (changed)
- `apps/api/thinktrace_api/auth/rate_limit.py` (changed)
- `apps/api/thinktrace_api/config.py` (changed)
- `apps/api/thinktrace_api/content_import/audio_upload.py` (changed)
- `apps/api/thinktrace_api/content_import/budget.py` (changed)
- `apps/api/thinktrace_api/content_import/loaders.py` (changed)
- `apps/api/thinktrace_api/content_import/schemas.py` (changed)
- `apps/api/thinktrace_api/dashboard/queries.py` (changed)
- `apps/api/thinktrace_api/dashboard/recommendations.py` (changed)
- `apps/api/thinktrace_api/errors.py` (changed)
- `apps/api/thinktrace_api/feedback/__init__.py` (changed)
- `apps/api/thinktrace_api/feedback/answer_rules.py` (changed)
- `apps/api/thinktrace_api/feedback/check_rules.py` (new)
- `apps/api/thinktrace_api/feedback/code_facts.py` (new)
- `apps/api/thinktrace_api/feedback/evidence.py` (changed)
- `apps/api/thinktrace_api/feedback/matching.py` (changed)
- `apps/api/thinktrace_api/feedback/sense.py` (new)
- `apps/api/thinktrace_api/feedback/service.py` (changed)
- `apps/api/thinktrace_api/feedback/session_rules.py` (changed)
- `apps/api/thinktrace_api/ids.py` (changed)
- `apps/api/thinktrace_api/jobs/worker.py` (changed)
- `apps/api/thinktrace_api/legal.py` (new)
- `apps/api/thinktrace_api/main.py` (changed)
- `apps/api/thinktrace_api/migrations/versions/0013_session_storage.py` (new)
- `apps/api/thinktrace_api/migrations/versions/0014_finding_levels.py` (new)
- `apps/api/thinktrace_api/migrations/versions/0015_foreign_key_indexes.py` (new)
- `apps/api/thinktrace_api/models/accounts.py` (changed)
- `apps/api/thinktrace_api/models/content.py` (changed)
- `apps/api/thinktrace_api/models/ops.py` (changed)
- `apps/api/thinktrace_api/models/practice.py` (changed)
- `apps/api/thinktrace_api/privacy/export.py` (changed)
- `apps/api/thinktrace_api/privacy/housekeeping.py` (changed)
- `apps/api/thinktrace_api/recordings/__init__.py` (changed)
- `apps/api/thinktrace_api/recordings/finalize.py` (changed)
- `apps/api/thinktrace_api/routers/account.py` (changed)
- `apps/api/thinktrace_api/routers/admin_site.py` (changed)
- `apps/api/thinktrace_api/routers/attempts.py` (changed)
- `apps/api/thinktrace_api/routers/auth.py` (changed)
- `apps/api/thinktrace_api/routers/dashboard.py` (changed)
- `apps/api/thinktrace_api/routers/recordings.py` (changed)
- `apps/api/thinktrace_api/routers/review.py` (changed)
- `apps/api/thinktrace_api/routers/sessions.py` (changed)
- `apps/api/thinktrace_api/routers/simulator.py` (changed)
- `apps/api/thinktrace_api/sessions/events.py` (changed)
- `apps/api/thinktrace_api/simulator/script.py` (changed)
- `apps/api/thinktrace_api/speech/service.py` (changed)
- `apps/api/thinktrace_api/storage/base.py` (changed)
- `apps/api/thinktrace_api/storage/local.py` (changed)
- `apps/api/thinktrace_api/storage/s3.py` (changed)
- `apps/api/thinktrace_api/text_safety.py` (new)

**apps/web**

- `apps/web/e2e/accessibility.spec.ts` (changed)
- `apps/web/e2e/account.spec.ts` (changed)
- `apps/web/e2e/admin.spec.ts` (changed)
- `apps/web/e2e/drills.spec.ts` (changed)
- `apps/web/e2e/learn.spec.ts` (changed)
- `apps/web/e2e/practice.spec.ts` (changed)
- `apps/web/e2e/questions.spec.ts` (changed)
- `apps/web/e2e/recording.spec.ts` (changed)
- `apps/web/e2e/runner.spec.ts` (changed)
- `apps/web/e2e/security.spec.ts` (changed)
- `apps/web/e2e/simulator.spec.ts` (changed)
- `apps/web/e2e/slot.ts` (new)
- `apps/web/e2e/support.ts` (changed)
- `apps/web/e2e/transcript.spec.ts` (changed)
- `apps/web/playwright.config.ts` (changed)
- `apps/web/src/components/ui/AudioPlayer.test.tsx` (removed)
- `apps/web/src/components/ui/AudioPlayer.tsx` (removed)
- `apps/web/src/components/ui/Tooltip.test.tsx` (removed)
- `apps/web/src/components/ui/Tooltip.tsx` (removed)
- `apps/web/src/features/dashboard/SkillTrend.tsx` (changed)
- `apps/web/src/features/dashboard/dashboard.test.ts` (changed)
- `apps/web/src/features/dashboard/labels.ts` (changed)
- `apps/web/src/features/practice/api.ts` (changed)
- `apps/web/src/features/practice/recorder/fitRun.ts` (changed)
- `apps/web/src/features/practice/recorder/outbox.ts` (changed)
- `apps/web/src/features/practice/recorder/recorder.test.ts` (changed)
- `apps/web/src/features/practice/recorder/recorder.ts` (changed)
- `apps/web/src/features/practice/recorder/uploader.ts` (changed)
- `apps/web/src/features/practice/room/EndSessionDialog.tsx` (changed)
- `apps/web/src/features/practice/room/SaveStatus.tsx` (changed)
- `apps/web/src/features/practice/room/saveMessages.ts` (new)
- `apps/web/src/features/questions/AnswerCheck.test.tsx` (changed)
- `apps/web/src/features/questions/AnswerCheck.tsx` (changed)
- `apps/web/src/features/replay/sessionReplay.ts` (changed)
- `apps/web/src/features/review/FindingsPanel.tsx` (changed)
- `apps/web/src/features/simulator/InterviewerPane.tsx` (changed)
- `apps/web/src/features/simulator/engine.test.ts` (changed)
- `apps/web/src/features/simulator/engine.ts` (changed)
- `apps/web/src/features/simulator/interview.test.ts` (changed)
- `apps/web/src/features/simulator/interview.ts` (changed)
- `apps/web/src/features/simulator/labels.ts` (changed)
- `apps/web/src/features/simulator/useInterview.ts` (changed)
- `apps/web/src/lib/api/openapi.json` (changed)
- `apps/web/src/lib/api/schema.ts` (changed)
- `apps/web/src/lib/contracts/sessionEvents.ts` (changed)
- `apps/web/src/lib/legal.ts` (changed)
- `apps/web/src/lib/runner/harness.py` (changed)
- `apps/web/src/lib/runner/runner.test.ts` (changed)
- `apps/web/src/lib/runner/runner.ts` (changed)
- `apps/web/src/lib/siteFacts.ts` (changed)
- `apps/web/src/lib/storableText.test.ts` (new)
- `apps/web/src/lib/storableText.ts` (new)
- `apps/web/src/routes/DashboardPage.test.tsx` (changed)
- `apps/web/src/routes/DashboardPage.tsx` (changed)
- `apps/web/src/routes/account/SignupPage.test.tsx` (changed)
- `apps/web/src/routes/admin/AdminDisputesPage.tsx` (changed)
- `apps/web/src/routes/admin/AdminSessionsPage.tsx` (changed)
- `apps/web/src/routes/admin/admin.test.tsx` (changed)
- `apps/web/src/routes/drills/DrillPage.test.tsx` (changed)
- `apps/web/src/routes/info/AboutPage.tsx` (changed)
- `apps/web/src/routes/info/PrivacyPage.tsx` (changed)
- `apps/web/src/routes/practice/PracticeRoomPage.test.tsx` (changed)
- `apps/web/src/routes/practice/PracticeRoomPage.tsx` (changed)
- `apps/web/src/routes/practice/PracticeSetupPage.test.tsx` (changed)
- `apps/web/src/routes/questions/QuestionPage.test.tsx` (changed)
- `apps/web/src/routes/replay/ReviewPage.tsx` (changed)
- `apps/web/src/routes/replay/replay.test.tsx` (changed)
- `apps/web/src/routes/simulator/SimulatorPage.test.tsx` (changed)
- `apps/web/src/test/dashboard.ts` (changed)
- `apps/web/src/test/review.ts` (changed)
- `apps/web/vite-plugins/securityHeaders.test.ts` (changed)
- `apps/web/vite-plugins/securityHeaders.ts` (changed)

**content/knowledge**

- `content/knowledge/databases.json` (changed)
- `content/knowledge/oop.json` (changed)
- `content/knowledge/os.json` (changed)

**content/problems**

- `content/problems/sorted-first-match/problem.json` (changed)
- `content/problems/sorted-first-match/tests.json` (changed)

**content/replay**

- `content/replay/demos.json` (changed)

**content/simulator**

- `content/simulator/fixtures.json` (changed)
- `content/simulator/policy.json` (changed)

**docs/ACCESSIBILITY.md**

- `docs/ACCESSIBILITY.md` (changed)

**docs/ARCHITECTURE.md**

- `docs/ARCHITECTURE.md` (new)

**docs/CONTENT_REVIEW.md**

- `docs/CONTENT_REVIEW.md` (new)

**docs/DEVELOPMENT.md**

- `docs/DEVELOPMENT.md` (changed)

**docs/FEEDBACK.md**

- `docs/FEEDBACK.md` (new)

**docs/LAUNCH_CHECKLIST.md**

- `docs/LAUNCH_CHECKLIST.md` (changed)

**docs/OWNER_DECISIONS.md**

- `docs/OWNER_DECISIONS.md` (new)

**docs/PORTFOLIO.md**

- `docs/PORTFOLIO.md` (new)

**docs/PROJECT_REPORT.md**

- `docs/PROJECT_REPORT.md` (removed)

**docs/PUBLISHING.md**

- `docs/PUBLISHING.md` (new)

**docs/README.md**

- `docs/README.md` (changed)

**docs/REMEDIATION_TRACKER.md**

- `docs/REMEDIATION_TRACKER.md` (new)

**docs/SECURITY.md**

- `docs/SECURITY.md` (changed)

**docs/STATUS.md**

- `docs/STATUS.md` (changed)

**docs/WEBSITE_BUILD_PLAN.md**

- `docs/WEBSITE_BUILD_PLAN.md` (changed)

**docs/archive**

- `docs/archive/2026-12-15-audit/AUDIO_INVENTORY_REPORT.md` (moved from `docs/audit/AUDIO_INVENTORY_REPORT.md`)
- `docs/archive/2026-12-15-audit/AUDIO_QUALITY_REPORT.md` (moved from `docs/audit/AUDIO_QUALITY_REPORT.md`)
- `docs/archive/2026-12-15-audit/CREDIT_RECONCILIATION_REPORT.md` (moved from `docs/audit/CREDIT_RECONCILIATION_REPORT.md`)
- `docs/archive/2026-12-15-audit/DUPLICATION_AND_CREDIT_WASTE_REPORT.md` (moved from `docs/audit/DUPLICATION_AND_CREDIT_WASTE_REPORT.md`)
- `docs/archive/2026-12-15-audit/FINAL_AUDIT_SUMMARY.md` (moved from `docs/audit/FINAL_AUDIT_SUMMARY.md`)
- `docs/archive/2026-12-15-audit/FULL_PROJECT_AUDIT.md` (moved from `docs/audit/FULL_PROJECT_AUDIT.md`)
- `docs/archive/2026-12-15-audit/PHASE_COMPLETION_MATRIX.md` (moved from `docs/audit/PHASE_COMPLETION_MATRIX.md`)
- `docs/archive/2026-12-15-audit/REGENERATION_REQUIRED.md` (moved from `docs/audit/REGENERATION_REQUIRED.md`)
- `docs/archive/2026-12-15-audit/REMAINING_WORK.md` (moved from `docs/audit/REMAINING_WORK.md`)
- `docs/archive/2026-12-15-audit/TECHNICAL_CONTENT_AUDIT.md` (moved from `docs/audit/TECHNICAL_CONTENT_AUDIT.md`)
- `docs/archive/2026-12-15-audit/TRANSCRIPT_VERIFICATION_REPORT.md` (moved from `docs/audit/TRANSCRIPT_VERIFICATION_REPORT.md`)
- `docs/archive/2026-12-15-audit/batch_audit.csv` (moved from `docs/audit/batch_audit.csv`)
- `docs/archive/2026-12-15-audit/per_file_audit.csv` (moved from `docs/audit/per_file_audit.csv`)
- `docs/archive/PHASE_LOG.md` (new)
- `docs/archive/README.md` (new)
- `docs/archive/audio-generation/AUDIO_GENERATION_PROGRESS.md` (moved from `docs/automation/AUDIO_GENERATION_PROGRESS.md`)
- `docs/archive/audio-generation/AUDIO_VALIDATION_REPORT.md` (moved from `docs/automation/AUDIO_VALIDATION_REPORT.md`)
- `docs/archive/audio-generation/AUTOMATION_PROGRESS.md` (moved from `docs/automation/AUTOMATION_PROGRESS.md`)
- `docs/archive/audio-generation/CREDIT_RECONCILIATION.md` (moved from `docs/automation/CREDIT_RECONCILIATION.md`)
- `docs/archive/audio-generation/NEXT_STEPS.md` (moved from `docs/automation/NEXT_STEPS.md`)
- `docs/archive/audio-generation/TRANSCRIPT_REVIEW.md` (moved from `docs/automation/TRANSCRIPT_REVIEW.md`)
- `docs/archive/audio-plans/AUDIO_EXPANSION_AUDIT.md` (moved from `docs/AUDIO_EXPANSION_AUDIT.md`)
- `docs/archive/audio-plans/AUDIO_EXPANSION_PLAN.md` (moved from `AUDIO_EXPANSION_PLAN.md`)
- `docs/archive/audio-plans/AUDIO_GENERATION_PLAN.md` (moved from `AUDIO_GENERATION_PLAN.md`)
- `docs/archive/audio-plans/AUDIO_INTEGRATION_PLAN.md` (moved from `docs/AUDIO_INTEGRATION_PLAN.md`)
- `docs/archive/audio-plans/COMMUNICATION_COURSE_PLAN.md` (moved from `docs/COMMUNICATION_COURSE_PLAN.md`)
- `docs/archive/audio-plans/CONTENT_INVENTORY.md` (moved from `docs/CONTENT_INVENTORY.md`)
- `docs/archive/audio-plans/INTERVIEW_LIBRARY_PLAN.md` (moved from `docs/INTERVIEW_LIBRARY_PLAN.md`)
- `docs/archive/audio-plans/OFFLINE_INTERVIEWER_PLAN.md` (moved from `docs/OFFLINE_INTERVIEWER_PLAN.md`)
- `docs/archive/audio-plans/QUESTION_BANK_PLAN.md` (moved from `docs/QUESTION_BANK_PLAN.md`)
- `docs/archive/audio-plans/SCRIPT_REVIEW.md` (moved from `docs/audio/SCRIPT_REVIEW.md`)

**docs/audio**

- `docs/audio/AUDIO_EXPANSION_STATUS.md` (moved from `AUDIO_EXPANSION_STATUS.md`)

**docs/audit**

- `docs/audit/2026-12-22/AI_AND_REASONING_ENGINE_AUDIT.md` (new)
- `docs/audit/2026-12-22/AUDIO_LIBRARY_AUDIT.md` (new)
- `docs/audit/2026-12-22/AUDIT_EVIDENCE.md` (new)
- `docs/audit/2026-12-22/BACKEND_AND_DATABASE_AUDIT.md` (new)
- `docs/audit/2026-12-22/COMPLETE_PROJECT_AUDIT.md` (new)
- `docs/audit/2026-12-22/DEPLOYMENT_READINESS.md` (new)
- `docs/audit/2026-12-22/EDUCATIONAL_CONTENT_AUDIT.md` (new)
- `docs/audit/2026-12-22/EXECUTIVE_SUMMARY.md` (new)
- `docs/audit/2026-12-22/FILE_BY_FILE_AUDIT.md` (new)
- `docs/audit/2026-12-22/FRONTEND_AUDIT.md` (new)
- `docs/audit/2026-12-22/GITHUB_PUBLICATION_SAFETY.md` (new)
- `docs/audit/2026-12-22/PERFORMANCE_AND_RELIABILITY_REPORT.md` (new)
- `docs/audit/2026-12-22/PHASE_COMPLETION_REPORT.md` (new)
- `docs/audit/2026-12-22/PRIVACY_ACCESSIBILITY_AND_LICENSING.md` (new)
- `docs/audit/2026-12-22/RELEASE_CHECKLIST.md` (new)
- `docs/audit/2026-12-22/REMAINING_WORK.md` (new)
- `docs/audit/2026-12-22/REMEDIATION_ROADMAP.md` (new)
- `docs/audit/2026-12-22/REPOSITORY_STRUCTURE.md` (new)
- `docs/audit/2026-12-22/REQUIREMENTS_TRACEABILITY_MATRIX.md` (new)
- `docs/audit/2026-12-22/RESUME_AND_PORTFOLIO_READINESS.md` (new)
- `docs/audit/2026-12-22/SECURITY_AUDIT.md` (new)
- `docs/audit/2026-12-22/TESTING_AND_QUALITY_REPORT.md` (new)
- `docs/audit/2026-12-22/audit_summary.json` (new)

**docs/evaluation**

- `docs/evaluation/ANNOTATION_GUIDE.md` (new)
- `docs/evaluation/CONSENT.md` (new)
- `docs/evaluation/README.md` (new)

**docs/images**

- `docs/images/review.png` (new)

**infra/Dockerfile**

- `infra/Dockerfile` (changed)

**infra/rehearsal**

- `infra/rehearsal/check.py` (changed)

**packages/contracts**

- `packages/contracts/README.md` (changed)
- `packages/contracts/fixtures/session-events.json` (changed)
- `packages/contracts/legal-versions.json` (new)
- `packages/contracts/session-events.schema.json` (changed)

**scripts/audit**

- `scripts/audit/per_file.py` (changed)

**scripts/e2e-api.sh**

- `scripts/e2e-api.sh` (changed)

**scripts/third_party.py**

- `scripts/third_party.py` (new)

**tests/test_content_review.py**

- `tests/test_content_review.py` (new)

**tests/test_evaluation.py**

- `tests/test_evaluation.py` (new)

**tests/test_runner_harness.py**

- `tests/test_runner_harness.py` (changed)

**tests/test_simulator.py**

- `tests/test_simulator.py` (changed)

**tools/content_review.py**

- `tools/content_review.py` (new)

**tools/coverage_plugin.py**

- `tools/coverage_plugin.py` (new)

**tools/evaluation.py**

- `tools/evaluation.py` (new)

**tools/simulator.py**

- `tools/simulator.py` (changed)
