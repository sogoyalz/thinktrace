# Remediation roadmap

Do the phases in order. Tasks inside a phase can be done in any order unless "needs" says otherwise. Severity and files are in the finding.

## Phase A: Critical security and data

### A1. Clean null and surrogate characters everywhere, and stop endless retries

- **Finding:** TT-01 (High)
- **Files:** `apps/api/thinktrace_api/sessions/events.py:94` `check_events`, `apps/api/thinktrace_api/routers/attempts.py:301`, `apps/api/thinktrace_api/routers/common.py:18` `SearchText`, `apps/web/src/features/practice/recorder/uploader.ts:223`
- **Root cause:** PostgreSQL cannot store `\u0000`, and UTF-8 cannot encode a lone surrogate. The API accepts both, then fails while saving, with a 500. The web outbox treats a 500 as temporary and sends the same batch again for ever.
- **Priority:** P0. **Needs:** none. **Effort:** half a day
- **Approach:** Shared text validator in the API, cleaning in `fitRun.ts`, outbox gives up with a true message
- **Deliverable:** Fix and tests
- **Tests:** API: null and surrogate in each text field give 2xx or 422, never 5xx. Browser: a program that prints `chr(0)` can still finish its session.
- **Done when:** A session whose program prints `chr(0)` can be finished; no 500 from any text field
- **Blocks:** Public beta

### A2. Give up on jobs that kill the worker

- **Finding:** TT-05 (Medium)
- **Files:** `apps/api/thinktrace_api/jobs/worker.py:84-119` (`tidy`, `_claim`)
- **Root cause:** `max_attempts` is checked only after a job returns. `tidy` puts a job whose worker died back in the queue whatever its count.
- **Priority:** P0. **Needs:** none. **Effort:** 2 hours
- **Approach:** Check tries in `tidy` and call `gave_up`
- **Deliverable:** Fix and test
- **Tests:** After three deaths the job is failed and the next job runs.
- **Done when:** The job is failed after three deaths
- **Blocks:** Public beta

### A3. Limits on sessions and stored events

- **Finding:** TT-04 (Medium)
- **Files:** `apps/api/thinktrace_api/routers/sessions.py:258`, `apps/api/thinktrace_api/sessions/events.py:245`
- **Root cause:** Recordings have a quota. Sessions and events have only a request rate limit. An unconfirmed account may use them, and creating a session has no idempotency key.
- **Priority:** P0 for open sign-up. **Needs:** none. **Effort:** 1 day
- **Approach:** Quotas and an idempotency key
- **Deliverable:** Migration, limits, tests
- **Tests:** Going over each limit gives a clear 4xx, and nothing is stored.
- **Done when:** Limits hold in a test and give a clear message
- **Blocks:** Open public sign-up

### A4. Check the terms version; expire old log entries

- **Finding:** TT-06 (Low), TT-08 (Low)
- **Files:** `apps/api/thinktrace_api/routers/auth.py:87,229`; `apps/api/thinktrace_api/routers/auth.py:256`, `apps/api/thinktrace_api/privacy/housekeeping.py`
- **Root cause:** The field is checked for its form only. Housekeeping cleans sign-ins, links, exports and recordings, but no log entries. An entry without an account is never reached by deleting an account.
- **Priority:** P1. **Needs:** none. **Effort:** 3 hours
- **Approach:** Known versions list; housekeeping rule; privacy notice
- **Deliverable:** Fix, tests, text
- **Tests:** An unknown version gives 422. Old entries are gone after housekeeping; admin entries follow their own limit.
- **Done when:** Unknown version 422; old entries gone
- **Blocks:** Before real users

## Phase B: Core functionality

### B1. Interviewer asks for evidence before praise

- **Finding:** TT-03 (Medium)
- **Files:** `apps/web/src/features/simulator/labels.ts` (`MOVES`), `apps/web/src/features/simulator/engine.ts`, `content/simulator/policy.json`
- **Root cause:** The interviewer trusts what the learner says they did ("I described an efficient approach"). It does not look at notes, speech or code for that.
- **Priority:** P1. **Needs:** none. **Effort:** 1 to 2 days
- **Approach:** Neutral lines or an evidence check in the engine
- **Deliverable:** Engine and policy change
- **Tests:** With no evidence, no line that praises the approach may play, and coding does not count as done while the starter code is unchanged.
- **Done when:** The click-only path hears no praise
- **Blocks:** No, if documented

### B2. Build the evaluation set

