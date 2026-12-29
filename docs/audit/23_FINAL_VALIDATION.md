# Last run, in a new clone

Commit `b089cbf`, cloned into an empty folder, with an empty database. Followed the README.

| Steps | Result | Status |
|---|---|---|
| 1, 2 Checkout, install from the lock files | 4 s, packages already in the computer's cache | PASS |
| 3 to 6 Docker, PostgreSQL, tables, migrations | Healthy | PASS |
| 7 Content | 444 files, one active release. A step of its own; until then the pages are empty, as the README says | PASS |
| 8 to 10 API, website | Both answer after 5 to 8 s | PASS |
| 11, 12 Account, signed in | The browser's time zone is kept | PASS |
| 13 Lesson finished | 1 of 16 | PASS |
| 14 Question answered | Asks how it went before it saves | PASS |
| 15 Python | 9 of 9 tests | PASS |
| 16 Mock interview | To its end, rules kept | PASS |
| 17 Recording | Generated sound, by the journeys | PARTIALLY VERIFIED |
| 18, 19 Feedback, replay | Shown; the replay ends with the right code | PASS |
| 20, 21 Progress, next review | Counted; the review is at local midnight | PASS |
| 22 to 24 Sign out, shut down, start again | Nothing left running | FIXED AND VERIFIED (BUG-011) |
| 25, 26 Sign in, saved data | Sessions, progress and replay the same after two restarts | PASS |
| 27, 28 Suites | API 1,418 passed, 6 skipped (speech package not installed); tools 1,424; website 899 | PASS |
| 29 Journeys in Chrome | See below | PASS |
| 30 Build; format, lint, types, generated files, notices | Clean | PASS |

**Journeys:** 75 passed, 2 were skipped (no speech model) and 3 failed in the first run. The Mac had gone to sleep for ten minutes, and those three were the ones running at that moment, one in each part. Their three files were run again in full, with sleep turned off: 12 of 12 passed. The run before it, in the folder of the audit, was 80 of 80.

## To repeat

```bash
pnpm install --frozen-lockfile && pnpm dev          # then load the content, README step 4
pnpm check                                           # format, lint, types, website tests, build
(cd apps/api && REQUIRE_DB_TESTS=1 uv run pytest)    # API
uv run pytest                                        # content and tools
pnpm test:e2e                                        # Chrome; E2E_BROWSER=webkit for Safari's engine
BACK_TO=668ed9d bash scripts/rehearse.sh             # deployment, backup, going back
```

Keep the computer awake for the journeys (`caffeinate -i` on a Mac).
