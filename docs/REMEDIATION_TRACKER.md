# Remediation tracker

What happened to each finding of the audit of 22 December 2026 (`docs/audit/2026-12-22/`), at commit `28d9a47`. This file is kept up to date while the work goes on. The audit reports are not edited: they say what was true that day.

**Status words.** *Resolved*: the original failure was run again and no longer happens, and a test guards it. *Mitigated*: the harm is smaller, and what is left is written down. *Accepted*: known, and left as it is for a reason. *Deferred*: for later, with a reason. *Open*: not done, or waiting for the owner.

**Blocks** says what a finding still stands in the way of: **B** a private beta, **V** a public version 1.0. (**S**, publishing the source, was done by the owner on 24 December 2026.)

The audit read about 56 source files in depth and measured the rest by tests and tools. It was not a line-by-line review of everything. Files read since are listed at the end.

## Findings

| ID | Severity | Finding | Status | Still blocks |
|---|---|---|---|---|
| TT-01 | High | A null character printed by a program locks the session for ever | Resolved | |
| TT-02 | High | Feedback ratings follow keywords, not reasoning | Mitigated | |
| TT-03 | Medium | The interviewer praises reasoning nobody showed | Mitigated | |
| TT-04 | Medium | No limit on what practice sessions store | Resolved | |
| TT-05 | Medium | A job that kills its worker is tried for ever | Resolved | |
| TT-06 | Low | Any made-up version of the terms can be agreed to | Resolved | |
| TT-07 | Low | Some ways of leaving a program are reported wrongly | Resolved | |
| TT-08 | Low | The security log never expires | Resolved | |
| TT-09 | Low | Large files are read whole into memory | Resolved | |
| TT-10 | Low | Foreign keys without an index | Resolved | |
| TT-11 | Low | Unused code and an import cycle | Resolved | |
| TT-12 | Low | A linear search passes a binary search problem | Resolved | |
| TT-13 | Medium | Outdated documents | Resolved | |
| TT-14 | High | Feedback has never been compared with people | Open: procedure ready, needs people | V |
| TT-15 | High | No person has reviewed the teaching content | Open: tools ready, needs a person | V |
| TT-16 | High | Nobody has listened to the audio | Open: 10 of 2,282 heard, on 23 December 2026, and two of them are to be recorded again; the rest needs a person | V |
| TT-17 | High | The right to publish the audio is not settled | Mitigated: playing on the site is decided, and the provider's public pages allow it, also after the plan ends. Whether that is enough is the owner's to say | B (with audio), V |
| TT-18 | Medium | No licence chosen | Resolved | |
| TT-19 | Medium | No address for security reports | Resolved: GitHub's private form is on since 24 December 2026 | V |
| TT-20 | Low | Provider details in tracked files | Open: harmless, owner accepts or removes | |
| TT-21 | High | Never deployed | Open: rehearsed, owner decides | B, V |
| TT-22 | Medium | Firefox, Safari, phones and screen readers untested | Mitigated | V |
| TT-23 | Medium | Pull requests skip browser tests; branch unprotected and misnamed | Mitigated: the checks run on pull requests, and the branch is protected since 24 December 2026. Its name is left | V |
| TT-24 | Info | Sign-up says whether an address has an account; no second step at sign-in | Accepted | |
| TT-25 | Info | Results are computed in the learner's browser | Accepted | |
| TT-26 | Info | Two advisories in the editor's copy of a library | Accepted | |
| TT-27 | Info | API documentation is on in staging | Resolved | |
| TT-28 | Low | No coverage report | Mitigated | |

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

### TT-02. Ratings that follow keywords

