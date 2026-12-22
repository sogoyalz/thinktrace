# File-by-file audit

1,177 tracked files at commit `28d9a47`: 682 code files (511 application, tool and content files, 171 tests and helpers) and 495 others.

## How to read this

- **Purpose** comes from the file's own first comment, or from what it defines.
- **Used by** counts the non-test files that import it. **Tests** counts the test files that import it directly, and those that reach it through other files. This is not line coverage (TT-28).
- **Depth** is honest about the review. **read**: read by the auditor in full, or nearly (56 files, chosen for risk: sign-in, access, input, storage, jobs, privacy, feedback, runner, replay). **scanned**: covered by pattern searches, linters, type checks, the import graph and its tests, but not read line by line.
- A file with no note works as far as those checks show. Its state is "in use, tests pass". Improvements are in the findings.

Searches over all code found no `TODO` or `FIXME`, no leftover `console` calls in the site, no `dangerouslySetInnerHTML`, no `shell=True`, no `pickle` and no SQL built from strings. 13 lint exceptions each give a reason.

Of 416 non-test files in `apps` and `tools`, 200 are imported by a test and 389 are reached by one. The other 27 are migrations, start files and build settings, which other checks run.

## Application, tools and content code

### `apps/api`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `load/reads.py` | 149 | Load test for the routes that only read (docs/WEBSITE_BUILD_PLAN.md, section 9): 95 of 100 answers within 200 ms on every route, while 20 learners use the site. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |

### `apps/api/thinktrace_api`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `__init__.py` | 8 | ThinkTrace website backend. | 13 | 5 / 35 | scanned |  |
| `activity.py` | 57 | The learner's day, in their own time zone, and the daily_activity row it is counted in. | 4 | 2 / 35 | scanned |  |
| `alerts.py` | 93 | E-mails the owner when something breaks (ALERT_EMAIL). | 2 | 1 / 34 | scanned |  |
| `audit.py` | 35 | The audit log: sign-ins, password resets, role changes and admin actions. | 9 | 0 / 34 | read |  |
| `cli.py` | 502 | The `thinktrace-api` command: serve, settings, migrations, content import, audio upload, admins, invites, and the browser runner's test fixture. | 0 | 6 / 6 | scanned | entry point or loaded by a tool |
| `config.py` | 265 | Settings, read from the environment and an optional repo-root `.env` file. | 21 | 14 / 40 | read | TT-27 |
| `content_release.py` | 89 | The active content release, and HTTP caching keyed by it. | 11 | 0 / 34 | scanned |  |
| `db.py` | 93 | Database engine, sessions and transactions (Postgres through psycopg 3, async). | 34 | 4 / 36 | scanned |  |
| `deps.py` | 42 | FastAPI dependencies shared by routers. | 13 | 0 / 34 | read |  |
| `errors.py` | 167 | One error shape for every failure the API returns. | 29 | 2 / 37 | scanned |  |
| `flags.py` | 113 | Feature switches: the environment gives the defaults, `feature_flags` rows override them. | 8 | 1 / 34 | scanned |  |
| `ids.py` | 28 | Time-ordered UUIDs (version 7, RFC 9562). | 3 | 3 / 39 | scanned | TT-11 |
| `judge_fixture.py` | 63 | A test fixture for the browser runner: every problem's tests, exactly as the importer would store them, with the problem's reference solution. | 1 | 1 / 6 | scanned |  |
| `logging_setup.py` | 63 | Structured JSON logs, one object per line. | 2 | 1 / 34 | scanned |  |
| `mailer.py` | 155 | Sending e-mail: verification and password-reset links. | 8 | 5 / 34 | scanned |  |
| `main.py` | 181 | Application factory. | 1 | 7 / 34 | read |  |
| `maintenance.py` | 78 | Maintenance mode: while the switch is on, only administrators can use the site. | 2 | 1 / 34 | scanned |  |
| `middleware.py` | 253 | ASGI middleware: request IDs and access logs, security headers, host check and body limit. | 3 | 0 / 34 | read |  |
| `migrate.py` | 43 | Run Alembic from code: used by `thinktrace-api db ...` and by the tests. | 2 | 1 / 34 | scanned |  |
| `pagination.py` | 38 | `?page=&page_size=` for list routes, and the page shape they return. | 8 | 0 / 34 | scanned |  |
| `preflight.py` | 199 | Checks for a deployment, run with `thinktrace-api preflight` inside the API's container. | 1 | 1 / 6 | scanned |  |
| `request_context.py` | 28 | Per-request values that logging and error handlers need without passing them around. | 4 | 0 / 37 | scanned |  |
| `security.py` | 43 | Small cryptographic helpers shared by sign-in, CSRF, rate limits and storage links. | 10 | 2 / 34 | read |  |
| `spaced_review.py` | 58 | When to practise an item again: a simple variant of the SM-2 method. | 1 | 1 / 35 | scanned |  |
| `text_search.py` | 74 | Search helpers: Postgres full-text queries, safe ILIKE patterns and highlighted snippets. | 5 | 0 / 34 | scanned |  |
| `viewer.py` | 88 | Who is making a request. | 22 | 10 / 34 | read |  |

