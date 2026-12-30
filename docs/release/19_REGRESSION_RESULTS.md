# The last run of everything

29 December 2026, on one Mac (Apple M5, 16 GB). Nothing here ran on a server or on a real phone. GitHub came afterwards, at the end of this page.

**A new clone** of this branch in an empty folder, with an empty database: `git clone`, `pnpm bootstrap`, `pnpm dev`, then a new learner's way through the site in Chrome, driven by a program. After it, every automatic check.

## The 40 steps of the brief

| # | Step | How | Result |
|---|---|---|---|
| 1–7 | Clone, packages, settings, Docker, Postgres, tables, content | `pnpm bootstrap`, first try, 10 s (packages were in this Mac's cache) | PASS |
| 8, 9 | API and website start | `pnpm dev`: both answer after 4 s, `/health/ready` says every part is fine | PASS |
| 10, 11 | Create an account; confirm the address, sign out, sign in, wrong password | Walk | PASS. The e-mail is a file here |
| 12, 13 | Welcome questions; dashboard of somebody new | Walk | PASS. The time zone is the browser's |
| 14 | A lesson, and the place in it after a reload | Walk | PASS |
| 15, 20, 27 | Find a question, answer in writing, feedback, date of the next review | Walk | PASS |
| 16 | Debugging drill opens | Walk; every drill in the journeys | PASS |
| 17–19 | Editor, Python in the browser, tests | Walk: a wrong version fails, the right one passes 9 of 9 | PASS |
| 21 | Record, reload in the middle, play, delete | Walk, with an artificial microphone | PASS. **Real microphone: NOT TESTED** |
| 22 | Speech to text | The real model on artificial speech: 52 tests, and the journeys | PASS. **Real voice: NOT TESTED** |
| 23 | Interview | Walk: a slip leads to a question that shows it, its repair to another | PASS |
| 24 | Feedback | Walk, and the eight sets of cases | PASS as software; whether it is right: HUMAN REVIEW REQUIRED ([03](03_FEEDBACK_EVALUATION.md)) |
| 25 | Replay | Walk: goes to the first run and shows the wrong version that was run | PASS |
| 26 | Progress | Walk | **FAIL, then FIXED AND VERIFIED** (BUG-022 below) |
| 28 | Settings: name, copy of one's data, delete the account | Walk: nothing of the account is left in the database | PASS |
| 29 | The sign-in ends during a session | Walk: "Sign in to save it", then back, nothing lost | PASS |
| 30 | The database stops during a session | Walk: "Your work is kept on this device", `/health/ready` 503, stored when it is back | PASS |
| 31 | Reload | Walk | PASS |
| 32, 33 | Stop and start the site; the session goes on | Walk | **FAIL, then FIXED AND VERIFIED** (BUG-023 below): the stop could hang |
| 34 | Backup and restore | `scripts/backup.sh daily`, encrypted: 43 tables, same rows and contents. In the rehearsal a deleted database came back in 5 s | PASS |
| 35 | Production build | `pnpm check`; the container in the rehearsal | PASS |
| 36–38 | Chrome, Firefox, WebKit | Below | PASS, with 22 skipped for a reason |
| 39 | Accessibility | axe, zoom, keyboard on about 60 pages, in all three | PASS for programs; screen reader NOT TESTED |
| 40 | Speed | `scripts/perf.sh` | **FAIL, then FIXED AND VERIFIED** (scripts too large, below) |

## Tests

| What | Executed | Passed | Failed | Skipped |
|---|---:|---:|---:|---:|
| API, with a real database | 1,601 | 1,601 | 0 | 0 (12 only in `pnpm test:speech`, where they passed) |
| Website | 956 | 956 | 0 | 0 |
| Content and tools (one more test since) | 1,463 | 1,463 | 0 | 0 |
| Journeys, Chrome on the Mac | 97 | 97 | 0 | 0 |
| Journeys, WebKit on the Mac | 93 | 93 | 0 | 4 |
| Journeys, Firefox on Linux | 93 | 93 | 0 | 4 |
| Journeys, WebKit on Linux | 83 | 83 | 0 | 14 |
| Walk through the new clone | 21 | 21 | 0 | 0 |
| Rehearsal of a deployment, with going back to 0.9.0 (`668ed9d`) | all steps | all | 0 | 0 |
| Speed limits: 5 pages in Lighthouse, 8 on a slow line, 16 API routes | 29 | 29 | 0 | 0 |
| Lint, types, format, generated files, build, notices of others' licences | 11 | 11 | 0 | 0 |

Skipped, and why: Firefox and WebKit, see [10](10_CROSS_BROWSER_TESTING.md). In the new clone 18 API tests are skipped, because the speech package is optional; they ran in the folder that has it.

## What failed on the way

Three faults of the software, all mended, each with a test or a limit that would notice it again:

| What | Cause | Repair |
|---|---|---|
| BUG-022: the dashboard suggested "Course 1, because it comes after Course 3" | The reason named the last chapter that was finished, wherever it stood | It names the chapter right before, and only if there is one |
| BUG-023: after Ctrl-C the API kept running and its port stayed taken | Two stop signals close together lock uvicorn's reloader: 1 of 30 tries | `pnpm dev` ends it after 5 s. Only development; the server on a host runs without the reloader |
| The front page and Learn loaded more scripts than the project allows (155 KB of 150, 162 of 160) | This work's own change for speed; only the new measurement had been run after it | [11](11_PERFORMANCE.md): 149 and 151 KB |

The program that walks through the site also failed several times through its own mistakes: it looked for a link that is a button, mixed `localhost` with `127.0.0.1`, and did not tick the consent box. It is not kept in the repository: the journeys cover the same ways and are.

## Which commit

| Run at | What |
|---|---|
| `e4cd4ed`, the last change to code | Chrome, WebKit on the Mac, rehearsal, every check of `pnpm check`, page speed |
| `dbe2b86` | WebKit on Linux; the new clone and its walk (at `f03a7c3`, the same code) |
| `0d730f0` | Firefox; and Chrome and WebKit on the Mac a first time, with the same results |

What changed after Firefox's run: the reason for a suggested chapter, the stop of `pnpm dev`, and how the built site is cut into files. The journeys do not use the built site; the rehearsal does. Later commits change documents only.

## Not run

A real host, bucket, e-mail service or Google; real phones, microphones, screen readers; Windows; more than 20 learners at once.

## The first run on GitHub

Pull request 14, commit `7022c1d`: the website and the API passed, **the tools' tests failed**, and the browser journeys were not started because of it. Eight tests of the set-up scripts waited for a database on the computer's real port 5433. On the Mac one of our own was running there each time, so nothing showed. The cause is the wait added in `002a796`, and the fault was in the tests: they have a port of their own now, and one more test checks that nothing starts before the database can be reached. It could be repeated on the Mac with nothing on that port. A second fault showed only there: the main branch requires a check named "Browser journeys", and the new workflow gave its parts other names, so the pull request could never have been merged. One more job now reports under that name, and passes only if every part did. At the merge of pull request 14, `067f466`, every job passed on 29 December 2026 (run 52584816172), on the main branch, in all three engines: Chrome 95 journeys and 2 skipped, Firefox 93 and 4, WebKit 83 and 14.

## After the guide and the plan, 30 December 2026

On the same Mac, with an empty database. The migration `0021` only adds a table, so an older version runs on it as it is.

| What | Executed | Passed | Failed | Skipped |
|---|---:|---:|---:|---:|
| API, with a real database | 1,636 | 1,636 | 0 | 12, which need the speech model |
| Website | 1,004 | 1,004 | 0 | 0 |
| Content and tools | 1,464 | 1,464 | 0 | 0 |
| Journeys, Chrome on the Mac | 102 | 102 | 0 | 0 |
| Journeys, WebKit on the Mac | 98 | 98 | 0 | 4 |
| Speed limits for pages | 13 | 13 | 0 | 0 |
| Types, lint, format, generated files, packages | all | all | 0 | 0 |

After the full runs, the rule for mock interviews in the plan changed. Its own tests, the plan's journeys and the accessibility checks ran again after that. Not run again here: Firefox, WebKit on Linux, the speech model, the rehearsal of a deployment, and the API with 20 learners at once.