- **Cause.** Each part got 0 to 3 from the words it held. Word rules cannot tell a sound argument from one that uses the same words.
- **Fix.** The numbers are gone. A finding now says "signs found", "some signs", "check this" or "not observed", quotes the learner, names the point it was matched with, and says what the rules cannot tell. Words in no readable order are not compared, words that fit another problem are named as that, denied sentences do not count, and what was said is set beside the final code and the tests. Results of the earlier rules are not shown or counted; the learner can ask again. [FEEDBACK.md](FEEDBACK.md) explains it. Migration 0014.
- **The original failure, run again.** Strong interviews with their words shuffled scored 12.5 of 18, against 16.9 for the real ones; nonsense with reason words scored 17. Now something is found in 0.0% of the parts of the shuffled ones and 4.4% of the nonsense, against 92.0% for the real ones. Set beside another problem: 0.0%.
- **Tests.** `tests/test_feedback_validity.py` (shuffled, nonsense, another problem, denied, another correct approach, unfinished, a changed approach, code that contradicts the words, short notes and learners' English) holds the shares that `check_rules` measures.
- **Found while checking.** "Can the list be empty?" was "not observed", because it has too few words of its own. Short questions made only of input words now count, and the advice no longer suggests the question just asked. The shares above did not change. `tests/test_feedback_rules.py` has the cases.
- **Limits.** *Mitigated*, not resolved: fluent false statements with the right words are still "signs found", and answers to knowledge questions can still match by listing terms (24% of points when shuffled, 38% as a bag of words). On 132 unseen cases the rules were right in 57%, and 13 of 20 fluent wrong statements got praise ([evaluation/BASELINE.md](evaluation/BASELINE.md)). Since then, a finding that quotes the learner's words says that nobody checked them, and one question is asked about them; the rules are the same. Whether people agree with the findings is TT-14.

### TT-03. Praise for reasoning nobody showed

- **Cause.** The learner presses "I described an efficient approach", and the rules answered with lines such as "That sounds solid. Go ahead and code it."
- **Fix.** Eight rules now use neutral lines that were already recorded, and three follow-ups that say "your method works" are left out of interviews. "Good catch" stays for one case, which the room sees itself: the tests failed, the code changed, and now they pass. Each step keeps what stood behind it: the room, new notes, a recording, or only the button. The learner sees which stages have something behind them, and the replay says it too. Nothing is held back or counted against anyone, and silence only ever gets a check-in.
- **Tests.** `tests/test_simulator.py` checks every line that can be reached, and runs the original button-only interview on all 30 problems. `interview.test.ts` covers what stands behind a button.
- **Limits.** *Mitigated* since the check of the release: an interview can still be finished with the buttons alone. It hears no praise, and the page says that nothing stands behind those steps. A recording is known to have run, not to hold an answer. Interviews already begun keep the lines of their release; a new content import is needed for the new lines.

### TT-14. Never compared with people

- **Ready.** The procedure, a consent text, a guide for reviewers, a blind review page and the calculation of agreement (`docs/evaluation/`, `tools/evaluation.py`). A learner's session without consent is refused, and results from fewer than 30 learners' sessions say so.
- **Blocker.** People: at least two reviewers, and learners who agree. The owner must also approve the consent text. No annotation exists, and none was made up.

### TT-07. Unusual exceptions

- **Fix.** The judge catches `BaseException`, while loading the code and in each test.
- **Tests.** `tests/test_runner_harness.py`: `KeyboardInterrupt`, `GeneratorExit` and an exception of the learner's own, each shown by name with its line.

### TT-09. Large files in memory, and locks during uploads

- **Fix.** Storage can copy an object in pieces (`copy_to`), used by the copy of a learner's data and by speech recognition. Joining a recording reads one piece of at most 2 MB at a time, as before. A piece is now stored with nothing locked and no transaction open; the rules are checked before and again after. A piece's name holds part of its hash, so two uploads cannot replace each other's.
- **Tests.** `tests/test_storage.py` (folder and S3), `tests/test_recordings_api.py` (no transaction while storing, and nothing left behind when the recording is deleted meanwhile).
- **Limits.** Many long recordings at once were not measured.

### TT-10. Foreign keys without an index

- **Fix.** Migration 0015 adds five. `tests/test_db_schema.py` now checks every foreign key in the real database.

### TT-11. Unused code and an import cycle

- **Fix.** `AudioPlayer.tsx`, `Tooltip.tsx`, their tests, `uuid7_timestamp_ms` and `SimulatorFixturesFile` are removed (they stay in the history). `content_import` no longer imports itself.

### TT-12. A scan passes the binary search problem

- **Fix.** Two large cases that count how many items are read. The scan is reported as reading too much; `tests/test_problems.py` checks that it fails and that binary search passes.

### TT-28. Coverage

- **Fix.** `tools/coverage_plugin.py` measures the Python tests with what Python itself offers, so nothing had to be installed. On 22 December 2026 the API tests reached 97.4% of lines (13,948 of 14,316) and 84.2% of the ways out of conditions (3,813 of 4,526) in 131 files.
- **Least reached.** `cli.py` (73% of lines), `check_rules.py` (82%), `preflight.py` (84%) and `main.py` (90%): commands and start-up. `migrations/env.py` (65%) is run by the migration tests in part.
- **Limits.** *Mitigated*: reached is not the same as checked. The website has no figure yet: it needs the package `@vitest/coverage-v8`, and installing one needs the owner's yes.

### TT-15 and TT-16. Content nobody approved, sound nobody heard

- **Ready.** `tools/content_review.py` lists all 1,086 items in the order of their importance, marks what a program noticed, plays the clips, and records who approved which exact text. A changed text loses its approval. The listening page for the sound existed already. [CONTENT_REVIEW.md](CONTENT_REVIEW.md) explains both, and keeps apart what a program checked, what a person read and what a person heard.
- **Done meanwhile.** The 30 problems and 287 knowledge answers were read once for technical mistakes: no false statement, four inexact ones corrected. On 24 December 2026 the rest was read as well: three small mistakes, corrected. The written answers of the 120 spoken exercises were missing from the list; they are on it now, and a test keeps them there.
- **Tests.** `tests/test_content_review.py`: nothing is approved without a named person.
- **Blocker.** A person's time. 0 of 1,086 items are approved. 10 of 2,282 clips are recorded as heard: eight approved, two to record again.

### TT-13. Outdated documents

- **Fix.** [STATUS.md](STATUS.md) is the one document on where the project stands. 28 old plans, reports and notes are in [archive](archive), each with its date and the words "Out of date". README, CONTRIBUTING and SECURITY say what is true now, among it that the drafts were made with AI help and the feedback has no score.
- **Limits.** `WEBSITE_BUILD_PLAN.md` is the plan of each step and still describes ratings; its first lines say that STATUS.md and the code win.
- **Opened again on 24 December 2026.** When the repository became public, seven documents still said that it was not, or that merged work was waiting. They are corrected. Nothing guards this but reading: whoever changes a fact has to look for the documents that name it.

### TT-17 to TT-20. What only the owner can decide

- **What blocked the source.** TT-18 did, and the source is public since 24 December 2026: the licence file said things that would be false in a public repository. The owner chose MIT for the code and CC BY-NC-SA 4.0 for the content on 22 December 2026, and both are applied. TT-19 could only be finished once the repository was public, because GitHub offers the form only there. The form is on since 24 December 2026. TT-20 names a plan, credits and public ids of voices, no key and no account; it needs a yes, not a repair. TT-17 is about the recordings, which are not in the repository. The owner chose on 22 December 2026 that every visitor hears them on the site. The provider's help pages, its use policy and its age rule were read on 24 December 2026 and allow this use, also after the paid plan ends (`content/audio/rights.json`). Whether public pages are enough, or a written answer is wanted, is the owner's to say. Handing out the files is not part of that choice.
- **Ready.** [LICENSING.md](LICENSING.md) has the licences and their scope. [OWNER_DECISIONS.md](OWNER_DECISIONS.md) has the choices for the recordings, the security address and the provider details, and how to carry each out. `THIRD_PARTY_NOTICES.md` lists every package that ships, written and checked by `scripts/third_party.py`. [PUBLISHING.md](PUBLISHING.md) has the steps.
- **Blocker.** The owner's decisions that are left: whether the provider's public pages are enough, and the provider details.

### TT-21. Never deployed

- **Ready.** `scripts/rehearse.sh` was run on 22 December 2026 and passes: the server image, the built site behind https, migrations, content, a worker, a private bucket, encrypted mail, sign-up with secure cookies, limits that made-up addresses cannot avoid, two journeys in Chrome, and a backup restored with the same rows in all 40 tables. Its own visitor agreed to a made-up version of the terms, which is refused since TT-06; it now sends the real one.
- **Blocker.** Hosts, a domain and mail cost money or need accounts. [OWNER_DECISIONS.md](OWNER_DECISIONS.md) and [DEPLOYMENT.md](DEPLOYMENT.md) have the rest.
- **Limits.** The bucket and the mail server are stand-ins, and it all ran on one Mac.

### TT-22. Other browsers and devices

- **Done.** `E2E_BROWSER` runs every browser test in another engine, and `E2E_SLOT` lets two runs go side by side. WebKit 2336, the engine of Safari, ran them on 22 December 2026.
- **Found and fixed.** Runaway recursion filled the browser's stack before Python's own limit, so the learner read "Python stopped": now `RecursionError`. The development server's policy allowed `ws:`, which by the standard matches every http address, and WebKit follows it: now it names the one socket. The built site never had this.
- **Tests.** `runner.test.ts`, `securityHeaders.test.ts`, and the journeys themselves. Recording runs in WebKit with a generated sound.
- **Limits.** *Mitigated*. Firefox is not installed here, and a download needs the owner's yes. Real phones, a real microphone, VoiceOver and Safari itself need a person: [ACCESSIBILITY.md](ACCESSIBILITY.md) has the list. In WebKit a function that recurses through several layers of calls can end at about 200 levels, against 1,000 in Chrome.

### TT-23. Pull requests and the branch

- **Fix.** Pull requests now run the journeys for signing up, practising, running code and security. It ran there with the first pull requests, on 23 December 2026.
- **Seen after the push.** The checks failed on `632d856`: two new tests need the API's packages, which that job did not install. It does now, and the job passes on `739d22e`. On `4bc1a11` all six jobs passed, every journey among them.
- **Protected** on 24 December 2026: four checks must pass, no force push, no deletion. Renaming it is the owner's, in GitHub's settings.

### TT-24 to TT-26. Known and accepted

- **TT-24.** Creating an account still says that an address is taken, limited to 3 tries an hour. A second step at sign-in does not exist; it should come before a second admin does. [SECURITY.md](SECURITY.md) says both.
- **TT-25.** Results come from the learner's browser. They are for the learner alone.
- **TT-26.** The newest editor (0.58.0) still holds dompurify 3.4.17. The advisories need an option that nothing here uses.

### TT-27. API documentation in staging

- **Fix.** Only a developer's computer serves it.
- **Tests.** `tests/test_health.py` (staging and production), `tests/test_config.py`.

## Files read since the audit

`main.py`, `errors.py`, `text_safety.py`, `sessions/` (all), `routers/sessions.py`, `jobs/` (all), `privacy/housekeeping.py`, `recorder/` (all), `useSessionRecorder.ts`, `PracticeRoomPage.tsx`, `ReviewPage.tsx`, `feedback/` (all), `simulator/` (all), `storage/` (all), `privacy/export.py`, `routers/recordings.py`, `content_import/`, `harness.py`, `runner.ts`, `worker.ts`, `lib/recorder/`, `securityHeaders.ts`, `tools/audio/review.py`, `scripts/rehearse.sh`. This is still not a line-by-line review of everything.
