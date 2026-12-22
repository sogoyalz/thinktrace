# Complete project audit

ThinkTrace, 22 December 2026, commit `28d9a47` on `phase-0-2/audio-pipeline`, which is the same as on GitHub. This is the register of findings. The other files refer to it by number.

**Scope.** All tracked files, the published Git history, the database, the running site, all content and all recordings. Nothing in the project was changed, and nothing was spent, pushed or published. The only new files are these reports.

**What the auditor could not do:** listen to audio, use a screen reader, a phone, Firefox or Safari, speak into a real microphone, or test a real host. Those are marked as not verified.

## Findings at a glance

7 high, 8 medium, 9 low, 4 for information. None is critical.

| No. | Severity | Area | Finding | Blocks |
|---|---|---|---|---|
| TT-01 | High | Reliability / input validation | A null character in a program's output or a note locks a practice session for good | Public beta |
| TT-02 | High | Correctness / honesty of feedback | Written and spoken answers are graded by word overlap, so nonsense can score full marks | Version 1.0; also any claim that feedback is accurate |
| TT-03 | Medium | Core function | A mock interview can be completed by pressing buttons, with nothing said, typed or coded | No, if documented |
| TT-04 | Medium | Availability / abuse | One account can store practice data without any limit | Open public sign-up |
| TT-05 | Medium | Reliability | A background job that kills its worker is tried again for ever | Public beta |
| TT-06 | Low | Records of consent | The server accepts any text as the version of the terms | Before real users |
| TT-07 | Low | Code runner | Some exceptions in learner code get a misleading message | No |
| TT-08 | Low | Privacy / retention | Failed sign-ins for unknown addresses stay in the security log for ever | Before real users |
| TT-09 | Low | Reliability (from reading) | Large files are read whole into memory, and locks are held during uploads | No |
| TT-10 | Low | Database | Five foreign keys have no index | No |
| TT-11 | Low | Code health | A little dead code and one circular import | No |
| TT-12 | Low | Content | A slow solution passes the problem whose lesson is speed | No |
| TT-13 | Medium | Documentation | Several documents say things that are no longer true | Public GitHub (recommended) |
| TT-14 | High | Evaluation | Nobody has measured the feedback against people | Version 1.0 |
| TT-15 | High | Content | No person has reviewed the lessons, questions or problems | Version 1.0 |
| TT-16 | High | Audio | No person has listened to the 2,282 recordings | Turning on public audio |
| TT-17 | High | Licensing | The right to publish the recordings is not settled | Turning on public audio; not the code |
| TT-18 | Medium | GitHub publication | The licence, readme and contribution guide describe a private repository | Public GitHub |
| TT-19 | Medium | GitHub publication | The security policy has no way for a stranger to write | Public GitHub |
| TT-20 | Low | GitHub publication | Provider account details are in tracked files | Recommended before public GitHub |
| TT-21 | High | Deployment | The site has never run on a real host | Any public site |
| TT-22 | Medium | Accessibility | No screen reader, phone, Firefox or Safari has been tried | Version 1.0 |
| TT-23 | Medium | Process | Pull requests skip the browser tests, and the default branch is not protected | Recommended before public GitHub |
| TT-24 | Info | Accounts | Known limits of sign-in | No |
| TT-25 | Info | Code runner | Results come from the learner's own browser | No |
| TT-26 | Info | Dependencies | Two advisories in a library inside the code editor | No |
| TT-27 | Info | Configuration | API documentation is on in staging | No |
| TT-28 | Low | Testing | No line coverage is measured | No |

**Severity.** Critical: data or accounts exposed now. High: loses work, misleads people, or must be settled before a public version. Medium: real harm under some conditions. Low: small effect. Info: known and accepted.

## Findings in detail

### TT-01 · High · A null character in a program's output or a note locks a practice session for good