- **Finding:** TT-14 (High)
- **Files:** `tools/`, `tests/` (nothing exists)
- **Root cause:** Phase 25 (evaluation set, metrics) was not built.
- **Priority:** P1. **Needs:** people who agree to take part. **Effort:** 1 to 2 weeks, mostly people's time
- **Approach:** Consent, two raters, agreement figures, repeatable script
- **Deliverable:** Labelled set and report
- **Tests:** A script that repeats the numbers from the labelled file.
- **Done when:** Agreement and error rates with sample size
- **Blocks:** Version 1.0

### B3. Decide on the parts of the first plan that were not built

- **Finding:** none, a gap
- **Files:** see the approach
- **Root cause:** not built or not decided
- **Priority:** P2. **Needs:** owner. **Effort:** 1 hour to decide
- **Approach:** Session import, tags, algorithm sound, language model feedback, static demo: build or drop
- **Deliverable:** An ADR
- **Tests:** none
- **Done when:** Each item is built or marked dropped
- **Blocks:** nothing

## Phase C: Correctness

### C1. Make the answer check harder to fool

- **Finding:** TT-02 (High)
- **Files:** `apps/api/thinktrace_api/feedback/matching.py:179,275`, `apps/api/thinktrace_api/feedback/answer_rules.py:80,122`, `apps/api/thinktrace_api/feedback/session_rules.py:149-416`
- **Root cause:** Fixed rules look for stems, phrases and markers such as "because" or "O(n)". Nothing checks that a sentence is true or makes sense.
- **Priority:** P1. **Needs:** B2. **Effort:** 3 to 5 days
- **Approach:** Lower the top rating or remove it; add relations between terms
- **Deliverable:** Rules and tests
- **Tests:** Shuffled words, another problem's answer and grammatical nonsense must not get the top rating.
- **Done when:** Shuffled, off-topic and nonsense answers never get the top mark
- **Blocks:** Version 1.0; also any claim that feedback is accurate

### C2. Human review of content

- **Finding:** TT-15 (High)
- **Files:** `content/**` (`status: draft`, "AI-assisted draft")
- **Root cause:** The content was drafted with AI help and checked by programs.
- **Priority:** P1. **Needs:** owner. **Effort:** 20 to 40 hours of reading
- **Approach:** Read and sign off in order of use
- **Deliverable:** Review status per item
- **Tests:** The importer reports how many items are reviewed.
- **Done when:** 30 problems and 100 most used questions reviewed for beta, all for 1.0
- **Blocks:** Version 1.0

### C3. Speed check for Sorted First Match

- **Finding:** TT-12 (Low)
- **Files:** `content/problems/sorted-first-match/tests.json`
- **Root cause:** Seven problems have no large test. For six of them no slower approach is taught, so it does not matter. This one teaches binary search.
- **Priority:** P3. **Needs:** none. **Effort:** 2 hours
- **Approach:** Counting list or a note
- **Deliverable:** Test change
- **Tests:** The scan is reported as too slow, binary search passes.
- **Done when:** The scan is flagged
- **Blocks:** No

### C4. Clear message for unusual exceptions

- **Finding:** TT-07 (Low)
- **Files:** `apps/web/src/lib/runner/harness.py:407,471`
- **Root cause:** The harness catches `Exception` and `SystemExit`, not `KeyboardInterrupt`, `GeneratorExit` or a learner's own `BaseException`.
- **Priority:** P3. **Needs:** none. **Effort:** 1 hour
- **Approach:** Catch `BaseException`
- **Deliverable:** Fix and tests
- **Tests:** Each of the three shows its own name in the result.
- **Done when:** The exception's name is shown
- **Blocks:** No

## Phase D: Testing and performance

### D1. Measure line coverage

- **Finding:** TT-28 (Low)
- **Files:** `apps/api/pyproject.toml`, `apps/web/package.json`
- **Root cause:** No coverage tool is installed.
- **Priority:** P2. **Needs:** permission to install two tools. **Effort:** 3 hours
- **Approach:** Coverage in both suites
- **Deliverable:** Report in the checks
- **Tests:** The report exists in the checks.
- **Done when:** A starting figure is recorded
- **Blocks:** No

### D2. Stream large files; indexes

