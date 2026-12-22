# Audit evidence

Commit `28d9a47`, 22 December 2026. Apple M5, 10 cores, 16 GB, macOS. Times are local.

## Commands

| No. | Command | Exit | Output, short |
|---|---|---:|---|
| E1 | `uv run pytest` in `apps/api` with `REQUIRE_DB_TESTS=1`, three parts | 0 | 442 + 287 + 252 = 981 passed |
| E2 | `pnpm test` | 0 | 69 files, 763 passed |
| E3 | `uv run pytest` in the root | 0 | 1,377 passed |
| E4 | `pnpm test:e2e` | 0 | 59 passed (14.1m) |
| E5 | `ruff check`, `ruff format --check`, `mypy`, `prettier --check`, `eslint`, `tsc -b` | 0 | clean |
| E6 | `git clone`, `pnpm install --offline --frozen-lockfile`, `uv sync --frozen --offline`, `pnpm check`, `pnpm check:api`, `pnpm check:contracts`, `uv run pytest` | 0 | clean clone passes |
| E7 | `bash scripts/perf.sh pages` | 0 | 15 Lighthouse runs, all limits hold |
| E8 | `bash scripts/perf.sh api` | 0 | 2,188 requests, 0 failed, "Every route is within its limit" |
| E9 | `python -m tools.audio.validate --assets` | 0 | 272 groups, 2,282 of 2,282 files pass |
| E10 | `thinktrace-api import-content --dry-run` | 0 | 444 files valid, hash `5aebc90f5480` |
| E11 | Alembic: upgrade, check, downgrade to base, upgrade, check, on an empty database | 0 | "No new upgrade operations" |
| E12 | `uv audit`; `pnpm audit` | 0; reported | 0; 1 high and 1 moderate, reviewed |
| E13 | `gh run list` | 0 | Checks for `28d9a47`: success; dependency audit 21 December: success |

## Tests written for the audit

Kept outside the repository, because the task was not to change the project.

| No. | What | Result |
|---|---|---|
| P1 | Every operation without sign-in, without CSRF token, as another user, as a normal learner on admin routes | As designed |
| P2 | Odd input: SQL-like text, long text, huge numbers, deep JSON, null, lone surrogate | 500 for the last two in notes and written answers, and for null in search |
| P3 | 60 sessions and 8 large batches from one account | All kept; 6.7 million characters |
| P4 | A job whose worker dies each time, `max_attempts=3` | Claimed 12 of 12 times |
| P5 | Registration with terms version `any-old-string` | 201 |
| P6 | 30 problems, 1,000 random inputs, all approaches, own solutions | 64,000 comparisons, 0 differences |
| P7 | 60 random sessions, 6,000 jumps, shuffled events | 0 wrong |
| P8 | 20,000 random interviews | 397,290 steps, no rule broken |
| P9 | 287 questions with seven kinds of answer | Table in AI_AND_REASONING_ENGINE_AUDIT.md |
| P10 | Session feedback on strong, weak, recovery, shuffled, off-topic and nonsense text | Table in the same file |
| P11 | All recordings: checksum, decode, loudness, silence, length | 64 s, no fault |
| P12 | Pattern scan of every change in the published history | No secret |
| P13 | Import graph over 682 files | 1 cycle, 4 dead pieces |

## Seen in the running site

| No. | Step | Seen |
|---|---|---|
| O1 | Register, start Pair Sum, solution `return print(chr(0)) or []`, Run examples | Page: "1 of 2 tests passed", then "Not connected. Your work is kept on this device" |
| O2 | API log at the same time | `POST /sessions/{id}/events` status 500, again and again with growing pauses |
| O3 | End session, wait 12 seconds, reload | Never ends; the same message after the reload |
| O4 | Mock interview with buttons only | All stages in 37 seconds; "That sounds solid. Go ahead and code it." |
| O5 | Review of that interview | Six times "Not observed"; code unchanged |
| O6 | Python: loops, recursion, memory, long output, network | Stopped or limited each time |
| O7 | Delete the account, wrong password then right | 403, then 204; no row of the test accounts left |

To repeat TT-01: start the site, open any problem, write a solution that prints `chr(0)`, run it, and try to end the session.

## How far the review went

- Read in full: about 60 code files with the highest risk, marked **read** in [FILE_BY_FILE_AUDIT.md](FILE_BY_FILE_AUDIT.md). The other code was checked by search, linters, types, the import graph and its tests.
- TT-08 to TT-10 and TT-27 come from reading code or the database catalogue, not from a failure that was seen.
- The amount of content was counted by program. The words were sampled, not read in full.

## Not verified

Sound by ear; real microphone, phone, Firefox, Safari; screen readers; real hosting, e-mail, storage and proxy; heavy load; days of running; the restore of a backup and the deployment rehearsal (both recorded by the project on 19 December, not repeated); accuracy of speech to text with real voices; the provider's current terms.

## Changes made by the audit

None in the project's files. Two test accounts in the local database were made and deleted. The local Docker machine was started for the database. These 23 files were added and are not committed.
