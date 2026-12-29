# Architecture and environment

## How it fits together

| Part | What it is | Judgement |
|---|---|---|
| `apps/web` | React 19, Vite, Tailwind, TanStack Query, Monaco, Pyodide in a worker | Clear split into features, routes and shared parts |
| `apps/api` | FastAPI, async SQLAlchemy, PostgreSQL 18, 18 migrations | Thin routers over services; one shape for every error |
| `packages/contracts` | The schema of session events, from which both sides generate code | Prevents the two sides from drifting apart |
| `content` | 444 files, checked and imported as a release | A release is known by its hash; importing it twice changes nothing |

A practice session is a list of events that only grows. The browser keeps unsent events in IndexedDB and sends them again until the server has them; feedback and replay are both worked out from that list. Background jobs are rows in PostgreSQL, so there is no second service to run. These choices suit a one-person project and held up under every outage tried here.

Weak points:

- The recorder's rule "unavailable means try again, 500 means this event is broken" made every wrongly labelled server error dangerous (BUG-006).
- A few comments promised behaviour that did not exist (BUG-009) or passed "nothing" to a library that then used its own default (BUG-010).
- The room's editor chunk is 2.2 MB (573 KB compressed). It is loaded only where code is written.

## Environment

Tried on macOS, Apple M5, 16 GB. Node and Python versions, both lock files and the Docker images are pinned.

| Check | Status |
|---|---|
| `pnpm install --frozen-lockfile`, `uv sync` in a fresh clone | PASS |
| `scripts/dev.sh` without Docker running: a clear message | PASS |
| Port 5433 already used: a clear message from Docker | PASS |
| Known weaknesses in packages | PASS: only the two in the editor's copy of a library that the project already accepts |
| Third-party notices, generated API types and event types match | PASS |
| Windows, Linux as a developer's computer | NOT TESTED (Linux runs in the project's GitHub checks) |

The optional speech package changes what `scripts/third_party.py --check` sees. Run it after `uv sync --no-default-groups`, as the GitHub check does.