- **Finding:** TT-09 (Low), TT-10 (Low)
- **Files:** `apps/api/thinktrace_api/recordings/finalize.py:44`, `apps/api/thinktrace_api/privacy/export.py:237-267`, `apps/api/thinktrace_api/routers/recordings.py:253`; `apps/api/thinktrace_api/models/`: `clip_reviews.reviewed_by`, `feature_flags.updated_by`, `invites.created_by`, `content_items` to `audio_groups`, `content_items` to `problems`
- **Root cause:** Simple code that is fine for small files. Not added.
- **Priority:** P2. **Needs:** none. **Effort:** 1 day
- **Approach:** Streaming, one migration
- **Deliverable:** Fixes
- **Tests:** A 30 minute recording and an export stay under a set memory limit. Catalogue check in the tests.
- **Done when:** Memory stays under a set limit
- **Blocks:** No

### D3. Remove dead code and the cycle

- **Finding:** TT-11 (Low)
- **Files:** `apps/web/src/components/ui/AudioPlayer.tsx`, `apps/web/src/components/ui/Tooltip.tsx`, `apps/api/thinktrace_api/ids.py:27`, `apps/api/thinktrace_api/content_import/schemas.py:344`; cycle in `apps/api/thinktrace_api/content_import/`
- **Root cause:** Left over from earlier steps.
- **Priority:** P3. **Needs:** none. **Effort:** 2 hours
- **Approach:** Delete, move types
- **Deliverable:** Smaller code
- **Tests:** Existing tests.
- **Done when:** All tests pass
- **Blocks:** No

## Phase E: User experience and accessibility

### E1. Manual accessibility checks

- **Finding:** TT-22 (Medium)
- **Files:** `docs/ACCESSIBILITY.md`
- **Root cause:** Needs a person and devices.
- **Priority:** P1. **Needs:** devices, a person. **Effort:** 1 to 2 days
- **Approach:** The ten rows in ACCESSIBILITY.md
- **Deliverable:** Filled table
- **Tests:** Dates and results in the table.
- **Done when:** No blocking problem is open
- **Blocks:** Version 1.0

### E2. Firefox and WebKit in the browser tests

- **Finding:** TT-22 (Medium)
- **Files:** `docs/ACCESSIBILITY.md`
- **Root cause:** Needs a person and devices.
- **Priority:** P2. **Needs:** permission to download browsers. **Effort:** 1 day
- **Approach:** New Playwright projects
- **Deliverable:** Passing runs
- **Tests:** Dates and results in the table.
- **Done when:** Main journeys pass in both
- **Blocks:** Version 1.0

## Phase F: Documentation and deployment

### F1. Archive old reports and correct the numbers

- **Finding:** TT-13 (Medium)
- **Files:** `docs/STATUS.md`, `docs/audit/*.md` (15 December), `docs/PROJECT_REPORT.md`, `content/audio/rights.json`
- **Root cause:** Snapshots were kept beside the current documents.
- **Priority:** P1. **Needs:** none. **Effort:** half a day
- **Approach:** Archive folder, one status document
- **Deliverable:** Clean docs
- **Tests:** A link check, and a test that compares the main counts with the content.
- **Done when:** No document contradicts the code
- **Blocks:** Public GitHub (recommended)

### F2. Choose hosts and run staging

- **Finding:** TT-21 (High), TT-27 (Info)
- **Files:** `docs/DEPLOYMENT.md`, `docs/LAUNCH_CHECKLIST.md`, `apps/web/src/lib/siteFacts.ts`; `apps/api/thinktrace_api/config.py:213`
- **Root cause:** Hosts, domain and e-mail service are not chosen. Only production turns it off.
- **Priority:** P1 for a site. **Needs:** owner, money. **Effort:** 2 to 4 days
- **Approach:** LAUNCH_CHECKLIST.md
- **Deliverable:** Working staging
- **Tests:** `preflight` without a FAIL; the journeys on staging; a restore from a real backup. Settings test.
- **Done when:** Checklist section 3 is ticked
- **Blocks:** Any public site; No

## Phase G: GitHub publication

### G1. Choose the licence; reword readme and guide

- **Finding:** TT-18 (Medium)
- **Files:** `LICENSE:3`, `README.md` (Contributing, Audio), `CONTRIBUTING.md:3`
- **Root cause:** Written while the repository was private.
- **Priority:** P0 for public. **Needs:** owner. **Effort:** 1 hour
- **Approach:** Decision, then text
- **Deliverable:** LICENSE, README, CONTRIBUTING
- **Tests:** Read once more after the change.
- **Done when:** Nothing says "private"
- **Blocks:** Public GitHub

### G2. Public security contact