- **Where:** `apps/api/thinktrace_api/sessions/events.py:94` `check_events`, `apps/api/thinktrace_api/routers/attempts.py:301`, `apps/api/thinktrace_api/routers/common.py:18` `SearchText`, `apps/web/src/features/practice/recorder/uploader.ts:223`
- **Cause:** PostgreSQL cannot store `\u0000`, and UTF-8 cannot encode a lone surrogate. The API accepts both, then fails while saving, with a 500. The web outbox treats a 500 as temporary and sends the same batch again for ever.
- **Evidence:** Reproduced in the real app: a solution that runs `print(chr(0))` was tested, the events call answered 500 at every try, the page said "Not connected. Your work is kept on this device", and End session never finished. After a reload it was the same. By API: notes with `\u0000` or `\ud800`, a written answer with a null, and `GET /search?q=` and `GET /problems?q=` with a null (no sign-in needed) all answer 500. A display name with a null is refused properly (422).
- **Effect:** Everything after that moment stays only in that browser. The session cannot be ended or reviewed, and the message blames the connection. Anonymous visitors can also fill the error log.
- **Fix:** Remove or replace nulls and lone surrogates in one shared validator for every free-text field and query; clean the run output in `fitRun.ts` too; make the outbox stop and explain after repeated 5xx answers to the same batch.
- **Test to add:** API: null and surrogate in each text field give 2xx or 422, never 5xx. Browser: a program that prints `chr(0)` can still finish its session.
- **Blocks:** Public beta

### TT-02 · High · Written and spoken answers are graded by word overlap, so nonsense can score full marks

- **Where:** `apps/api/thinktrace_api/feedback/matching.py:179,275`, `apps/api/thinktrace_api/feedback/answer_rules.py:80,122`, `apps/api/thinktrace_api/feedback/session_rules.py:149-416`
- **Cause:** Fixed rules look for stems, phrases and markers such as "because" or "O(n)". Nothing checks that a sentence is true or makes sense.
- **Evidence:** See the measurements in AI_AND_REASONING_ENGINE_AUDIT.md. The key words of an answer in random order got the top mark for 208 of 287 knowledge questions (72%). A strong interview for a different problem averaged 13.7 of 18. One invented nonsense paragraph got 17 of 18.
- **Effect:** The rating rewards vocabulary. A learner can be told that a wrong explanation is strong. The pages say the check is a guess and never a hiring score, which limits the harm.
- **Fix:** Show matched points without a strength rating, or lower the top rating until a human-labelled set shows it can be trusted. Require word order or a relation between terms for a match. Build the evaluation set in TT-14 first.
- **Test to add:** Shuffled words, another problem's answer and grammatical nonsense must not get the top rating.
- **Blocks:** Version 1.0; also any claim that feedback is accurate

### TT-03 · Medium · A mock interview can be completed by pressing buttons, with nothing said, typed or coded

- **Where:** `apps/web/src/features/simulator/labels.ts` (`MOVES`), `apps/web/src/features/simulator/engine.ts`, `content/simulator/policy.json`
- **Cause:** The interviewer trusts what the learner says they did ("I described an efficient approach"). It does not look at notes, speech or code for that.
- **Evidence:** All six stages were completed in 37 seconds with an unchanged `pass` solution. The interviewer said "That sounds solid. Go ahead and code it." The review afterwards was honest: all six criteria "Not observed".
- **Effect:** The interviewer can praise work that does not exist. Calling it an adaptive interviewer without explaining this would mislead.
- **Fix:** Before praise, require some evidence (a note, a transcript or a code change), or use neutral wording. Say in the setup page that the learner reports their own moves.
- **Test to add:** With no evidence, no line that praises the approach may play, and coding does not count as done while the starter code is unchanged.
- **Blocks:** No, if documented

### TT-04 · Medium · One account can store practice data without any limit

- **Where:** `apps/api/thinktrace_api/routers/sessions.py:258`, `apps/api/thinktrace_api/sessions/events.py:245`
- **Cause:** Recordings have a quota. Sessions and events have only a request rate limit. An unconfirmed account may use them, and creating a session has no idempotency key.
- **Evidence:** One new, unconfirmed account opened 60 of 60 sessions and stored 6.7 million characters with no refusal.
- **Effect:** With open sign-up, one person could fill the database and raise the bill. Creating a session twice by accident is also possible.
- **Fix:** Limits on open sessions, bytes per session and bytes per account; confirm the e-mail address before heavy use; add an idempotency key.
- **Test to add:** Going over each limit gives a clear 4xx, and nothing is stored.
- **Blocks:** Open public sign-up

### TT-05 · Medium · A background job that kills its worker is tried again for ever

