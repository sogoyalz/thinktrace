# ThinkTrace website: full build plan

Written 2026-12-17. This was the plan. All 23 steps are built now, and nothing is deployed: [STATUS.md](STATUS.md) has the current state. Where the two differ, for example about ratings in the feedback, STATUS.md and the code are right.

How to use it:
1. Read sections 1 to 9 once. They are the shared specification that every step refers to.
2. Settle the owner decisions in section 1.3, or accept the defaults.
3. Build one step from section 10 at a time. Each step has a ready-to-use **build prompt**, a "done when" list and its tests. Finish and check a step before starting the next.
4. Each step ends with a local commit. Nothing is pushed or deployed without the owner saying so.

`PROJECT_PLAN.md` stays the product vision. This document replaces its "local-only, single user" assumption (ADR-001) with a hosted, multi-user website, and turns phases 4 to 27 into concrete build steps.

---

## 1. Goal, scope and decisions

### 1.1 Goal

A website where anyone can sign up and practise technical interviews out loud:
- learn from worked interviews and lessons;
- solve coding problems in the browser while explaining their reasoning;
- answer knowledge, resume and behavioural questions;
- do communication drills;
- review their sessions with evidence-linked feedback;
- follow their progress on a personal dashboard.

The owner gets an admin dashboard for content, audio, users and the system.

### 1.2 What is in and out

In scope for v1:
- public landing pages;
- accounts;
- every content module that exists today (section 3);
- the in-browser Python runner;
- practice sessions with autosave;
- microphone recording;
- replay;
- rule-based feedback;
- learner and admin dashboards;
- a staging and a production environment.

Out of scope for v1, as `PROJECT_PLAN.md` §1.4 already says:
- payments, leaderboards and social features;
- video, emotion, accent or personality analysis;
- hiring predictions;
- running learner code on the server;
- languages other than Python for the runner;
- a mobile app (the site is responsive instead);
- microservices, Kubernetes and vector databases.

### 1.3 Owner decisions needed

Each decision has a default, so the build can start before it is settled. Steps that depend on a decision name it.

| # | Decision | Default used by this plan | Needed before |
|---|---|---|---|
| D1 | **Audio rights for a public site.** Decided on 22 December 2026: every visitor can hear the lessons (`content/audio/rights.json`). | `AUDIO_PUBLIC` is on by default. Every audio feature still has text and captions, and falls back to them where there are no files. | Decided |
| D2 | Hosting | Web: a static host with a CDN. API and worker: one container host. Database: managed Postgres (the Neon connector is already set up). Files: a private S3-compatible bucket. | Step 23 |
| D3 | Sign-in method | Own email and password (argon2 hashes, server-side sessions in an httpOnly cookie), plus email verification and password reset. Google sign-in was added on 22 December 2026 (`docs/SECURITY.md`, "Signing in with Google"). | Step 5 |
| D4 | Transcribing speech | Typed answers and recordings work without transcription at launch. Step 19 adds server-side transcription with an open-source Whisper model behind a feature flag, limited per user per day. | Step 19 |
| D5 | Optional AI feedback | None at launch: only the deterministic rule-based engine (ADR-003, ADR-006). | Later |
| D6 | Domain name, email sender, privacy-friendly analytics | No analytics at launch. An email provider is needed for verification emails. | Step 23 |
| D7 | Who can sign up | Open sign-up with an invite-code switch (`SIGNUP_MODE=open\|invite\|closed`), so the owner can start as a closed beta. | Step 5 |
| D8 | Terms, privacy policy, minimum age | Plain-language drafts in Step 21 for the owner to review. Not legal advice. | Step 23 |

---

## 2. Rules for every step

Every build prompt says "follow section 2". These rules come from the owner and `AGENTS.md`.

1. **No AI tool names anywhere:** not in commits, PRs, file contents, comments or co-author trailers. Do not name any AI assistant, coding tool or language-model product. Commit messages are plain and neutral, with no attribution lines.
2. **No push, deploy, publish, spending, purchase, plan change or billing change without the owner's explicit "yes"** for that action. Commit locally only.
3. **Secrets come only from the environment.** Never print, log or commit them. `.env.example` lists names only.
4. **Audio files never go into git.** They are uploaded to private storage and served through the API (Step 4). Public playback is controlled by D1.
5. **ElevenLabs audio is never used to train or evaluate AI models.**
6. **Learner code never runs on the server** (ADR-007). It runs only in the browser's Pyodide worker.
7. **Before reporting a step as done, run:**
   - at the repo root, `uv run ruff check tools tests`, `uv run mypy` and `uv run pytest`; in `apps/api`, `uv run ruff check`, `uv run mypy` and `uv run pytest`;
   - `pnpm lint`, `pnpm typecheck`, `pnpm test` and `pnpm build`;
   - the step's own checks.
   Report failures honestly, and never edit a test only to make it pass.
8. **Keep the existing audio tooling working.** `tools/`, `tests/`, `content/` and the audio pipeline are not refactored unless a step says so.
9. **Pin exact dependency versions** after checking current stable versions in the official docs. Commit the lockfiles.
10. **Accessibility is part of "done" for every UI step:**
    - keyboard access, visible focus and labelled controls;
    - captions or text for all audio;
    - no autoplay, and respect for reduced motion;
    - target WCAG 2.2 AA.
11. **Plain-language UI text.** Never show a "score" as a prediction of interview success.
12. Do not start the next step automatically. Stop at the end of the step and report.

---

## 3. What already exists

All content is original, versioned JSON in `content/`, and is checked by the Python tests in `tests/`.

| Content | Where | Count |
|---|---|---|
| Coding problems: statement, signature, starter code, hints, approaches, edge cases, follow-ups | `content/problems/<id>/problem.json`, `tests.json`, `rubric.json`, `reference.py` | 30 problems |
| Knowledge questions: question, level, key points, follow-ups, common mistakes, some runnable examples | `content/knowledge/{os,concurrency,databases,networking,oop,testing}.json` | 287 questions in 6 subjects |
| Resume and project questions | `content/resume/prompts.json` | 40 prompts |
| Behavioural questions | `content/behavioral/prompts.json` | 32 prompts |
| System design topics | `content/system_design/topics.json` | 20 topics, each with a spoken walkthrough |
| Communication course chapters | `content/audio/scripts/course-*.json` (the lesson text is in the script turns) | 16 chapters |
| AlgoHear lessons | `content/audio/scripts/ah-*.json` | 30 lessons |
| Worked, contrast, full, recovery and weak-variant interviews | `content/audio/scripts/*` (category field) | 5, 5, 25, 25 and 30 |
| Replay demos, with timed events (speech, code, runs and annotations) and feedback | `content/replay/demos.json` | 35 demos |
| Verbal exercises | `content/exercises/bank.json` | 120 in 12 sets |
| Communication gym | `content/gym/exercises.json` | 30 |
| Interruption drills | `content/interruptions/drills.json` | 15 |
| Pressure scenarios | `content/pressure/scenarios.json` | 57 |
| Debugging challenges (with buggy and fixed code) | `content/debugging/` | 30 |
| Code reviews | `content/code_review/reviews.json` | 8 |
| Speech and code consistency scenarios | `content/consistency/scenarios.json` | 60 |
| Solution studio comparisons | `content/studio/comparisons.json` | 30 |
| Coaching feedback lines | `content/coaching/feedback.json` | 25 |
| Interview simulator policy (stages, events, hint ladder, rules) | `content/simulator/policy.json`, `fixtures.json` | 1 policy |
| Audio clips | `content/audio/manifest.json`; the MP3s are in `private/audio/` (gitignored) | 2,282 clips in 272 groups |

**Code that exists:**
- `apps/web`: a Vite, React 19 and TypeScript placeholder page with a health check.
- `apps/api`: empty folders.
- `tools/audio`: the Python audio pipeline, which stays separate from the website.
- `tests/`: 1,142 Python tests over the content and tools.

**Facts the website must respect:**
- Five clips are flagged for the owner to listen to: `cc-events`, `os-numa`, `db-backups`, `oop-duck-typing` and `oop-factory`.
- `docs/archive/module-notes/CONTENT_MODULES.md` says the content is AI-assisted draft material that needs the owner's review.
- The admin dashboard should let the owner record that review.

---

## 4. Architecture

```mermaid
flowchart LR
  B[Browser: React app] -->|HTTPS JSON, cookie session| A[FastAPI API]
  B --> W[Pyodide runner worker in the browser]
  B -->|upload chunks| A
  A --> P[(Postgres)]
  A --> S[(Private object storage: audio, recordings)]
  J[Job worker: same codebase] --> P
  J --> S
  C[content/ JSON + private/audio] -->|import command, owner-run| A
```

| Layer | Choice | Notes |
|---|---|---|
| Frontend | React 19, TypeScript strict, Vite, React Router, TanStack Query, Zustand for UI state, Tailwind CSS, Monaco editor | Keeps the stack already in `apps/web`. No server-side rendering; landing pages are pre-rendered static routes. |
| In-browser runner | Pyodide in a dedicated Web Worker, with a time limit, killed and recreated after each run (no separate memory cap: see Step 8) | ADR-007 |
| Backend | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2 (typed ORM), Alembic, psycopg 3 | The same language as the existing tooling. |
| Database | Postgres 18 everywhere: local Docker (port 5433) for development, managed Postgres for staging and production | Uses JSONB for content bodies and event payloads, and full-text search through tsvector. |
| Files | S3-compatible private bucket (local folder in development), served only through the API with short-lived signed URLs | Audio and user recordings |
| Background jobs | A Postgres `jobs` table plus a worker process (`SELECT … FOR UPDATE SKIP LOCKED`) | No Redis until a measured need |
| Email | A provider adapter with a console backend in development | D6 |
| Testing | pytest, httpx, Hypothesis; Vitest and Testing Library; Playwright and axe-core | |
| CI | GitHub Actions: lint, types, unit tests and build on every PR; end-to-end tests on main | `.github/` already exists |

### 4.1 Repository layout (target)

```
apps/
  api/
    pyproject.toml            # own package: thinktrace_api
    alembic.ini, migrations/
    thinktrace_api/
      main.py                 # app factory, middleware, routers
      config.py               # pydantic-settings, all env vars
      db.py                   # engine, session, transaction helpers
      errors.py               # error shape, exception handlers
      security/               # passwords, sessions, CSRF, rate limits
      models/                 # SQLAlchemy models, one file per area
      schemas/                # Pydantic request/response models
      routers/                # health, auth, content, audio, sessions, attempts, progress, dashboard, admin
      services/               # business logic, no HTTP
      content_import/         # loaders per content type + validators
      feedback/               # rule-based evaluation engine
      storage/                # local + S3 adapters
      jobs/                   # queue, worker, job handlers
    tests/
  web/
    src/
      app/                    # router, providers, layout, error boundary
      routes/                 # one folder per page
      features/               # auth, catalog, practice, learn, questions, drills, simulator, review, dashboard, admin
      components/ui/          # design-system pieces
      lib/api/                # typed client generated from the OpenAPI schema
      lib/runner/             # Pyodide worker + judge
      lib/recorder/           # mic capture, chunk outbox (IndexedDB)
    e2e/                      # Playwright
packages/
  contracts/                  # JSON Schemas for event types; generated TS types
infra/
  docker-compose.yml          # postgres for local dev (files use a local folder)
  Dockerfile.api
```

The API types for the frontend are generated from FastAPI's OpenAPI schema (`pnpm gen:api`), so the two sides cannot drift apart.

---

## 5. Database design

The tables are grouped by area. Rules for all of them:
- IDs are UUIDs, except content, which keeps its stable slug from the JSON.
- Timestamps are `timestamptz` in UTC.
- Every table has `created_at`, plus `updated_at` where rows change.
- Foreign keys are on. Deleting a user cascades to everything they own.
- Fixed value sets (roles, statuses, kinds) are text columns with CHECK constraints, not native enums, so adding a value is a one-line migration.

**As built in Step 2:**
- **Content is keyed by release.** Every content table's key is (release_id, slug), so a staged import can sit next to the active one.
- **Releases in use are kept.** Sessions and attempts point at the release they used, with RESTRICT, so that release cannot be deleted.
- **Progress carries over.** Progress, lesson position and bookmarks are keyed by (module_id, slug) without a release, so they carry over to new releases.
- **New table `clip_reviews`** (asset_id, status, note, reviewed_by) holds the owner's listening review. It replaces `audio_clips.owner_review` and `owner_note`, so the review survives re-imports.
- **Owner columns added:**
  - `recordings.user_id`, for quotas and deletion;
  - `jobs.user_id`, so only the owner can read a job.
- **Linking and naming:**
  - Recordings point at their attempt (`recordings.attempt_id`); `attempts.recording_id` was dropped to avoid a circular reference.
  - `daily_activity.date` is named `day`.
  - `feature_flags` has a `value` column for non-boolean switches such as `SIGNUP_MODE`.
  - `content_releases` uses `created_at` plus `activated_at`, instead of `imported_at`.
- **New columns on content tables:** `problems.body` keeps the full `problem.json`, like `content_items.body`.
- **Extra safety constraints:**
  - one active release at a time;
  - the same (commit, content hash) cannot be imported twice;
  - a recording and an evaluation each belong to exactly one session or attempt;
  - a run cannot pass more cases than it has;
  - code snapshots are at most 64 KiB in bytes.

**Changed in Step 3 (migration `0002`):**
- **Content items are keyed by module.** Slugs are unique within a module but not across modules: `greedy-coins` is both a pressure scenario and a debugging challenge. `content_items` is keyed by (release_id, module_id, id), and `attempts`, `item_progress`, `lesson_progress` and `bookmarks` carry `module_id` with the item id.
- **Every transcript-check status is allowed.** `audio_clips.stt_status` accepts the five statuses the transcript check writes: `PASS`, `PASS_WITH_MINOR_VARIATION`, `POSSIBLE_TECHNICAL_ERROR`, `POSSIBLE_TRUNCATION` and `REVIEW_REQUIRED`. It is NULL for a clip with no check of its current file.

### 5.1 Content (imported from `content/`; read-only to learners)