- **Finding:** TT-19 (Medium)
- **Files:** `.github/SECURITY.md`
- **Root cause:** It asks for "a channel you already share".
- **Priority:** P0 for public. **Needs:** owner. **Effort:** 15 minutes
- **Approach:** Address or private reports
- **Deliverable:** SECURITY.md
- **Tests:** None.
- **Done when:** A stranger can report in private
- **Blocks:** Public GitHub

### G3. Take working notes of the audio project out of the public tree

- **Finding:** TT-20 (Low)
- **Files:** `content/audio/rights.json`, `content/audio/expansion/inventory.json`, `AUDIO_*.md`, `docs/automation/*`, `docs/STATUS.md`
- **Root cause:** Working notes of the audio project.
- **Priority:** P1. **Needs:** owner decides about history. **Effort:** 2 hours
- **Approach:** Move or accept
- **Deliverable:** Smaller root folder
- **Tests:** Run the secret scan again.
- **Done when:** Only current documents in the root
- **Blocks:** Recommended before public GitHub

### G4. Protect the branch, rename it to `main`

- **Finding:** TT-23 (Medium)
- **Files:** `.github/workflows/checks.yml`
- **Root cause:** Saves time; protection was not set.
- **Priority:** P1. **Needs:** owner. **Effort:** 30 minutes
- **Approach:** GitHub settings
- **Deliverable:** Protected `main`
- **Tests:** A pull request with a failing test cannot be merged.
- **Done when:** A failing pull request cannot be merged
- **Blocks:** Recommended before public GitHub

### G5. Settle the audio rights and listen

- **Finding:** TT-16 (High), TT-17 (High)
- **Files:** `content/audio/manifest.json`, admin page Audio clips; `content/audio/rights.json`
- **Root cause:** Only programs have checked them. Owner decision still open.
- **Priority:** P1 for audio. **Needs:** owner. **Effort:** 1 day
- **Approach:** Read the terms; hear the first ten, then a sample
- **Deliverable:** rights.json, reviews
- **Tests:** Each heard clip has a review entry. The switch stays off by default (tested).
- **Done when:** Decision written down with its date
- **Blocks:** Turning on public audio; Turning on public audio; not the code

## Phase H: Portfolio

### H1. Short demo video

- **Finding:** none, a gap
- **Files:** see the approach
- **Root cause:** not built or not decided
- **Priority:** P2. **Needs:** A1. **Effort:** half a day
- **Approach:** Two to three minutes: solve, explain, replay
- **Deliverable:** Video
- **Tests:** none
- **Done when:** Shows real use only
- **Blocks:** nothing

### H2. Readme for visitors: honest limits, how it was made

- **Finding:** TT-02 (High), TT-03 (Medium), TT-15 (High)
- **Files:** `apps/api/thinktrace_api/feedback/matching.py:179,275`, `apps/api/thinktrace_api/feedback/answer_rules.py:80,122`, `apps/api/thinktrace_api/feedback/session_rules.py:149-416`; `apps/web/src/features/simulator/labels.ts` (`MOVES`), `apps/web/src/features/simulator/engine.ts`, `content/simulator/policy.json`; `content/**` (`status: draft`, "AI-assisted draft")
- **Root cause:** Fixed rules look for stems, phrases and markers such as "because" or "O(n)". Nothing checks that a sentence is true or makes sense. The interviewer trusts what the learner says they did ("I described an efficient approach"). It does not look at notes, speech or code for that. The content was drafted with AI help and checked by programs.
- **Priority:** P1. **Needs:** G1. **Effort:** 1 hour
- **Approach:** Say that content was drafted with AI help, voices are computer-made and feedback is rule based
- **Deliverable:** README
- **Tests:** Shuffled words, another problem's answer and grammatical nonsense must not get the top rating. With no evidence, no line that praises the approach may play, and coding does not count as done while the starter code is unchanged. The importer reports how many items are reviewed.
- **Done when:** A reader knows what is not proven
- **Blocks:** Version 1.0; also any claim that feedback is accurate; No, if documented; Version 1.0

### H3. Practise defending the design

- **Finding:** none, a gap
- **Files:** see the approach
- **Root cause:** not built or not decided
- **Priority:** P1. **Needs:** none. **Effort:** 2 to 4 days
- **Approach:** RESUME_AND_PORTFOLIO_READINESS.md has the questions
- **Deliverable:** Own notes
- **Tests:** none
- **Done when:** The owner can explain and change the core code
- **Blocks:** nothing
