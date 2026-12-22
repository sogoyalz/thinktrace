# Testing and quality

Apple M5, 10 cores, 16 GB, macOS, 22 December 2026. No test was changed or skipped to get these results.

## Results

| Check | Command | Exit | Result | Time |
|---|---|---:|---|---:|
| API tests, real PostgreSQL | `uv run pytest` in `apps/api`, in three parts | 0 | 981 passed | 42 to 77 s |
| Website tests | `pnpm test` | 0 | 763 passed, 69 files | 17 s |
| Content and tools | `uv run pytest` | 0 | 1,377 passed | 33 s |
| Browser journeys, Chrome | `pnpm test:e2e` | 0 | 59 passed | 14.1 min |
| API lint, format, types | `ruff check`, `ruff format --check`, `mypy` | 0 | clean | |
| Tools lint, types | `ruff check`, `mypy` | 0 | clean | |
| Website format, lint, types | `prettier`, `eslint`, `tsc` | 0 | clean | 34 s |
| Production build and size limits | `pnpm build` | 0 | passes | 1 s for the bundle |
| Generated API types and contracts | `pnpm check:api`, `pnpm check:contracts` | 0 | up to date | |
| Content import, dry run | `thinktrace-api import-content --dry-run` | 0 | 444 files valid | |
| Recordings | `tools.audio.validate --assets` | 0 | 2,282 of 2,282 | |
| Page speed | `scripts/perf.sh pages` | 0 | within limits | 105 s |
| API speed | `scripts/perf.sh api` | 0 | within limits | 97 s |
| Python packages | `uv audit` | 0 | none known | |
| JavaScript packages | `pnpm audit` | | 2 reviewed (TT-26) | |

**3,180 tests passed, none failed.**

**Fresh clone:** cloned from the local repository, installed from the package cache without network, then the website checks, generated files, build, and content tests. All passed. The API tests, the browser journeys and an install from the internet were not repeated there; GitHub does those on its own machines.

**One false alarm:** the first API run failed because the database machine was off. After starting it, everything passed.

**GitHub:** the checks for `28d9a47` are green. The run before it, `760542a`, failed and was fixed by `28d9a47`.

## Extra tests written for this audit

They are not in the repository. Results are in the topic reports: 64,000 solution comparisons, 6,000 replay jumps, 20,000 interviews, answers and sessions full of nonsense, access to all routes, odd input, jobs that die, migrations up and down.

## Weak points

- No line coverage (TT-28).
- Chrome only (TT-22).
- Browser journeys run after landing, not on pull requests (TT-23).
- The tests missed TT-01, TT-04 and TT-05. They check what the design expects, and less what a hostile or unlucky user does.
- Nothing measures the quality of feedback (TT-14).
- Speech and microphone tests use artificial sound.
