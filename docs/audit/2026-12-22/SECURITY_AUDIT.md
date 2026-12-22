# Security audit

22 December 2026, commit `28d9a47`. Every test ran against this computer only. Full text of each finding, with cause, reproduction and fix: [COMPLETE_PROJECT_AUDIT.md](COMPLETE_PROJECT_AUDIT.md).

**Result:** no critical finding, and no way found to reach another person's data. TT-01 and TT-05 should be fixed before anyone else uses the site, and TT-04 before sign-up is open to everyone.

| No. | Severity | Finding | Blocks |
|---|---|---|---|
| TT-01 | High | A null character in a program's output or a note locks a practice session for good | Public beta |
| TT-04 | Medium | One account can store practice data without any limit | Open public sign-up |
| TT-05 | Medium | A background job that kills its worker is tried again for ever | Public beta |
| TT-06 | Low | The server accepts any text as the version of the terms | Before real users |
| TT-08 | Low | Failed sign-ins for unknown addresses stay in the security log for ever | Before real users |
| TT-24 | Info | Known limits of sign-in | No |
| TT-25 | Info | Results come from the learner's own browser | No |
| TT-26 | Info | Two advisories in a library inside the code editor | No |
| TT-27 | Info | API documentation is on in staging | No |

## What was tried

| Area | Test | Result |
|---|---|---|
| Access without signing in | All 107 operations in the API description | Only the intended public ones answer. Sound answers 403 |
| Forged requests | Every change without the CSRF token | 403 for all |
| Other people's data | Nine operations on a second user's session | 404 for all |
| Admin routes | All 27 as a normal learner | 403 for all |
| Input | SQL-like text, 5,000 characters, huge numbers, deep JSON | Refused or harmless |
| Input | Null and lone surrogate characters | **500 (TT-01)** |
| Volume | 60 sessions, 6.7 million characters | **No limit (TT-04)** |
| Jobs | A job that kills its worker | **Claimed 12 times out of 12 (TT-05)** |
| Account deletion | Wrong password, then the right one | 403, then the account and its data were gone |
| Secrets | Pattern scan of every change in the published history | None. Only the documented password of the local database |
| Dependencies | `uv audit`, `pnpm audit` | Python 0. JavaScript 2, not reachable (TT-26) |

## How it is protected

| Risk | Protection | Where | Judgement |
|---|---|---|---|
| Password theft | argon2id, equal time for unknown addresses, 5 tries a minute | `auth/passwords.py`, `auth/rate_limit.py` | Good |
| Stolen sign-in | HttpOnly, SameSite, `__Host-` cookie; only a hash is stored; sign-ins can be ended | `auth/sessions.py` | Good |
| Cross-site requests | Signed double-submit token, origin check, one CORS origin | `auth/`, `middleware.py` | Good |
| Script injection | React escaping, strict page policy; styles allow inline for the editor | `vite-plugins/securityHeaders.ts` | Good |
| File access | Keys built by the server, signed links that expire | `storage/local.py`, `storage/s3.py` | Good |
| Media files | Fixed commands without a shell, size and time limits, in a worker | `recordings/media.py` | Good; runs without a sandbox of its own |
| Wrong settings in production | The API refuses to start with weak settings | `config.py`, `preflight.py` | Good |
| Admin accounts | Role check on the whole router, audit log | `routers/admin*.py` | Good, but one password only (TT-24) |

## Running the learner's code

Python runs with Pyodide in a web worker in the learner's browser. No learner code runs on the server. The audit never ran candidate code on the computer itself outside the browser; the project's own reference solutions were run there.

| Try | Result |
|---|---|
| Endless loop, loop while loading, loop that catches everything | Stopped after 3 seconds; the next run works |
| Recursion without end, limit raised to a million | Timeout or RecursionError; the next run works |
| Allocating 50 MB blocks | MemoryError |
| Very long output | Cut |
| State left by an earlier run | Gone |
| Network from Python | "Host is unreachable" |
| Script through the Pyodide module | Module reachable, but the policy blocks running script |
| `KeyboardInterrupt` and similar | Misleading message (TT-07) |
| An object that equals everything | Passes the tests (TT-25) |

**Limits of this design.** The worker shares the site's origin and is held back by its own policy, so **any host must send the worker policy on `/workers/*`**. A heavy program can still slow the learner's own tab. Results must never be used to rank or select people.

## Not tested

Real hosting and its proxy, attacks with heavy traffic, and any test by an outside expert.
