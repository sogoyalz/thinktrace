# Go or wait

The record for phases 4 and 5 of the engineering plan, 23 December 2026. **It is a recommendation. Only the owner decides,** and every step outside this computer needs the owner's yes.

| Way of releasing it | Recommendation | What is missing |
|---|---|---|
| Shown on one's own computer | **Go** | Nothing. Say that it is local |
| Five people watched on that computer | **Go, after two approvals** | The owner's yes to the permission text, and a review of the problem used ([pilot](pilot/README.md)) |
| Public source code | **Done by the owner on 24 December 2026** | Nothing that blocks it. Private security reports, secret scanning with push protection and a protected main branch are on ([PUBLISHING.md](PUBLISHING.md)) |
| Text only, for a few invited people | **Wait** | Hosting; the five people; reviewed content for all that is shown; phones; a restore at the real provider |
| Public website | **Wait** | All of the above, and a comparison of the feedback with people |
| Public sound | **Wait** | The listening, and the public website. The provider's public pages allow use after the plan ends ([OWNER_DECISIONS.md](OWNER_DECISIONS.md), 3). The owner wants it on |

**The one thing that weighs most:** the feedback cannot tell whether an argument is right. Of 37 wrong statements it had not seen, it praised 4 (26 before 24 December) and recognised 9; most are "Not checked" ([FEEDBACK_REPORT.md](FEEDBACK_REPORT.md)). Nobody has seen whether learners understand that label or find it useful. This is why the five people come before hosting.

## What was tried

| | |
|---|---|
| Version of the app | `898b4d4`. The commits after it change documents, the rehearsal and the tool for reviewers, not the website or what the API answers |
| Database revision | 0016 |
| Content | hash `c895827b25d9`, 444 files |
| Feedback rules | rules-v2, revision 4 |
| Switches in the rehearsal | Sound tried on and off; speech to text off; sign-up open; no Google |

**The rehearsal of a deployment** (`scripts/rehearse.sh`), on one Mac with stand-ins for the bucket and the mail:

| Step | Result |
|---|---|
| Image, https, database, worker, private bucket, mail, limits on sign-in | Passed |
| Practising, and recording with a made-up sound, in Chrome on the built site | 2 of 2 passed |
| Sound for a visitor who is not signed in | On: sent to the clip. Switched off in the admin's setting: refused at once, without a restart. `AUDIO_PUBLIC=false`: refused. The words stay in both cases |
| Backup, and a restore into an empty database | 41 tables with the same number of rows, in under a second. The database was almost empty, so the time says nothing about a real one |
| Going back to `0ee10a4`, before phase 2, on the database of the new version | Answered after 5 seconds; a learner of the new version signed in and their pages answered. Then forward again: the same |

**The rehearsal again, later on 23 December 2026,** on `ffe4712`, with feedback rules revision 8 and the same content and database revision: every step passed again, and both journeys in Chrome. This time it went back to `f08d17b`, the version on GitHub, and forward again.

**This is not a hosted test.** Nothing here says how a real provider's mail, bucket, proxy or restore behave.

## When to stop

Any of these stops the release, however good the rest is.

| If this happens | What stands against it today | What it does not cover |
|---|---|---|
| Somebody sees another person's work | API tests of every kind of data with a second account | A mistake at the host, such as a public bucket. `preflight` looks for that |
| Something deleted is not gone | Tests of deletion, also with late files and late feedback | After a real restore, deleted accounts come back until step 3 of [DEPLOYMENT.md](DEPLOYMENT.md#a-real-restore) is done by hand. That step was not rehearsed |
| Work is lost without a word | Tests with full storage, no network, reloads and two tabs | Phones that lock or run out of memory |
| Learners' code runs on the server | It runs only in the browser; the API has no way to run it | |
| Sound is heard that should not be | The rehearsal above | |
| The main path cannot be finished | The browser journeys, also with the keyboard alone | People who have never seen it |

**What to do then:** close sign-up on the admin page **Switches**, switch off the part that is wrong, keep the data, and start the image before. [DEPLOYMENT.md](DEPLOYMENT.md#every-new-version) has the steps. The owner decides to stop and to start again.

## In which order

1. The owner approves the permission text, and somebody reads the starter items ([CONTENT_REVIEW.md](CONTENT_REVIEW.md)).
2. Five people are watched. The biggest obstacle is mended, and five others are watched.
3. The owner decides about hosting ([LAUNCH_CHECKLIST.md](LAUNCH_CHECKLIST.md), section 1). First only the owner can sign in, with sound off.
4. There: the rehearsal's steps again, real mail, real phones, a real restore.
5. Beside it: at least 30 sessions of 10 people who agreed, judged by two reviewers ([evaluation/README.md](evaluation/README.md)).
6. This page is filled in again, and the owner decides about inviting people. Look at the numbers after the first five of them, and after the first week. Change one thing at a time.

**Stopping here is a good result too.** As a project to show, it is complete when somebody can install it, watch a weak answer become a better one, and get good answers from its author about how it was built.

## What was not done, and by whom it can be

No person has been watched, no feedback was compared with a person's judgement, no content approved, ten of 2,282 clips heard (eight approved, two to record again), no account opened, nothing bought or deployed. Real Google sign-in, Safari, VoiceOver, real microphones and phones are open ([MANUAL_TESTING.md](MANUAL_TESTING.md)).