- **Where:** `apps/api/thinktrace_api/jobs/worker.py:84-119` (`tidy`, `_claim`)
- **Cause:** `max_attempts` is checked only after a job returns. `tidy` puts a job whose worker died back in the queue whatever its count.
- **Evidence:** A job with `max_attempts=3` was claimed 12 of 12 times when the worker died each time.
- **Effect:** One bad audio file that crashes or fills the memory of the worker could stop all jobs, including deleting files.
- **Fix:** In `tidy`, mark such a job failed when its tries are used up, and call `gave_up`.
- **Test to add:** After three deaths the job is failed and the next job runs.
- **Blocks:** Public beta

### TT-06 · Low · The server accepts any text as the version of the terms

- **Where:** `apps/api/thinktrace_api/routers/auth.py:87,229`
- **Cause:** The field is checked for its form only.
- **Evidence:** Registering with `any-old-string` answered 201 and stored it as consent.
- **Effect:** The proof of what someone agreed to is weak.
- **Fix:** Accept only known versions.
- **Test to add:** An unknown version gives 422.
- **Blocks:** Before real users

### TT-07 · Low · Some exceptions in learner code get a misleading message

- **Where:** `apps/web/src/lib/runner/harness.py:407,471`
- **Cause:** The harness catches `Exception` and `SystemExit`, not `KeyboardInterrupt`, `GeneratorExit` or a learner's own `BaseException`.
- **Evidence:** Raising them ends the run with "Python stopped… recurses very deeply or uses too much memory". The next run works.
- **Effect:** Confusing, not dangerous.
- **Fix:** Catch `BaseException` around learner calls.
- **Test to add:** Each of the three shows its own name in the result.
- **Blocks:** No

### TT-08 · Low · Failed sign-ins for unknown addresses stay in the security log for ever

- **Where:** `apps/api/thinktrace_api/routers/auth.py:256`, `apps/api/thinktrace_api/privacy/housekeeping.py`
- **Cause:** Housekeeping cleans sign-ins, links, exports and recordings, but no log entries. An entry without an account is never reached by deleting an account.
- **Evidence:** Read in the code: no delete of `AuditEntry` outside account deletion.
- **Effect:** Hashed internet addresses are kept without end, and the table grows with each attack. The privacy notice says the log is kept until the account is deleted, which does not cover people without one.
- **Fix:** Keep log entries for a fixed time, such as 180 days, and say so in the notice.
- **Test to add:** Old entries are gone after housekeeping; admin entries follow their own limit.
- **Blocks:** Before real users

### TT-09 · Low · Large files are read whole into memory, and locks are held during uploads

- **Where:** `apps/api/thinktrace_api/recordings/finalize.py:44`, `apps/api/thinktrace_api/privacy/export.py:237-267`, `apps/api/thinktrace_api/routers/recordings.py:253`
- **Cause:** Simple code that is fine for small files.
- **Evidence:** Read in the code; not measured under load.
- **Effect:** Many long recordings at once could use much memory or hold database connections.
- **Fix:** Stream files; upload before taking the row lock.
- **Test to add:** A 30 minute recording and an export stay under a set memory limit.
- **Blocks:** No

### TT-10 · Low · Five foreign keys have no index

- **Where:** `apps/api/thinktrace_api/models/`: `clip_reviews.reviewed_by`, `feature_flags.updated_by`, `invites.created_by`, `content_items` to `audio_groups`, `content_items` to `problems`
- **Cause:** Not added.
- **Evidence:** Catalogue query on a freshly migrated database.
- **Effect:** Slow deletes later. Not visible at today's size.
- **Fix:** Add indexes in a migration.
- **Test to add:** Catalogue check in the tests.
- **Blocks:** No

### TT-11 · Low · A little dead code and one circular import

- **Where:** `apps/web/src/components/ui/AudioPlayer.tsx`, `apps/web/src/components/ui/Tooltip.tsx`, `apps/api/thinktrace_api/ids.py:27`, `apps/api/thinktrace_api/content_import/schemas.py:344`; cycle in `apps/api/thinktrace_api/content_import/`
- **Cause:** Left over from earlier steps.
- **Evidence:** Import graph over 682 code files.
- **Effect:** Small upkeep cost.
- **Fix:** Remove the dead code; move the shared types out of `__init__.py`.
- **Test to add:** Existing tests.
- **Blocks:** No

### TT-12 · Low · A slow solution passes the problem whose lesson is speed