| Table | Columns (main) | Notes |
|---|---|---|
| `content_releases` | id, git_commit, content_hash, imported_at, imported_by, counts JSONB, status (`staged`, `active`, `retired`) | Every import is a release. Learner sessions store the release they used. |
| `problems` | id (slug), release_id, version, title, topic, topics text[], difficulty, function_name, signature, statement, input_spec JSONB, output_spec, constraints JSONB, starter_code, hints JSONB, approaches JSONB, edge_cases JSONB, follow_ups JSONB, learning_objectives JSONB, check_mode, review_status | From `problem.json`, plus `check` from `tests.json` |
| `problem_tests` | id, problem_id, case_id, kind, input JSONB, expected JSONB, visible bool, position | Sample cases are visible. The rest are used only when a solution is submitted. |
| `rubrics` | problem_id, version, levels JSONB, criteria JSONB (id, name, weight, expected_facts), common_mistakes JSONB | From `rubric.json` |
| `modules` | id (slug), kind, title, about, position, settings JSONB | One row per learnable area (see 5.1.1) |
| `content_items` | id (slug), module_id, kind, position, title, level, problem_id NULL, body JSONB (the full source object), audio_group_id NULL, search tsvector | One generic table for questions, prompts, drills, scenarios, chapters and lessons. `body` keeps every field from the JSON. |
| `audio_groups` | group_id, title, category, sequence, objective, disclosure, review_status | From `content/audio/scripts/*.json` |
| `audio_clips` | asset_id, group_id, position, speaker_role, display_text, duration_ms, sha256, storage_key, rights_status, stt_status (the transcript check's status, or NULL) | From `manifest.json`. The owner's review lives in `clip_reviews` (see "As built in Step 2"). |
| `replay_demos` | id, group_id, problem_id, category, title, duration_ms, events JSONB, feedback JSONB | From `content/replay/demos.json` |
| `simulator_policies` | id, body JSONB | From `content/simulator/policy.json` |

#### 5.1.1 Module kinds and where they come from

| kind | Source | Item kind |
|---|---|---|
| `knowledge` (6 modules: os, concurrency, databases, networking, oop, testing) | `content/knowledge/*.json` | `question` |
| `resume` | `content/resume/prompts.json` | `prompt` |
| `behavioral` | `content/behavioral/prompts.json` | `prompt` |
| `system_design` | `content/system_design/topics.json` | `topic` |
| `course` | `content/audio/scripts/course-*.json` | `chapter` (turns in body) |
| `algohear` | `content/audio/scripts/ah-*.json` | `lesson` |
| `interviews` | scripts with the categories worked, contrast, full, recovery and weak-variant | `interview` |
| `exercises` | `content/exercises/bank.json` | `exercise` |
| `gym` | `content/gym/exercises.json` | `gym_exercise` |
| `interruptions` | `content/interruptions/drills.json` | `drill` |
| `pressure` | `content/pressure/scenarios.json` | `scenario` |
| `debugging` | `content/debugging/challenges.json` plus the `buggy.py` and `fixed.py` files | `challenge` |
| `code_review` | `content/code_review/reviews.json` | `review` |
| `consistency` | `content/consistency/scenarios.json` | `scenario` |
| `studio` | `content/studio/comparisons.json` | `comparison` |
| `coaching` | `content/coaching/feedback.json` | `feedback_line` (used by the feedback engine, not listed to learners) |

### 5.2 Users and accounts

| Table | Columns | Notes |
|---|---|---|
| `users` | id, email (citext, unique), password_hash (argon2id; empty for somebody who only signs in with Google), display_name, role (`learner`, `admin`), email_verified_at, status (`active`, `suspended`, `deleted`), last_login_at | |
| `auth_sessions` | id, user_id, token_hash, created_at, expires_at, last_seen_at, ip_hash, user_agent, revoked_at | Only a SHA-256 hash of the token is stored. The cookie holds the raw token. |
| `google_accounts` | subject (Google's number for the person) PK, user_id (unique), created_at | Which Google account opens which account |
| `email_tokens` | id, user_id, purpose (`verify`, `reset`), token_hash, expires_at, used_at | Single use, valid for 30 minutes |
| `invites` | code_hash, created_by, max_uses, uses, expires_at | Used when `SIGNUP_MODE=invite` |
| `user_settings` | user_id PK, audio_enabled, playback_rate, captions_on, text_only_mode, theme, reduced_motion, editor_font_size, keybindings, daily_goal_minutes, timezone | |
| `consents` | id, user_id, kind (`terms`, `privacy`, `recording`, `transcription`), version, granted_at, revoked_at | Recording and transcription each need their own consent. |

### 5.3 Practice sessions (coding with the editor)

| Table | Columns | Notes |
|---|---|---|
| `practice_sessions` | id, user_id, mode (`practice`, `simulator`, `explain_only`, `debug`), problem_id, problem_version, release_id, status, started_at, ended_at, duration_ms, final_revision, final_sha256, submitted bool, result_summary JSONB, client_info JSONB | Status flow: `draft → active → finalizing → recorded → transcribing → review_ready → evaluating → complete` (from `PROJECT_PLAN.md` §4.1), plus `abandoned` |
| `session_events` | id, session_id, seq, t_ms, type, payload JSONB, digest | Unique (session_id, seq) and unique (id). The event types come from `PROJECT_PLAN.md` §6.1. Indexed on (session_id, t_ms, seq). |
| `code_snapshots` | session_id, revision, t_ms, sha256, source | Materialised from `code.snapshot` events for fast replay. Each source is at most 64 KiB. |
| `runs` | id, session_id, client_run_id, revision, kind (`run`, `submit`), status, passed, total, results JSONB, elapsed_ms, runner_version, t_ms | Reported by the browser runner. Submitted results are re-checked against hidden tests in the browser and the case IDs are stored. |
| `recordings` | id, session_id NULL, attempt_id NULL, segment_no, storage_key, mime, bytes, sha256, duration_ms, status (`uploading`, `processing`, `final`, `failed`), failure | Belongs to a session or to an attempt |
| `recording_chunks` | recording_id, idx, bytes, sha256 | Idempotent chunk upload |
| `transcripts` | id, recording_id, revision, source (`asr`, `typed`, `corrected`), engine, engine_version | |
| `transcript_segments` | id, transcript_id, start_ms, end_ms, text, corrected_text NULL, confidence | |
| `evaluations` | id, session_id or attempt_id, rubric_version, engine (`rules-v1`), input_digest, output JSONB, created_at, evaluated_at | Re-running with the same input digest reuses the stored result. The one evaluated last is current. |
| `findings` | id, evaluation_id, position, criterion_id, kind (as in the coaching lines), rating 0–3 or NULL (meaning "not observed"), evidence JSONB (quote, t_ms, code revision, run id), explanation, suggested_module_id + suggested_item_id, coaching_id, dispute_status, dispute_reason | "Unknown is not zero" |

### 5.4 Question and drill attempts

| Table | Columns | Notes |
|---|---|---|
| `attempts` | id, user_id, item_id, module_id, answer_mode (`typed`, `spoken`, `both`), answer_text, recording_id NULL, duration_ms, self_check JSONB (which key points the learner ticked), auto_check JSONB (matched key points, required concepts, misconceptions; whether a consistency label was right), response JSONB NULL (a drill's choice, findings or code), rating 0–3 NULL, created_at | One answer to one question or drill |
| `item_progress` | user_id + module_id + item_id PK, status (`new`, `seen`, `practised`, `confident`), attempts_count, best_rating, last_attempt_at, next_review_at, interval_days, ease | Spaced review (a simple SM-2 variant) |
| `lesson_progress` | user_id + module_id + item_id PK, last_turn_index, completed_at | Course chapters, AlgoHear lessons and interviews |
| `bookmarks` | user_id + module_id + item_id PK, created_at | |
| `daily_activity` | user_id + date PK, minutes, attempts, sessions | Feeds streaks and charts. Updated in the same transaction as each attempt or session. |

### 5.5 Operations

| Table | Columns | Notes |
|---|---|---|
| `jobs` | id, kind, status (`queued`, `running`, `done`, `failed`, `cancelled`), payload JSONB, attempts, max_attempts, run_after, locked_by, locked_at, error_code, error_detail (safe), result JSONB | Transcription, evaluation, export and email |
| `clip_reports` | id, user_id, asset_id, reason (`wrong_word`, `quality`, `other`), note, status | Learners report audio problems |
| `feature_flags` | key, enabled, description, updated_by | For example `AUDIO_PUBLIC`, `AUDIO_TESTERS`, `TRANSCRIPTION`, `SIGNUP_MODE`. A row overrides the environment's default. |
| `audit_log` | id, actor_id, action, target_type, target_id, details JSONB, created_at | Every admin action, logins and account deletions |
| `data_exports` | id, user_id, status, include_audio, bytes, storage_key, expires_at | |
| `rate_limits` | bucket, key_hash, window_start, hits | Fixed-window counters for sign-in, sign-up and reset limits (Step 5). Keys are HMACs of the IP address, e-mail or user id. Rows older than a day are deleted. |

---

## 6. API design

All routes are under `/api/v1`, except `/health`.

**Requests and errors:**
- JSON in and out.
- Errors have the shape `{"error": {"code", "message", "retryable", "request_id"}}`. Validation errors (422) also include `fields`: a list of `{location, message}`, without the submitted values.
- Status codes: 400 or 422 for invalid input, 401 when not signed in, 403 when not allowed, 404 when missing, 409 for a state or revision conflict, 413 when too large, 429 when rate-limited, 503 when an adapter is unavailable.

**Sign-in and security:**
- Signing in sets an httpOnly, Secure, SameSite=Lax cookie.
- Every POST, PUT, PATCH and DELETE needs a CSRF token header (double-submit pattern).
- Only the web origin is allowed by CORS.

**Logging:**
- Logs never contain passwords, tokens, answers, transcripts or code.

| Area | Method and route | Purpose |
|---|---|---|
| Health | GET `/health` | version, database reachable, feature flags that are safe to show |
| Auth | POST `/auth/register`, `/auth/login`, `/auth/logout`, `/auth/verify-email`, `/auth/request-verification`, `/auth/request-reset`, `/auth/reset-password`; GET `/auth/me`; GET `/auth/csrf`; POST `/auth/google/start`, `/auth/google/signup`, `/auth/google/link`; GET `/auth/google/callback`, `/auth/google/pending` | Rate-limited by IP and email (Step 5) |
| Account | GET/PATCH `/me/settings`; GET/POST `/me/consents`; POST `/me/export` (starts a job); GET `/me/exports`, `/me/exports/{id}` and `/me/exports/{id}/download`; GET `/me/sessions`, DELETE `/me/sessions/{id}`, POST `/me/sessions/sign-out`; DELETE `/me` (asks for the password again) | The export and sign-in routes were built in Step 21 |
| Catalog | GET `/modules`; GET `/modules/{id}`; GET `/modules/{id}/items?level=&q=&show=&page=`; GET `/modules/{id}/items/{item_id}`; PUT/DELETE `/modules/{id}/items/{item_id}/bookmark`; GET `/progress/modules`; GET `/search?q=&module=` | Includes the user's progress on each item when signed in. Items are addressed through their module, because slugs repeat across modules (Step 3). |
| Problems | GET `/problems?topic=&difficulty=&q=`; GET `/problems/{id}` (statement, starter code, visible tests, hints); GET `/problems/{id}/judge-bundle?session_id=` (all tests, for the runner, only during the caller's active session); GET `/problems/{id}/rubric` | |
| Learn | GET `/lessons` (all, with progress); GET `/lessons/{id}` (turns, captions, clip IDs, code timeline); POST `/lessons/{id}/progress` | Course, AlgoHear and interviews |
| Audio | GET `/audio/{asset_id}` returns a 302 redirect to a signed URL valid for 5 minutes, or 403 if audio is not allowed for this user (D1) | Supports range requests through storage. Testers are listed in the `AUDIO_TESTERS` flag. |
| Replay demos | GET `/demos`; GET `/demos/{id}` | |
| Sessions | POST `/sessions`; GET `/sessions?page=`; GET `/sessions/{id}`; POST `/sessions/{id}/events` (batch of up to 200; returns the stored seqs and any gaps); GET `/sessions/{id}/events?after_seq=`; POST `/sessions/{id}/runs`; POST `/sessions/{id}/finish`; DELETE `/sessions/{id}` | Duplicate identical events count as success; conflicting ones return 409. |
| Recording | POST `/recordings` (for a session or attempt); PUT `/recordings/{id}/chunks/{idx}`; POST `/recordings/{id}/finalize`; GET `/recordings/{id}`; GET `/recordings/{id}/audio` (redirects to a short-lived signed URL); DELETE `/recordings/{id}`; GET `/recordings/usage`; GET `/sessions/{id}/recordings`. All owner only | Each chunk is at most 2 MB; each recording at most 30 minutes |
| Transcripts | POST `/recordings/{id}/transcribe` (202 Accepted, starts a job); GET `/recordings/{id}/transcript`; PATCH `/transcript-segments/{id}` (a correction; returns the new revision) | Starting one is behind the `TRANSCRIPTION` flag (D4) and the learner's `transcription` consent |
| Questions | GET `/questions/{item_id}`; GET `/question-sets?pick=&count=&module=&level=` | One question by its id, and a short set to work through (Step 11) |
| Drills | GET `/drills/{module_id}/{ref}`; GET `/drill-sets?module=&pick=&count=&level=` | One drill by its id or number, and a short set from one module (Step 12) |
| Attempts | POST `/modules/{id}/items/{item_id}/attempts`; GET `/modules/{id}/items/{item_id}/attempts`; GET `/attempts/{id}` | The learner rates it and ticks the points covered; from Step 15 the rule engine also checks it as soon as it is saved |
| Interview simulator | GET `/sessions/{id}/interview` | The rules, the interviewer's lines and the key idea for a session with mode `simulator` (Step 13) |
| Review | POST `/sessions/{id}/evaluate` (202 Accepted); GET `/sessions/{id}/review`; POST `/findings/{id}/dispute` | Owner only. Finishing a session asks for its feedback by itself; `status` says how far it is (Step 15) |
| Jobs | GET `/jobs/{id}` | Only the owner of the job can see it. Not built in Step 14: a recording's own `status` says how far its job is |
| Dashboard | GET `/dashboard/summary`; GET `/dashboard/activity?from=&to=`; GET `/dashboard/skills`; GET `/dashboard/review-queue`; GET `/dashboard/recommendations` | The learner's own only; never kept by a shared cache (Step 17) |
| Reports | POST `/audio/{asset_id}/report` | Signed-in learners, 20 an hour. A second report while the first is open replaces it (Step 18) |
| Admin (role `admin`) | GET `/admin/overview`; GET `/admin/content/releases`; POST `/admin/content/releases/{id}/activate`; GET `/admin/content/releases/{id}/modules`, `/items`, `/modules/{id}/items/{id}`, `/problems`, `/problems/{id}`; GET `/admin/clips?category=&group=&speaker=&stt=&review=&needs_listening=&q=`; GET `/admin/clips/filters`; GET `/admin/clips/export`; PATCH `/admin/clips/{id}` (status, note); GET `/admin/clip-reports`; PATCH `/admin/clip-reports/{asset_id}`; GET `/admin/budget`; GET `/admin/users`; PATCH `/admin/users/{id}` (suspend, role); POST `/admin/users/{id}/resend-verification`; GET `/admin/sessions/stats`; GET `/admin/disputes`; PATCH `/admin/disputes/{id}`; GET `/admin/jobs`; POST `/admin/jobs/{id}/retry` and `/cancel`; GET/PATCH `/admin/flags`; GET `/admin/audit` | Every change writes to `audit_log` (Step 18) |

---

## 7. Website pages

| Route | Page | Main contents |
|---|---|---|
| `/` | Landing | What ThinkTrace is, the three ways to use it (Learn, Practise, Review), a short demo replay as text and animation, sign-up. No claims about hiring outcomes. |
| `/about`, `/privacy`, `/terms`, `/accessibility` | Static pages | Drafts for the owner to review (Step 21) |
| `/signup`, `/login`, `/google`, `/verify`, `/reset`, `/reset/confirm` | Account | |
| `/onboarding` | First run | Goals, daily minutes, microphone check (optional), and a choice between text-only and speaking |
| `/dashboard` | Learner dashboard | Section 8.1 |
| `/learn` | Learn hub | Course chapters, AlgoHear lessons, worked and contrast interviews |
| `/learn/course/:id`, `/learn/algohear/:id`, `/learn/interviews/:id` | Lesson player | Turn-by-turn text with speaker labels, audio when allowed, captions, code panel, pause and repeat, "try it" exercise, mark as complete |
| `/practice` | Problem catalog | Filter by topic, difficulty and mode; progress badges |
| `/practice/:problemId/setup` | Setup | Mode (practice, explain-only, debug), microphone or text, timer, hint level, consent for recording |
| `/practice/session/:sessionId` | Practice room | Problem pane, Monaco editor, run and submit, test results, notes box, interviewer prompt captions, mic indicator, timer, save status, end-session dialog |
| `/practice/session/:sessionId/processing` | Processing | Saving, transcribing and evaluating progress, retry, "continue without transcript" |
| `/review/:sessionId` | Review and replay | Section 7.1 |
| `/questions` | Question hub | Knowledge (6 subjects), resume, behavioural, system design |
| `/questions/:moduleId` | Question list | Level filter, search, progress, "practise 5 at random", "due for review" |
| `/questions/item/:itemId` | Answer a question | Hear or read the question, answer by typing or recording, a timer, then reveal the key points, tick the ones covered, see common mistakes and follow-ups, and rate confidence |
| `/drills` | Drill hub | Exercises, gym, interruptions, pressure, debugging, code review, consistency, solution studio |
| `/drills/:moduleId` | Drill list | The same filters, search and sets as the question list |
| `/drills/:moduleId/:itemId` | Drill player | A layout for each kind (section 7.2) |
| `/simulator` | Interview simulator | A full mock interview driven by `simulator/policy.json`: stages, the hint ladder and interviewer-bank clips, with the editor alongside |
| `/demos`, `/demos/:id` | Replay library | The 35 demo replays |
| `/history` | My sessions and attempts | Search, filter, open, export, delete (with confirmation) |
| `/settings` | Settings | Audio, captions, text-only, theme, editor, keyboard, data export, delete account |
| `/admin/*` | Admin dashboard | Section 8.2 (admins only) |

### 7.1 Review and replay page

- A timeline across the top shows speech, code edits, test runs, interviewer prompts and markers.
- Selecting a point shows the code at that moment, the transcript line and the test results.
- The audio player is synchronised with the timeline. If audio is unavailable, the transcript plays as captions.
- Findings are grouped by rubric criterion. Each shows a rating or "not observed", an evidence quote with a "jump to" link, the code revision, an explanation and a suggested drill.
- Each finding has a dispute button that asks for a reason.
- A side-by-side "compare with worked example" link points to the matching worked interview or demo.

### 7.2 Drill layouts

| Kind | Layout |
|---|---|
| exercise (verbal) | Prompt, answer box or recorder, hint, then reveal the model answer and a required-concept checklist |
| gym | Countdown timer (`time_limit_s`), focus tags, answer, then the model answer and the five criteria (structure, precision, evidence, concision, honesty) |
| interruptions | Context ("when"), the interviewer's interruption, the learner's recovery, then the model recovery and the principle behind it |
| pressure | The scenario and what changes, the learner's reasoning, then the expected reasoning, alternatives, model response and coaching |
| debugging | Buggy code in a read-only editor plus an editable copy, run the cases, explain the root cause, then reveal the explanation and fix |
| code_review | The submission, the learner's findings (typed list), then the expected findings by kind and the improved version |
| consistency | A claim and the code: the learner labels them consistent or inconsistent and explains, then the evidence and explanation are revealed |
| studio | The deciding question, the learner's choice of approach with a reason, then each approach's trade-offs and the summary |

### 7.3 Design system

Tailwind with design tokens for colour, spacing and type, light and dark themes.

Components:
- Button, Link, Input, Textarea, Select, Checkbox, Radio, Tabs, Dialog, Toast, Tooltip;
- PageHeader, RowLink with the list rows in `styles.ts`, Card, Badge, ProgressRing, ProgressBar, Timeline, AudioPlayer (captions, speed, keyboard), Recorder (level meter, consent);
- CodeEditor (Monaco wrapper), TestResults, EmptyState, ErrorState, Skeleton, Pagination, SearchBox.

Rules:
- All components are keyboard-accessible and have Testing Library tests.

---

## 8. Dashboards

### 8.1 Learner dashboard (`/dashboard`)

| Panel | Contents | Data |
|---|---|---|
| Today | Today's goal against minutes done, a "continue where you left off" card, and 3 suggested items | `daily_activity`, the latest unfinished session or lesson, recommendations |
| Streak and activity | Current and best streak; a 12-week activity heatmap | `daily_activity` |
| Progress by area | One ring each for Learn, Problems, Knowledge (per subject), Resume, Behavioural, System design and Drills: done out of total | `item_progress`, `lesson_progress`, counts from `content_items` |
| Due for review | Questions whose `next_review_at` has passed | `item_progress` |
| Communication skills | For each rubric criterion (clarifying, approach, correctness, complexity, testing, communication), the trend of ratings across recent sessions, including "not observed" counts. Shown as practice feedback, not a score of the person. | `findings` |
| Problems | Solved, attempted and untouched, by topic and difficulty | `practice_sessions`, `runs` |
| Recent activity | The last 10 sessions and attempts, with links to review | |
| Recommendations | Rule-based: weakest criterion leads to a drill for it, overdue reviews, the next course chapter, an untouched topic | `services/recommendations.py`, deterministic and explained ("because…") |

### 8.2 Admin dashboard (`/admin`)

| Page | Contents |
|---|---|
| Overview | Users (total, new in the last 7 days, active), sessions and attempts per day, failed jobs, open clip reports, the active content release, feature flags |
| Content | Releases (stage, diff the counts, activate, roll back); browse modules and items with their JSON; problems with tests and rubrics; review status from the content files |
| Audio clips | Browse all 2,282 clips by category, group, speaker and status. Play a clip (admins always can), with the script text beside it. Set `owner_review` to `ok` or `retake_wanted` and add a note. The "Needs listening" filter starts with the five flagged clips. The flagged list can be exported as JSON for the audio pipeline. The website never calls ElevenLabs. |
| Clip reports | Learner reports, grouped by clip, with resolve or dismiss |
| Budget (read-only) | Imported from `content/audio/expansion/inventory.json` and `AUDIO_EXPANSION_STATUS.md` at release time: cap, used, reserve, credits per category. Never calls the provider. |
| Users | Search, view (no answers or recordings unless the user shared them), suspend, change role, resend verification |
| Sessions and attempts | Aggregate statistics only: counts, completion rate, average duration, feedback distribution |
| Jobs | Queue state, failures with safe error codes, retry, cancel |
| Flags | Turn `AUDIO_PUBLIC`, `TRANSCRIPTION`, `SIGNUP_MODE` and maintenance mode on or off |
| Audit log | Filterable list of admin and security events |

Admins cannot read learners' answers, recordings or transcripts. That is a privacy rule enforced in the API, not only hidden in the UI.

---

## 9. Cross-cutting requirements

**Security:**
- Passwords are hashed with argon2id.
- Session tokens are random 256-bit values, stored as hashes.
- Cookies are httpOnly, Secure and SameSite=Lax; CSRF tokens are required for changes.
- Rate limits: login 5 per minute per IP and email; register 3 per hour per IP; uploads per user.
- Content Security Policy (allowing the Pyodide CDN, or self-hosting it), HSTS, no wildcard CORS.
- Every request is validated by Pydantic, with size limits.
- Signed URLs for all files.
- Dependency scanning in CI.

**Privacy:**
- Recording only with explicit consent, and recording can stop at any time.
- Users can export and delete all their data.
- Recordings are kept until the user deletes them, or for 180 days if a policy is set (D8).
- No third-party trackers.
- Admins cannot see private answers.

**Reliability:**
- Session events are written to an IndexedDB outbox first, then sent in batches with retries, so a refresh loses nothing.
- Every write is idempotent.
- Jobs retry with backoff.
- Database backups through the managed provider; a restore is rehearsed before launch.

**Performance budgets:**
- Landing page under 150 KB of JavaScript (gzip). The app shell loads lazily; Monaco and Pyodide load only on pages that need them.
- API p95 under 200 ms for reads.
- Catalog pages are paginated.

**Accessibility:** section 2, rule 10.
- axe checks in every Playwright test.
- A manual VoiceOver and keyboard check per major page before launch.

**Observability:**
- Structured JSON logs with a request ID.
- An error tracker without PII (optional, D6).
- `/health` for uptime checks.

**Content updates:** the owner changes `content/` in git, then runs `thinktrace-api import-content` to create a staged release, then activates it on the admin dashboard. Sessions keep their release ID, so old reviews still make sense.

---

## 10. Build steps

Each step is one focused piece of work. The order respects dependencies. Steps 1 to 9 give a working site you can sign up to and practise problems on. Later steps add each module, the dashboards and launch.

| Step | Title | Depends on |
|---|---|---|
| 0 | Prepare the repository and local infrastructure | none |
| 1 | Backend skeleton | 0 |
| 2 | Database models and migrations | 1 |
| 3 | Content importer | 2 |
| 4 | Content and audio read API | 3 |
| 5 | Accounts and authentication | 2 |
| 6 | Frontend foundation and design system | 1, 5 |
| 7 | Auth pages, onboarding and settings | 6 |
| 8 | In-browser Python runner | 6 |
| 9 | Problem catalog and practice room | 4, 7, 8 |
| 10 | Learn: course, AlgoHear and interviews | 4, 6 |
| 11 | Question modules | 4, 7 |
| 12 | Drill modules | 8, 11 |
| 13 | Interview simulator | 9 |
| 14 | Microphone recording and upload | 9, 11 |
| 15 | Rule-based feedback engine | 9, 11 |
| 16 | Review and replay | 14, 15 |
| 17 | Learner dashboard and recommendations | 11, 15 |
| 18 | Admin dashboard | 4, 5, 6 |
| 19 | Transcription jobs | 14 |
| 20 | Accessibility, responsive design and polish | 9 to 18 |
| 21 | Privacy, security hardening, export and delete | 5, 14 |
| 22 | End-to-end tests, performance and CI | all above |
| 23 | Staging, production and launch checklist | 22 + owner decisions |

---

### Step 0: Prepare the repository and local infrastructure

**Build prompt**
```text
Follow section 2 of docs/WEBSITE_BUILD_PLAN.md.
Goal: make the repo ready for the website without touching the audio pipeline.
1. Add infra/docker-compose.yml with Postgres 18 (named volume, healthcheck, port bound to
   127.0.0.1 only). Local files use a folder (STORAGE_BACKEND=local); no S3 container.
2. Create apps/api as its own Python package "thinktrace_api" managed by uv (its own
   pyproject.toml, or a uv workspace member of the root project; pick one and explain why).
   Keep the root project's tools/ and tests/ working unchanged.
3. Add .env.example entries (names only): DATABASE_URL, STORAGE_BACKEND, S3_ENDPOINT, S3_BUCKET,
   S3_ACCESS_KEY, S3_SECRET_KEY, SESSION_SECRET, WEB_ORIGIN, EMAIL_BACKEND, AUDIO_PUBLIC,
   SIGNUP_MODE, TRANSCRIPTION_ENABLED.
4. Add scripts/dev.sh that starts docker compose, the API (reload) and the web dev server.
5. Root package.json scripts: "dev", "dev:web", "db:up", "db:down"; keep existing ones.
   ("gen:api" is added in Step 6, when there is an API schema to generate from.)
6. Document setup in docs/DEVELOPMENT.md (prerequisites, first run, common problems).
Do not add application features yet.
```
**Status:** done 2026-12-17. The API is its own uv project in `apps/api` (not a workspace member), so its dependencies never touch the audio tooling's lockfile. Postgres runs on port 5433 because a local Postgres already uses 5432. MinIO is no longer on Docker Hub, so files use a local folder in development. Setup is in `docs/DEVELOPMENT.md`.

**Done when:**
- `scripts/dev.sh` brings up Postgres.
- The existing 1,142 Python tests still pass.
- `pnpm check` passes.

**Tests:** the existing suites, plus a smoke test that the compose file parses (`docker compose config`).

### Step 1: Backend skeleton

**Build prompt**
```text
Follow section 2 of docs/WEBSITE_BUILD_PLAN.md. Build the FastAPI app skeleton in apps/api.
- main.py with an app factory create_app(settings); config.py with pydantic-settings reading
  every variable from .env.example; fail fast on missing required settings.
- Middleware: request ID (header X-Request-ID, generated if absent), structured JSON logging
  (no bodies), CORS allowing only WEB_ORIGIN with credentials, security headers, body size
  limit (1 MB default).
- errors.py: the error shape {"error":{code,message,retryable,request_id}} for HTTPException,
  validation errors (422) and unexpected errors (500, no traceback in the response).
- GET /health: version, database reachable (once Step 2 exists; for now "unknown"), public flags.
- OpenAPI served at /api/docs only when ENV != production.
- A CLI entry point "thinktrace-api" (Typer) with "serve" and placeholder subcommands.
- pytest setup with an httpx AsyncClient fixture.
```
**Status:** done 2026-12-17. Notes on what was built:
- Middleware order, outermost first: request ID and access log, security headers, CORS, host check, body limit, then a catch-all for unexpected errors. CORS sits outside the host check and body limit, so the browser can read those errors too.
- The host check (`ALLOWED_HOSTS`) answers in the standard error shape.
- Validation errors add a `fields` list of `{location, message}`, and never echo what was sent.
- Staging and production refuse to start without the settings they need.
- The CLI has `serve` and `show-config` (secrets hidden). There are no placeholder commands; later steps add theirs.

**Done when:** the health endpoint and error-shape tests pass, ruff and mypy (strict) are clean, and `thinktrace-api serve` runs.

**Tests:**
- the health response;
- 404 and 422 return the error shape;
- the request ID is echoed;
- CORS rejects other origins;
- oversized bodies get 413.

### Step 2: Database models and migrations

**Build prompt**
```text
Follow section 2. Implement every table in section 5 of docs/WEBSITE_BUILD_PLAN.md with
SQLAlchemy 2 typed models (models/<area>.py) and one Alembic baseline migration.
- db.py: async engine (psycopg 3), session dependency, transaction helper, naming convention
  for constraints.
- Use UUID primary keys (uuid7 if the library supports it, else uuid4), timestamptz, JSONB,
  citext for email (create the extension in the migration), text[] for topics, tsvector for
  content_items.search with a GIN index.
- Add every unique constraint, foreign key (ON DELETE CASCADE from users), check constraint
  (ratings 0..3, enums) and index named in section 5.
- Test database: a pytest fixture that creates a fresh schema per test session against the
  docker Postgres and wraps each test in a rolled-back transaction.
- thinktrace-api db upgrade / db downgrade commands.
```
**Status:** done 2026-12-17. 37 tables in one baseline migration (`0001`), generated from the models and reviewed. The schema notes in section 5 list how the tables differ from the first draft.
- **UUIDs:** ids are UUID version 7 from a small local function, since Python 3.12 has no `uuid.uuid7`.
- **Tests:** they run against a fresh `thinktrace_test` database, with each test rolled back. They skip without Postgres, and fail instead when `REQUIRE_DB_TESTS=1`.
- **`pnpm dev`:** applies migrations and uses the Docker database when `DATABASE_URL` is unset.
- **`/health`:** answers 503 with `"status": "degraded"` when the database is configured but down.

**Done when:**
- `alembic upgrade head` and `alembic downgrade base` both work.
- The model and migration autogenerate diff is empty.

**Tests:**
- constraints reject bad data: a duplicate (session_id, seq), a rating of 4, an unknown enum value;
- deleting a user cascades.

### Step 3: Content importer

**Build prompt**
```text
Follow section 2. Build thinktrace-api import-content [--activate] that reads content/ and
creates a content release (section 5.1, 5.1.1).
- One loader per source in content_import/, each returning validated Pydantic models; reuse
  the field names already in the JSON (do not rename content files).
- Problems: problem.json + tests.json (cases with kind "example" are visible, 49 in all;
  cases with kind "edge" are hidden until submit, 160 in all) + rubric.json. Do not import reference.py
  into any public field.
- Course, AlgoHear and interview modules come from content/audio/scripts by category;
  store turns (speaker, text, clip id) in content_items.body.
- audio_groups and audio_clips from content/audio/scripts and content/audio/manifest.json;
  stt_status from docs/automation/TRANSCRIPT_VERIFICATION.json; storage_key from the
  asset id and sha256. Do not upload audio in this step.
- Build content_items.search from title + question/prompt text + key points.
- Idempotent: same git commit + content hash = no new release. Print counts per module and
  compare them with section 3 of the plan; fail if any source fails validation.
- Separate command thinktrace-api upload-audio --from private/audio that uploads MP3s to
  the bucket (private ACL), skipping ones whose sha256 already exists. It must never run in CI.
```
**Status:** done 2026-12-17. The real import gives every count in section 3: 30 problems, 209 tests (49 visible, 160 hidden), 21 modules, 856 items, 267 audio groups, 2,227 clips and 35 replay demos. On 2026-12-18 the system design and behavioural modules grew, and the import now gives 890 items, 272 audio groups and 2,282 clips; `apps/api/tests/test_content_loaders.py` pins the new counts. Notes on what was built:
- **Commands:**
  - `import-content` validates every file first and lists every problem with its file and item, then writes nothing.
  - `--dry-run` validates and prints counts without a database, so CI can run it.
  - The same content (by content hash) reuses its release; `--activate` retires the old active release in the same transaction.
- **Modules:** 21 modules: the six knowledge files are a module each (`os`, `concurrency`, `databases`, `networking`, `oop`, `testing`), and the rest follow section 5.1.1. Module ids use dashes (`system-design`, `code-review`).
- **Derived fields in `body`:** a few keys the files do not spell out are added:
  - each script turn gets `clip_id`;
  - exercises get `set` and `audio`; coaching lines get `audio`;
  - debugging challenges get `buggy_code`, `fixed_code` and their `audio_clips`;
  - consistency scenarios get `code_source`.
- **Audio:**
  - Every item links to its audio group.
  - Storage keys are `audio/<asset id>.<sha256>.mp3`.
  - `stt_status` is used only when the check heard the clip's current file. 4 clips were re-recorded after their check, so 1,517 of the 1,521 checks apply.
- **Search:** `search` weights the title as A and the main text and key points as B (English configuration).
- **`upload-audio`:**
  - It checks each file against the manifest's sha256 and skips keys already stored.
  - It asks before writing to a bucket, and refuses to run when `CI` is set.
  - Into local storage it copied all 2,227 clips, and a second run skipped them all.
- **S3:** the adapter uses boto3 and is tested against moto's mocked S3. Objects are written without an ACL, so a private bucket keeps them private.
- **Hidden data:** `reference.py` is never opened, and a test checks that no reference function body appears in the problem rows.

**Done when:**
- The import produces the counts in section 3: 30 problems, 287 knowledge questions, 40 resume prompts, 2,227 clips, and the rest.
- Running the import twice creates one release.
- `upload-audio` works with the local storage backend, and the S3 adapter passes tests against a mocked S3.

**Tests:**
- each loader runs on the real content files;
- a broken fixture file fails with a clear message;
- the importer is idempotent;
- no field contains `reference.py` code.

### Step 4: Content and audio read API

**Build prompt**
```text
Follow section 2. Implement the read-only routes in section 6 for Catalog, Problems, Learn,
Replay demos, Search and Audio, against the active release.
- Pagination: ?page=&page_size= (max 50) with total count.
- GET /problems/{id} returns statement, signature, starter code, visible tests, hints
  (hints are returned in order; the client reveals them one at a time).
- GET /problems/{id}/judge-bundle requires an active practice session for that problem.
- GET /audio/{asset_id}: 302 to a 5-minute signed URL if allowed, else 403 with code
  "audio_unavailable". Allowed = user is admin, or flag AUDIO_PUBLIC is on, or the user is
  on the tester allow-list. Log no URLs.
- Search: Postgres full-text over content_items with ranking; return module, title, snippet.
- Cache headers: content responses are public for 5 minutes, keyed by release id (ETag).
```
**Status:** done 2026-12-17. Every route in the build prompt answers against the active release, and the real content passes through all of them: 20 modules (coaching is hidden), 831 items, 30 problems with 49 visible and 160 hidden tests, 136 lessons and 35 demos. Reads take 8 to 16 ms on the local database. Notes on what was built:
- **Who is asking:** routes depend on a `Viewer` (`viewer.py`). Until Step 5 every request is anonymous; Step 5 replaces `get_viewer` with the cookie lookup. Tests stand in signed-in users and admins.
- **Routes that differ from section 6:**
  - An item is `/modules/{module_id}/items/{item_id}`, not `/items/{id}`, because slugs repeat across modules. The Attempts routes in section 6 now follow the same path.
  - The judge bundle takes `?session_id=` and returns the tests of the release the session started on, not the active one. Only an `active` session of the caller's, for that problem, opens it (401 signed out, 403 `no_active_session` otherwise).
  - POST `/lessons/{id}/progress` is a write that needs sign-in, so it moves to Step 10.
- **Problem brief:** `GET /problems/{id}` returns the statement, signature, starter code, assumptions, the visible examples, the number of hidden tests and the hints sorted by level. Approaches, the correctness argument, edge cases and common mistakes are left out; Step 16 decides when the review shows them.
- **Search:** `websearch_to_tsquery` accepts any text. Hits are ranked with `ts_rank`; each snippet is a list of `{text, match}` parts, so the client never renders server HTML. List routes also accept `q`, which matches indexed words or part of the title.
- **Caching:**
  - Anonymous content responses are `public, max-age=300` with an ETag of the release id and API version, so a new release or a new API version changes it. A matching `If-None-Match` gets 304 before the content is read.
  - Signed-in responses include progress, so they are `private, no-cache` with no ETag. Every content response carries `X-Content-Release`.
- **Audio:**
  - Allowed for admins, for everyone while `AUDIO_PUBLIC` is on, and for the e-mail addresses in the `AUDIO_TESTERS` flag. A `feature_flags` row overrides the environment default, and `/health` now shows the stored switches (never the tester list).
  - With a bucket the link is presigned. With local storage it is an HMAC-signed link to the API's own `/api/v1/storage/{key}`, which serves the file with range requests. The signing key is derived from `SESSION_SECRET`. That route is left out of the OpenAPI schema and answers 404 when a bucket is in use.
  - Links are never logged: the access log records the path only, and a test checks the log.
- **Not in Step 4:** whether audio is allowed is not part of content responses (they are cached publicly). The client tries `/audio` and falls back to captions on 403; `/auth/me` gives the answer since Step 5.

**Done when:** every route has tests, including permissions for audio and the judge bundle, and the generated OpenAPI schema lists them.

**Tests:**
- pagination limits;
- 404s;
- the ETag changes after a new release is activated;
- audio returns 403 when the flag is off and 302 for an admin.

### Step 5: Accounts and authentication

**Build prompt**
```text
Follow section 2. Implement section 5.2 tables' behaviour and the Auth and Account routes.
- Register (email, password >= 12 chars, display name, accepted terms version) respecting
  SIGNUP_MODE (open / invite / closed). Login sets the session cookie; logout revokes it.
- Sessions: random 32-byte token, store SHA-256 only, 30-day sliding expiry, revoke all on
  password reset. current_user dependency; require_admin dependency.
- CSRF: GET /auth/csrf sets a readable csrf cookie; mutating requests must send the same
  value in X-CSRF-Token.
- Email verification and password reset with single-use hashed tokens (30 minutes) through an
  email adapter (console backend in dev, provider backend chosen in D6 later).
- Rate limits (in Postgres or in-memory per process for now, documented): login, register,
  reset.
- First admin: thinktrace-api create-admin --email (prompts for password; never via HTTP).
- Audit log entries for login success/failure (no passwords), password reset, role changes.
```
**Done when:** the full flow works through the API: register, verify, log in, `/auth/me`, log out, reset password.

**Tests:**
- wrong password;
- rate limit reached;
- an expired or reused token;
- CSRF missing;
- a suspended user;
- invite mode;
- a non-admin is blocked from `/admin`.

**Status:** done 2026-12-17. The whole flow works through the API, in tests and against a real server: register, verify, log in, `/auth/me`, log out, reset the password. Notes on what was built:
- **Passwords:** argon2id with the library's default parameters (`auth/passwords.py`), hashed in a worker thread. A hash with outdated parameters is upgraded at the next sign-in. An unknown e-mail is checked against a dummy hash, so it takes as long as a wrong password, and both get the same 401 `invalid_credentials`.
- **Sessions:**
  - The cookie holds a random 32-byte token; `auth_sessions` stores only its SHA-256, a keyed hash of the IP address and the user agent.
  - A session lasts 30 days (`SESSION_DAYS`) from its last use. The expiry moves forward at most once an hour, so reads do not write on every request.
  - Signing in replaces the browser's old session. Logging out revokes the session; a password reset or a suspension revokes all of them.
  - The cookie is `HttpOnly`, `SameSite=Lax` and, over https, `Secure` with the `__Host-` prefix (`COOKIE_SECURE`, on by default in staging and production).
  - `get_viewer` reads the cookie; `SignedIn` and `Admin` (in `viewer.py`) are the current-user and admin dependencies.
- **CSRF:** every POST, PUT, PATCH and DELETE under `/api/v1` needs `X-CSRF-Token`, equal to the `tt_csrf` cookie and signed by the server. GET `/auth/csrf` also returns the token in its body, because the web app cannot read the API's cookie when the two run on different hosts. A request whose `Origin` is not `WEB_ORIGIN` is refused.
- **E-mail tokens:** single use, 30 minutes, stored as SHA-256. A new token cancels the user's older ones of the same kind. Links carry the token after `#`, so it never reaches a server log. The reset link also confirms the address. `POST /auth/request-verification` sends a new link.
- **E-mail:** the `console` backend writes each e-mail as a text file to `EMAIL_OUTBOX_DIR` (`.local/outbox`). The `provider` backend fails with a clear error until D6 chooses one; the request that sends the e-mail still succeeds. E-mails are sent after the response, and the log names the file, never the link.
- **Rate limits:** counted in Postgres (`rate_limits`, migration `0003`), so every API process shares them. Fixed windows, keyed by HMACs of the IP address, e-mail or user id:
  - sign-in: 5 a minute per IP and 5 per e-mail;
  - sign-up: 3 an hour per IP;
  - reset e-mails: 3 an hour per e-mail and 10 per IP;
  - token checks: 10 a minute per IP; new verification links: 3 an hour per user; account deletion: 5 an hour per user.

  Every attempt counts, successful sign-ins included. Many learners behind one shared address (a college lab) could reach the per-IP sign-in limit; review this before launch. A 429 carries `Retry-After`.
- **Sign-up modes:** `SIGNUP_MODE` (or its `feature_flags` row) is `open`, `invite` or `closed`. Invite codes come from `thinktrace-api create-invite`: shown once, stored as a hash, limited in uses and days. Registering records consent to the terms and privacy notice at `terms_version` and creates the settings row. An e-mail already in use gets 409 `email_taken`.
- **Admins:** `thinktrace-api create-admin --email` asks for the password twice on the terminal (never an argument). It promotes an existing account without changing its password. There is no HTTP route that makes an admin. Step 5 adds GET `/admin/users` and PATCH `/admin/users/{id}` (role, suspend); admins cannot change their own role or status. Step 18 builds the rest of the Admin API.
- **Audit log:** registration, sign-in, failed sign-in (with the reason; an unknown e-mail is stored as a keyed hash), logout, verification, reset request, password reset, consent changes, role changes, suspension, admin creation, invites and account deletion. Entries never hold passwords, tokens or plain e-mail addresses.
- **Account:** GET/PATCH `/me/settings`; GET/POST `/me/consents` (recording and transcription can be withdrawn; terms and privacy cannot, short of deleting the account); DELETE `/me` with the password. Deletion removes every row the user owns and unlinks their audit entries, keeping an anonymous `account.deleted` entry. Export, and deleting stored files once recordings exist, are Step 21.
- **Audio testers** must have a verified address, because anyone could sign up with a listed address before its owner does. `/auth/me` says whether audio plays for the user (`can_play_audio`).

### Step 6: Frontend foundation and design system

**Build prompt**
```text
Follow section 2. In apps/web add React Router, TanStack Query, Zustand, Tailwind and the
design system in section 7.3.
- app/: router with lazy routes for every page in section 7 (placeholders for now), layout
  with header (logo, nav: Dashboard, Learn, Practice, Questions, Drills, History), user menu,
  footer, skip link, error boundary, 404 page, toast region.
- lib/api: fetch wrapper that sends credentials and the CSRF header, maps the error shape to
  typed errors, and a generated client from the API's OpenAPI schema (pnpm gen:api).
- Auth context: load /auth/me once, protected route wrapper, admin route wrapper.
- Theme (light/dark/system) and reduced-motion support from user settings.
- components/ui: every component in section 7.3 with Testing Library tests and keyboard tests.
Keep the existing health check visible in a "System status" footer link.
```
**Done when:**
- All routes render placeholders inside the layout.
- Component tests pass.
- Lighthouse accessibility score of 100 on the layout.
- `pnpm build` passes.

**Tests:** components, the router guards (redirect to `/login`), and API error mapping.

**Status:** done 2026-12-17. Every route in section 7 renders inside the layout, the component tests pass, Lighthouse gives accessibility 100 on the layout, and `pnpm build` passes. Notes on what was built:
- **Packages (exact versions):** React Router 8.5.5, TanStack Query 5.108.8, Zustand 5.1.0, Tailwind 4.3.5, openapi-fetch 0.17.0 with openapi-typescript 7.13.0, Monaco 0.58.0, and self-hosted fonts from Fontsource (Recursive and Schibsted Grotesk, Latin only, about 250 kB in all).
- **Design system:**
  - The tokens live in `src/styles/index.css`. They are CSS variables for a light and a dark theme, mapped to Tailwind colours (`paper`, `surface`, `ink`, `graphite`, `pen`, `mark`, `ok`, `bad`, `warn` and others); every text and background pair meets WCAG AA.
  - The look was redone on 22 December 2026. From back to front there are three quiet shades: `base` (the window), `paper` (the panel a page sits in) and `surface` (a card on it). Blue is for what to press, amber for what to look at. The front page and the account forms have a floating menu, the practice room a bar at the top, and every other page a menu down the side from 1280 px (`layout` in `app/handle.ts`). Lists of things to work through are sheets, one row each with its state at the end (`Sheet`). The replay panels carry the class `studio`, which sets the dark values again, so they are dark in both themes.
  - Two sets of drawings, both plain SVG in the code: `SectionArt` for the top of each section, made of voice bars, lines of code and test marks, and `GlyphTile` for each problem and subject. A problem's drawing comes from its topics (`features/practice/glyph.ts`).
  - Headings and body text use Schibsted Grotesk, and code uses Recursive Mono (since the design review of 19 December 2026; headings used Recursive's casual style before). One focus style is used everywhere: a 3 px ring in the pen colour.
  - The logo and the progress ring are a pen trace. The replays show speech as the bars of a sound recording. The bars are a picture, not a measurement (`lib/voice.ts`).
- **Components** (`src/components/ui`): Button, links (`TextLink`, `ExternalLink`, `ButtonLink`), Input, Textarea, Select, Checkbox, RadioGroup, Tabs, Dialog (native `<dialog>`), Toast, Tooltip, Card, Badge, ProgressRing, Timeline, AudioPlayer, Recorder, CodeEditor, TestResults, EmptyState, ErrorState, Skeleton, Pagination and SearchBox. Each has Testing Library tests with keyboard checks, and most run axe-core.
  - AudioPlayer never autoplays. Captions are on by default, the full transcript is one click away, and K, J and L work inside the player. With no audio (`src` null), it shows the transcript instead.
  - Recorder only draws the controls: the start button stays off until the consent box is ticked. Step 14 connects the microphone.
  - Timeline and Tabs are one tab stop each; the arrow keys, Home and End move inside them.
- **Code editor:**
  - Monaco loads only when a page shows the editor. `src/lib/monaco` bundles the editor core, a chosen set of editing features and Python, with no autocomplete.
  - A plain text area stands in while Monaco loads, if it fails, and in tests. The hint below the editor says how to leave it with the keyboard (Ctrl+M, or Ctrl+Shift+M on a Mac, makes Tab move focus).
  - A production build was checked in a browser: the editor, its highlighting and its worker all work. It adds about 3.4 MB minified (about 880 kB gzipped) in chunks loaded on demand. When Step 9 puts it on a page, Vite will warn about the chunk size; decide then whether to raise the limit for those chunks or split them further.
- **App shell** (`src/app`):
  - `routes.ts` lists 42 routes: 21 public, 11 for signed-in users and 10 for admins. Pages load on demand.
  - Pages that later steps build show a placeholder that names the step. A step builds a page by swapping the route's placeholder loader for the page's own module.
  - The layout has a skip link, a header with the main navigation (a menu button on small screens), the account menu, a footer with the "System status" link and the theme choice, and the toast region.
  - After each navigation the document title changes and keyboard focus moves to the new page's heading. Errors inside a page keep the header and footer usable. Unknown addresses get a 404 page.
  - The header fits at 320 px wide.
- **API client** (`src/lib/api`):
  - `thinktrace-api openapi --out` writes the API's OpenAPI schema; `pnpm gen:api` regenerates `openapi.json` and the typed `schema.ts` from it, and `pnpm check:api` fails if they are out of date.
  - The client sends cookies, adds the CSRF token to changes, and retries once with a fresh token if the API rejects it.
  - Failures become an `ApiError` with a `kind` (not signed in, forbidden, not found, conflict, invalid, too large, rate limited, unavailable, server, network) and the API's own message. Only network trouble, 5xx and rate limits are retried.
- **Sign-in state:**
  - `/auth/me` is asked once per page load. `RequireAuth` sends signed-out visitors to `/login?next=…`; only same-site paths are kept in `next`.
  - `RequireAdmin` tells learners plainly that the page is for admins. A failed sign-in check shows an error with a retry, not a redirect.
  - Signing out forgets the CSRF token and every cached query.
- **Theme and motion:** the choice is kept in the browser and applied before the first paint. When signed in, the saved settings (`theme`, `reduced_motion`) take over, and the footer's theme choice is saved to the account. "Same as this device" follows the operating system.
- **Checks:** 192 web tests, 336 API tests (one new, for the `openapi` command) and 1,142 root tests pass. Lighthouse accessibility scored 100 on the home page (desktop, light), a placeholder page (mobile, dark) and the 404 page.
- **Left for later:**
  - A signed-out `/auth/me` answers 401, which browsers log as a console error. This costs Lighthouse Best Practices a few points (96).
  - Layout shift is 0.096 on mobile while the sign-in check and fonts load (Step 20).
  - `robots.txt` is Step 23.
  - The home page is a first version; Step 7 finishes it.

### Step 7: Auth pages, onboarding and settings

**Build prompt**
```text
Follow section 2. Build /signup, /login, /verify, /reset, /reset/confirm, /onboarding and
/settings against the Step 5 API.
- Forms with inline validation, server error display, loading states, password visibility
  toggle, "remember me" not needed (sessions are 30 days).
- Onboarding: goal (job search, school, curiosity), daily minutes, optional microphone check
  (request permission only on click; show level meter; explain where audio goes), choose
  speaking or text-only. Saves user_settings and the recording consent if given.
- Settings: audio, captions, playback speed, text-only mode, theme, editor font size,
  keybindings, consents (revoke recording), links to export and delete (Step 21).
- Landing page "/" and static pages with placeholder copy marked TODO for the owner.
```
**Done when:** a new user can sign up, verify (with the console email in development), finish onboarding and change settings.

**Tests:** form validation, error states, and the onboarding saving its choices. Add the first Playwright test: sign up → onboarding → dashboard placeholder.

**Status:** done 2026-12-17. A new learner can sign up, finish onboarding, confirm the address from the development outbox and change settings, in the browser and in the first Playwright test. Notes on what was built:
- **API changes** (migration `0004`):
  - `user_settings` gains `goal` (job search, school or curiosity, or empty) and `onboarded_at`.
  - `POST /api/v1/me/onboarding` saves the answers (goal, daily minutes, text-only mode, time zone) in one go, grants the recording consent if it was given, and writes an `account.onboarded` audit entry. Answering again keeps the first `onboarded_at`.
  - `PATCH /me/settings` accepts `goal`.
- **Forms** (`src/lib/forms.ts`):
  - Fields are checked when they lose focus and again on submit. A failed submit shows an error summary at the top that takes focus and links to each field (the GOV.UK pattern).
  - The API's field errors (`body.<field>`) land on the matching field. A rate limit says how long to wait.
  - Password fields have a Show button that announces the change. Sign-up asks for 12 to 256 characters and refuses a password that contains the e-mail address. Sign-in has no "remember me", because sessions last 30 days.
- **Pages:**
  - `/signup` handles all three signup modes (open, invite with a code field, closed with a message), and an address that already has an account.
  - `/login` sends the learner on to the `next` page if it is on this site; otherwise to `/onboarding` until it is done, then to `/dashboard`.
  - `/verify` and `/reset/confirm` read the token from the link's `#token=`, then remove it from the address bar. A used or expired link says so and offers a new one. `/reset` always gives the same answer, so it never reveals whether an address has an account.
  - A banner asks signed-in learners with an unconfirmed address to confirm it, with a "Send a new link" button.
- **Onboarding:**
  - Asks three questions: the goal, the minutes a day, and speaking or typing.
  - The microphone check appears only for speakers and asks for the microphone only when its button is pressed. It shows a level meter, says when it can hear you, and keeps nothing: the sound is measured in the browser and dropped.
  - The recording consent is a separate, unticked box. A learner who has already onboarded sees their answers filled in.
- **Settings:**
  - Every choice saves as soon as it changes, with a "Saving…/Saved." line and a plain message if a save fails. Changes are sent one at a time, in order, so a slow answer never undoes a newer change.
  - The page covers the goal, daily minutes, time zone, audio, captions, playback speed, text-only mode, recordings (agree or stop), theme, reduced motion, editor text size and keyboard shortcuts.
  - Export and account deletion were added in Step 21.
- **Home page and information pages:**
  - The home page shows what the product does and a made-up replay of a one-minute session that the visitor can step through. It never plays by itself.
  - About, Privacy, Terms and Accessibility carry a "Draft" notice, and Privacy and Terms say they are not legal advice. Each lists what the owner must still decide under "To do for the owner".
  - The terms and recording-notice version is `2026-12-draft` (`src/lib/legal.ts`). Change it when the owner approves final wording, because consents are stored with the version.
- **Browser tests:**
  - `pnpm test:e2e` runs Playwright 1.66.0 with the installed Google Chrome. It starts its own API on port 8766, with a fresh `thinktrace_e2e` database each run, and a web server on 5174, so the development servers can keep running.
  - Every page in the test passes axe-core with WCAG 2.2 AA tags. On its first run it found a real problem: the account menu button's visible initial was not part of its accessible name (WCAG 2.5.3). The initial is now drawn by CSS.
- **Checks:**
  - 262 web tests, 340 API tests (4 new, for onboarding and the goal) and 1,142 root tests pass, and the Playwright test passes.
  - Lighthouse accessibility scored 100 on the home page and `/signup` (mobile, dark) and on `/privacy` (desktop).
- **Left for later:**
  - The information pages need the owner's wording, and Privacy and Terms need legal review before the site opens to the public.
  - The recording notice promises that recordings can be deleted. The step that first stores recordings (Step 14) must ship deletion with it.
  - The 401 console error and `robots.txt` (Step 23) still cost Lighthouse a few points, as in Step 6.

### Step 8: In-browser Python runner

**Build prompt**
```text
Follow section 2. Build lib/runner: run learner Python in a Pyodide Web Worker, never on the
server.
- Worker loads Pyodide (pinned version, self-hosted under /pyodide or a pinned CDN URL allowed
  by CSP). Expose run(code, cases, functionName, checkMode, limits) -> results.
- Judge: for each case call the function with the case input, compare using the problem's
  check mode. There are five modes: exact (24 problems), valid-pair (2), sorted-groups (2),
  unordered (1) and valid-topo (1). Port each one exactly from tools/problems.py, with tests, capture stdout (truncated to 10 KB), exceptions with line numbers.
- Limits: wall-clock timeout per run (default 5 s) enforced by terminating the worker and
  starting a fresh one; output cap; recursion limit; no network (block js/pyodide.http).
- Results: status (pass, fail, error, timeout), per-case details, elapsed_ms, runner_version.
- A "runner lab" dev page to try any problem.
Verify against content: every problem's reference.py must pass all its cases in the runner
(build a Vitest or Playwright test that loads each reference solution from a test fixture
exported by the importer; never ship reference.py to users).
```
**Done when:**
- All 30 reference solutions pass in the browser runner.
- An infinite loop times out and the next run still works.

**Tests:** each check mode, a timeout, an exception, output truncation, and blocked network access.

**Status:** done 2026-12-17. All 30 reference solutions pass all 209 of their tests in the runner in Chrome. An infinite loop times out, and the next run passes. After the audit of 2026-12-19 there are 254 tests and seven check modes: `linked-list` and `linked-cycle` give the function real nodes. Notes on what was built:
- **The runner** (`apps/web/src/lib/runner/`):
  - `createRunner()` and the `useRunner()` hook expose `run({ code, function_name, check_mode, cases, limits })`. The result has a status (`pass`, `fail`, `error`, `timeout`), one entry per case (status, answer, expected value, printed output, error, note, time), `elapsed_ms` and `runner_version` (`1+pyodide.314.0.8`). Field names match the `runs` table.
  - Each run gets a fresh Web Worker, which is stopped afterwards (ADR-007). The next worker starts loading straight away, so a run on it waits only for the code: 4 ms for a small problem. The first run of a visit takes about 1.4 s while Python loads. Two runs straight after each other cost 1.2 to 2 s each, because the second waits for its new worker.
  - The time limit (5 s by default) starts once Python has loaded, so a slow download never counts against the learner. Cases are reported as they finish, so a timeout keeps the finished cases, marks the stuck one "timeout" and the rest "not run".
- **The judge** (`harness.py`, run inside Pyodide):
  - The five check modes are copied from `tools/problems.py`. `tests/test_runner_harness.py` (93 tests, repo root) checks that both give the same answer for every test case and for many wrong answers: other orders, every index pair for valid-pair, and every order of small graphs for valid-topo. Breaking two of the copied checks on purpose made these tests fail, as they should.
  - It calls the function with a fresh copy of the input, so changing the input cannot change the check. Errors give the type, message, line and a traceback that shows only the learner's code. Printed output is kept per case, up to 10,240 characters per run.
  - An answer of `None` says the function returned nothing and points to the missing `return`. `input()` and `exit()` give plain messages. An `if __name__ == "__main__":` block does not run.
- **Limits and isolation:**
  - The recursion limit is 1,000 by default. Infinite recursion stops with a RecursionError at the right line, not a crash.
  - Importing `js`, `pyodide` (and so `pyodide.http`), `pyodide_js` or `micropip` fails with "your code runs without access to the network or the page". `urllib` and `socket` cannot reach any host.
  - The worker deletes `fetch`, `XMLHttpRequest`, `WebSocket`, `EventSource`, `WebTransport`, `importScripts` and `Worker` before any learner code runs. Code that reaches JavaScript some other way finds them all undefined; a browser test checks this.
  - **Closed in Step 21:** a module worker cannot remove dynamic `import()`. The Content-Security-Policy closes it: the worker script has its own policy header, with `script-src 'self' 'wasm-unsafe-eval'` and `connect-src 'self'`, and a browser test shows that `import()` of another origin fails.
  - There is no separate memory cap. A run that uses too much memory crashes its own worker, which reports "Python stopped" and is replaced. This was not tested with a real out-of-memory case.
- **Pyodide 314.0.8** (Python 3.14) comes from npm and is served from `/pyodide/`, with no CDN. In development a Vite plugin serves it; the build copies 13.4 MB into `dist/pyodide/` (6.3 MB with gzip). The judge also runs on Python 3.12 for the root tests.
- **The runner lab** (`/dev/runner`, development builds only):
  - It runs any code against any cases, or fills in a problem's function, check and examples from the API. It shows the whole result, including tracebacks and printed output.
  - Buttons fill in code that tests each limit. The production build contains neither the lab nor the runner yet; the practice room (Step 9) will be the first page to use it.
- **The reference check:**
  - `thinktrace-api export-judge-fixture` writes every problem's tests, in the importer's order, with the problem's `reference.py`. It refuses any place inside the repository except `.local/`. The importer itself still never reads `reference.py`, and nothing in `dist/` contains it.
  - `e2e/runner.spec.ts` exports the fixture and runs every reference in the browser. It also checks the timeout and the next run, errors, truncation, recursion, network blocking, a wrong answer for each check mode, and the lab page with axe.
- **Other changes:**
  - `TestResults` gains a "Not run" status and shows printed output.
  - The Playwright web server passes `--bypass-lock` and uses its own Vite cache, because Vite 8 refuses a second dev server for the same project.
- **Checks:** 288 web tests, 349 API tests (9 new, for the fixture export) and 1,235 root tests (93 new) pass. All 10 Playwright tests pass in Chrome, the runner's 9 among them, taking 1.6 minutes in all.
- **Left for later:**
  - The Content-Security-Policy described above (done in Step 21).
  - The two-runs-in-a-row wait: if it bothers learners in the practice room, keep two workers warm.

### Step 9: Problem catalog and practice room

**Build prompt**
```text
Follow section 2. Build /practice, /practice/:id/setup and /practice/session/:id plus the
Sessions API (section 6) and event storage (section 5.3).
- Catalog: filters (topic, difficulty, mode), search, progress badges, estimated time.
- Setup: mode, text or mic (mic only records from Step 14; show "coming soon" until then),
  timer on/off, hint level, consent notice. POST /sessions creates the session.
- Practice room: resizable panes (problem / editor / tests+notes), Monaco with Python, run
  visible tests, submit (runs all tests from the judge bundle), hints revealed one at a time
  (event logged), notes box, timer, save indicator, end-session dialog.
- Event recorder: monotonic clock (performance.now from session start), seq numbers, event
  types from PROJECT_PLAN.md section 6.1, debounced code snapshots (500 ms, plus before run,
  submit and blur), IndexedDB outbox (Dexie), batch upload with retry and backoff, resume
  after reload with a session.gap event.
- Server: validate event types against packages/contracts JSON Schemas, idempotent batches,
  409 on conflicting duplicates, materialise code_snapshots and runs, finish moves the state
  to "recorded" (or "review_ready" when there is no recording).
```
**Done when:** a user can pick a problem, code, run, submit, reload mid-session without losing work, and finish. The session appears on `/history`.

**Tests:**
- contract tests for event batches: duplicates, gaps, conflicts and oversized events;
- the outbox survives a reload (Playwright);
- submit stores the run results.

**Status:** done 2026-12-18. In Chrome a learner can pick a problem, write code, run the examples, submit, reload mid-session without losing work (a note typed just before the reload included), and finish; the session then shows on `/history`. Notes on what was built:
- **The event contract** (`packages/contracts/`, with a `README.md`):
  - `session-events.schema.json` (JSON Schema 2020-12) defines the envelope and the ten event types used so far: `session.started`, `session.gap`, `session.submitted`, `session.ended`, `code.snapshot`, `run.requested`, `run.completed`, `run.failed`, `hint.revealed` and `candidate.note`, from PROJECT_PLAN.md section 6.1. `fixtures/session-events.json` holds valid and invalid examples.
  - The API checks every event against it (`jsonschema` 4.26.0) and refuses unknown types. The website's types are generated from it (`pnpm gen:contracts`; `pnpm check:contracts` catches a forgotten run). The API reads the schema from `packages/contracts`, so **the API's container image must include that folder (Step 23).**
- **The Sessions API** (`/api/v1/sessions`):
  - `POST` creates a session from the setup page's choices, stored in the new `practice_sessions.settings` column (migration `0005`): typing or speaking, the timer, the hint limit, and for debug sessions the challenge to start from. `GET` lists the learner's sessions, a page at a time, in progress or finished. `GET /{id}` returns the session with what a reload needs to carry on: the newest code, notes, opened hints and the last `seq`. `DELETE /{id}` removes the session and everything recorded in it.
  - `POST /{id}/events` stores up to 200 events. Sending a batch again is safe: events already stored come back as duplicates. An event that reuses a stored `seq` or id with different content is a conflict (409), and nothing in its batch is stored. Missing `seq` numbers are reported as gaps until they arrive, never filled in. Limits: 256 KiB an event (413), 20,000 events a session. `GET /{id}/events` reads the log back.
  - Each `code.snapshot` is also written to `code_snapshots` (the hash is checked; a revision saved again with other code is a 409), and each `run.completed` to `runs`. A submission must include every test in the judge bundle. `session.submitted` marks the session as submitted as soon as it is stored, so the room and the history see it at once.
  - `POST /{id}/finish` ends the session once every event up to `last_seq` has arrived (409 otherwise). With no recording before Step 14, it always goes to `review_ready`; Step 14 will send sessions with audio to `recorded`. A finished session takes no new events.
  - **Changed from the plan:** there is no `POST /runs`: runs are written from `run.completed` events, so a run is never stored apart from the log. Errors gain a `details` field (for example the conflicting `seq` numbers).
- **The catalogue** (`/practice`): search and filters for topic, difficulty and way to practise, kept in the address; progress ("In progress" with a link to continue, "Tried" or "Solved") and the estimated time on each problem. The API adds `estimated_minutes`, `modes`, `progress` and a list of topics for the filter. **Changed from the plan:** the content has no timings yet, so the estimate comes from the difficulty (15, 25 or 40 minutes).
- **Setup** (`/practice/:id/setup`): the way to practise (solve and explain, explain only, or debug, with a choice of bug when there are several), the timer, the hint limit and a notice of what is saved. Speaking, and the interview simulator, say "coming in a later update" (Step 14 and later). An open session on the same problem is offered to continue instead.
- **The practice room** (`/practice/session/:id`, a wide page):
  - Resizable panes (problem, code, tests and notes) on wide screens, stacked on narrow ones. Pane sizes are kept per browser, and "Pane sizes" buttons do the same as dragging (WCAG 2.5.7). Explain-only sessions show the problem and the explanation box only.
  - Monaco with Python; "Run examples" and "Submit" (every test from the judge bundle; hidden tests show as "Hidden test: 1 of 6"); hints opened one at a time, with focus moved to each; notes; the timer, which announces 5 minutes left, 1 minute left and time up; a save indicator; and an end-session dialog that says when nothing was submitted.
  - A session open in another tab says so instead of recording twice (Web Locks). An ended session shows as ended.
- **The recorder** (`features/practice/recorder/`):
  - Session time comes from `performance.now()`. Code is saved 500 ms after typing stops, and before a run, a submission, when the editor loses focus, when the page is hidden and at the end; notes 1 s after typing stops and when the box loses focus. Each snapshot has the next revision and a SHA-256.
  - Events go to an IndexedDB outbox (Dexie) first, then to the API in batches, retrying with a doubling wait (up to 30 s, and at once when the browser comes back online). A refusal that retrying cannot fix stops the uploads and shows "Not saved" with a "Try saving again" button; the events stay on the device.
  - **Added to the plan:** an IndexedDB write started while the page unloads can be cut off, and a browser check lost a note typed just before a reload. So when the page is hidden or closed, edits not saved yet are also copied to `localStorage` at once (`drafts.ts`) and recorded when the session next opens, unless something newer was saved after them.
  - After a reload the room restores the code, notes and hints from the server and the outbox, records a `session.gap`, and says "Welcome back". `session.ended` is written only once, even when ending is tried again.
- **History** (`/history`): every session, newest first, with its mode, time, outcome (solved, last submission, runs, hints), a filter, "Continue" or "Practise again", and delete with confirmation (which also clears what this device kept of the session). The session just finished is marked.
- **Fixed on the way:**
  - The code editor applied the page's copy of the code after each render, so a key typed between a render and the screen update was lost and the cursor jumped to the start. It now ignores the page showing back its own edits. The plain text box shown while Monaco loads now hands the focus and cursor over to it.
  - The history page's delete buttons were announced as "Deletethe session on …". The space now sits outside the hidden text.
  - The code editor's on-demand chunks set off Vite's 500 kB warning, as Step 8 expected. `vite-plugins/chunkBudget.ts` now keeps 500 kB for the app's own chunks and allows the editor's up to 2,500 kB.
  - The generator options `declarationStyle` and `readonly` in `scripts/gen-contracts.ts` do not exist in `json-schema-to-typescript` 16 and were silently ignored; they are removed, and the output is unchanged. The `scripts` folder is now type-checked.
- **Known limits:**
  - The problem pane shows the active content release, while the judge bundle uses the session's own release. They differ only for a session that spans a content release.
  - The outbox and the drafts copy stay on the device until the session finishes or is deleted. Since Step 21, signing out clears them, and asks first if something has not been sent.
  - If ending fails while offline and the learner keeps working, `session.ended` is already in the log, and later edits are recorded after it.
  - Session time does not count the time between closing the page and opening it again; the `session.gap` event records that wall-clock time.
- **Tests:**
  - API: 77 new, among them the contract tests for duplicates, gaps, conflicts and oversized events, a submission storing its run, finishing, and deleting.
  - Web: 62 new, for the recorder (outbox, uploads, retries, reload, drafts), the catalogue, setup, the room, history and the editor fixes.
  - Playwright: `e2e/practice.spec.ts` runs the whole journey in Chrome with axe on every page. It also blocks the events endpoint, edits, checks the events are waiting in IndexedDB, reloads, and sees them reach the API. The test API now imports `content/`.
- **Checks:** 350 web tests, 426 API tests and 1,235 root tests pass. All 11 Playwright tests pass in Chrome, taking 2.2 minutes; the new journey also passed 3 more times in a row.
- **Left for later:**
  - Clearing the outbox and the drafts copy at sign-out (done in Step 21).
  - Recording out loud (done in Step 14), and the simulator (done in Step 13).

### Step 10: Learn (course, AlgoHear and interviews)

**Build prompt**
```text
Follow section 2. Build /learn and the lesson player for the course (16 chapters), AlgoHear
(30 lessons) and interviews (worked, contrast, full, recovery, weak variants).
- Lesson player: turns in order with speaker labels (instructor, interviewer, candidate,
  coach, narrator), current-turn highlight, captions always available, play/pause/next/
  previous/repeat, speed control, keyboard shortcuts that do not clash with screen readers.
- Audio: fetch /audio/{asset_id}; on 403 or failure, switch to text mode automatically with a
  short notice. Never autoplay on page load.
- Code panel for interviews that have code turns or demo events.
- Exercises at the end of course chapters link to the matching drill (Step 12) or answer box.
- Progress saved to lesson_progress (resume where left off; mark complete).
```
**Done when:** every lesson opens and plays in text mode, plays audio when allowed, and saves progress.

**Tests:** player keyboard controls, the text fallback, progress saving, and an axe check.

**Status:** done 2026-12-18. All 136 lessons open in Chrome with all of their words and step through as text; audio plays clip by clip when it is allowed; and a signed-in learner's place is saved. Notes on what was built:
- **The API** (`routers/learn.py`):
  - `GET /lessons` is new: every lesson with its kind, problem, number of turns, length, whether it has code, and the learner's place. The list is short (136), so it has no pages.
  - `GET /lessons/{id}` gains `turns` (speaker, words, clip, length, whether it has audio), `code` and `runs` from the lesson's replay demo, `compare_with`, `module_kind` and `problem_title`. 25 weak interviews reuse a clip from the strong version for their first turn. The old `clips` list leaves those out; `turns` includes them.
  - `POST /lessons/{id}/progress` saves the turn the learner is on and, when asked, marks the lesson complete or takes that back. It needs sign-in and a CSRF token, and refuses a turn the lesson does not have. Marking a lesson complete twice keeps the first date. The `lesson_progress` table needed no change.
- **The Learn page** (`/learn`): three tabs, kept in the address. The course is a numbered list, AlgoHear is alphabetical, and the interviews have one row for each problem with its three versions side by side (strong answer, mistake and recovery, weak explanation) and a search. Unfinished lessons come first.
- **The lesson player** (one page for all three kinds):
  - Every turn is on the page with its speaker, and the current one is marked. The bar (previous, play, next, repeat, speed, sound, captions) sits above the turns, so the keyboard reaches it first, and stays in view while scrolling. Weak, strong and deliberately wrong examples are labelled.
  - K, J, L and R work only while focus is inside the player, and never with a modifier key or in the speed list (WCAG 2.1.4).
  - **Sound:** no clip is requested before Play. If a clip is refused or fails, the lesson says so and carries on as text from the same turn, with a button to try the audio again. When the learner cannot have audio at all, the page says so and asks for no clips.
  - **Text mode:** Play moves through the turns at speaking pace, using each clip's recorded length and the chosen speed. Each new turn is announced to screen readers, but not while a clip is playing.
  - **Settings:** speed, captions and "play audio in lessons" come from Settings. A change made in the player lasts until the page is reloaded. Captions can be hidden only while there is sound.
  - **Place:** saved 0.8 s after the learner moves to another turn, and at once when they leave. A lesson opens where they left off; a completed one opens at the start.
  - **Code panel:** the 35 interviews with a replay demo show their code from the turn it belongs to, with the recorded test result. It says that this is the finished code, not what the candidate typed.
- **Changed from the plan:** the drills do not exist until Step 12, so each chapter's exercise has an answer box now. The answer stays in this browser (`localStorage`, kept apart for each account) and is never sent.
- **Fixed on the way:**
  - On phones, the signed-out header was wider than the screen, so every page scrolled sideways: "Create account" was meant to be hidden there and was not.
  - Tabs showed a stray vertical scrollbar.
  - A practice room test assumed that no time passes between opening the page and recording the first event, and failed now and then. It now allows for the running clock.
- **Known limits:**
  - There is a short silence between clips, because each clip needs its own five-minute link.
  - Learning does not count towards `daily_activity`, which has no column for lessons (Step 17 should decide).
  - Exercise answers are only in the browser. Since Step 21, signing out asks whether to delete or keep them.
  - No one has listened to the clips in the player yet; playback was checked by machine only.
- **Tests:**
  - API: 15 new, including every real lesson's turns, lengths and code.
  - Web: 31 new, for the keyboard, sound and its failures, text mode, the saved place, the exercise box and the Learn page, with axe checks.
  - Playwright: `e2e/learn.spec.ts` has five journeys, with axe on the pages. They use a generated tone instead of the real recordings. Only one of them signs up, because the API allows three new accounts an hour from one address and the other journeys need two.
- **Checks:** 381 web tests, 441 API tests and 1,236 root tests pass, and so do all 16 Playwright tests (3.1 minutes). One real chapter was also played to the end, muted, through a temporary local API with audio switched on.
- **Left for later:** linking each exercise to its matching drill (done in Step 12).

### Step 11: Question modules

**Build prompt**
```text
Follow section 2. Build /questions, /questions/:moduleId and /questions/item/:itemId for the 6
knowledge subjects, resume, behavioural and system design, plus the Attempts API.
- Lists: level filter, search, progress status, bookmarks, "practise 5 at random", "due for
  review" (item_progress.next_review_at).
- Answer page: question text (and audio when allowed), answer by typing (recording arrives in
  Step 14), optional timer, then reveal: key points (tick the ones you covered), follow-ups,
  common mistakes, runnable example (run in the Step 8 runner) or SQL example (show query and
  expected rows; do not run SQL in the browser in v1). Resume prompts show structure and
  include/avoid lists, never an example answer (the content forbids it).
- Self-rating (0-3) plus auto-check from Step 15 when available; save the attempt; update
  item_progress with a simple SM-2 interval; update daily_activity.
```
**Done when:** a user can work through any of the 379 questions (287 knowledge, 40 resume, 32 behavioural and 20 system design), and their progress and review dates update.

**Tests:** the spaced-review intervals, saving an attempt, resume pages never showing a model answer, and running a runnable example.

**Status:** done 2026-12-18. All 379 questions open in Chrome and can be answered, checked, rated and saved; progress and review dates move with each answer. Notes on what was built:
- **The API** (`routers/questions.py`, `routers/attempts.py`, `routers/catalog.py`). No table changed.
  - `POST /modules/{id}/items/{item_id}/attempts` saves an answer, the points ticked and a rating from 0 to 3. The browser makes the attempt's id, so a request repeated after a lost reply is stored once. Saving also updates `item_progress` and `daily_activity`, in one transaction. `GET` on the same path lists your answers, and `GET /attempts/{id}` gives one; both are only for their owner.
  - `GET /questions/{item_id}` finds a question by its id alone, with its module's advice and the clips that have a file. Ids are unique across the nine question modules, and a test on the real content checks it.
  - `GET /question-sets?pick=random|due` picks up to 20 questions, from one module or all of them.
  - `PUT` and `DELETE /modules/{id}/items/{item_id}/bookmark`; `show=new|due|bookmarked` on the item list; and `GET /progress/modules` with each module's counts.
- **Spaced review** (`spaced_review.py`), a simple variant of SM-2:

  | Rating | Next review |
  |---|---|
  | 0, could not answer | Tomorrow, and later gaps grow more slowly |
  | 1, got part of it | The same gap as last time, at least 1 day |
  | 2, got most of it | 1 day, then 6, then the last gap times the item's ease (starts at 2.5) |
  | 3, could explain it well | 4 days the first time, then as for 2, with later gaps growing faster |

  No gap is longer than 180 days. Answering again before the review is due is extra practice and does not move the date, unless the rating is 0. A question is due from midnight in the learner's own time zone.
- **The pages:**
  - `/questions` lists the modules with your progress, and starts a review or five random questions. `/questions/:moduleId` has the search, the level and progress filters (kept in the address) and bookmarks. Both are open to visitors; answering needs an account.
  - The answer page takes a typed answer or one said out loud, with an optional timer that never stops the learner. "Check my answer" then shows the points to tick, common mistakes and follow-up questions, and the example. A typed answer is kept in the browser until it is saved.
  - A set of questions lives in the address (`?set=`), so a reload or the Back button keeps it.
  - Resume and behavioural questions show a clear order to answer in, what to include and what to avoid. Only system design shows one way to answer. The page leaves out an answer even if one were added to a resume question by mistake.
- **Examples:** of the 52 Python examples, 45 run in the browser. The other 7 say why they cannot: 5 start threads, 1 runs an event loop and 1 makes links between files. SQL examples show the statements and the expected rows.
- **Changed from the plan:**
  - Answers given out loud are stored as `spoken` with no text. Nothing is recorded until Step 14.
  - Drills could not be saved as attempts in this step. Step 12 added their kinds.
- **Fixed on the way:** the Python runner (Step 8) failed on any code that used `@dataclass`, a learner's own solution included, because it ran the code in a module Python could not look up. The judge's version is now 2.
- **Known limits:**
  - An unsaved typed answer is only in the browser. Since Step 21, signing out asks whether to delete or keep it.
  - The time kept for an answer is the time the page was in view, up to an hour, not the time spent speaking.
  - Playing a question's audio was tested only with a stand-in for the browser's player. No one has listened to the clips on these pages.
- **Tests:**
  - API: 44 new, including the intervals, midnight across time zones and clock changes, repeated and refused attempts, and every real question.
  - Web: 42 new, with axe checks on the pages.
  - Runner: 2 new, for dataclasses and for names not leaking between solutions.
  - Playwright: `e2e/questions.spec.ts` has five journeys, including all 379 questions and all 52 examples. It shares one account with the Learn journey, because the API allows three new accounts an hour from one address.
- **Checks:** 423 web tests, 485 API tests and 1,238 root tests pass, and so do all 21 Playwright tests.
- **Left for later:** recording an answer (Step 14) and the automatic check (Step 15; `auto_check` is stored as null).

### Step 12: Drill modules

**Build prompt**
```text
Follow section 2. Build /drills and the drill player for every layout in section 7.2:
exercises (120), gym (30), interruptions (15), pressure (57), debugging (30), code review (8),
consistency (60), solution studio (30).
- Shared shell: prompt, timer when the content has one, answer (typed now, spoken in Step 14),
  reveal step, self-rating, next item, attempts saved like Step 11.
- Debugging: buggy code read-only plus an editable copy in Monaco; run the challenge cases in
  the runner; reveal root cause and fix.
- Consistency: label consistent/inconsistent before reveal; score the label automatically.
- Code review: list findings with a kind (from finding_kinds); compare with expected findings.
```
**Done when:** every drill kind is playable from start to finish and saves attempts.

**Tests:** one end-to-end test per drill kind, plus automatic labelling for consistency.

**Status:** done 2026-12-18. All eight kinds can be played from start to finish and saved, and all 350 drills open in Chrome and can be checked. Notes on what was built:
- **The API** (`routers/drills.py`, `routers/attempts.py`):
  - `GET /drills/{module_id}/{ref}` gives one drill with its problem, the clips that have a file, and the next drill. `ref` is its id, or its number in the module counting from 1.
  - `GET /drill-sets?module=&pick=random|due` picks up to 20 drills from one module.
  - Attempts accept every drill kind. The new `attempts.response` column (migration `0006`) keeps the part of an answer that is not words: the label or approach chosen, the findings, or the code and how many cases it passed.
  - The server marks a consistency label itself and stores the result in `auto_check`. It refuses a label or approach that does not exist, and a kind of finding the content does not have.
- **The pages:**
  - `/drills` lists the eight kinds with your progress, and `/drills/:moduleId` has the same search, filters, bookmarks and sets as the questions. Both are open to visitors; answering needs an account.
  - Every drill goes the same way: read, answer out loud or in writing, "Check my answer", rate, save, next drill. An unsaved answer is kept in the browser.
  - **Exercises, interruptions and pressure** show the points to tick (interruptions have none) and one way to say it. Pressure shows what changes before the answer.
  - **Gym** has a countdown of the drill's own length. It starts only when asked and never stops the learner. The criteria the drill practises can be ticked; the others are listed.
  - **Debugging** shows the buggy code and an editable copy that runs in the browser against the drill's cases. Checking shows an input that fails, the cause and the fix. A pass count is saved only if that exact code was run.
  - **Code review** takes a list of findings, each with a kind, a comment and an optional line. The expected ones are then shown by kind, to tick, with an improved version.
  - **Consistency** asks for a label before it shows anything, then says whether it was right, with the evidence.
  - **Solution studio** asks for an approach, then shows what each one costs and when to prefer it. The choice is not marked right or wrong.
- **Course chapters:** each of the 16 chapter exercises now links to a drill on the same skill (`features/learn/chapterDrills.ts`). This was left from Step 10.
- **Shared with the questions:** the hub, the list, the rating, the saved message and the earlier answers are now the same components for both.
- **Choices to know about:**
  - Consistency drills are addressed by number, because their ids end in "buggy" or "fixed", which is the answer. The ids and the content still reach the browser, so someone who looks at the network traffic can find it, as with the questions.
  - The recorded explanation of a consistency drill describes the bug, so it is offered only with the version that has the bug.
  - Trees are written as [value, left, right], as in the content.
- **Known limits:**
  - The number of cases passed comes from the learner's browser and is not checked by the server.
  - Results of the last run stay on the page while the code is being edited.
  - No one has listened to the clips on these pages.
- **Tests:**
  - API: 31 new, including every one of the 350 real drills.
  - Web: 35 new, with axe checks on the pages.
  - Playwright: `e2e/drills.spec.ts` has 13 journeys: one for each kind, a set of five, the chapter links, a phone-sized screen, all 350 drills, and all 30 debugging challenges (the buggy code fails and the fixed code passes).
  - The shared account now signs in once and keeps its session, because the API limits how often one address may sign in.
- **Checks:** 458 web tests, 516 API tests and 1,238 root tests pass, and so do all 34 Playwright tests (9 minutes).
- **Left for later:** recording an answer (Step 14).

### Step 13: Interview simulator

**Build prompt**
```text
Follow section 2. Build /simulator: a mock interview that follows content/simulator/policy.json
(stages, events, hint ladder, rules) using the interviewer-bank clips, with the practice room
editor.
- Implement the policy as a pure state machine in TypeScript (and the same in Python for
  server-side replay checks), tested with content/simulator/fixtures.json.
- Learner signals come from buttons and editor events in v1 (e.g. "I'm stuck", "ask for a
  hint", run tests, long silence timer) and later from the transcript (Step 19).
- Interviewer prompts play as audio when allowed, always shown as captions; logged as
  interviewer.prompt.started/ended events so they appear in replay.
- The session is a normal practice session with mode "simulator".
```
**Done when:** a full simulated interview runs from start to finish, and every fixture in `fixtures.json` passes in both implementations.

**Tests:** the state machine fixtures, the hint ladder ordering, and a simulator session replaying correctly.

**Status:** done 2026-12-18. A full mock interview runs from start to finish in Chrome, with a reload in the middle, and all 60 golden interviews in `fixtures.json` pass in both implementations. Notes on what was built:
- **The rules** are a pure state machine, written twice: `apps/web/src/features/simulator/engine.ts` and `apps/api/thinktrace_api/simulator/engine.py`. The browser runs its copy, so the interviewer answers at once and works without a connection.
- **Three new events** in `packages/contracts`: `simulator.step` (the signal, the interviewer's lines, the stage and the hint level), `interviewer.prompt.started` and `interviewer.prompt.ended`. Each hint also writes `hint.revealed`.
- **The API:**
  - `POST /sessions` accepts mode `simulator`. The sessions routes do the rest, as for any practice session.
  - `GET /sessions/{id}/interview` gives the rules, the problem's follow-ups, the words of every line and the key idea, from the release the session started with.
  - Finishing replays the recorded signals through the Python rules. `result_summary.interview` says which stage it reached and whether every step follows the rules. A step that does not is kept and reported, not refused.
- **The pages:**
  - `/simulator` picks a problem ("Surprise me" is the default), keeps to 40 minutes if wanted, and offers an interview in progress.
  - The practice room has the interviewer above the problem: the stage, the conversation, the key idea after the last hint, and only the buttons the rules answer in that stage.
  - The interview and its clock start when the learner presses "Start the interview". Every line is on the page; the voice plays when audio is allowed, and can be stopped, heard again or turned off.
- **Signals from the room:** starting to code, a failed test, a fix, passing tests, two minutes of coding with nothing explained, five minutes left, and time up. After two quiet minutes the interviewer checks in, at most twice, and never with a hint.
- **Choices to know about:**
  - "I am stuck" is a button only. The policy also allows a timer for it, but guessing that someone is stuck would give hints nobody asked for.
  - Test results get an answer only in the testing stage, as in the policy.
  - "Five minutes left" moves the interview on to testing only from an earlier stage.
- **Also fixed in the practice room** (the first three were there since Step 9):
  - Leaving a session by a link and coming back showed the starting code, and saved it over the newer work. The recorder now asks the server again when the page's copy is out of date.
  - Running code that could not load (a syntax error, or no function) made a result the API refused, and nothing after it could be saved. Every test is now listed as "not run".
  - The panes stayed at their smallest height on any screen. They now use the height of the window.
  - The problem and test panes can be reached and scrolled with the keyboard.
- **Known limits:**
  - Nothing listens to the learner. The interviewer believes the buttons, so an answer is not judged.
  - Three signals need the learner's words and wait for transcripts (Step 19): naming an algorithm without a reason, stating a wrong cost, and apologising for a pause.
  - The key idea and the lines reach the browser at the start, so someone who looks at the network traffic can read them.
  - No one has listened to the interviewer's clips on this page.
- **Tests:** the golden interviews in both languages, the hint ladder, carrying on from any point, the interviewer's timers and voice, the replay check (including steps that break the rules), and two Playwright journeys in `e2e/simulator.spec.ts`.
- **Checks:** 554 web tests, 593 API tests and 1,238 root tests pass, and so do all 36 Playwright tests.
- **Left for later:** showing the interview in a replay (Step 16) and feedback on it (Step 15).

### Step 14: Microphone recording and upload

**Build prompt**
```text
Follow section 2. Build lib/recorder and the Recording API.
- Recording only after the recording consent; visible mic indicator; stop at any time.
- MediaRecorder with feature detection (webm/opus, mp4/aac fallback), 5-second chunks stored
  in IndexedDB first, uploaded with PUT /recordings/{id}/chunks/{idx} (sha256 checked,
  idempotent), finalize concatenates server-side and validates with ffprobe in a job.
- mic.segment.* and mic.chunk.stored events on the session timeline.
- Attempts (Step 11/12) can be spoken: record, play back, re-record, then submit.
- Limits: 30 minutes per recording, 2 MB per chunk, per-user storage quota (configurable).
```
**Done when:**
- A recording survives a page reload during the session and is playable after finishing.
- Spoken answers can be saved on question and drill pages.

**Tests:** chunk idempotency, a hash mismatch, quota limits, finalisation, and a browser test with a fake media stream.

**Status:** done 2026-12-18. In Chrome, a recording cut off by a reload is kept, sent and playable after the session, and spoken answers are saved on question and drill pages. Notes on what was built:
- **In the browser** (`apps/web/src/lib/recorder/`):
  - `capture.ts` makes one recording. Every five seconds a part goes into IndexedDB, and only then is it sent. It also stops when the microphone goes away, the device is full, or after 30 minutes.
  - `upload.ts` sends recordings in the background on every page: start, parts in order, finish. Each request can be repeated safely. It waits and tries again when the connection or server is down. A refusal that waiting cannot fix keeps the recording on the device, with "Try again" and "Delete it".
  - A recording that a reload or crash cut off is closed and sent when the site is next open. At most the last few seconds are lost.
- **The API** (`thinktrace_api/recordings/`, `routers/recordings.py`, migration `0007`):
  - Parts are checked against their sha256. The same part twice is fine; a different one with the same number is refused.
  - Finishing starts a job that joins the parts, checks them with `ffprobe`, and rewrites the file with `ffmpeg` without re-encoding, so players know its length and can seek.
  - Playing goes through a short-lived signed link, for the owner only.
  - Each account may keep 500 MB by default (`RECORDING_QUOTA_MB`).
- **Background jobs** (`thinktrace_api/jobs/`): a queue in Postgres, with retries and recovery of jobs whose worker died. Development runs it inside the API. Elsewhere `thinktrace-api worker` must run as well, with ffmpeg installed.
- **Three new events:** `mic.segment.started`, `mic.segment.ended` (with the reason) and `mic.chunk.stored`. The start event places the sound on the session's timeline for the replay (Step 16).
- **The pages:**
  - Practice and simulator setup ask how the learner answers: typing (the default) or microphone.
  - The room has a recording bar with the state in words, the time and the sound level. It stays in view while recording.
  - Question and drill pages can record an answer, play it back, record it again or delete it. It stays on the device until the answer is saved, and for a week at most.
  - History lists a session's recordings, to play or delete. Earlier answers show theirs. Settings shows the space used.
- **Deletion:** deleting a recording, a session or the account deletes the files too.
- **Choices to know about:**
  - Consent is asked where recording first happens, not on the setup page. The API refuses a recording without it.
  - Withdrawing consent stops new recordings. Recordings already made stay until the learner deletes them.
  - Recording never starts again by itself after a reload.
- **Known limits:**
  - Tested only in Chrome with a fake microphone. MP4 is covered by unit and API tests, but Safari and Firefox have not been tried, nor has a real microphone.
  - Recordings have no captions until transcripts exist (Step 19).
  - Nothing judges what was said; the interviewer still goes by the buttons.
  - Leaving an unfinished recording on one device and opening another does not move it. It is sent when the first device is used again.
- **Also fixed:** the recorder's clock was inside a live region, so a screen reader would have read it out every second.
- **Tests:** the job queue, every recording route and limit, and real WebM and MP4 files through ffmpeg; the capture, the device store, the uploader (lost connection, refusals, two accounts on one device); the pages with a fake microphone; and four Playwright journeys in `e2e/recording.spec.ts` that really play the sound.
- **Checks:** 591 web tests, 636 API tests and 1,238 root tests pass, and so do all 40 Playwright tests.
- **Left for later:** feedback on recordings (Step 15), replay with the code (Step 16), transcripts (Step 19), and a worker process in the deployment (Step 23).

### Step 15: Rule-based feedback engine

**Build prompt**
```text
Follow section 2. Build feedback/ in the API: deterministic evaluation (engine "rules-v1"),
no AI model.
- Practice sessions: per rubric criterion (rubric.json criteria and expected_facts), find
  evidence in notes, transcript (when present), code snapshots and runs: e.g. tests run before
  submit, edge cases from the problem tested, complexity stated, approach changed and why.
  Each finding: rating 0-3 or null ("not observed"), evidence refs (quote + t_ms, code
  revision, run id), explanation and a suggested drill item. Use coaching/feedback.json lines
  for wording.
- Attempts: match key points / required concepts / misconceptions with normalised keyword and
  synonym lists stored next to the engine (not in the content files); never claim certainty.
- Store evaluations with an input digest so the same input is not re-evaluated.
- Validate every finding references real evidence; drop any that do not.
Build a fixtures suite from content/replay/demos.json: the strong demo of each problem should
rate higher than its weak variant on the relevant criteria.
```
**Done when:**
- Evaluations exist for sessions and attempts.
- The demo-fixture checks pass.
- Every finding's evidence points at stored data.

**Tests:** the fixture comparisons, "not observed" handling, digest reuse, and an empty session.

**Status:** done 2026-12-19. Finishing a session prepares feedback in the background, and every saved answer with words is checked as it is saved. Everything a finding quotes is in the stored session or answer. Notes on what was built:
- **The engine** (`thinktrace_api/feedback/`, engine `rules-v1`) uses fixed rules and no AI model. The same input always gives the same result.
  - `matching.py` and `synonyms.py` compare words: endings are removed, words that mean the same are grouped, and a point counts when enough of its ideas are in one sentence.
  - `complexity.py` reads claims such as "linear time" or "O(n log n)" and compares them with the approaches in the problem file. Since the audit of 2026-12-19, `growth.py` parses the formula itself: a cost it cannot read is "unknown", never a guess, and a denied cost ("not O(n)") does not count.
  - `session_rules.py` has one rule for each of the six rubric criteria. `answer_rules.py` compares an answer with its item's lists.
  - `evidence.py` holds what is stored about a session. A finding may only point at something in it. Evidence that is not there is dropped, and a finding left without any becomes "not observed".
- **Ratings** are 1 to 3, or "not observed" when there is nothing to go on, which is never shown as zero. A 0 is given in one case only: the last submission passes fewer than half of the tests, and no reason was given for the approach.
- **Each finding** has its evidence (a quote with its time and code revision, or a run), an explanation, a drill to try unless the rating is 3, and a line from `coaching/feedback.json` of the same criterion and kind, as an example.
- **Routes** (`routers/review.py`, owner only):
  - GET `/sessions/{id}/review` says whether the feedback is `none`, `working`, `ready` or `failed`, and gives the findings.
  - POST `/sessions/{id}/evaluate` asks for it again. Unchanged input reuses the stored result, with its disputes.
  - POST `/findings/{id}/dispute` keeps the learner's reason. It can be changed until someone answers it.
- **Migration `0008`:** a finding's order, kind, drill module and coaching line, and when an evaluation was last used.
- **On the pages:** after saving a question or drill, "What we found in your words" shows the points that seem to be there, each with the learner's own sentence, and anything close to a common mistake. It says that it can miss points. The learner's own ticks stay what counts.
- **Choices to know about:**
  - Feedback does not change a session's status; recording uses that.
  - Personal and behavioural questions are not checked. Their lists describe a good answer, not words to look for. Gym exercises are not checked either.
  - A written review is compared only with the words of the learner's findings.
- **How well it does:**
  - On the 30 problems' strong and weak demos (180 comparisons), the strong one rates higher in 176, the same in 4, and lower in none. **The rules were adjusted on these same demos**, and the strong ones are also longer, so expect less from real sessions.
  - On the site's own model answers it finds 76% of the points. In unrelated answers it wrongly finds about 2%.
- **Known limits:**
  - It compares words, not meaning. It can miss a point said in an unusual way, and can credit a sentence that only uses the right words.
  - Speech is judged only when it has been turned into text (Step 19).
  - Nobody could answer a dispute until Step 18 added the admin pages.
- **Tests:** the matching, the synonyms and the rules; all 30 pairs of demos; the job, the routes, reuse, transcripts, ownership and deletion against a real database; the new part of the pages; and the Playwright practice journey, which now waits for its feedback and checks its evidence.
- **Checks:** 597 web tests, 751 API tests and 1,238 root tests pass, and so do all 40 Playwright tests.
- **Also fixed:** after saving, a long button label made the page wider than a phone's screen. Button labels now wrap on small screens.
- **Left for later:** the page that shows a session's feedback with its replay (Step 16), and trends over time (Step 17).

### Step 16: Review and replay

**Build prompt**
```text
Follow section 2. Build /review/:sessionId and /demos per section 7.1, reading
GET /sessions/{id}/events, /review and recordings.
- Replay projector: given events, compute the state at any t_ms (code revision, last run,
  transcript line, interviewer prompt). Pure function, unit-tested, same logic used for demos
  (content/replay/demos.json) and user sessions.
- Timeline with lanes (speech, code, runs, prompts, markers), keyboard scrubbing, audio sync.
- Findings panel with "jump to evidence" and dispute.
- Processing page for sessions still transcribing/evaluating with polling of /jobs/{id}.
```
**Done when:**
- All 35 demos replay correctly.
- A user's own session replays with code at the right times.
- Jumping to the evidence of a finding works.

**Tests:** the projector at the edges (time 0, between events, after the end), and replaying every demo end to end.

**Status:** done 2026-12-19, after steps 17 and 18. Notes on what was built:
- **One projector for both** (`apps/web/src/features/replay/`). `demoReplay` and `sessionReplay` turn the two kinds of events into the same replay, and `stateAt` gives the words, code, last test run and notes at any moment. It is a pure function. An event counts from its own millisecond on.
- **The timeline** has a lane for each kind of event, with one slider lying over all of them, so mouse, touch and keyboard use the same control. Arrow keys move five seconds. Previous and Next stop at events, and "All moments" lists every event in words.
- **Sound:** while a clip or recording covers the moment, its own position is the clock, so sound and picture cannot drift apart. In between, and without sound, time runs by itself. The learner's own recording wins over an interviewer clip at the same time.
- **Demos** (`/demos`) are open to visitors. They show the finished code at once, because that is all their content has, and the page says so.
- **The review** (`/review/:id`) shows the notes as they were at each moment. Lines that changed in the code are marked. Each piece of evidence has a button that moves the replay there and takes the focus along. A learner can say a finding is wrong, with a reason, and can change the reason until an admin has answered.
- **Ending a session** now leads to a page that waits for the recordings and the feedback, then opens the review. It asks for the session's own status; GET `/jobs/{id}` was not needed. History, the dashboard and an ended session link to the review as well.
- **Known limits:** edits less than ten seconds apart are one stop on the timeline, though the slider still shows each of them. Spoken words are not shown as text until there are transcripts (Step 19).
- **Tests:** the projector at zero, just before, at and after events, and after the end; all 35 demos at every event and a millisecond either side; the pages with accessibility checks; and Playwright journeys that replay every demo to its end, and that follow real practice, recorded and simulator sessions into their reviews.
- **Checks:** 702 web tests pass, and so do the practice, recording, simulator, dashboard and demo journeys. The API did not change. The full browser set runs again after the next steps.

### Step 17: Learner dashboard and recommendations

**Build prompt**
```text
Follow section 2. Build /dashboard (section 8.1) and the Dashboard API.
- Aggregations in SQL (no N+1), cached per user for 60 seconds.
- Streak from daily_activity in the user's timezone.
- Skills panel shows trends of finding ratings per criterion and "not observed" counts, with
  plain wording; no single overall score.
- Recommendations service: deterministic rules with an explanation string each; tests for
  every rule.
- Empty states for new users that point to onboarding steps.
```
**Done when:** the dashboard is correct for a seeded test user with known activity, and is fast (one round trip per panel or fewer).

**Tests:** the streak across time zones, recommendation rules, the empty state, and query count checks.

**Status:** done 2026-12-19, before Step 16 at the owner's request. Notes on what was built:
- **Five panels, one request each.** The number of queries stays the same however much the learner has done; a test compares an empty account with a busy one.
- **Caching** is in the browser: an answer is kept for 60 seconds, and read again after the learner saves something. The server keeps nothing, so a saved answer shows at once.
- **Days** are the learner's own, in the time zone from their settings. A streak that ended yesterday still counts, because today is not over. Finishing a lesson now counts towards the day, with the lesson's length.
- **Suggestions** (`thinktrace_api/dashboard/recommendations.py`) come from five fixed rules, in this order: reviews due, the part of explaining with the most room to improve, a part that was not observed three times in a row, the next course chapter, and a problem on a new topic. Each one says why.
- **How you explain** shows each rubric criterion over the last 10 sessions with feedback, as steps with words. "Not observed" is drawn as an empty box and never as a low step. Nothing is added up into a score.
- **In words too:** the activity calendar, the trends and the bars all have the same facts as text.
- Finished sessions linked to the history page until Step 16 added the review.
- **Tests:** streaks, three time zones, every rule, the empty account, ownership, query counts, one failing panel, accessibility checks, and a Playwright journey that answers a question and sees it on the dashboard.
- **Checks:** 612 web tests, 788 API tests and 1,238 root tests pass. The dashboard, learning and sign-up journeys pass in Chrome; the full browser set runs again after Step 18.

### Step 18: Admin dashboard

**Build prompt**
```text
Follow section 2. Build /admin/* (section 8.2) and the Admin API, admin role only.
- Overview, Content releases (stage/activate/rollback), Audio clips (filters, player with
  script text, owner_review ok / retake_wanted + note; a "Needs listening" filter that starts
  with cc-events, os-numa, db-backups, oop-duck-typing, oop-factory and any clip with
  stt_status REVIEW_REQUIRED; export the list as JSON), Clip reports, Budget (read-only,
  from imported inventory and status files), Users, Sessions statistics (aggregates only),
  Jobs, Flags, Audit log.
- Every mutation writes audit_log. Admin endpoints never return learners' answers,
  transcripts or recordings.
- The website never calls ElevenLabs and never regenerates audio.
```
**Done when:**
- The owner can review every flagged clip, and the status survives a content re-import.
- Admin-only access is enforced by the API (tested).

**Tests:** permissions on every admin route, the audit log being written, and the privacy rule.

**Status:** done 2026-12-19. Notes on what was built:
- **Eleven pages** under `/admin`, with links between them: the ten in section 8.2 and one for disputes.
- **Listening review.** The clips page opens on the clips to hear first: the five named above, every clip the transcript check was unsure about, and every clip with an open report. It shows the script, plays the clip and keeps "Sounds right" or "Wants a retake" with a note. A verdict belongs to the clip's id, so a new content release keeps it. The list can be saved as JSON. **No clip has been listened to yet**; this step only makes it possible.
- **Releases** are imported on the server with `import-content`, because that is where the content files are. The page shows what changed in counts, makes a release active, and goes back to an earlier one. Sessions that have started keep the content they began with.
- **Budget** is read from the two files during `import-content` and stored with the release (migration `0009`). It is not part of the content's hash. Nothing asks the audio provider.
- **Reports** from learners: a "Report a problem with this audio" button in the lesson player, and beside a question's clip once it has been played.
- **Disputes.** An admin sees the part of the feedback, its rating, the problem and the reason the learner wrote, but not the words quoted as evidence or who the learner is. Feedback the admin agrees was wrong no longer counts on the learner's dashboard.
- **Jobs** are shown without what they hold or whose they are. A job that has not started can be cancelled, except deleting files, which has to happen. Retrying a failed recording lets it be prepared again.
- **Maintenance mode** is a new switch. While it is on, everyone but admins gets 503 and a notice; signing in still works, so an admin can turn it off. Each server process notices a change within five seconds.
- **Privacy rule.** A test puts marked words everywhere a learner's words are kept, and checks that no admin route returns them. Another takes the list of admin routes from the app itself and checks that visitors get 401 and learners 403, so a new route cannot be forgotten.
- **Not built:** a separate review status for content that can be edited on the site. The status comes from the content files and is shown.
- **Tests:** the two above, every change with its audit entry, releases and going back, filters, jobs, switches, maintenance mode; every page with accessibility checks; and a Playwright journey through all eleven pages on a desktop and a 360 px phone.
- **Checks:** 641 web tests, 815 API tests and 1,238 root tests pass, and so do all 43 Playwright tests. In the full browser run one question journey failed, because the dashboard journey had used the same shared learner. Its check now looks at its own question set, and it passed when run again with the journeys around it.

### Step 19: Transcription jobs

**Build prompt**
```text
Follow section 2. Behind the TRANSCRIPTION flag and decision D4, add transcription.
- Job handler in the worker: decode the finalised recording with ffmpeg, run an open-source
  Whisper model (faster-whisper or whisper.cpp; pick after a short benchmark on the target
  server and document it), store transcript + segments with confidence, enqueue evaluation.
- Per-user daily limit; consent check; graceful "unavailable" state.
- Transcript editing on the review page (corrected_text, new revision, re-evaluation).
- Feed transcript signals to the simulator (Step 13) when available.
Note: this transcribes learners' own speech, not ElevenLabs audio. ElevenLabs clips are never
used to evaluate the model (section 2, rule 5).
```
**Done when:** a spoken session gets a transcript and feedback that cites quotes, and the editing flow works.

**Tests:** the job state machine, retries, consent enforcement, and a short fixture recording (a recording of the developer's own voice, not an ElevenLabs clip).

**Status:** done 2026-12-19, switched off by default. Notes on what was built:
- **Model:** faster-whisper with `small.en`, on the CPU in 8-bit numbers (`apps/api/thinktrace_api/speech/`). It is an optional install (`uv sync --extra speech`). A job never downloads a model: `thinktrace-api speech-model --download` does that once, when the server is set up.
- **Benchmark** (Apple M5, 4 threads, 36 seconds of speech from the computer's built-in voice and 20 seconds of silence):

  | Model | Time for 56 s | Speed | Peak memory |
  |---|---:|---:|---:|
  | `small.en` | 6.5 s | 9 times faster than real time | 1.1 GB |
  | `large-v3-turbo` | 16.7 s | 3 times faster than real time | 2.1 GB |

  Both heard nearly the same words. The only differences were in punctuation and one "so". **This says little about accuracy with real people:** accents, noise and laptop microphones were not tried. There is no target server yet, so the speed has to be measured again on it (Step 23).
- **Decoding** is done by ffmpeg, with the same limits as when a recording is prepared. Silence is skipped, because the model makes words up there. Parts of a sentence are joined, because the feedback rules read whole sentences.
- **Consent and limits:** it needs its own consent (`transcription`), asked for on the review page and shown in Settings. Once given, a session's recordings become text by themselves. Consent and the switch are checked again when the job starts and before the text is saved. Each learner can have 60 minutes a day (`TRANSCRIPTION_MINUTES_PER_DAY`).
- **Jobs:** transcribing has its own worker loop next to the other jobs, so feedback and recordings never wait for it. A failed job is tried three times. Without a model the page says that the server cannot do it, and the rest of the review works.
- **Corrections:** what was heard never changes. The first correction makes a second revision that holds both texts. Feedback is made again after each correction.
- **Deleting a recording** deletes its text, and any feedback made since there was text, because it may quote it. Feedback is made again from what is left. A dispute on deleted feedback goes with it. This settles the open point from Step 15.
- **Mock interviews:** the interviewer can react to the three signals that need words (Step 13), each once. There is only text after a recording is stopped, so these come late, and usually not at all when the learner records in one go.
- **Costs said out loud**, such as "O of n squared", are now understood as well as written ones. This also applies to typed answers.
- **Known limits:** English only. Recorded answers to questions and drills are not turned into text. The session's status stays `recorded`; progress is read from the transcript itself.
- **Not done:** the fixture recording in the developer's own voice. The browser test uses the computer's built-in voice instead. No ElevenLabs clip was used.
- **Tests:** consent, the switch, the daily limit, retries, a server without a model, corrections, deletion, ownership and signals against a real database; the pages with accessibility checks; and a Playwright journey with the real model, from a spoken sentence to feedback that quotes it and a correction that changes it.
- **Checks:** 711 web tests, 845 API tests and 1,238 root tests pass, and so does the new browser journey. The full browser run is under Step 20.

### Step 20: Accessibility, responsive design and polish

**Build prompt**
```text
Follow section 2. Audit and fix every page for WCAG 2.2 AA, keyboard use, screen readers
(VoiceOver), reduced motion, 200% zoom and mobile widths (360px). Add loading skeletons,
empty and error states everywhere, consistent copy, and a keyboard shortcuts help dialog.
Write docs/ACCESSIBILITY.md with what was tested manually and what remains.
```
**Done when:** axe reports no violations in Playwright, the manual checklist is complete, and every page works at 360 px wide.

**Status:** built 2026-12-19. The checks by a person (VoiceOver, a real phone, Windows) are **not done**; they need the owner. Notes on what was built:
- **Audit:** `apps/web/e2e/accessibility.spec.ts` opens about 60 pages and checks each in both themes, at 360 px, at 200% zoom, with wide text spacing, with reduced motion, and through its first 45 Tab stops. New pages belong in its list.
- **Found and fixed:** pane edges with no visible focus, a replay slider without height in an empty session, a header and headings too wide with large text spacing, and buttons, marks and current items that vanished in high-contrast mode. `docs/ACCESSIBILITY.md` has the full list.
- **Keyboard shortcuts** are listed in a window opened from the bottom of every page. It has no key of its own, on purpose (WCAG 2.1.4).
- **Loading, empty and error states** were already on the pages that load data; nothing was missing.
- **Size:** the store of recordings now loads after the page, and only for signed-in learners. The main script went from 511 kB to 414 kB, under its budget of 500 kB.
- **Checks:** 712 web tests, 845 API tests and 1,238 root tests pass. In the full browser run 49 of 50 journeys passed; the speech to text one made one sign-up too many for the hourly limit, and passes now that it uses the shared account.
- **Manual checklist:** in `docs/ACCESSIBILITY.md`, with room for results. The public accessibility page says that nobody has tried the site with a screen reader yet.

### Step 21: Privacy, security hardening, export and delete

**Build prompt**
```text
Follow section 2. Implement data export (JSON + optional audio, as a job, download link
expiring in 24 hours), account deletion (cancel jobs, delete storage objects and rows, keep
only an anonymous audit entry), recording retention setting, CSP and security headers
review, dependency audit in CI, rate-limit review, session listing and "log out
everywhere". Draft plain-language privacy policy, terms and accessibility statement for the
owner to review (mark them DRAFT; not legal advice).
```
**Done when:** export contains everything the user owns, deletion leaves no rows or files, and the security header tests pass.

**Status:** done 2026-12-19. `docs/SECURITY.md` has the details. Notes on what was built:
- **Export:** a ZIP file with `data.json`, a readme and, if wanted, the sound. A job makes it, and it can be downloaded for 24 hours. A test compares the export with every table that points at a user, so a new table cannot be forgotten.
- **Account deletion** now also removes the learner's own entries in the security log, waiting exports and their files. What stays is an `account.deleted` entry that does not say whose.
- **Retention:** recordings are kept until deleted, or for 30, 90, 180 or 365 days. The default is until deleted, because decision D8 is open. Choosing a shorter time asks first.
- **Sign-ins:** Settings lists them, ends one, all others, or all.
- **This browser:** signing out clears what the account left there. It asks first when something exists nowhere else, such as exercise answers.
- **Headers:** pages and workers have separate policies. Learners' code can no longer turn text into JavaScript either. A host other than Cloudflare Pages needs the headers set up by hand (Step 23).
- **Limits:** new ones on exports and on all changes by one user. The table is in `docs/SECURITY.md`.
- **Dependency audit:** `scripts/audit-deps.sh`, and a GitHub workflow that runs it. Two advisories about a library inside the code editor were reviewed and do not apply.
- **Legal drafts:** privacy, terms and accessibility are still marked as drafts, with notes for what only the owner can fill in.
- **Found by testing in a browser:** a new header would have stopped sound from playing when the API is on another address. It was corrected before it was committed.
- **Not done:** no review by an outside expert. How long backups are kept is for Step 23.
- **Checks:** 740 web tests, 866 API tests, 1,238 root tests and all 55 browser journeys pass. One new journey downloads a copy, ends a sign-in and deletes an account; four try to get past the security policies.

### Step 22: End-to-end tests, performance and CI

**Build prompt**
```text
Follow section 2. Complete the Playwright suite for the main journeys (sign up and onboard,
practise a problem and review it, answer questions and see the dashboard change, a drill of
each kind, a lesson in text mode, admin reviews a clip, export and delete). Add Lighthouse CI
budgets (section 9), API load test for read routes (k6 or Locust), and GitHub Actions jobs:
lint, types, unit, API tests with Postgres service, build, e2e on main. CI must never need
ElevenLabs keys or the private audio.
```
**Done when:** CI passes on a clean clone, and the performance budgets hold.

**Status:** done 2026-12-19. All five jobs pass on GitHub. `docs/DEVELOPMENT.md` says how to run everything. Notes on what was built:
- **Journeys:** most already existed from earlier steps. New ones play a lesson as text to its end without asking for any sound, and check on the built site that the code editor and Python load only where they are needed.
- **Page limits:** Lighthouse CI 0.18.0, five pages, three runs each, as on a mid-range phone. The landing page loads 141 kB of JavaScript (limit 150). Performance scores are 91 to 96.
- **A problem this found:** on Learn and Questions the footer showed under the loading lines and then jumped (layout shift 0.25, score 80). It now waits below the screen on every page that is loading.
- **API limit:** Locust 2.48.0, 16 read routes, 20 learners each opening something about once a second, one signed-in account with about 200 answers. The slowest route's 95th percentile was 50 ms (limit 200). A first version had all 20 click at the same moment, which measured the queue and not the routes; even so it stayed within the limit.
- **GitHub:** five jobs in `.github/workflows/checks.yml`. The journeys and speed limits run only on the main branch. No job has secrets.
- **Lockfile:** `pnpm-lock.yaml` is now in the repository, and the dependency audit reads it.
- **Clean copy:** the workflow's commands passed in a fresh clone on this Mac (the journeys with the exception below), with Node 24 and without a `.env` file or the private recordings. GitHub then ran them on Linux.
- **Known limits:**
  - The numbers are from a fast laptop with the database next to the API. Measure again on the real host (Step 23).
  - In the first run on GitHub the API limits held, but Learn and Questions were blocked for 329 ms (limit 300), against 0 on the Mac. On GitHub, Lighthouse now slows the processor down 2 times instead of 4; the limits did not change. The next run passed, but the results vary a lot there: Learn was blocked for 506, 166 and 153 ms. Most of those computers scored only a little below the Mac, so this is mostly uneven speed and not slow processors, and the check may still fail now and then.
  - The same run failed three recording journeys. The browser job had no ffmpeg, which the worker needs to prepare recordings, and one test waited for an exact second that a slow computer had already passed. Both are fixed.
  - GitHub's computers are slower and vary. If the API limit fails there with nothing changed, look at the numbers before raising it.
  - The API does not compress its answers. The host should (Step 23): the list of lessons is about 40 kB.
  - The speech to text journey needs a Mac voice and the speech model, so it is skipped on GitHub.
- **Checks:** 740 web tests, 866 API tests and 1,238 root tests pass, and so do all 57 browser journeys. In the full run on the clean copy 55 passed, one was skipped because the speech model is not there, and one of the new ones failed because the test looked for the marked turn in the wrong place. Both then passed on their own.

### Step 23: Staging, production and launch checklist

**Build prompt**
```text
Follow section 2. Prepare deployment for the hosting choice in decision D2, without deploying.
- Dockerfile for the API and worker, static build for the web, environment configuration for
  staging and production, database migrations on deploy, bucket setup (private), backups and
  a restore rehearsal plan, uptime check on /health.
- docs/LAUNCH_CHECKLIST.md: owner decisions D1-D8 answered, the open points
  about the audio settled (AUDIO_PUBLIC is on by default since 22 December 2026), legal drafts reviewed,
  admin account created, content release activated, flagged clips reviewed, backups tested.
Stop and ask the owner before any deploy, domain purchase, paid plan or account creation.
```
**Done when:**
- The checklist exists and the deploy artefacts build locally.
- The owner explicitly approves deploying to staging. That approval is a separate step.

**Status:** built 2026-12-19. **Nothing is deployed**, and no account, domain or plan exists. Deploying to staging still needs the owner's approval. `docs/DEPLOYMENT.md` is the guide and `docs/LAUNCH_CHECKLIST.md` the list. Notes on what was built:
- **Image:** `infra/Dockerfile`, 985 MB, mostly Python packages and ffmpeg. The API and the worker are two commands of it. It runs without rights and works with a read-only disk. Speech to text is an option that adds about 350 MB; the model is never inside.
- **Website:** `scripts/build-site.sh` refuses to build without https addresses. New: `robots.txt`, one-year caching for files with a hash in their name, a real 404 for missing files, and a header that keeps staging out of search engines.
- **E-mail:** the `provider` backend now sends over SMTP, so decision D6 can be any service. Always encrypted, with the certificate checked.
- **Proxy:** `TRUSTED_PROXIES` says whose word about the visitor's address counts. If it is wrong, the API says so in its log. It refuses to trust everybody.
- **`thinktrace-api preflight`** tries what the settings point at: addresses, database, content, bucket (a stranger must be refused), e-mail sign-in, ffmpeg.
- **Backups:** `scripts/backup.sh` makes a copy and practises restoring it, comparing every table's number of rows. It was tried with a wrong count and with a file cut short, and noticed both.
- **Rehearsal:** `scripts/rehearse.sh` runs all of it on one computer behind https, with staging's settings, and takes it down again.
- **A problem the rehearsal found:** in the built site the code editor never appeared in the light theme, and learners got a plain text box instead. The build shortens `#FFFFFF` to `#fff`, which the editor refuses. The browser journeys could not see it, because they use the development server. Fixed, with a test, and the rehearsal now runs a practice and a recording journey on the built site.
- **Another fix:** when settings were refused, the error repeated part of what was given, which could have put a secret in the log.
- **Not tried, because it needs real accounts:** any real host, bucket, e-mail service or managed database. The stand-in bucket does not check signatures, so `preflight` has to prove that on the real one.
- **Left for staging:** measure the speed of the API and of speech to text on the real host, and see whether its proxy compresses answers.
- **Checks:** 744 web tests, 898 API tests and 1,238 root tests pass, and so do all 57 browser journeys, the page speed limits and the rehearsal. In the full runs the speech to text journey and one API test were skipped, because the optional speech package was not installed; both passed once it was. The API speed limit was not measured again. GitHub has not run this step yet.

---

## 11. Suggested order of work and milestones

| Milestone | Steps | What you can do at the end |
|---|---|---|
| M1 Foundations | 0 to 5 | The API serves all content from Postgres; accounts work through the API |
| M2 First usable site | 6 to 9 | Sign up, then practise any of the 30 problems in the browser with autosave |
| M3 All learning content | 10 to 13 | Lessons, all question modules, every drill and the simulator, in text mode |
| M4 Voice and feedback | 14 to 16 | Spoken answers, rule-based feedback and full replay |
| M5 Dashboards | 17 to 18 | Learner progress dashboard and the owner's admin dashboard |
| M6 Launch ready | 19 to 23 | Transcription, polish, privacy, tests, deploy artefacts and launch checklist |

## 12. Risks and how the plan handles them

| Risk | Handling |
|---|---|
| Audio rights unclear for public use | The owner decided to play it on the site (D1); text and captions everywhere; the `AUDIO_PUBLIC` flag turns it off at once |
| Running untrusted code | Browser worker only, timeouts, no network, worker recreated after each run |
| Server costs of transcription | Flagged, per-user limits, optional at launch (D4) |
| Content is AI-assisted draft material | Admin review statuses; the owner reviews before public launch; disclosures shown on lesson pages |
| Losing practice data | IndexedDB outbox, idempotent APIs, backups with a rehearsed restore |
| Feedback that overclaims | Deterministic engine, evidence required for every finding, "not observed" instead of zero, a dispute button, no hiring predictions |
| Scope creep | The out-of-scope list in 1.2; one step at a time |