### `apps/api/thinktrace_api/auth`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `__init__.py` | 1 | Accounts and sign-in: passwords, sessions, CSRF, e-mail tokens and rate limits (Step 5). | 7 | 2 / 34 | read |  |
| `csrf.py` | 76 | CSRF protection for every POST, PUT, PATCH and DELETE under /api/v1 (double-submit cookie). | 3 | 0 / 34 | read |  |
| `passwords.py` | 49 | Password hashing with argon2id (argon2-cffi's default parameters, RFC 9106 low-memory). | 4 | 4 / 35 | read |  |
| `rate_limit.py` | 103 | Rate limits, counted in Postgres. | 7 | 2 / 34 | read |  |
| `sessions.py` | 125 | Sign-in sessions: a random 32-byte token in an httpOnly cookie, its SHA-256 in auth_sessions. | 20 | 3 / 34 | read |  |
| `tokens.py` | 66 | Single-use e-mail tokens for verifying or changing an address and resetting a password. | 3 | 0 / 34 | read |  |
| `write_limit.py` | 27 | One limit on everything a signed-in user changes, so that a broken or hostile script cannot fill the database. | 1 | 0 / 34 | read |  |

### `apps/api/thinktrace_api/content_import`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `__init__.py` | 15 | Import the content in `content/` into the database as a release (Step 3). | 5 | 6 / 36 | scanned |  |
| `audio_upload.py` | 74 | Copy the recorded MP3s listed in content/audio/manifest.json into private storage. | 1 | 1 / 6 | scanned |  |
| `budget.py` | 61 | The audio budget, for the admin page (docs/WEBSITE_BUILD_PLAN.md, section 8.2). | 1 | 1 / 7 | scanned |  |
| `loaders.py` | 672 | Read every content file into validated rows, ready to insert. | 3 | 3 / 36 | scanned |  |
| `schemas.py` | 345 | Pydantic models for every content file, using the field names already in the JSON. | 2 | 0 / 36 | scanned | TT-11 |
| `source.py` | 127 | Reading content files: path safety, JSON parsing, error collection and the content hash. | 3 | 0 / 36 | scanned |  |
| `writer.py` | 166 | Write a loaded content bundle to the database as a release, and activate releases. | 1 | 1 / 36 | scanned |  |

### `apps/api/thinktrace_api/dashboard`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `__init__.py` | 5 | What the learner's dashboard shows (docs/WEBSITE_BUILD_PLAN.md, section 8.1). | 1 | 0 / 34 | scanned |  |
| `queries.py` | 468 | Reads for the dashboard. | 1 | 0 / 34 | scanned |  |
| `recommendations.py` | 175 | What to practise next: fixed rules over what the learner has done, each with its reason. | 2 | 1 / 35 | scanned |  |

### `apps/api/thinktrace_api/feedback`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `__init__.py` | 26 | Feedback from fixed rules (docs/WEBSITE_BUILD_PLAN.md, Step 15). | 3 | 3 / 36 | scanned |  |
| `answer_rules.py` | 165 | Comparing the answer to a question or drill with its list of points. | 1 | 2 / 36 | read | TT-02 |
| `complexity.py` | 85 | Reading time and space costs out of words: "O(n log n)", "linear time", "constant space". | 1 | 2 / 36 | read |  |
| `evidence.py` | 102 | What the rules look at in a session, and the proof a finding must point at. | 3 | 2 / 36 | read |  |
| `growth.py` | 215 | How fast a cost formula grows: "n log n", "(m+n) log(m+n)", "n^2 k", "2^n". | 2 | 1 / 36 | scanned |  |
| `matching.py` | 310 | Finding an expected point in what a learner wrote or said, by comparing words. | 4 | 2 / 36 | read | TT-02 |
| `service.py` | 366 | Reading what the rules need from the database, and storing what they find. | 6 | 0 / 34 | scanned |  |
| `session_rules.py` | 448 | Rating a practice session on its problem's rubric. | 3 | 2 / 36 | read | TT-02 |
| `synonyms.py` | 116 | Words that count as the same when an answer is compared with an expected point. | 1 | 0 / 36 | scanned |  |

### `apps/api/thinktrace_api/jobs`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `__init__.py` | 7 | Background jobs: a Postgres table (`jobs`) and a worker that takes from it. | 0 | 1 / 1 | scanned | entry point or loaded by a tool |
| `handlers.py` | 41 | Every kind of job the worker can run. | 2 | 1 / 34 | scanned |  |
| `heartbeat.py` | 78 | Whether the worker runs. | 3 | 1 / 34 | scanned |  |
| `queue.py` | 83 | Adding jobs, and what a job handler is given and may raise. | 14 | 7 / 34 | read |  |
| `worker.py` | 184 | The worker: takes queued jobs one at a time and runs them. | 2 | 5 / 34 | read | TT-05 |

### `apps/api/thinktrace_api/migrations`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `env.py` | 61 | Alembic environment. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `versions/0001_baseline.py` | 918 | Baseline: every table in docs/WEBSITE_BUILD_PLAN.md, section 5. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `versions/0002_items_keyed_by_module.py` | 98 | Key content items by module; accept every transcript-check status. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `versions/0003_rate_limits.py` | 36 | Add rate_limits: fixed-window counters for sign-in, sign-up and password reset limits. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `versions/0004_onboarding.py` | 33 | Add user_settings.goal and user_settings.onboarded_at for the onboarding page (Step 7). | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `versions/0005_session_settings.py` | 34 | Add practice_sessions.settings: how the learner chose to practise (Step 9). | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `versions/0006_attempt_response.py` | 28 | Add attempts.response: what the learner did in a drill besides their words (Step 12). | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `versions/0007_recordings.py` | 34 | Recordings: the "processing" status and why a recording failed (Step 14). | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `versions/0008_feedback.py` | 43 | What rule-based feedback needs (Step 15). | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `versions/0009_audio_budget.py` | 28 | The audio budget read from the repository's files when content is imported (Step 18). | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `versions/0010_privacy.py` | 42 | Data export and how long recordings are kept (Step 21). | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `versions/0011_linked_list_checks.py` | 34 | Two more ways to check an answer, for problems about linked lists. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `versions/0012_email_change_and_worker_beats.py` | 54 | Changing the e-mail address, seeing whether the worker runs, and three missing indexes. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |

### `apps/api/thinktrace_api/models`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `__init__.py` | 74 | All database models. | 47 | 22 / 38 | scanned |  |
| `accounts.py` | 137 | Users and accounts (docs/WEBSITE_BUILD_PLAN.md, section 5.2). | 4 | 0 / 38 | scanned |  |
| `base.py` | 66 | Declarative base, shared column types and helpers for every model. | 7 | 0 / 38 | scanned |  |
| `content.py` | 282 | Content tables (docs/WEBSITE_BUILD_PLAN.md, section 5.1). | 2 | 0 / 38 | scanned |  |
| `learning.py` | 122 | Question and drill attempts, progress and activity (docs/WEBSITE_BUILD_PLAN.md, 5.4). | 1 | 0 / 38 | scanned |  |
| `ops.py` | 128 | Operations: jobs, clip reports, feature switches, audit log, rate limits and exports (section 5.5). | 1 | 0 / 38 | scanned |  |
| `practice.py` | 273 | Practice sessions, recordings, transcripts and feedback (docs/WEBSITE_BUILD_PLAN.md, 5.3). | 2 | 1 / 38 | scanned |  |

### `apps/api/thinktrace_api/privacy`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `__init__.py` | 2 | What learners can do with the data kept about them: take a copy, delete it, and say how long recordings are kept. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `deletion.py` | 42 | Deleting an account: nothing that belongs to the learner stays, in the database or in storage. | 1 | 0 / 34 | read |  |
| `export.py` | 322 | A copy of everything ThinkTrace keeps about a learner, made by a job when they ask for it. | 3 | 1 / 34 | read | TT-09 |
| `housekeeping.py` | 50 | Deleting what is past the time it is kept for. | 1 | 0 / 34 | read | TT-08 |

### `apps/api/thinktrace_api/recordings`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `__init__.py` | 41 | Learners' recordings: where their files are kept, and the limits on them. | 9 | 2 / 34 | scanned |  |
| `finalize.py` | 125 | The job that turns a recording's chunks into one playable file. | 1 | 0 / 34 | read | TT-09 |
| `media.py` | 101 | Checking and tidying recorded audio with ffprobe and ffmpeg. | 2 | 1 / 34 | read |  |
| `remove.py` | 29 | Deleting a recording: when its learner asks, or when it is older than they want to keep. | 2 | 0 / 34 | scanned |  |

### `apps/api/thinktrace_api/routers`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `__init__.py` | 1 | HTTP routers. | 1 | 1 / 34 | scanned |  |
| `account.py` | 275 | The signed-in user's own account: settings, onboarding, consents and deleting the account (section 6). | 1 | 0 / 34 | scanned |  |
| `admin.py` | 158 | Admin API: accounts (section 8.2). | 1 | 0 / 34 | scanned |  |
| `admin_content.py` | 677 | Admin API: content releases, the content in them, audio clips, reports about them and the audio budget (section 8.2). | 1 | 0 / 34 | read |  |
| `admin_site.py` | 639 | Admin API: the overview, practice statistics, disputes, jobs, switches and the audit log (section 8.2). | 1 | 0 / 34 | read |  |
| `attempts.py` | 398 | Attempts: one answer to one question (Step 11) or drill (Step 12), kept with the learner's own check of it. | 1 | 1 / 34 | read | TT-01 |
| `audio.py` | 145 | Audio clips: a short-lived link for each clip, given only to people allowed to play audio. | 1 | 0 / 34 | read |  |
| `auth.py` | 396 | Sign-up, sign-in, sign-out, e-mail verification and password reset (section 6, Auth). | 3 | 0 / 34 | read | TT-06, TT-08, TT-24 |
| `catalog.py` | 467 | Catalog: modules, their items, and full-text search across items (section 6). | 4 | 0 / 34 | scanned |  |
| `common.py` | 37 | Parameters and response parts shared by the content routers. | 16 | 0 / 34 | scanned | TT-01 |
| `dashboard.py` | 343 | The learner's dashboard (docs/WEBSITE_BUILD_PLAN.md, section 8.1): one route for each panel. | 1 | 1 / 34 | scanned |  |
| `drills.py` | 181 | Drills: the exercises, gym, interruptions, pressure, debugging, code review, consistency and solution studio modules (Step 12). | 1 | 1 / 34 | scanned |  |
| `health.py` | 83 | GET /health: is the API up, which version, and which public switches are on. | 1 | 0 / 34 | scanned |  |
| `learn.py` | 519 | Lessons (course chapters, AlgoHear lessons and interviews) and replay demos. | 1 | 0 / 34 | scanned |  |
| `privacy.py` | 257 | The signed-in user's data and sign-ins: a copy of everything kept about them, where they are signed in, and signing out of those places. | 1 | 0 / 34 | scanned |  |
| `problems.py` | 374 | Coding problems: the catalog, one problem's brief, its rubric, and the judge bundle. | 1 | 0 / 34 | scanned |  |
| `profile.py` | 142 | Changing the name and the e-mail address of an account. | 1 | 0 / 34 | read |  |
| `questions.py` | 151 | Questions: the knowledge, resume, behavioural and system design modules (Step 11). | 2 | 1 / 34 | scanned |  |
| `recordings.py` | 406 | Recordings of the learner's voice (docs/WEBSITE_BUILD_PLAN.md, section 6). | 2 | 0 / 34 | read | TT-09 |
| `review.py` | 223 | Feedback on a finished session (docs/WEBSITE_BUILD_PLAN.md, section 6): asking for it, reading it, and disputing a finding. | 1 | 0 / 34 | scanned |  |
| `sessions.py` | 457 | Practice sessions (docs/WEBSITE_BUILD_PLAN.md, section 6): create, list, read, record events, finish and delete. | 1 | 0 / 34 | read | TT-04 |
| `simulator.py` | 118 | The interview simulator: what the browser needs to run one interview. | 1 | 0 / 34 | scanned |  |
| `transcripts.py` | 156 | Text made from a learner's recordings (docs/WEBSITE_BUILD_PLAN.md, Step 19, decision D4). | 1 | 0 / 34 | scanned |  |

### `apps/api/thinktrace_api/sessions`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `__init__.py` | 0 | Package marker or setup | 5 | 0 / 34 | scanned |  |
| `contracts.py` | 90 | Checks session events against packages/contracts/session-events.schema.json. | 1 | 1 / 35 | scanned |  |
| `events.py` | 314 | Storing a batch of practice session events (docs/WEBSITE_BUILD_PLAN.md, 5.3). | 2 | 1 / 35 | read | TT-01, TT-04 |
| `lifecycle.py` | 239 | A practice session from setup to finish (docs/WEBSITE_BUILD_PLAN.md, 5.3). | 5 | 0 / 34 | read |  |

### `apps/api/thinktrace_api/simulator`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `__init__.py` | 1 | The interview simulator: the interviewer's rules, and what an interview needs to run. | 3 | 0 / 34 | scanned |  |
| `engine.py` | 129 | What the interviewer says next: the simulator's rules as a pure state machine. | 1 | 1 / 35 | read |  |
| `script.py` | 145 | What one interview needs from its content release: the rules, the problem's follow-ups, the words of every line the interviewer can say, and the key idea the last hint sh | 4 | 0 / 34 | read |  |

### `apps/api/thinktrace_api/speech`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `__init__.py` | 5 | Turning learners' own recordings into text (docs/WEBSITE_BUILD_PLAN.md, Step 19). | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `engine.py` | 138 | The speech model: faster-whisper on the CPU. | 5 | 2 / 34 | read |  |
| `service.py` | 305 | Transcripts: asking for one, the job that makes it, and the learner's corrections. | 4 | 0 / 34 | scanned |  |
| `signals.py` | 53 | What the interviewer in a mock interview may react to in the learner's words (Step 13's policy): naming an algorithm without a reason, an unexpected cost, and saying sorr | 1 | 1 / 34 | scanned |  |