- **Where:** `content/problems/sorted-first-match/tests.json`
- **Cause:** Seven problems have no large test. For six of them no slower approach is taught, so it does not matter. This one teaches binary search.
- **Evidence:** The linear scan passes all 10 tests.
- **Effect:** A learner may think a scan is what was asked.
- **Fix:** Count reads of the list, or say in the result that the speed was not checked.
- **Test to add:** The scan is reported as too slow, binary search passes.
- **Blocks:** No

### TT-13 · Medium · Several documents say things that are no longer true

- **Where:** `docs/STATUS.md`, `docs/audit/*.md` (15 December), `docs/PROJECT_REPORT.md`, `content/audio/rights.json`
- **Cause:** Snapshots were kept beside the current documents.
- **Evidence:** STATUS.md still has phases 3 to 30 as "not-started" in a table. The old audit says "the application does not exist" and 1,521 clips. PROJECT_REPORT.md says 37 tables and 977, 760 and 58 tests; it is now 39 tables and 981, 763 and 59. `rights.json` says 1,631 credits used; the ledger has 129,191.
- **Effect:** A visitor or interviewer who opens the wrong file sees a contradiction.
- **Fix:** Move old reports to an archive folder with a dated banner; correct the numbers; keep one status document.
- **Test to add:** A link check, and a test that compares the main counts with the content.
- **Blocks:** Public GitHub (recommended)

### TT-14 · High · Nobody has measured the feedback against people

- **Where:** `tools/`, `tests/` (nothing exists)
- **Cause:** Phase 25 (evaluation set, metrics) was not built.
- **Evidence:** No human-labelled set, agreement figure or error rate exists in the repository. The figures in this audit use scripts written for the project, so they are not independent.
- **Effect:** No accuracy claim can be made, and TT-02 cannot be tuned safely.
- **Fix:** Collect 50 to 100 answers from people who agreed to it, have two people rate them, and report agreement, precision and misses. Do not use the generated recordings for this.
- **Test to add:** A script that repeats the numbers from the labelled file.
- **Blocks:** Version 1.0

### TT-15 · High · No person has reviewed the lessons, questions or problems

- **Where:** `content/**` (`status: draft`, "AI-assisted draft")
- **Cause:** The content was drafted with AI help and checked by programs.
- **Evidence:** All 30 problem packs are marked `draft`. 64,000 random comparisons of all 64 solutions found no mismatch, so the code is sound. The prose of 287 knowledge answers and 136 lessons has no human sign-off.
- **Effect:** Wrong or clumsy explanations may be taught.
- **Fix:** The owner reads the content in the order of use and records it. Start with the 30 problems and the most used questions.
- **Test to add:** The importer reports how many items are reviewed.
- **Blocks:** Version 1.0

### TT-16 · High · No person has listened to the 2,282 recordings

- **Where:** `content/audio/manifest.json`, admin page Audio clips
- **Cause:** Only programs have checked them.
- **Evidence:** File, signal and transcript checks pass for all clips. `review_status: approved` in the manifest means the script, not the sound.
- **Effect:** Wrong pronunciation or odd delivery may remain.
- **Fix:** Listen to the ten suggested clips first, then a sample of every group.
- **Test to add:** Each heard clip has a review entry.
- **Blocks:** Turning on public audio

### TT-17 · High · The right to publish the recordings is not settled

- **Where:** `content/audio/rights.json`
- **Cause:** Owner decision still open.
- **Evidence:** `status: partially verified`, `bundled_in_public_demo: unknown`, `public_packaging_decision: not decided`.
- **Effect:** Publishing the audio could break the provider's terms. No audio is, or ever was, in Git, so the code can be published without it.
- **Fix:** Read the current terms for the plan, write down the answer and date, keep the audio private until then.
- **Test to add:** The switch stays off by default (tested).
- **Blocks:** Turning on public audio; not the code

### TT-18 · Medium · The licence, readme and contribution guide describe a private repository

- **Where:** `LICENSE:3`, `README.md` (Contributing, Audio), `CONTRIBUTING.md:3`
- **Cause:** Written while the repository was private.
- **Evidence:** LICENSE says "This repository is private. No licence is granted to use, copy…". That would be false the moment it is public.
- **Effect:** Confusing for visitors and employers.
- **Fix:** The owner chooses: all rights reserved but viewable, or an open licence for the code with separate terms for the content.
- **Test to add:** Read once more after the change.
- **Blocks:** Public GitHub

