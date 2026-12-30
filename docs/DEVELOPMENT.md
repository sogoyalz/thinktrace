# Local development

How to run the ThinkTrace website on your own machine. The build plan is [in the history](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/docs/WEBSITE_BUILD_PLAN.md); this page covers only setup.

## Prerequisites

| Tool | Version | Used for |
|---|---|---|
| Node.js | 24 or newer (`.nvmrc`) | the web app |
| pnpm | 10.18.3 (`packageManager` in `package.json`) | JavaScript packages |
| Python | 3.12 | the API and the audio tooling |
| uv | 0.11 or newer | Python packages and virtual environments |
| ffmpeg (with ffprobe) | tested with 9.1 | preparing recordings for playing (`brew install ffmpeg`) |
| Docker with Compose | any recent version; Colima works | the local Postgres database |

## Repository layout

| Folder | What it is | Python project |
|---|---|---|
| `apps/web` | React website (Vite, TypeScript) | none |
| `apps/api` | Website backend, package `thinktrace_api` | its own: `apps/api/pyproject.toml` and `apps/api/uv.lock` |
| `infra` | Local services (`docker-compose.yml`), the server image (`Dockerfile`), settings for staging and production (`env`), and the rehearsal of a deployment | none |
| `packages/contracts` | Formats the website and the API share: the JSON Schema for practice session events (see its `README.md`) | none |
| `tools`, `tests`, `content` | Content files and the offline audio pipeline | the root `pyproject.toml` and `uv.lock` |

The API is a separate uv project, not a workspace member of the root project:
- Its dependencies (FastAPI, SQLAlchemy and others) never change the audio tooling's lockfile.
- Its container (`infra/Dockerfile`) needs only `apps/api`, `content` and `packages/contracts`.
- It reads files from `content/`, but never imports `tools/`. A test checks this.

## First run

1. Start Docker. With Colima:
   ```bash
   colima start
   ```