### `apps/api/thinktrace_api/storage`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `__init__.py` | 40 | File storage for audio and learner recordings. | 13 | 8 / 34 | scanned |  |
| `base.py` | 62 | The storage interface every backend implements. | 4 | 0 / 34 | scanned |  |
| `local.py` | 98 | Storage in a local folder, for development and tests. | 1 | 1 / 34 | read |  |
| `s3.py` | 126 | Storage in an S3-compatible bucket (AWS S3, Cloudflare R2, Backblaze B2, Tigris, ...). | 1 | 0 / 34 | read |  |

### `apps/web`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `eslint.config.js` | 44 | Package marker or setup | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `playwright.config.ts` | 48 | Browser tests (e2e/). | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `playwright.rehearsal.config.ts` | 25 | Journeys through the built site, behind https, with the API and the files at other addresses: what visitors get, and what the development server cannot show. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `scripts/gen-contracts.ts` | 24 | Writes src/lib/contracts/sessionEvents.ts from packages/contracts/session-events.schema.json, the schema the API checks every session event against. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `vite-plugins/chunkBudget.ts` | 42 | Warns when a built chunk grows past its budget. | 1 | 0 / 0 | scanned |  |
| `vite-plugins/pyodide.ts` | 76 | Serves the pinned Pyodide package under /pyodide/ in development and copies it into the build, so Python loads from this site and not from a CDN (src/lib/runner/worker.ts | 1 | 0 / 0 | scanned |  |
| `vite-plugins/securityHeaders.ts` | 170 | The site's security headers, in one place: the development and preview servers send them, and the build writes them to dist/_headers for a static host (Cloudflare Pages r | 1 | 1 / 1 | read |  |
| `vite.config.ts` | 34 | Package marker or setup | 0 | 0 / 0 | scanned | entry point or loaded by a tool |

### `apps/web/src`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `main.tsx` | 23 | Package marker or setup | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `vite-env.d.ts` | 10 | Base URL of the local API. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |

### `apps/web/src/app`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `App.tsx` | 17 | Defines `App` | 1 | 0 / 0 | scanned |  |
| `AppLoading.tsx` | 11 | Shown while the first page's code loads, before the layout can draw. | 1 | 0 / 11 | scanned |  |
| `Footer.tsx` | 38 | Defines `Footer` | 1 | 0 / 11 | scanned |  |
| `Header.tsx` | 260 | The address the menu goes by. | 1 | 1 / 11 | scanned |  |
| `Layout.tsx` | 47 | Defines `Layout` | 1 | 0 / 11 | scanned |  |
| `Logo.tsx` | 15 | The mark: a pen trace that loops once (a thought) and runs on (the explanation). | 1 | 0 / 11 | scanned |  |
| `MaintenanceNotice.tsx` | 19 | Says on every page that the site is closed for maintenance, when it is. | 1 | 0 / 11 | scanned |  |
| `PenUnderline.tsx` | 24 | The hand-drawn underline under the current page's nav link. | 1 | 0 / 11 | scanned |  |
| `RouteError.tsx` | 65 | What shows when a page fails to load or throws. | 1 | 0 / 11 | scanned |  |
| `ShortcutsHelp.tsx` | 109 | The list of keyboard shortcuts, opened from the bottom of every page. | 1 | 0 / 11 | scanned |  |
| `handle.ts` | 20 | What each route tells the layout: the page's title and width. | 2 | 0 / 11 | scanned |  |
| `queryClient.ts` | 26 | Retry only what might work a second time: network trouble, 5xx and rate limits. | 1 | 1 / 1 | scanned |  |
| `routes.ts` | 223 | Every page in docs/WEBSITE_BUILD_PLAN.md section 7. | 1 | 11 / 11 | scanned |  |
| `useRouteChrome.ts` | 47 | After each page change: set the document title (the page's own, or the route's), and move keyboard focus to the new page's heading so screen-reader users hear where they  | 2 | 0 / 11 | scanned |  |

### `apps/web/src/components/ui`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `AudioPlayer.tsx` | 291 | An audio player with captions. | 0 | 1 / 1 | scanned | TT-11, dead code |
| `Badge.tsx` | 33 | A short status word ("Solved", "Easy"). | 30 | 1 / 32 | scanned |  |
| `Button.tsx` | 34 | Shows a spinner, blocks clicks and tells screen readers the action is under way. | 55 | 2 / 34 | scanned |  |
| `Card.tsx` | 41 | Heading level for the title, to fit the page outline. | 16 | 1 / 19 | scanned |  |
| `Checkbox.tsx` | 47 | Extra detail under the label; may hold links (e.g. | 10 | 1 / 21 | scanned |  |
| `CodeEditor.tsx` | 258 | The code editor. | 3 | 1 / 16 | scanned |  |
| `Dialog.tsx` | 73 | A modal dialog on the native <dialog> element: the browser traps focus, makes the page behind it inert and closes it on Escape. | 14 | 1 / 21 | scanned |  |
| `EmptyState.tsx` | 38 | What to do next, in a sentence. | 16 | 1 / 22 | scanned |  |
| `ErrorState.tsx` | 40 | The error to explain; ApiError messages come from the API in plain language. | 26 | 1 / 28 | scanned |  |
| `ErrorSummary.tsx` | 66 | The list of problems at the top of a form. | 7 | 1 / 14 | scanned |  |
| `FormField.tsx` | 224 | Labelled form controls. | 35 | 1 / 27 | scanned |  |
| `Icon.tsx` | 102 | Small line icons drawn with the same pen stroke as the logo. | 42 | 1 / 44 | scanned |  |
| `Link.tsx` | 68 | A link inside the app (client-side navigation). | 46 | 1 / 28 | scanned |  |
| `PageHeader.tsx` | 32 | The top of a page: where it sits, its title, what it is for, and the main thing to do. | 8 | 0 / 18 | scanned |  |
| `Pagination.tsx` | 88 | Page links for long lists (the API pages at most 50 items). | 11 | 1 / 19 | scanned |  |
| `ProgressBar.tsx` | 28 | How much of something is done, as a thin bar. | 1 | 0 / 12 | scanned |  |
| `ProgressRing.tsx` | 66 | Progress drawn as the pen trace closing a circle, e.g. | 1 | 1 / 13 | scanned |  |
| `RadioGroup.tsx` | 88 | Native radio buttons in a fieldset: arrow keys move between options, as browsers do natively. | 9 | 1 / 26 | scanned |  |
| `Recorder.tsx` | 157 | The recording controls. | 1 | 1 / 16 | scanned |  |
| `SearchBox.tsx` | 94 | A search form (role "search"). | 7 | 1 / 16 | scanned |  |
| `Skeleton.tsx` | 31 | Placeholder lines while something loads. | 26 | 1 / 28 | scanned |  |
| `Tabs.tsx` | 100 | Tabs (WAI-ARIA tabs pattern, automatic activation): Tab moves into the tab list and out to the panel; Left/Right arrows move between tabs and wrap; Home and End jump to t | 2 | 1 / 13 | scanned |  |
| `TestResults.tsx` | 128 | The results of running a solution against test cases. | 4 | 1 / 16 | scanned |  |
| `Timeline.tsx` | 146 | Events along a session: speech, code edits, test runs, interviewer prompts and markers. | 4 | 1 / 16 | scanned |  |
| `Toast.tsx` | 108 | The toast region, rendered once in the layout. | 1 | 2 / 13 | scanned |  |
| `Tooltip.tsx` | 71 | A short description shown on hover and keyboard focus (WAI-ARIA tooltip). | 0 | 1 / 1 | scanned | TT-11, dead code |
| `pageWindow.ts` | 16 | Pages to show: the first, the last, and two either side of the current one. | 1 | 1 / 19 | scanned |  |
| `styles.ts` | 52 | Class recipes shared by components (kept apart so component files export components only). | 24 | 0 / 40 | scanned |  |

### `apps/web/src/features/account`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `AccountCard.tsx` | 51 | Defines `AccountCard` | 1 | 0 / 12 | scanned |  |
| `ChangeEmailButton.tsx` | 116 | Asks for the new address and the password. | 1 | 0 / 12 | scanned |  |
| `ChangeNameButton.tsx` | 80 | Defines `ChangeNameButton` | 1 | 0 / 12 | scanned |  |
| `DataExportCard.tsx` | 87 | Defines `DataExportCard` | 1 | 0 / 12 | scanned |  |
| `DeleteAccountCard.tsx` | 97 | Defines `DeleteAccountCard` | 1 | 0 / 12 | scanned |  |
| `RetentionChoice.tsx` | 69 | How long recordings are kept. | 1 | 0 / 12 | scanned |  |
| `SignInsCard.tsx` | 101 | Defines `SignInsCard` | 1 | 0 / 12 | scanned |  |
| `api.ts` | 93 | The signed-in learner's data and sign-ins: /me/export(s), /me/sessions and DELETE /me. | 5 | 0 / 12 | scanned |  |
| `describeBrowser.ts` | 27 | "Firefox on Windows", from what a browser says it is. | 1 | 1 / 12 | scanned |  |
| `deviceData.ts` | 73 | What an account leaves in this browser, and clearing it. | 3 | 1 / 12 | scanned |  |
| `onlyHere.ts` | 23 | "2 answers you have not saved", ... | 1 | 1 / 12 | scanned |  |
| `useLeave.tsx` | 104 | Signing out without leaving work behind for the next person, and without losing any. | 2 | 0 / 12 | scanned |  |

### `apps/web/src/features/admin`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `AdminLayout.tsx` | 47 | The frame around every admin page: links to the others beside or above the page itself. | 1 | 0 / 11 | scanned |  |
| `DayTable.tsx` | 47 | Sessions and answers for each day. | 2 | 0 / 11 | scanned |  |
| `Loaded.tsx` | 28 | What a page shows while something loads, when that fails, and once it is there. | 11 | 0 / 11 | scanned |  |
| `PageHeading.tsx` | 16 | Defines `PageHeading` | 11 | 0 / 11 | scanned |  |
| `Table.tsx` | 68 | A table of facts. | 5 | 0 / 11 | scanned |  |
| `api.ts` | 356 | Everything the admin pages read and change. | 13 | 1 / 11 | scanned |  |
| `labels.ts` | 86 | Plain words for what the admin API sends as codes. | 11 | 0 / 11 | scanned |  |
| `useFilters.ts` | 32 | Filters and the page number kept in the address, so a list can be reloaded or shared. | 8 | 0 / 11 | scanned |  |

### `apps/web/src/features/auth`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `AuthFrame.tsx` | 25 | The narrow single-column page that every account form (sign up, sign in, reset) sits in. | 6 | 0 / 11 | scanned |  |
| `ResendVerification.tsx` | 37 | "Send a new link" for a signed-in learner whose address is not confirmed yet. | 3 | 0 / 12 | scanned |  |
| `VerifyEmailBanner.tsx` | 31 | A reminder at the top of every page while a signed-in learner's address is unconfirmed. | 1 | 0 / 11 | scanned |  |
| `guards.tsx` | 51 | Route wrappers. | 1 | 1 / 12 | scanned |  |
| `paths.ts` | 12 | "/login?next=/practice" — only same-site paths are kept, so the link cannot send people elsewhere. | 4 | 1 / 16 | scanned |  |
| `session.ts` | 159 | Who is signed in, and the actions that change it. | 32 | 1 / 31 | scanned |  |
| `siteFlags.ts` | 11 | The public switches from /health: who may sign up, and whether audio is public. | 7 | 0 / 19 | scanned |  |
| `useMayPlayAudio.ts` | 11 | Whether this learner may hear audio: yes, no, or not known yet. | 5 | 0 / 19 | scanned |  |

### `apps/web/src/features/dashboard`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `ActivityCalendar.tsx` | 101 | Twelve weeks of practice, a square for each day: darker for more minutes. | 1 | 0 / 12 | scanned |  |
| `ProblemTotals.tsx` | 72 | Problems solved, tried and not tried, by difficulty, and by topic in a list that opens. | 1 | 0 / 12 | scanned |  |
| `SkillTrend.tsx` | 48 | One part of explaining, over the last sessions with feedback: a step for each session, higher for a clearer one. | 1 | 0 / 12 | scanned |  |
| `api.ts` | 61 | The dashboard's panels. | 6 | 0 / 15 | scanned |  |
| `calendar.ts` | 61 | The days of the activity calendar, in weeks. | 1 | 1 / 13 | scanned |  |
| `key.ts` | 2 | The first part of every dashboard query's key. | 3 | 0 / 18 | scanned |  |
| `labels.ts` | 136 | Words, addresses and groupings for the dashboard. | 3 | 1 / 15 | scanned |  |

### `apps/web/src/features/drills`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `DebugWork.tsx` | 128 | The learner's copy of the buggy code, and the challenge's cases to run it against. | 1 | 0 / 12 | scanned |  |
| `DrillReveal.tsx` | 244 | What a drill shows once the learner has answered: how to check it, and a good way to do it. | 1 | 0 / 12 | scanned |  |
| `DrillWork.tsx` | 126 | What a drill shows and asks for before the learner checks their answer. | 1 | 0 / 12 | scanned |  |
| `FindingsEditor.tsx` | 117 | The learner's list of findings in a code review, with a small form to add to it. | 1 | 0 / 12 | scanned |  |
| `api.ts` | 55 | One drill, and short sets of them. | 9 | 1 / 18 | scanned |  |
| `area.ts` | 43 | The drills as an area of the site: their sections, descriptions and addresses. | 3 | 0 / 16 | scanned |  |
| `content.ts` | 280 | Reads a drill's content into a shape for its kind. | 5 | 1 / 13 | scanned |  |
| `draft.ts` | 60 | What a learner has written and chosen in a drill so far. | 1 | 1 / 13 | scanned |  |
| `drillPath.ts` | 15 | Addresses of drills. | 3 | 1 / 18 | scanned |  |
| `findings.ts` | 37 | A code review finding as the learner fills it in, before it is added to their list. | 2 | 1 / 13 | scanned |  |
| `python.ts` | 70 | Python for the drills: writing values and calls as Python does, and running a challenge. | 2 | 1 / 13 | scanned |  |

### `apps/web/src/features/home`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `ReplayDemo.tsx` | 207 | The front page's example replay: the same idea as the review page, in miniature. | 1 | 1 / 12 | scanned |  |
| `exampleSession.ts` | 122 | A short made-up practice session for the front page: what was said, the code at each edit, and the test runs. | 1 | 1 / 12 | scanned |  |

### `apps/web/src/features/learn`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `LessonCode.tsx` | 64 | The code in an interview: what is on screen at the current turn, and the recorded test run. | 1 | 0 / 12 | scanned |  |
| `LessonExercise.tsx` | 48 | The exercise at the end of a course chapter, with a place to write an answer. | 1 | 0 / 12 | scanned |  |
| `PlayerControls.tsx` | 133 | The lesson player's bar: previous, play or pause, next, repeat, speed, sound and captions. | 1 | 0 / 12 | scanned |  |
| `ReportClip.tsx` | 121 | "Report a problem with this audio": what is wrong with a clip, in one short form. | 2 | 1 / 16 | scanned |  |
| `Transcript.tsx` | 71 | Every turn of a lesson, in order, with the current one marked. | 1 | 0 / 12 | scanned |  |
| `api.ts` | 62 | Lessons: the list, one lesson, and saving the learner's place in it. | 7 | 1 / 20 | scanned |  |
| `chapterDrills.ts` | 50 | The drill that practises the same thing as a course chapter's exercise. | 1 | 0 / 12 | scanned |  |
| `exerciseNotes.ts` | 56 | What a learner writes for a chapter's exercise. | 4 | 1 / 17 | scanned |  |
| `labels.ts` | 92 | Words and links for lessons: speakers, titles, the kinds of interview and their addresses. | 3 | 0 / 13 | scanned |  |
| `listening.ts` | 21 | How the learner listens, kept while they move from lesson to lesson. | 2 | 1 / 14 | scanned |  |
| `useLessonPlayer.ts` | 194 | Plays a lesson one turn at a time. | 5 | 0 / 19 | scanned |  |
| `useSavedPlace.ts` | 64 | Saves the turn a signed-in learner is on: shortly after it changes, and at once when they leave the page. | 1 | 0 / 12 | scanned |  |

### `apps/web/src/features/onboarding`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `MicCheck.tsx` | 154 | "Check my microphone": asks for the microphone only when clicked, shows a level meter while the learner speaks, and says in words when it hears them. | 1 | 1 / 12 | scanned |  |

### `apps/web/src/features/practice`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `api.ts` | 188 | Problems and practice sessions: queries and changes for the practice pages. | 11 | 6 / 22 | scanned |  |
| `labels.ts` | 61 | Words for practice modes, difficulty and progress, used across the practice pages. | 9 | 0 / 20 | scanned |  |
| `problem.ts` | 52 | The loosely typed parts of a problem (content JSON), read safely for display. | 3 | 0 / 14 | scanned |  |
| `recorder/clock.ts` | 29 | Session time: milliseconds from the start of a session, on the page's monotonic clock (performance.now), so changing the computer's clock does not move it. | 1 | 1 / 15 | scanned |  |
| `recorder/drafts.ts` | 134 | The last edits not saved yet, copied synchronously when the page is hidden or closed. | 3 | 4 / 17 | scanned |  |
| `recorder/fitRun.ts` | 71 | A run result as a `run.completed` payload, made small enough for the contract's 256 KiB event limit. | 1 | 1 / 15 | read |  |
| `recorder/outbox.ts` | 211 | Events waiting to reach the server, kept on this device (IndexedDB, through Dexie) so that a reload, a crash or a lost connection does not lose work. | 5 | 5 / 23 | scanned |  |
| `recorder/recorder.ts` | 592 | Records a practice session as events (packages/contracts/session-events.schema.json). | 5 | 2 / 15 | read |  |
| `recorder/tabLock.ts` | 47 | One tab records a session at a time. | 1 | 0 / 14 | scanned |  |
| `recorder/uploader.ts` | 238 | Sends a session's waiting events to the server, oldest first, in batches the server accepts (at most 200 events and well under its 1 MiB request limit). | 5 | 1 / 23 | scanned | TT-01 |
| `results.ts` | 44 | Runner results as rows for the TestResults list. | 4 | 0 / 15 | scanned |  |
| `room/EndSessionDialog.tsx` | 67 | Asks before ending a session. | 1 | 0 / 13 | scanned |  |
| `room/ProblemPane.tsx` | 212 | The problem in the practice room: statement, function, inputs and output, examples, constraints and the hints. | 1 | 0 / 13 | scanned |  |
| `room/ResultsPane.tsx` | 79 | The tests pane: what the last run or submission found, or how to get started. | 1 | 0 / 13 | scanned |  |
| `room/RoomPanes.tsx` | 275 | How the practice room's panes are laid out. | 1 | 0 / 13 | scanned |  |
| `room/SaveStatus.tsx` | 60 | Whether the session's work has reached the server. | 1 | 0 / 13 | scanned |  |
| `room/SessionTimer.tsx` | 78 | The session clock: time left when the learner set a timer, otherwise time so far. | 2 | 0 / 13 | scanned |  |
| `useSessionRecorder.ts` | 218 | The practice room's recorder. | 2 | 2 / 14 | scanned |  |

### `apps/web/src/features/questions`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `AnswerCheck.tsx` | 72 | What the rules found when they compared a saved answer with its points. | 2 | 1 / 15 | scanned |  |
| `AnswerParts.tsx` | 157 | The parts of an answer page that questions and drills share. | 3 | 0 / 14 | scanned |  |
| `AnswerTimer.tsx` | 78 | An optional countdown for one answer. | 2 | 0 / 14 | scanned |  |
| `BookmarkButton.tsx` | 47 | In a list, say which question this is for. | 3 | 0 / 16 | scanned |  |
| `CodeBlock.tsx` | 37 | Code to read, not edit. | 7 | 0 / 14 | scanned |  |
| `EarlierAnswers.tsx` | 152 | The learner's earlier answers to a question or drill, closed until they ask for them. | 2 | 1 / 14 | scanned |  |
| `HearClip.tsx` | 99 | A button that reads one clip out. | 6 | 0 / 14 | scanned |  |
| `ModuleHub.tsx` | 86 | Every module in an area, in sections, with the learner's progress in each. | 2 | 0 / 13 | scanned |  |
| `ModuleItems.tsx` | 286 | One module's questions or drills: search and filter them, see where you are with each, and start a short set. | 2 | 0 / 13 | scanned |  |
| `PythonExample.tsx` | 84 | A question's Python example, which runs in this browser. | 1 | 0 / 13 | scanned |  |
| `SqlExample.tsx` | 51 | A question's SQL example: the statements and what they give. | 1 | 0 / 13 | scanned |  |
| `StartSet.tsx` | 79 | Buttons that start a short set of questions or drills, then open its first one. | 2 | 0 / 13 | scanned |  |
| `api.ts` | 226 | Questions and drills: the modules, their lists, bookmarks, sets and saved attempts, and one question. | 14 | 3 / 23 | scanned |  |
| `area.ts` | 49 | The questions and the drills work the same way: a hub, a list for each module, and short sets. | 7 | 0 / 17 | scanned |  |
| `check.ts` | 10 | What the rules made of a saved answer. | 2 | 1 / 15 | scanned |  |
| `content.ts` | 116 | Reads a question's content. | 9 | 1 / 17 | scanned |  |
| `example.ts` | 47 | Turns a question's example into something the Python runner can run. | 1 | 1 / 14 | scanned |  |
| `labels.ts` | 109 | Words for question modules, and for levels, progress and ratings everywhere. | 9 | 1 / 21 | scanned |  |
| `questionSet.ts` | 27 | A short set of questions to work through, kept in the address (?set=id,id,id), so it survives a reload and the Back button. | 5 | 1 / 21 | scanned |  |
| `timerChoice.ts` | 4 | The last timer length chosen, kept from question to question until the page is reloaded. | 1 | 0 / 14 | scanned |  |
| `useTimeOnPage.ts` | 28 | Counts the time a page has been in view, leaving out time in another tab. | 2 | 0 / 14 | scanned |  |

### `apps/web/src/features/recordings`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `AnswerModeChoice.tsx` | 47 | Typing only, or also talking with the microphone: chosen when a session is set up. | 2 | 0 / 13 | scanned |  |
| `PendingNotice.tsx` | 82 | Says when recordings are still on this device: the connection is down, or the server refused one (no space left, for example). | 4 | 1 / 18 | scanned |  |
| `Playback.tsx` | 75 | Plays a recording: one the server has, or one that is still only on this device. | 2 | 0 / 15 | scanned |  |
| `RecorderPanel.tsx` | 101 | The recording controls with everything behind them: asking for the learner's consent the first time, opening the microphone, and showing how loud and how long it is while | 2 | 0 / 15 | scanned |  |
| `SavedRecording.tsx` | 111 | One recording the server has: play it, or delete it. | 2 | 0 / 15 | scanned |  |
| `SessionMicBar.tsx` | 55 | The microphone in the practice room. | 1 | 0 / 13 | scanned |  |
| `SessionRecordings.tsx` | 58 | A finished session's recordings, closed until the learner asks for them. | 1 | 1 / 13 | scanned |  |
| `SpokenAnswer.tsx` | 59 | Recording an answer to a question or drill: record, listen to it, record it again, or throw it away. | 2 | 0 / 14 | scanned |  |
| `api.ts` | 110 | The learner's recordings: sending them, listing a session's, and deleting one. | 9 | 1 / 18 | scanned |  |
| `recorderControl.ts` | 124 | Starts and stops one recording at a time for a page. | 4 | 0 / 15 | scanned |  |
| `uploads.ts` | 14 | The page's one uploader of recordings, and what it is doing. | 7 | 1 / 18 | scanned |  |
| `useRecorderPhase.ts` | 6 | Defines `useRecorderPhase` | 3 | 0 / 15 | scanned |  |
| `useSendRecordings.ts` | 38 | Sends the signed-in learner's recordings from any page (used once, by the layout). | 1 | 0 / 11 | scanned |  |
| `useSessionMic.ts` | 64 | The practice room's microphone: one recording per press of Start, noted on the timeline. | 2 | 0 / 13 | scanned |  |
| `useSpokenAnswer.ts` | 96 | The state behind recording an answer: the recording in progress, or the one kept so far. | 3 | 0 / 14 | scanned |  |

### `apps/web/src/features/replay`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `ReplayCode.tsx` | 39 | The code at one moment, with the lines that changed since the version before it. | 1 | 0 / 13 | scanned |  |
| `ReplayTimeline.tsx` | 126 | The session from left to right, one lane for each kind of event, with the slider lying over the lanes: the same control for a mouse, a finger and the keyboard. | 1 | 0 / 13 | scanned |  |
| `ReplayView.tsx` | 305 | A replay on the page: the timeline and its buttons, and the words, the code, the tests and the notes as they were at the chosen moment. | 2 | 0 / 13 | scanned |  |
| `replay.ts` | 252 | Replays a session: what was said, the code and the last test run at any moment. | 8 | 1 / 14 | read |  |
| `sessionReplay.ts` | 216 | A learner's own session, from its stored events, as a `Replay`. | 1 | 1 / 14 | read |  |
| `useReplay.ts` | 47 | A replay with its clock, the learner's choices about sound, and a way to jump to a moment. | 2 | 0 / 13 | scanned |  |
| `useReplayClock.ts` | 165 | The clock of a replay. | 2 | 0 / 13 | scanned |  |

### `apps/web/src/features/review`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `FindingsPanel.tsx` | 267 | Feedback on a session: one finding for each part of explaining a solution, with the words, code or test run it rests on. | 1 | 0 / 13 | scanned |  |
| `api.ts` | 131 | A finished session's feedback and events, and the example sessions to compare it with. | 5 | 1 / 13 | scanned |  |
| `demoLabels.ts` | 48 | Words for the example sessions. | 2 | 1 / 13 | scanned |  |

### `apps/web/src/features/settings`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `ThemeSelect.tsx` | 60 | Light, dark or follow the system. | 1 | 0 / 11 | scanned |  |
| `choices.ts` | 51 | The choices offered for each setting, in the words learners see. | 4 | 0 / 14 | scanned |  |
| `consents.ts` | 26 | The consents in force for the signed-in learner (/me/consents), and giving or withdrawing one. | 3 | 0 / 17 | scanned |  |
| `settings.ts` | 99 | The signed-in learner's saved settings (/me/settings). | 17 | 1 / 21 | scanned |  |
| `usePreferenceSync.ts` | 24 | Keeps the page's theme and motion in step with the learner's choices: the local copy first (so a reload does not flash), then the saved account settings once signed in. | 1 | 0 / 11 | scanned |  |

### `apps/web/src/features/simulator`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `InterviewTimer.tsx` | 24 | The interview's clock. | 1 | 0 / 13 | scanned |  |
| `InterviewerPane.tsx` | 305 | The interviewer in the practice room: which stage the interview is in, what has been said, and the buttons the learner uses to say what they did. | 1 | 0 / 13 | scanned |  |
| `api.ts` | 22 | The interviewer's rules and lines for one simulator session. | 4 | 0 / 14 | scanned |  |
| `engine.ts` | 129 | What the interviewer says next: the simulator's rules as a pure state machine. | 3 | 2 / 20 | scanned | TT-03 |
| `interview.ts` | 407 | One mock interview: it takes what the learner does, runs it through the rules (engine.ts), says the interviewer's lines and records it all in the session. | 5 | 1 / 14 | read |  |
| `labels.ts` | 76 | Words for the interview's stages, and for the things a learner can tell the interviewer. | 4 | 0 / 18 | read | TT-03 |
| `speaker.ts` | 44 | Plays the interviewer's clips, one at a time, through a single audio element. | 2 | 1 / 14 | scanned |  |
| `useHeardWords.ts` | 22 | Lets the interviewer react to what the learner said, when there is text of it. | 1 | 0 / 13 | scanned |  |
| `useInterview.ts` | 45 | Hooks for an interview while the practice room is open: its clock, its view, and silence when the room closes. | 3 | 0 / 13 | scanned |  |

### `apps/web/src/features/transcripts`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `TranscriptPanel.tsx` | 290 | What the learner said, as text, on the review page. | 1 | 0 / 13 | scanned |  |
| `api.ts` | 88 | The text made from a learner's recordings: reading it, asking for it, and correcting it. | 4 | 1 / 15 | scanned |  |

### `apps/web/src/lib`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `apiAddress.ts` | 2 | Where `pnpm dev` runs the API. | 2 | 0 / 37 | scanned |  |
| `config.ts` | 4 | Where the API runs. | 5 | 0 / 36 | scanned |  |
| `cx.ts` | 4 | Join class names, skipping false, null and undefined. | 38 | 0 / 47 | scanned |  |
| `format.ts` | 64 | 65_000 ms -> "1:05"; 3_725_000 ms -> "1:02:05". | 35 | 2 / 32 | scanned |  |
| `forms.ts` | 108 | Form validation that works the same on every page: - a field's error shows once the person has left the field, or after they press submit; - a submit with problems lists  | 6 | 1 / 15 | scanned |  |
| `health.ts` | 27 | Ask the local API whether it is up. | 1 | 0 / 12 | scanned |  |
| `legal.ts` | 19 | Versions of the texts people agree to. | 5 | 0 / 17 | scanned |  |
| `siteFacts.ts` | 46 | Facts about the running site that the legal pages name. | 4 | 2 / 12 | scanned | TT-21 |
| `theme.ts` | 25 | The theme in effect right now ("system" resolved against the operating system). | 1 | 0 / 16 | scanned |  |
| `useMediaQuery.ts` | 21 | Whether a CSS media query matches now, kept up to date. | 2 | 1 / 14 | scanned |  |

### `apps/web/src/lib/api`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `client.ts` | 148 | The typed API client. | 19 | 1 / 35 | scanned |  |
| `errors.ts` | 165 | Every API error has the shape {"error": {code, message, retryable, request_id, fields?}} (docs/WEBSITE_BUILD_PLAN.md, section 6). | 44 | 7 / 42 | scanned |  |
| `schema.ts` | 8572 | This file was auto-generated by openapi-typescript. | 17 | 1 / 37 | scanned | generated |

### `apps/web/src/lib/contracts`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `sessionEvents.ts` | 340 | Generated from packages/contracts/session-events.schema.json by `pnpm gen:contracts`. | 10 | 2 / 24 | scanned | generated |

### `apps/web/src/lib/monaco`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `features.ts` | 33 | Package marker or setup | 1 | 0 / 16 | scanned |  |
| `load.ts` | 25 | Loads the code editor on demand (it is large, so only pages that edit code pay for it). | 2 | 1 / 16 | scanned |  |

### `apps/web/src/lib/recorder`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `capture.ts` | 182 | One recording, from pressing Start to the last part being on this device. | 2 | 1 / 16 | scanned |  |
| `formats.ts` | 26 | Which kind of audio file this browser can record: WebM with Opus, or MP4 with AAC (Safari). | 7 | 1 / 22 | scanned |  |
| `limits.ts` | 6 | The same limits as the API (apps/api/thinktrace_api/recordings). | 3 | 1 / 20 | scanned |  |
| `locks.ts` | 53 | Which recordings are being made right now. | 3 | 2 / 20 | scanned |  |
| `microphone.ts` | 84 | The microphone: its sound, and how loud it is now. | 4 | 2 / 17 | scanned |  |
| `store.ts` | 200 | Recordings on this device (IndexedDB, through Dexie). | 8 | 4 / 20 | scanned |  |
| `upload.ts` | 271 | Sends the recordings kept on this device to the server, in the background and on any page: start the recording there, send its parts in order, then say how many there are | 2 | 1 / 19 | read |  |

### `apps/web/src/lib/runner`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `harness.py` | 508 | The judge that runs inside the browser's Python worker (Pyodide). | 1 | 0 / 23 | read | TT-07 |
| `index.ts` | 11 | Package marker or setup | 2 | 1 / 22 | read |  |
| `protocol.ts` | 40 | Messages between the runner (main thread) and the Python worker. | 2 | 2 / 23 | read |  |
| `runner.ts` | 301 | Runs learner Python in the browser, never on the server (ADR-007). | 6 | 1 / 23 | read |  |
| `types.ts` | 93 | What the Python runner takes and gives back. | 11 | 3 / 26 | read |  |
| `useRunner.ts` | 33 | A runner for one page: created on first use (Python loads only when needed), stopped when the page goes away. | 3 | 0 / 22 | read |  |
| `worker.ts` | 119 | The Python worker: loads Pyodide from this site (/pyodide/, see vite-plugins/pyodide.ts), then runs one solution through the judge (harness.py) and reports as it goes. | 1 | 0 / 23 | read |  |

### `apps/web/src/routes`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `DashboardPage.tsx` | 407 | Dashboard (/dashboard): today's goal, what to do next and why, and how practice is going. | 1 | 1 / 12 | scanned |  |
| `HistoryPage.tsx` | 321 | History (/history): the learner's practice sessions, newest first. | 1 | 1 / 12 | scanned |  |
| `HomePage.tsx` | 127 | The front page: what ThinkTrace is, an example replay (the idea the product is built on), what is inside, and sign-up. | 1 | 0 / 11 | scanned |  |
| `NotFoundPage.tsx` | 20 | Defines `NotFoundPage` | 1 | 0 / 11 | scanned |  |
| `OnboardingPage.tsx` | 222 | /onboarding: the first questions after sign-up. | 1 | 0 / 11 | scanned |  |
| `SettingsPage.tsx` | 373 | /settings: everything the learner can change about how ThinkTrace works for them. | 1 | 1 / 12 | scanned |  |
| `StatusPage.tsx` | 48 | Is the API up? | 1 | 1 / 12 | scanned |  |

### `apps/web/src/routes/account`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `ChangeEmailPage.tsx` | 79 | /change-email: the page the link to a new address opens (/change-email#token=…). | 1 | 0 / 11 | scanned |  |
| `LoginPage.tsx` | 143 | /login: sign in with e-mail and password. | 1 | 0 / 11 | scanned |  |
| `ResetConfirmPage.tsx` | 134 | /reset/confirm: the page the reset e-mail links to (/reset/confirm#token=…). | 1 | 0 / 11 | scanned |  |
| `ResetRequestPage.tsx` | 116 | /reset: ask for a link to choose a new password. | 1 | 0 / 11 | scanned |  |
| `SignupPage.tsx` | 229 | /signup: create an account with a name, an e-mail address and a password. | 1 | 0 / 11 | scanned |  |
| `VerifyPage.tsx` | 117 | /verify: the page the confirmation e-mail links to (/verify#token=…). | 1 | 0 / 11 | scanned |  |

### `apps/web/src/routes/admin`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `AdminAuditPage.tsx` | 116 | Audit log (/admin/audit): sign-ins, account changes and everything admins changed. | 1 | 0 / 11 | scanned |  |
| `AdminBudgetPage.tsx` | 53 | Audio budget (/admin/budget): the numbers from the repository's files. | 1 | 0 / 11 | scanned |  |
| `AdminClipReportsPage.tsx` | 143 | Clip reports (/admin/clip-reports): what learners said is wrong with a clip, clip by clip. | 1 | 0 / 11 | scanned |  |
| `AdminClipsPage.tsx` | 287 | Audio clips (/admin/clips): listen to a clip, compare it with its script and keep the verdict. | 1 | 0 / 11 | scanned |  |
| `AdminContentPage.tsx` | 431 | Content (/admin/content): the releases, and what is in one. | 1 | 0 / 11 | scanned |  |
| `AdminDisputesPage.tsx` | 133 | Disputes (/admin/disputes): feedback a learner says is wrong. | 1 | 0 / 11 | scanned |  |
| `AdminFlagsPage.tsx` | 163 | Switches (/admin/flags): site features on and off. | 1 | 0 / 11 | scanned |  |
| `AdminJobsPage.tsx` | 136 | Jobs (/admin/jobs): background work, what failed and why, with retry and cancel. | 1 | 0 / 11 | scanned |  |
| `AdminOverviewPage.tsx` | 113 | Admin overview (/admin): what needs attention first, then people and practice in numbers. | 1 | 0 / 11 | scanned |  |
| `AdminSessionsPage.tsx` | 108 | Practice (/admin/sessions): how much the site is used, in counts only. | 1 | 0 / 11 | scanned |  |
| `AdminUsersPage.tsx` | 255 | Users (/admin/users): find an account, change its role, suspend it or resend its link. | 1 | 0 / 11 | scanned |  |

### `apps/web/src/routes/dev`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `RunnerLabPage.tsx` | 329 | The runner lab (/dev/runner): try the in-browser Python runner with any code and cases, or start from a problem's examples. | 1 | 1 / 12 | scanned |  |

### `apps/web/src/routes/drills`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `DrillListPage.tsx` | 7 | One kind of drill (/drills/:moduleId). | 1 | 1 / 12 | scanned |  |
| `DrillPage.tsx` | 496 | One drill (/drills/:moduleId/:itemId). | 1 | 1 / 12 | scanned |  |
| `DrillsPage.tsx` | 18 | The drill hub (/drills): every kind of drill, with the learner's progress in each. | 1 | 1 / 12 | scanned |  |

### `apps/web/src/routes/info`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `AboutPage.tsx` | 40 | Defines `AboutPage` | 1 | 0 / 11 | scanned |  |
| `AccessibilityPage.tsx` | 45 | Defines `AccessibilityPage` | 1 | 0 / 11 | scanned |  |
| `InfoPage.tsx` | 45 | The frame for the information pages: About, Privacy, Terms and Accessibility. | 4 | 0 / 11 | scanned |  |
| `PrivacyPage.tsx` | 153 | Defines `PrivacyPage` | 1 | 0 / 11 | scanned |  |
| `TermsPage.tsx` | 90 | Defines `TermsPage` | 1 | 0 / 11 | scanned |  |

### `apps/web/src/routes/learn`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `LearnPage.tsx` | 293 | The Learn hub (/learn): the course's chapters in order, the AlgoHear lessons, and the example interviews, where every problem is told three ways. | 1 | 1 / 12 | scanned |  |
| `LessonPage.tsx` | 344 | The lesson player (/learn/course/:id, /learn/algohear/:id, /learn/interviews/:id): the words turn by turn with the current turn marked, sound when this learner may have i | 1 | 1 / 12 | scanned |  |

### `apps/web/src/routes/practice`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `PracticeCatalogPage.tsx` | 267 | The problem catalog (/practice): search and filter the problems, see how long each one usually takes and, when signed in, how far you got with it. | 1 | 1 / 12 | scanned |  |
| `PracticeRoomPage.tsx` | 695 | The practice room (/practice/session/:sessionId): the problem, the editor, the tests and the learner's notes. | 1 | 2 / 13 | scanned |  |
| `PracticeSetupPage.tsx` | 268 | Set up a practice session (/practice/:problemId/setup): how to practise, a timer, how many hints to allow, and what is saved. | 1 | 1 / 12 | scanned |  |

### `apps/web/src/routes/questions`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `QuestionListPage.tsx` | 7 | One module's questions (/questions/:moduleId). | 1 | 1 / 12 | scanned |  |
| `QuestionPage.tsx` | 358 | Answer one question (/questions/item/:itemId): answer in writing or out loud, show the key points, tick the ones covered, rate the answer and save it. | 1 | 2 / 13 | scanned |  |
| `QuestionsPage.tsx` | 26 | The question hub (/questions): every question module, with the learner's progress in each. | 1 | 1 / 12 | scanned |  |

### `apps/web/src/routes/replay`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `DemoPage.tsx` | 112 | One example session, replayed (/demos/:demoId). | 1 | 1 / 12 | scanned |  |
| `DemosPage.tsx` | 98 | The replay library (/demos): example sessions that can be replayed step by step. | 1 | 1 / 12 | scanned |  |
| `ProcessingPage.tsx` | 79 | Where the practice room sends the learner when a session ends (/practice/session/:sessionId/processing). | 1 | 2 / 13 | scanned |  |
| `ReviewPage.tsx` | 177 | The review of one of the learner's sessions (/review/:sessionId): the session replayed, and the feedback on it. | 1 | 2 / 13 | scanned |  |

### `apps/web/src/routes/simulator`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `SimulatorPage.tsx` | 211 | Set up a mock interview (/simulator): choose a problem or leave it to chance, and whether to keep to the 40 minutes the interviewer mentions. | 1 | 1 / 12 | scanned |  |

### `apps/web/src/stores`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `pageTitle.ts` | 24 | A page's own title, once it knows it ("Pair Sum: worked interview"), in place of its route's. | 7 | 0 / 19 | scanned |  |
| `preferences.ts` | 52 | Theme and motion preferences. | 6 | 3 / 19 | scanned |  |
| `toasts.ts` | 42 | Short messages shown in the toast region (components/ui/Toast.tsx). | 23 | 8 / 24 | scanned |  |

### `content (code)`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `content/debugging/closed-range-loop/buggy.py` | 11 | Defines `sorted_search` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/closed-range-loop/fixed.py` | 11 | Defines `sorted_search` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/depth-base/buggy.py` | 6 | Defines `tree_depth` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/depth-base/fixed.py` | 4 | Defines `tree_depth` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/diagonal-links/buggy.py` | 18 | Defines `island_count` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/diagonal-links/fixed.py` | 18 | Defines `island_count` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/divide-by-zero/buggy.py` | 5 | Defines `product_of_others` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/divide-by-zero/fixed.py` | 12 | Defines `product_of_others` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/every-other/buggy.py` | 2 | Defines `non_adjacent_sum` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/every-other/fixed.py` | 5 | Defines `non_adjacent_sum` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/first-match/buggy.py` | 11 | Defines `sorted_first_match` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/first-match/fixed.py` | 13 | Defines `sorted_first_match` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/greedy-coins/buggy.py` | 7 | Defines `fewest_coins` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/greedy-coins/fixed.py` | 8 | Defines `fewest_coins` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/inclusive-window/buggy.py` | 11 | Defines `recent_requests` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/inclusive-window/fixed.py` | 11 | Defines `recent_requests` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/index-by-value/buggy.py` | 8 | Defines `next_greater` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/index-by-value/fixed.py` | 8 | Defines `next_greater` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/leftover-openers/buggy.py` | 10 | Defines `balanced_delimiters` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/leftover-openers/fixed.py` | 10 | Defines `balanced_delimiters` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/leftover-tail/buggy.py` | 12 | Defines `merge_sorted_lists` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/leftover-tail/fixed.py` | 13 | Defines `merge_sorted_lists` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/letter-set/buggy.py` | 2 | Defines `is_anagram` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/letter-set/fixed.py` | 5 | Defines `is_anagram` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/lost-rest/buggy.py` | 8 | Defines `reverse_list` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/lost-rest/fixed.py` | 9 | Defines `reverse_list` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/merge-end/buggy.py` | 8 | Defines `merge_intervals` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/merge-end/fixed.py` | 8 | Defines `merge_intervals` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/mirror-index/buggy.py` | 6 | Defines `is_palindrome` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/mirror-index/fixed.py` | 6 | Defines `is_palindrome` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/parent-only/buggy.py` | 8 | Defines `is_search_tree` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/parent-only/fixed.py` | 7 | Defines `is_search_tree` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/popped-from-end/buggy.py` | 15 | Defines `level_order` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/popped-from-end/fixed.py` | 17 | Defines `level_order` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/range-off-by-one/buggy.py` | 5 | Defines `range_sum` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/range-off-by-one/fixed.py` | 5 | Defines `range_sum` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/read-not-use/buggy.py` | 18 | Defines `lru_cache_ops` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/read-not-use/fixed.py` | 22 | Defines `lru_cache_ops` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/reversed-edges/buggy.py` | 19 | Defines `course_order` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/reversed-edges/fixed.py` | 19 | Defines `course_order` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/self-pair/buggy.py` | 7 | Defines `pair_sum` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/self-pair/fixed.py` | 7 | Defines `pair_sum` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/shared-path/buggy.py` | 14 | Defines `all_subsets` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/shared-path/fixed.py` | 14 | Defines `all_subsets` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/single-minimum/buggy.py` | 15 | Defines `min_stack` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/single-minimum/fixed.py` | 15 | Defines `min_stack` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/stale-left/buggy.py` | 9 | Defines `longest_unique_window` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/stale-left/fixed.py` | 9 | Defines `longest_unique_window` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/strict-half/buggy.py` | 17 | Defines `rotated_search` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/strict-half/fixed.py` | 17 | Defines `rotated_search` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/unsorted-scan/buggy.py` | 5 | Defines `has_duplicate` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/unsorted-scan/fixed.py` | 6 | Defines `has_duplicate` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/value-cycle/buggy.py` | 11 | Defines `has_cycle` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/value-cycle/fixed.py` | 11 | Defines `has_cycle` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/wrong-pointer/buggy.py` | 11 | Defines `sorted_pair_sum` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/wrong-pointer/fixed.py` | 11 | Defines `sorted_pair_sum` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/zero-best/buggy.py` | 7 | Defines `max_subarray` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/zero-best/fixed.py` | 7 | Defines `max_subarray` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/zero-ways/buggy.py` | 6 | Defines `stair_ways` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/debugging/zero-ways/fixed.py` | 6 | Defines `stair_ways` | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/all-subsets/reference.py` | 34 | Reference solutions for all-subsets. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/anagram-check/reference.py` | 25 | Reference solutions for anagram-check. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/anagram-groups/reference.py` | 26 | Reference solutions for anagram-groups. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/balanced-delimiters/reference.py` | 24 | Reference solution for balanced-delimiters: stack of unmatched openers. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/course-order/reference.py` | 49 | Reference solutions for course-order. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/cycle-check/reference.py` | 36 | Reference solutions for cycle-check. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/duplicate-check/reference.py` | 24 | Reference solutions for duplicate-check. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/fewest-coins/reference.py` | 29 | Reference solutions for fewest-coins. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/island-count/reference.py` | 47 | Reference solutions for island-count. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/level-order/reference.py` | 50 | Reference solutions for level-order. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/longest-unique-window/reference.py` | 29 | Reference solutions for longest-unique-window. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/lru-cache/reference.py` | 92 | Reference solutions for lru-cache. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/merge-intervals/reference.py` | 38 | Reference solutions for merge-intervals. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/merge-sorted-lists/reference.py` | 41 | Reference solutions for merge-sorted-lists. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/min-stack/reference.py` | 52 | Reference solutions for min-stack. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/non-adjacent-sum/reference.py` | 22 | Reference solutions for non-adjacent-sum. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/pair-sum/reference.py` | 23 | Reference solution for pair-sum. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/product-of-others/reference.py` | 31 | Reference solutions for product-of-others. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/recent-requests/reference.py` | 26 | Reference solutions for recent-requests. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/reverse-list/reference.py` | 32 | Reference solutions for reverse-list. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/rotated-search/reference.py` | 31 | Reference solutions for rotated-search. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/shortest-grid-route/reference.py` | 55 | Reference solution for shortest-grid-route: BFS, visited on enqueue. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/sorted-first-match/reference.py` | 26 | Reference solution for sorted-first-match: lower bound on a half-open range. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/sorted-pair-sum/reference.py` | 27 | Reference solutions for sorted-pair-sum. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/sorted-search/reference.py` | 27 | Reference solutions for sorted-search. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/stair-ways/reference.py` | 26 | Reference solutions for stair-ways. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/top-k-frequent/reference.py` | 39 | Reference solutions for top-k-frequent. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/tree-depth/reference.py` | 37 | Reference solutions for tree-depth. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/tree-inorder/reference.py` | 50 | Reference solution for tree-inorder. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `content/problems/valid-search-tree/reference.py` | 39 | Reference solutions for valid-search-tree. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |

### `infra/rehearsal`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `check.py` | 174 | What scripts/rehearse.sh asks of the running site, from outside, as a browser would. | 0 | 0 / 0 | scanned | no importer found |

### `scripts/audit`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `code_audit.py` | 170 | Independent execution audit of every problem pack and debugging challenge. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `inventory.py` | 141 | Audio inventory audit: reconcile every audio file on disk with the manifest and the ledger. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `per_file.py` | 194 | Per-asset audit record: one row per manifest clip, with separate status fields. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `quality.py` | 139 | Extra audio quality measurements the health checker does not take. | 0 | 0 / 0 | scanned | entry point or loaded by a tool |

### `tools`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `__init__.py` | 0 | Package marker or setup | 0 | 0 / 0 | scanned | entry point or loaded by a tool |
| `problems.py` | 238 | Problem packs: load a pack's reference module and check an answer against an authored test case. | 1 | 6 / 7 | scanned |  |
| `replay.py` | 239 | Reasoning Replay: builds timed demo replays of voiced interviews from existing audio only. | 0 | 1 / 1 | scanned | entry point or loaded by a tool |
| `simulator.py` | 134 | Branching interview simulator: picks the interviewer's next clip from the existing bank. | 0 | 1 / 1 | scanned | entry point or loaded by a tool |

### `tools/audio`

| File | Lines | Purpose | Used by | Tests: direct / any | Depth | Notes |
|---|---:|---|---:|---:|---|---|
| `__init__.py` | 0 | Package marker or setup | 0 | 8 / 8 | scanned | entry point or loaded by a tool |
| `audiofile.py` | 42 | Small, dependency-free audio file checks. | 0 | 1 / 1 | scanned | entry point or loaded by a tool |
| `expansion.py` | 391 | Audio expansion (Phase 2A-2I): inventory, dry-run budget report and the pre-generation gate. | 0 | 1 / 1 | scanned | entry point or loaded by a tool |
| `fetch_mcp.py` | 90 | Download a batch of MCP takes and register take 1 of each in the ledger. | 0 | 1 / 1 | scanned | entry point or loaded by a tool |
| `followups.py` | 84 | Build problem-specific follow-up scripts (fu-<problem>.json) from each problem pack. | 0 | 1 / 1 | scanned | entry point or loaded by a tool |
| `generate.py` | 377 | Generate approved audio clips with a hard credit cap. | 0 | 2 / 2 | scanned | entry point or loaded by a tool |
| `health.py` | 319 | Technical health check for every generated clip in the manifest. | 0 | 1 / 1 | scanned | entry point or loaded by a tool |
| `ledger.py` | 123 | Append-only JSONL ledger of every paid-request attempt. | 0 | 5 / 5 | scanned | entry point or loaded by a tool |
| `pack.py` | 130 | Build a private, self-verifying audio pack (zip). | 0 | 1 / 1 | scanned | entry point or loaded by a tool |
| `plan.py` | 226 | Budget report and manifest export for the audio inventory. | 0 | 2 / 2 | scanned | entry point or loaded by a tool |
| `record_mcp.py` | 130 | Register a clip generated through the ElevenLabs MCP in the ledger. | 0 | 3 / 3 | scanned | entry point or loaded by a tool |
| `review.py` | 379 | Offline listening review for the generated audio library. | 0 | 1 / 1 | scanned | entry point or loaded by a tool |
| `scripts.py` | 241 | Load and validate authored audio scripts and generation config. | 0 | 14 / 14 | scanned | entry point or loaded by a tool |
| `speech.py` | 48 | Turn display text with technical notation into speech-ready text. | 0 | 1 / 1 | scanned | entry point or loaded by a tool |
| `transcript.py` | 406 | Transcript verification: does each clip say its expected words? | 0 | 1 / 1 | scanned | entry point or loaded by a tool |
| `validate.py` | 160 | Validate authored scripts and, optionally, generated audio files. | 0 | 2 / 2 | scanned | entry point or loaded by a tool |

## Tests

| Area | Test files |
|---|---:|
| `apps/api` | 45 |
| `apps/web` | 16 |
| `apps/web/src/app` | 4 |
| `apps/web/src/components/ui` | 15 |
| `apps/web/src/features/account` | 1 |
| `apps/web/src/features/auth` | 2 |
| `apps/web/src/features/dashboard` | 1 |
| `apps/web/src/features/drills` | 1 |
| `apps/web/src/features/home` | 1 |
| `apps/web/src/features/learn` | 1 |
| `apps/web/src/features/onboarding` | 1 |
| `apps/web/src/features/practice` | 2 |
| `apps/web/src/features/questions` | 2 |
| `apps/web/src/features/recordings` | 1 |
| `apps/web/src/features/replay` | 1 |
| `apps/web/src/features/settings` | 1 |
| `apps/web/src/features/simulator` | 2 |
| `apps/web/src/features/transcripts` | 1 |
| `apps/web/src/lib` | 4 |
| `apps/web/src/lib/api` | 2 |
| `apps/web/src/lib/recorder` | 2 |
| `apps/web/src/lib/runner` | 1 |
| `apps/web/src/routes` | 5 |
| `apps/web/src/routes/account` | 3 |
| `apps/web/src/routes/admin` | 1 |
| `apps/web/src/routes/dev` | 1 |
| `apps/web/src/routes/drills` | 2 |
| `apps/web/src/routes/learn` | 2 |
| `apps/web/src/routes/practice` | 3 |
| `apps/web/src/routes/questions` | 2 |
| `apps/web/src/routes/replay` | 1 |
| `apps/web/src/routes/simulator` | 1 |
| `apps/web/src/stores` | 1 |
| `tests` | 22 |
| **Total** | **151** |

## Files that are not code

Content files were checked by the importer and by the tests in `tests/`. Generated files are the lockfiles, `openapi.json`, `schema.ts`, `sessionEvents.ts`, `content/audio/manifest.json` and `content/replay/demos.json`. They were compared with a fresh run where a command exists for it.

| Folder | Type | Files |
|---|---|---:|
| `.dockerignore` | no extension | 1 |
| `.editorconfig` | no extension | 1 |
| `.env.example` | .example | 1 |
| `.github` | .md | 2 |
| `.github` | no extension | 1 |
| `.github/ISSUE_TEMPLATE` | .yml | 4 |
| `.github/workflows` | .yml | 2 |
| `.gitignore` | no extension | 1 |
| `.nvmrc` | no extension | 1 |
| `.prettierignore` | no extension | 1 |
| `.prettierrc.json` | .json | 1 |
| `AGENTS.md` | .md | 1 |
| `AUDIO_EXPANSION_PLAN.md` | .md | 1 |
| `AUDIO_EXPANSION_STATUS.md` | .md | 1 |
| `AUDIO_GENERATION_PLAN.md` | .md | 1 |
| `CONTRIBUTING.md` | .md | 1 |
| `LICENSE` | no extension | 1 |
| `PROJECT_PLAN.md` | .md | 1 |
| `README.md` | .md | 1 |
| `apps/api` | .ini | 1 |
| `apps/api` | .lock | 1 |
| `apps/api` | .mako | 1 |
| `apps/api` | .toml | 1 |
| `apps/web` | .css | 1 |
| `apps/web` | .html | 1 |
| `apps/web` | .json | 6 |
| `apps/web` | .svg | 1 |
| `apps/web` | .txt | 1 |
| `content/audio` | .json | 276 |
| `content/behavioral` | .json | 1 |
| `content/coaching` | .json | 1 |
| `content/code_review` | .json | 1 |
| `content/consistency` | .json | 1 |
| `content/debugging` | .json | 2 |
| `content/exercises` | .json | 1 |
| `content/gym` | .json | 1 |
| `content/interruptions` | .json | 1 |
| `content/knowledge` | .json | 6 |
| `content/pressure` | .json | 1 |
| `content/problems` | .json | 90 |
| `content/replay` | .json | 1 |
| `content/resume` | .json | 1 |
| `content/simulator` | .json | 2 |
| `content/studio` | .json | 1 |
| `content/system_design` | .json | 1 |
| `docs` | .md | 19 |
| `docs/adr` | .md | 2 |
| `docs/audio` | .md | 2 |
| `docs/audit` | .csv | 2 |
| `docs/audit` | .md | 11 |
| `docs/automation` | .json | 4 |
| `docs/automation` | .md | 6 |
| `docs/images` | .png | 2 |
| `infra` | .yml | 1 |
| `infra` | no extension | 1 |
| `infra/env` | .example | 2 |
| `infra/rehearsal` | .yml | 1 |
| `infra/rehearsal` | no extension | 1 |
| `package.json` | .json | 1 |
| `packages/contracts` | .json | 2 |
| `packages/contracts` | .md | 1 |
| `pnpm-lock.yaml` | .yaml | 1 |
| `pnpm-workspace.yaml` | .yaml | 1 |
| `pyproject.toml` | .toml | 1 |
| `scripts` | .sh | 7 |
| `uv.lock` | .lock | 1 |