### TT-19 · Medium · The security policy has no way for a stranger to write

- **Where:** `.github/SECURITY.md`
- **Cause:** It asks for "a channel you already share".
- **Evidence:** Read.
- **Effect:** A finder would have to report in public.
- **Fix:** Add the approved contact address or turn on private vulnerability reports.
- **Test to add:** None.
- **Blocks:** Public GitHub

### TT-20 · Low · Provider account details are in tracked files

- **Where:** `content/audio/rights.json`, `content/audio/expansion/inventory.json`, `AUDIO_*.md`, `docs/automation/*`, `docs/STATUS.md`
- **Cause:** Working notes of the audio project.
- **Evidence:** Plan name, credit limits and dates, stock voice ids, workflow ids and quotes from the owner's chat. No keys, invoices or passwords.
- **Effect:** Not secret, but it does not look professional and tells more than needed. It is also in the history.
- **Fix:** Move the working notes out of the public tree, or accept them. Changing history needs its own decision.
- **Test to add:** Run the secret scan again.
- **Blocks:** Recommended before public GitHub

### TT-21 · High · The site has never run on a real host

- **Where:** `docs/DEPLOYMENT.md`, `docs/LAUNCH_CHECKLIST.md`, `apps/web/src/lib/siteFacts.ts`
- **Cause:** Hosts, domain and e-mail service are not chosen.
- **Evidence:** Only a rehearsal on one Mac. The legal pages still say the site is not open.
- **Effect:** Real e-mail, storage, backups, proxy and monitoring are unproven.
- **Fix:** Follow the checklist: decide, stage, test, then launch.
- **Test to add:** `preflight` without a FAIL; the journeys on staging; a restore from a real backup.
- **Blocks:** Any public site

### TT-22 · Medium · No screen reader, phone, Firefox or Safari has been tried

- **Where:** `docs/ACCESSIBILITY.md`
- **Cause:** Needs a person and devices.
- **Evidence:** All ten manual rows say "not done". Automatic checks pass on about 60 pages in Chrome.
- **Effect:** A blind user may be stuck, for example in the code editor. Safari records in another format.
- **Fix:** Do the ten checks. Add Firefox and WebKit to the browser tests.
- **Test to add:** Dates and results in the table.
- **Blocks:** Version 1.0

### TT-23 · Medium · Pull requests skip the browser tests, and the default branch is not protected

- **Where:** `.github/workflows/checks.yml`
- **Cause:** Saves time; protection was not set.
- **Evidence:** Browser journeys and speed limits run only after landing. A change can be pushed without any check.
- **Effect:** A broken change can land, as on 20 December, when a check failed after the push and was fixed later.
- **Fix:** Protect the branch and require the quick checks; run a short set of journeys on pull requests; rename the default branch to `main`.
- **Test to add:** A pull request with a failing test cannot be merged.
- **Blocks:** Recommended before public GitHub

### TT-24 · Info · Known limits of sign-in

- **Where:** `apps/api/thinktrace_api/routers/auth.py:219`
- **Cause:** Deliberate or not built.
- **Evidence:** Registering says when an address already has an account. There is no two-step sign-in, also for admins, and no check against leaked passwords.
- **Effect:** Someone can find out who has an account, three tries an hour per address. An admin account rests on one password.
- **Fix:** Two-step sign-in for admins first.
- **Test to add:** None yet.
- **Blocks:** No

### TT-25 · Info · Results come from the learner's own browser

- **Where:** `apps/web/src/lib/runner/`
- **Cause:** By design: no learner code runs on the server.
- **Evidence:** An object whose `__eq__` returns True passes the tests. Hidden tests can be read. The import block can be passed through `sys.modules`, but the worker's policy still stopped script and network access.
- **Effect:** People can cheat only themselves. Never use the results for ranking or hiring.
- **Fix:** Keep it documented.
- **Test to add:** `e2e/security.spec.ts` covers the escape attempts.
- **Blocks:** No

### TT-26 · Info · Two advisories in a library inside the code editor

