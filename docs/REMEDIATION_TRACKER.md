# Remediation tracker

What happened to each finding of the audit of 22 December 2026 (`docs/audit/2026-12-22/`), at commit `28d9a47`. This file is kept up to date while the work goes on. The audit reports are not edited: they say what was true that day.

**Status words.** *Resolved*: the original failure was run again and no longer happens, and a test guards it. *Mitigated*: the harm is smaller, and what is left is written down. *Accepted*: known, and left as it is for a reason. *Deferred*: for later, with a reason. *Open*: not done, or waiting for the owner.

**Blocks** says what a finding still stands in the way of: **S** publishing the source, **B** a private beta, **V** a public version 1.0.

The audit read about 56 source files in depth and measured the rest by tests and tools. It was not a line-by-line review of everything. Files read since are listed at the end.

## Findings

| ID | Severity | Finding | Status | Still blocks |
|---|---|---|---|---|
| TT-01 | High | A null character printed by a program locks the session for ever | Resolved | |
| TT-02 | High | Feedback ratings follow keywords, not reasoning | Open | B, V |
| TT-03 | Medium | The interviewer praises reasoning nobody showed | Open | B, V |
| TT-04 | Medium | No limit on what practice sessions store | Resolved | |
| TT-05 | Medium | A job that kills its worker is tried for ever | Resolved | |
| TT-06 | Low | Any made-up version of the terms can be agreed to | Resolved | |
| TT-07 | Low | Some ways of leaving a program are reported wrongly | Open | |
| TT-08 | Low | The security log never expires | Resolved | |
| TT-09 | Low | Large files are read whole into memory | Open | |
| TT-10 | Low | Foreign keys without an index | Open | |
| TT-11 | Low | Unused code and an import cycle | Open | |
| TT-12 | Low | A linear search passes a binary search problem | Open | |
| TT-13 | Medium | Outdated documents | Open | S |
| TT-14 | High | Feedback has never been compared with people | Open | V |
| TT-15 | High | No person has reviewed the teaching content | Open | V |
| TT-16 | High | Nobody has listened to the audio | Open | V |
| TT-17 | High | The right to publish the audio is not settled | Open | B (with audio), V |
| TT-18 | Medium | No licence chosen | Open | S |
| TT-19 | Medium | No address for security reports | Open | S |
| TT-20 | Low | Provider details in tracked files | Open | S |
| TT-21 | High | Never deployed | Open | B, V |
| TT-22 | Medium | Firefox, Safari, phones and screen readers untested | Open | V |
| TT-23 | Medium | Pull requests skip browser tests; branch unprotected and misnamed | Open | S |
| TT-24 | Info | Sign-up says whether an address has an account; no second step at sign-in | Open | |
| TT-25 | Info | Results are computed in the learner's browser | Open | |
| TT-26 | Info | Two advisories in the editor's copy of a library | Open | |
| TT-27 | Info | API documentation is on in staging | Open | |
| TT-28 | Low | No coverage report | Open | |

## Details

### TT-01. A null character locks the session

- **Cause.** Two things. PostgreSQL refuses U+0000 and lone surrogates, and nothing removed them, so the save answered 500. And the browser took every 500 for "try again later" and a missing event stops a session from ending, so one event that could never be saved locked the session for good.
- **Fix.** `text_safety.py` cleans every JSON body (names, addresses and passwords are refused instead), and practice events after the hash of the code is checked. `lib/storableText.ts` does the same in the browser. Values the database refuses for any other reason answer 422, not 500. The uploader stops after five server errors, sends smaller batches to save everything before the bad event, and says what is really wrong instead of "Not connected". The learner can then end the session without that event; a new event, `session.events_lost`, takes its place and the review says that something is missing.
- **Sessions already locked** by the old version recover by themselves: the waiting events are sent again and are now accepted.
- **Tests.** `tests/test_text_safety.py`, `recorder.test.ts` ("work the server cannot take"), `storableText.test.ts`, and two journeys in `e2e/practice.spec.ts`, one of which is the original failure.
- **Limits.** The unreadable character itself is shown as `�`.

### TT-04. No limit on what sessions store

- **Fix.** `SESSION_MAX_EVENTS`, `SESSION_QUOTA_MB`, `PRACTICE_QUOTA_MB` and `MAX_OPEN_SESSIONS`, plus daily limits on new sessions and answers. They are checked while the learner's row is locked. The browser makes the session's id, so a repeated request gives the same session. A full session can still be ended, with the newest code and notes. Migration 0013 counts what existing sessions hold.
- **Tests.** `tests/test_session_limits.py`, with requests really sent at the same time on separate connections.
- **Limits.** The sizes are those of the events; the database uses about twice as much. Bookmarks, reports and feedback on findings have only the general limit of 600 changes a minute.

### TT-05. A job that kills its worker

- **Cause.** Tidying queued every job of a dead worker again and never looked at how often it had been tried.
- **Fix.** A job with no tries left ends as failed with the code `worker_died`, and what it was for is told (the recording or the copy of the data is marked as failed). One with tries left goes behind the jobs already waiting.
- **Tests.** `tests/test_jobs.py`: three tries and no more, other jobs still run, and a failure while giving up is tried again.
- **Limits.** A dead worker is noticed after twice the job's time limit (20 minutes for most).

### TT-06. Made-up versions of the terms

- **Fix.** `packages/contracts/legal-versions.json` lists the versions in force, for the website and the API. Anything else is refused at sign-up, in Settings and in the first steps.
- **Tests.** `tests/test_auth_api.py`, `tests/test_legal.py`.

### TT-08. The security log never expires

- **Fix.** Sign-ins and failed tries go after `SIGNIN_LOG_DAYS` (90), the rest after `ADMIN_LOG_DAYS` (365). The privacy notice says so and has a new version, 22 December 2026.
- **Tests.** `tests/test_privacy_api.py`; `tests/test_legal.py` compares the notice with the settings.
- **For the owner.** Both periods are a proposal. Confirm them before opening the site.

## Files read since the audit

`main.py`, `errors.py`, `text_safety.py`, `sessions/` (all), `routers/sessions.py`, `jobs/` (all), `privacy/housekeeping.py`, `recorder/` (all), `useSessionRecorder.ts`, `PracticeRoomPage.tsx`, `ReviewPage.tsx`.