2. From the top folder of the repository:
   ```bash
   pnpm bootstrap
   ```
   This runs `scripts/bootstrap.sh`. It checks the tools and names every one that is missing, installs the packages, starts Postgres on `127.0.0.1:5433`, applies the database migrations and loads `content/`. It can be run again at any time: it never deletes data, and it leaves the optional speech package alone. (It is not called `setup` because `pnpm setup` is a command of pnpm itself, which changes your shell's settings.)
3. Start everything:
   ```bash
   pnpm dev
   ```
   This runs `scripts/dev.sh`, which:
   - starts Postgres, unless `DATABASE_URL` in the shell or in `.env` names a database of your own;
   - applies migrations and loads `content/`, which takes about two seconds when nothing changed;
   - starts the API on `127.0.0.1:8765` and the website on http://127.0.0.1:5173.

   Ctrl-C stops the API and the website. If one of them ends by itself, the other is stopped too. Postgres keeps running. Started a second time, it says so and changes nothing. A mistake in a content file is printed, and the website starts with the content it had.

No settings file is needed. To change a setting, or for the Google keys, copy `.env.example` to `.env`.

After changing a content file while `pnpm dev` runs, load it from a second terminal. The `thinktrace-api` commands read `DATABASE_URL` from the shell or `.env`:

```bash
cd apps/api
export DATABASE_URL=postgresql://thinktrace:thinktrace_dev@127.0.0.1:5433/thinktrace
uv run thinktrace-api import-content --activate
```

Unchanged content is not imported twice.

## Useful commands

| Command | What it does |
|---|---|
| `pnpm dev` | Database, API and website together |
| `pnpm dev:web` | Website only |
| `pnpm db:up` / `pnpm db:down` | Start or stop the local Postgres. `down` keeps the data volume. |
| `docker compose --project-directory . -f infra/docker-compose.yml down -v` | Stop Postgres **and delete its data** |
| `pnpm bootstrap` | Tools, packages, database and content, see above |
| `pnpm check` | **Every check but the browser journeys**, as GitHub runs them: formatting, lint, types, generated files and tests of the website, the API and the tools, and the web build. About 70 seconds. It goes on after a failure and names each one; the full output is in `.local/check/` |
| `pnpm check:web` | Only the website's part |
| `pnpm test:e2e` | The browser journeys, see [The website](#the-website) |
| `pnpm test:speech` | What needs the speech model: the engine with silence, noise, pauses, quiet, slow and fast speech, and the spoken journeys. Here a missing model is a failure, where the other commands skip those tests |
| `cd apps/api && uv run ruff check && uv run mypy && uv run pytest` | API lint, types and tests |
| `uv run ruff check tools tests apps/web/src/lib/runner/harness.py && uv run mypy && uv run pytest` (repo root, as in `AGENTS.md`) | Audio tooling and content checks, and the browser runner's Python judge (`harness.py`), which must run on Python 3.12 here and 3.14 in the browser |

## The API

| Command (in `apps/api`) | What it does |
|---|---|
| `uv run thinktrace-api serve` | Run the API on `127.0.0.1:8765`. Add `--reload` to restart on code changes; `pnpm dev` does this for you. |
| `uv run thinktrace-api show-config` | Print the settings in use, with secrets hidden |
| `uv run thinktrace-api db upgrade` | Apply database migrations (`pnpm dev` does this on start) |
| `uv run thinktrace-api db current` | Show the database's migration revision and the latest one |
| `uv run thinktrace-api db downgrade -1` | Undo the last migration (asks first; `base` drops every table) |
| `uv run alembic revision --autogenerate -m "what changed"` | Draft a new migration from model changes. Always review it before committing. Autogenerate misses primary key changes, so write those by hand (see `0002`). |
| `uv run thinktrace-api import-content --dry-run` | Check every content file and print counts. Needs no database. |
| `uv run thinktrace-api import-content --activate` | Import `content/` as a release and make it the one the website shows. The same content imported again reuses its release. |
| `uv run thinktrace-api upload-audio` | Copy the clips in `content/audio/manifest.json` from `private/audio` to storage. It checks each file's sha256 and skips clips already stored. It never runs in CI. |
| `uv run thinktrace-api worker` | Run the background jobs: feedback on sessions, preparing recordings, turning them into text, and deleting files. Not needed in development, where the API runs them itself (`WORKER_IN_API`). |
| `uv run thinktrace-api create-admin --email you@example.com` | Make an admin account; it asks for the password twice. An existing account whose address is confirmed is promoted and keeps its password. Admins can only be made this way. |
| `uv run thinktrace-api reset-second-step --email you@example.com` | For an admin who lost the phone and the recovery codes: turns the second step off and signs them out everywhere. |
| `uv run thinktrace-api create-invite --uses 1 --days 14` | Make an invite code for `SIGNUP_MODE=invite`. The code is shown once. |
| `uv run thinktrace-api export-judge-fixture --out ../../.local/judge-fixture.json` | Write every problem's tests with its reference solution, for the browser runner's tests (`pnpm test:e2e` runs it for you). It refuses any place inside the repository except `.local/`, because reference solutions must never be committed or shipped. Needs no database. |

- **Interactive API docs:** http://127.0.0.1:8765/api/docs (not served in staging or production).
- **Content routes:** `/api/v1/modules`, `/api/v1/search?q=`, `/api/v1/problems`, `/api/v1/lessons/{id}`, `/api/v1/questions/{id}`, `/api/v1/demos` and `/api/v1/audio/{asset_id}`. The website does not use `/search`: every list has its own search. It is tested and stays until people have tried the site; if nobody misses one search over everything, remove it. They need an active content release (`import-content --activate`), and answer 503 with `no_active_release` until there is one.
- **Account routes:** `/api/v1/auth/*` (sign-up, sign-in, e-mail links, Google), `/api/v1/me/*` (settings, consents, deleting the account) and `/api/v1/admin/*` (admins only). See "Signing in locally" below.
- **Health check:** http://127.0.0.1:8765/health
- **Logs:** one JSON object per line, with a request ID. Every response carries the same ID in `X-Request-ID`, so you can match a browser error to its log line.

The `thinktrace-api db` commands and Alembic read `DATABASE_URL`. For the local Docker database, that is `postgresql://thinktrace:thinktrace_dev@127.0.0.1:5433/thinktrace`.

### Signing in locally

- **CSRF:** every POST, PUT, PATCH and DELETE under `/api/v1` needs the `X-CSRF-Token` header. Get the token from GET `/api/v1/auth/csrf`, which also sets the matching `tt_csrf` cookie, and send both. Interactive API docs cannot do this, so use the web app or a script with a cookie jar.
- **E-mails:** with `EMAIL_BACKEND=console`, each e-mail is a text file in `.local/outbox/`. Open the newest one and follow its link to verify an address or reset a password.
- **Sessions:** the `tt_session` cookie lasts 30 days from its last use. Without `SESSION_SECRET` the server makes a random secret on each start; that does not sign you out (sessions are looked up by token hash), but storage links and CSRF tokens from before the restart stop working.
- **Continue with Google** shows up once `.env` has `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`, and the API has restarted. They come from the [Google Cloud console](https://console.cloud.google.com/auth/clients): make a client of the type "Web application" with this redirect URI, exactly as written:

  ```text
  http://127.0.0.1:8765/api/v1/auth/google/callback
  ```

  Google shows the secret once. Keep it in `.env` only. A new or changed client can take from five minutes to a few hours to work. If Google says `redirect_uri_mismatch`, the address there is not the one above. If the site says that it did not work, the API's log has a line that starts with "a sign-in with Google failed" and says why.
- **Rate limits:** five sign-in attempts a minute from one address. If you hit one while testing, wait for the time in `Retry-After`.

### Recordings locally

- Recordings are files under `.local/storage/recordings/`, outside git. Deleting a recording, a session or the account deletes them.
- Without ffmpeg a recording arrives but cannot be prepared, and the page says so.
- Browsers allow the microphone only on `https://`, `localhost` and `127.0.0.1`.

### Turning recordings into text locally

It is switched on, but does nothing until the model is installed. Until then learners read that their voice is only for replay. To install it:

1. In `apps/api`, run `uv sync --extra speech`, then `uv run thinktrace-api speech-model`. If that says the model is not there, run it once with `--download` (about 500 MB, from the Hugging Face hub). A later `uv sync` without `--extra speech` removes the package again.
2. Start the API again. `/health` says `"transcription_ready": true`. If it does not, look whether your own `.env` still says `TRANSCRIPTION_ENABLED=false`, or **TRANSCRIPTION** is off under **Switches** in the admin pages.
3. Set up a practice session, choose to speak, and agree to have recordings turned into text.

How well it hears, how fast it is and what it needs: [SPEECH.md](SPEECH.md).

- `SPEECH_MODEL` takes another model's name or a folder. `SPEECH_DEVICE` says where it runs; `auto` tries the graphics chip first. `SPEECH_THREADS` says how many CPU threads it may use. The worker keeps the model in memory after the first recording (about 1.1 GB for `small.en`).
- To run the API tests in parts at the same time, give each part a database: `TEST_DB_NAME=thinktrace_test_a uv run pytest …`. `REQUIRE_DB_TESTS=1` makes a missing database a failure; without it those tests are skipped.
- The browser test `e2e/transcript.spec.ts` and the spoken interview in `e2e/interviews.spec.ts` need the model and a computer voice (`say` on macOS, `espeak-ng` elsewhere), and are skipped without them. `pnpm test:speech` runs them and fails instead of skipping.
- Never use ElevenLabs clips to try it out (section 2, rule 5 of the build plan).

### Feedback locally

- Feedback comes from fixed rules in `apps/api/thinktrace_api/feedback/`. Words that mean the same are grouped in `synonyms.py`.
- After changing a rule or a synonym, raise `RULES_REVISION` in `feedback/__init__.py`. Otherwise stored results are used again.
- The answer check does not credit a sentence that denies a point, or says it about the wrong one of two things the question compares (`read_claims` and `says_otherwise` in `matching.py`). It still reads words, not meaning: a wrong answer in other words can pass.
- `tests/test_feedback_rules.py` compares the strong and weak demo of every problem, so it shows quickly when a change makes things worse.

### Admin pages locally

Make an admin with `create-admin` (above), sign in, and open http://127.0.0.1:5173/admin. Playing a clip needs the recordings in local storage (`upload-audio`). Run `import-content` again after changing `docs/audio/AUDIO_EXPANSION_STATUS.md` or the inventory, so the budget page shows the new numbers.

If maintenance mode locks you out, sign in as an admin: signing in always works.

### Speed limits

`bash scripts/perf.sh` checks the limits in section 9 of the build plan and fails when one is broken. Add `pages` or `api` to run one half. It takes about four minutes, needs Docker, and uses the browser tests' ports and database, so do not run both at once. Close heavy programs first: a busy computer gives slow numbers.

| Part | Limit | Set in |
|---|---|---|
| Landing page | 150 kB of JavaScript, compressed | `apps/web/lighthouserc.json` |
| Learn, Practice, Questions, Sign in | 160 kB of JavaScript | the same file |
| All five pages, as on a mid-range phone (Lighthouse, middle of three runs) | largest element within 4 s, layout shift under 0.1, blocking time under 300 ms, accessibility 100 | the same file |
| 16 read routes, 20 learners at once (Locust) | 95 of 100 answers within 200 ms on every route, and no errors | `apps/api/load/reads.py` |

- `apps/web/scripts/paint.ts` then opens eight pages, some of them signed in, on a connection that really is slow. It checks when the main content shows, whether anything moves by itself, and how long a press takes to be answered. Lighthouse only estimates this ([numbers](release/11_PERFORMANCE.md)).
- The reports are in `.local/perf`. Nothing is uploaded.
- To act like a phone, Lighthouse slows the processor down 4 times. With `CI` set it is 2 times, because GitHub's computers are shared and their results jump around. The limits stay the same. The output shows each run's computer speed and blocking time. If only the blocking time fails there, run the job again before looking for a cause.
- `e2e/security.spec.ts` checks that the code editor and Python load only on pages where code is written.
- While a page shows a `Skeleton`, `Layout` keeps the footer below the screen. Without that the footer jumps when the content arrives.

### Checks on GitHub

`.github/workflows/checks.yml` runs on a clean copy of the repository. It has no secrets and no recordings, and must never need them.

| Job | What it runs | When |
|---|---|---|
| Website | format, lint, types, generated files, unit tests, build | every push to the main branch, every pull request |
| Audio and content tools | lint, types, tests; `shellcheck` on `scripts/` | the same |
| API | lint, format, types, tests with Postgres | the same |
| Browser journeys | `pnpm test:e2e`, in parts | all of them in Chrome, WebKit and Firefox on the main branch; the most important ones in Chrome on pull requests; after the others pass |
| Speech model | `pnpm test:speech` | only by hand, with its box ticked |
| Server image | builds `infra/Dockerfile` and tries it | the main branch only |
| Speed limits | `scripts/perf.sh` | the main branch only, after the others pass |

- The repository is public, so the minutes are free. A newer push cancels an older run.
- When a journey fails, its trace is kept with the run for a week.
- If the main branch gets another name, change it at the top of the workflow.
- Commit `pnpm-lock.yaml` and both `uv.lock` files with every dependency change. The workflow refuses to install when they do not match.

### Sending real e-mail

`EMAIL_BACKEND=provider` sends over SMTP (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`). `none` is for a site that sends nothing (`HOSTING.md`). Locally, leave it on `console`. The tests run a small e-mail server of their own (`tests/smtp_server.py`).

### Database tests

The API tests need the local Postgres (`pnpm db:up`):
- They create a separate `thinktrace_test` database, migrate it, and roll back every test, so your development data is never touched.
- Without Postgres, the database tests are skipped with a message. With `REQUIRE_DB_TESTS=1` set, they fail instead, which is what GitHub's checks do.

Settings come from environment variables, or from the repo-root `.env` if it exists. `.env.example` lists all of them, and copying it unchanged gives a working local setup.

## The website

The web app is in `apps/web/src`:

| Folder | What it holds |
|---|---|
| `app/` | The route table (`routes.ts`), the layout, header and footer, error pages and the query client |
| `routes/` | Pages. `routes/dev/` holds tools that exist only in development builds. |
| `features/` | Code for one area, such as sign-in (`auth/`), settings (`settings/`), lessons (`learn/`: the API hooks, the lesson player and the saved place) and practice (`practice/`: the API hooks, the practice room's panes and the session recorder) |
| `components/ui/` | The design system: buttons, form fields, dialogs, the audio player, the code editor and the rest |
| `lib/api/` | The typed API client, its error type, and the generated `openapi.json` and `schema.ts` |
| `lib/contracts/` | Types generated from `packages/contracts` by `pnpm gen:contracts`. Never edit them by hand. |
| `lib/recorder/` | Recording with the microphone: formats, the store on the device, and the uploader |
| `lib/runner/` | The Python runner: `createRunner()` and `useRunner()`, the Web Worker that hosts Pyodide, and `harness.py`, which calls the learner's function and checks each answer |
| `stores/` | Small client-side state: theme and motion preferences, toasts |
| `styles/index.css` | Design tokens (colours, type, radii) for the light and dark themes, and the fonts |
| `test/` | Test setup and helpers: a fake API, render helpers and an axe-core check |

| Command (in `apps/web`) | What it does |
|---|---|
| `pnpm gen:api` | Regenerate `src/lib/api/openapi.json` and `schema.ts` from the API. Run it after changing an API route or schema. |
| `pnpm check:api` | Regenerate them and fail if they changed, so a forgotten `gen:api` shows up. It compares with the files as they were before, so it also works before a commit. |
| `pnpm gen:contracts` | Regenerate `src/lib/contracts/sessionEvents.ts` from `packages/contracts/session-events.schema.json` |
| `pnpm check:contracts` | Regenerate it and fail if it changed |
| `pnpm test` | Vitest, once. `pnpm exec vitest` keeps watching. |
| `bash scripts/perf.sh` (repo root) | Speed limits, see [Speed limits](#speed-limits) |
| `bash scripts/rehearse.sh` (repo root) | The built site and the server image together, behind https, with two journeys in Chrome. See `DEPLOYMENT.md`. The browser tests use the development server, so this is the one that tries what visitors get |
| `E2E_BROWSER=webkit pnpm test:e2e` | The same tests in Safari's engine (or `firefox`), after `pnpm exec playwright install webkit`. `E2E_EXECUTABLE` names one that is already there |
| `E2E_SLOT=1 pnpm test:e2e runner.spec` | A second run at the same time, with its own ports (+10), database and folders. Two at once are fine on a fast computer, and five are on ten cores (`security.spec` in one of them only: it always uses port 5175); do not edit `apps/web` while they run, or the pages reload |
| `bash scripts/share.sh` (repo root) | **Puts a copy of the site online** with a temporary link, for people you know. See `SHARING.md` |
| `pnpm test:e2e` | Playwright browser tests (`e2e/`). Needs Docker running and Google Chrome installed. It starts its own API (port 8766, a fresh `thinktrace_e2e` database each run with `content/` imported, e-mails in `.local/e2e-outbox`, recordings in `.local/e2e-storage`) and web server (port 5174), so `pnpm dev` can keep running. The runner tests also need `uv`: they export the judge fixture to `.local/judge-fixture.json` first. Without Google Chrome, run `pnpm exec playwright install chromium` and set `E2E_CHANNEL=chromium`. With `CI` set, every time limit is four times longer. |

- **Recording** (`lib/recorder/`, `features/recordings/`): `capture.ts` keeps sound in IndexedDB, `upload.ts` sends it, and `RecorderPanel` is the control to put on a page. `test/media.ts` has a fake microphone for tests; Playwright uses Chrome's own fake one.
- **Adding a page:** create it in `routes/`, then add a route in `app/routes.ts` that imports it when it is opened. Give the route a `handle` with its `title`; it becomes the document title.
- **Calling the API:** `await call(api.GET('/api/v1/modules'))` returns the data or throws an `ApiError`. Paths, parameters and bodies are type-checked against the schema. The client adds the CSRF token to POST, PUT, PATCH and DELETE.
- **Tests:** `src/test/api.ts` fakes the API by "METHOD /path" (`signedInAs(LEARNER)` covers sign-in, settings and the CSRF token). `renderRoutes(routes, '/practice')` renders the real app at an address.
- **Forms:** `src/lib/forms.ts` holds the shared checks (e-mail, new password), `useFormValidation` (errors show after a field loses focus or on submit) and `serverProblems`, which puts the API's field errors on the right field. Show problems in an `ErrorSummary` above the form.
- **New accounts** go to `/onboarding` after sign-up, and after sign-in until onboarding is done (`onboarded_at` is set). Its second button goes on to `/plan`. A new account that was on its way to another page (`?next=`) goes there first; the plan and the dashboard lead back to the questions. The answers can be changed later in `/settings`.
- **The plan as a calendar file** (`features/plan/calendar.ts`) is made in the browser, one event for each practice day that is left. Its times have no time zone, so 18:00 stays 18:00 wherever it is opened. The names of the events stay the same, so a newer file changes them instead of adding more.
- **Information pages** (`routes/info/`: About, Privacy, Terms, Accessibility) take the facts that only the owner knows from `src/lib/siteFacts.ts`. While one is missing, the legal pages say that the site is not open yet. The versions of the texts are in `packages/contracts/legal-versions.json`; change one when its text changes in meaning, because consents are stored with the version.
- **Running learner code:** `useRunner()` gives `run({ code, function_name, check_mode, cases, limits })`, which resolves to a result with a status (`pass`, `fail`, `error` or `timeout`), one entry per case, `elapsed_ms` and `runner_version`. Code runs only in the browser, never on the server. Each run gets a fresh Web Worker, which is stopped afterwards; the next one starts loading straight away, so a run usually waits only a moment. The time limit (5 s by default) starts once Python has loaded and stops the worker when it runs out. Python may take 512 MB of memory; past that the solution gets a `MemoryError`, so a list that grows without an end cannot take the tab with it.
- **The runner lab** at http://127.0.0.1:5173/dev/runner runs any code against any cases, or a problem's examples, and shows the whole result. It exists only in development builds. Its buttons fill in code that tests each limit.
- **Pyodide** is the npm package `pyodide` (exact version in `package.json`), served from `/pyodide/` by `vite-plugins/pyodide.ts` in development and copied into `dist/pyodide/` by the build. Nothing is loaded from a CDN. Every run records `runner_version`, such as `5+pyodide.314.0.8`: the judge's `VERSION` in `harness.py` and the version Pyodide reports. After upgrading Pyodide, run `pnpm test:e2e`, which checks every reference solution in the real runner.
- **Changing the judge:** `harness.py` is a copy of the check modes in `tools/problems.py`. `tests/test_runner_harness.py` (repo root) checks the two agree on every test case and many wrong answers, so change both together, and raise `VERSION` in `harness.py` when results could change.
- **Linked-list problems** use the check modes `linked-list` and `linked-cycle`. Their tests hold plain values, and the judge turns them into `Node`s, calls the function with the head, and refuses an answer with new nodes, changed values or a circle. `Node` is ready to use in the learner's code. The debugging drills about these problems say the same in `input_format`.
- **Adding a problem test:** when a wrong solution passes, add a case that catches it to `tests.json`, and the wrong solution to `test_wrong_solution_fails_some_case` in `tests/test_problems.py`. Then run `uv run python -m tools.replay`, because the replays record real test results, and update the counts in `apps/api/tests/test_content_loaders.py`.
- **Large tests** catch solutions that are right but too slow. Mark the case with `"large": true`, put it last and keep it hidden. Write its values as recipes, such as `{"$range": [0, 100000, 1]}`: `build()` in `harness.py` lists them all. `{"$counted": [list, limit]}` fails a search that reads more than `limit` values. Mark an approach in `problem.json` with `"too_slow": true` when it should not pass them; `tests/test_problems.py` checks that it does not. Keep trees and recursive lists to 500 levels: much deeper ones can crash Python in a browser, whatever the recursion limit. Keep whole numbers below 2 to the 53, because the browser reads the tests as JSON.
- **The practice room** (`routes/practice/PracticeRoomPage.tsx`, `features/practice/`) records a session as events in the format of `packages/contracts`: code snapshots, runs, opened hints and notes. `SessionRecorder` gives each event the next `seq` and the session time, writes it to an outbox in IndexedDB first, and the uploader sends the outbox in batches, retrying with a growing wait. After a reload it restores the newest code, notes and hints from the server and the outbox, and records a `session.gap`. When the page is hidden or closed, edits not saved yet are also copied to `localStorage` at once (`recorder/drafts.ts`), because an IndexedDB write may not finish during unload. Only one tab records a session (Web Locks). The outbox and the copy are cleared when the session finishes or is deleted, and at sign-out, which asks first when something would be lost.
- **The lesson player** (`routes/learn/LessonPage.tsx`, `features/learn/`): `useLessonPlayer` moves through the turns, with clips or at speaking pace, and owns the audio element, which is never on the page. `useSavedPlace` sends the learner's turn to the API. `test/learn.ts` has the lessons for its tests; jsdom plays no sound, so the tests send the audio element's events themselves.
- **The question pages** (`routes/questions/`, `features/questions/`): `content.ts` is the only place that reads a question's content, and decides what each kind may show. `example.ts` turns an example and its check into a run, and names what cannot run in a browser. `test/questions.ts` has the questions for the tests. The hub, the list, the rating and the earlier answers are shared with the drills; `area.ts` holds what differs.
- **The drill pages** (`routes/drills/`, `features/drills/`): `content.ts` turns each kind's content into a checked shape. `DrillWork.tsx` is what shows before the answer and `DrillReveal.tsx` what shows after it. `python.ts` writes values as Python does and turns a debugging challenge into a run. Make links with `drillRef`, which hides the ids that give an answer away. `test/drills.ts` has one drill of each kind.
- **The interview simulator** (`features/simulator/`): `engine.ts` holds the rules and nothing else. `interview.ts` is one running interview: it turns buttons, code, test runs and the clock into signals, says the lines and records them. The API has its own copy of the rules (`thinktrace_api/simulator/engine.py`) and replays every finished interview with it. Change both copies together; both are tested with `content/simulator/fixtures.json`. The question about the learner's own words comes from `POST /sessions/{id}/interview/listen` (`thinktrace_api/simulator/listen.py`), and the interview goes on without it after 1.5 seconds. `test/interview.ts` gives the real rules to the web tests.
- **Review dates** are worked out in the API only (`spaced_review.py`, no database needed), and `activity.py` finds the learner's own day for both reviews and daily activity.
- **Browser tests and sign-up:** the API allows three new accounts an hour from one address, and the suite uses all three. A new journey should run signed out or use `signInAsSharedLearner` in `e2e/support.ts`, which keeps one session because sign-ins are limited too. `e2e/google.spec.ts` makes one more account, and says it comes from another address.
- **Testing the practice room:** `PracticeRoomPage` takes `createWorker` (a fake Python worker: `FakePython` in `src/test/practice.ts`) and `loadEditor={null}` (the plain text box instead of Monaco). `FakeEvents` stands in for the events and finish endpoints and keeps what it was sent. jsdom has no layout, so the room's tests use the stacked layout of a narrow screen. `fake-indexeddb` provides IndexedDB in the tests.
- **The code editor** (`components/ui/CodeEditor.tsx`) passes each edit up with `onChange`. When the page shows back an edit it was sent, the editor ignores it, because by then more may have been typed; any other `value` replaces the text. While Monaco loads, a plain text box takes typing, and it hands the focus and the cursor to the editor once it is ready. In a browser test, type into Monaco with a short delay between keys and let it indent, as `typeCode` in `e2e/support.ts` does: `keyboard.insertText` of several lines comes out indented unpredictably.
- **Bundle size:** `vite-plugins/chunkBudget.ts` warns when one of the app's own chunks passes 500 kB, or one of the code editor's on-demand chunks passes 2,500 kB.
- **The preview build** (`pnpm --dir apps/web preview`, port 4173) can call the API only if `WEB_ORIGIN=http://127.0.0.1:4173` is set for the API, because the API allows one web origin.

### Security headers

The development server sends the same kind of security policy as the built site (`vite-plugins/securityHeaders.ts`, `docs/SECURITY.md`). If the console says that something was refused because of the Content Security Policy, the built site would refuse it too. Two settings shape it, read from the shell or `apps/web/.env` when the site is built:
- `VITE_API_BASE_URL`: the API's address (`http://127.0.0.1:8765` if not set), or `same-origin` when a deployed website and its API share one address.
- `VITE_HOSTING` and `VITE_EMAIL_SERVICE`: who stores the data and who sends the e-mails (`none` if nobody), for the privacy notice.
- `VITE_MEDIA_ORIGINS`: where sound comes from when that is not the API, such as a bucket. Separate several with spaces.

`bash scripts/audit-deps.sh` looks for packages with known security problems. It sends package names and versions to osv.dev and the npm registry.

## Ports

| Port | Service |
|---|---|
| 5173 | Website dev server (`strictPort`: it fails instead of moving, because the API allows only this origin) |
| 4173 | Website preview build |
| 5174 | Website for the browser tests (`pnpm test:e2e`) |
| 8766 | API for the browser tests |
| 8765 | API |
| 8790 | The copy for guests (`scripts/share.sh`), see `SHARING.md` |
| 8443, 5434 | The rehearsal of a deployment (`scripts/rehearse.sh`): everything behind https, and its database |
| 5433 | Local Postgres in Docker. Not 5432, so it does not clash with a Postgres already installed on the machine. |

## Storage

`STORAGE_BACKEND=local` keeps audio and recordings in `.local/storage`, which is gitignored. Staging and production use a private S3-compatible bucket (`STORAGE_BACKEND=s3`).

The local setup has no S3 container. The MinIO image is no longer published on Docker Hub, so the S3 adapter is tested against a mocked S3 (moto) instead.

To fill local storage with the recorded clips, run `uv run thinktrace-api upload-audio` in `apps/api`. It copies about 270 MB into `.local/storage/audio`, named `<asset id>.<sha256>.mp3`. With `STORAGE_BACKEND=s3` the same command uploads to the bucket, after asking. The bucket must be private: the website plays the clips through links that last five minutes.

**Hearing audio locally.** `GET /api/v1/audio/{asset_id}` plays for everyone, because `AUDIO_PUBLIC` is on by default (decision D1). The clips are not in the repository: a fresh clone is silent until `upload-audio` has run, or `.local/storage/audio` has been copied from a computer that has them. With `AUDIO_PUBLIC=false` only admins and testers hear anything.

With local storage the API redirects to a signed link on itself (`/api/v1/storage/...`), valid for five minutes, and serves the file with range requests.

## Common problems

- **"Docker is not running"**: start Docker (`colima start`) and run `pnpm dev` again.
- **"Port 8765 is taken" or "Port 5173 is taken"**: `pnpm dev` is running already, perhaps in another window, or another program uses the port. The ports are fixed on purpose. `lsof -nP -iTCP:8765 -sTCP:LISTEN` names the program.
- **"port is already allocated" on 5433**: another container uses it. Stop that container, or change the published port in `infra/docker-compose.yml` and in `DATABASE_URL`.
- **uv warns that `VIRTUAL_ENV` does not match**: you have another virtual environment active in your shell. uv ignores it and uses the project's `.venv`. Run `deactivate` (or `unset VIRTUAL_ENV`) to silence it.
- **The website cannot reach the API (a CORS error in the console)**: open the site at `http://127.0.0.1:5173`, not `http://localhost:5173`. The API allows exactly one web origin (`WEB_ORIGIN`).