- **Where:** `pnpm-workspace.yaml`, `docs/SECURITY.md`
- **Cause:** monaco-editor 0.58.0 ships dompurify 3.4.17.
- **Evidence:** `pnpm audit`: 1 high, 1 moderate. Both need the option `SAFE_FOR_TEMPLATES`, which is not used. Python: none.
- **Effect:** Not reachable today.
- **Fix:** Look again when the editor is updated.
- **Test to add:** The weekly audit workflow.
- **Blocks:** No

### TT-27 · Info · API documentation is on in staging

- **Where:** `apps/api/thinktrace_api/config.py:213`
- **Cause:** Only production turns it off.
- **Evidence:** Read.
- **Effect:** It shows the routes, admin ones too, but gives no access.
- **Fix:** Turn it off there or put staging behind a password.
- **Test to add:** Settings test.
- **Blocks:** No

### TT-28 · Low · No line coverage is measured

- **Where:** `apps/api/pyproject.toml`, `apps/web/package.json`
- **Cause:** No coverage tool is installed.
- **Evidence:** By imports, 389 of 416 non-test code files are reached by at least one test; that is not line coverage.
- **Effect:** Untested lines are unknown.
- **Fix:** Add coverage to both suites and record a starting figure.
- **Test to add:** The report exists in the checks.
- **Blocks:** No


## Looked for and not found

- Secrets in the files or the published history.
- Audio, environment files or keys that were ever committed.
- A way to read another person's data: nine operations on someone else's session all answered 404, and all 27 admin routes refused a learner.
- A change that works without the CSRF token.
- Script injection, SQL built from strings, or unsafe loading of data.
- A wrong reference solution, a wrong replay position, a missing or damaged recording.
- Placeholder pages or fake data in the product. Demo sessions are labelled as examples.

## Too much for its purpose

- About 40 planning and audit documents for one developer, several of them out of date (TT-13).
- An admin area with 27 routes, a job queue, data exports and backups before there is a single user. It is well made, but it is more to maintain than a portfolio project needs.
- 2,282 recordings that no visitor can hear until the rights are settled (TT-17).

Nothing needs to be removed for this. New features should wait until the high findings are closed.

## The other reports

| Question | File |
|---|---|
| Short version | [EXECUTIVE_SUMMARY.md](EXECUTIVE_SUMMARY.md) |
| What was asked and what exists | [REQUIREMENTS_TRACEABILITY_MATRIX.md](REQUIREMENTS_TRACEABILITY_MATRIX.md), [PHASE_COMPLETION_REPORT.md](PHASE_COMPLETION_REPORT.md) |
| Code | [REPOSITORY_STRUCTURE.md](REPOSITORY_STRUCTURE.md), [FILE_BY_FILE_AUDIT.md](FILE_BY_FILE_AUDIT.md), [FRONTEND_AUDIT.md](FRONTEND_AUDIT.md), [BACKEND_AND_DATABASE_AUDIT.md](BACKEND_AND_DATABASE_AUDIT.md) |
| Engines and content | [AI_AND_REASONING_ENGINE_AUDIT.md](AI_AND_REASONING_ENGINE_AUDIT.md), [AUDIO_LIBRARY_AUDIT.md](AUDIO_LIBRARY_AUDIT.md), [EDUCATIONAL_CONTENT_AUDIT.md](EDUCATIONAL_CONTENT_AUDIT.md) |
| Quality | [SECURITY_AUDIT.md](SECURITY_AUDIT.md), [TESTING_AND_QUALITY_REPORT.md](TESTING_AND_QUALITY_REPORT.md), [PERFORMANCE_AND_RELIABILITY_REPORT.md](PERFORMANCE_AND_RELIABILITY_REPORT.md), [PRIVACY_ACCESSIBILITY_AND_LICENSING.md](PRIVACY_ACCESSIBILITY_AND_LICENSING.md) |
| Going public | [GITHUB_PUBLICATION_SAFETY.md](GITHUB_PUBLICATION_SAFETY.md), [DEPLOYMENT_READINESS.md](DEPLOYMENT_READINESS.md), [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md), [RESUME_AND_PORTFOLIO_READINESS.md](RESUME_AND_PORTFOLIO_READINESS.md) |
| What to do | [REMAINING_WORK.md](REMAINING_WORK.md), [REMEDIATION_ROADMAP.md](REMEDIATION_ROADMAP.md) |
| Proof | [AUDIT_EVIDENCE.md](AUDIT_EVIDENCE.md), [audit_summary.json](audit_summary.json) |
