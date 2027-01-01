# Status

**This is the one document that says where the project stands.** Last changed 30 December 2026. Older reports are in [archive](https://github.com/sogoyalz/thinktrace/tree/13cdd7c/docs/archive) and are not updated.

## In short

- **This is version 0.9.0.** The website is built, and a demo has been online since 30 December 2026 at https://thinktrace-x34g.onrender.com. 1.0 waits for hosting that suits real learners, and for the checks by people that are listed below.
- One command shares a copy of the site with a temporary public link ([SHARING.md](SHARING.md)). It was tried with a real link on 26 December 2026: pages, sound and the invite field worked from the public address, in Chrome at the size of a phone. No guest has used it yet.
- The demo uses free hosting without a domain: one container at Render, with the database and the voices at Neon ([HOSTING.md](HOSTING.md)). It sleeps when nobody uses it: on 31 December 2026 the first page took 36 seconds, and the next ones under a second. The site sends no e-mail there, so a forgotten password cannot be reset.
- The owner is the only person who checks the site. On 26 December 2026 they went through the pages and the sound on the Mac and found nothing wrong. They decided to leave out the test on a real phone.
- The source is public on GitHub since 24 December 2026, by the owner's decision. Private security reports, secret scanning and the protection of the main branch are on; [PUBLISHING.md](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/docs/PUBLISHING.md) has the few steps that are left.
- An audit on 22 December 2026 found 28 problems. [REMEDIATION_TRACKER.md](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/docs/REMEDIATION_TRACKER.md) says what became of each.
- Of the engineering plan, phases 1 and 2 are closed: all six jobs passed on GitHub on `4bc1a11` ([PHASE_2_REPORT.md](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/docs/PHASE_2_REPORT.md)). Phase 3 is built and pushed ([PHASE_3_REPORT.md](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/docs/PHASE_3_REPORT.md)). On GitHub one browser test failed there through a fault of its own, since mended, and all the code was then reviewed ([FULL_REVIEW.md](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/docs/FULL_REVIEW.md)). Of phases 4 and 5, what a program can prepare is ready; the rest needs people and hosting ([RELEASE_DECISION.md](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/docs/RELEASE_DECISION.md)).
- A second audit on 28 December 2026 found eleven more, all repaired: [audit](audit/README.md).
- On 28 and 29 December the feedback was rebuilt, the interviewer began to ask about the learner's own words, and phones, speed, recovery, set-up and browsers were worked on. What was done, measured and left is in [release](release/00_MASTER_CHECKLIST.md); [21](release/21_VERSION_1_RELEASE_DECISION.md) says why this is still 0.9.0.
- On 30 December came a guide to internships and interviews, a plan for each account, common questions and a few movements on the pages ([release/06](release/06_UI_UX_IMPROVEMENTS.md)). The guide's facts were read on the pages it links to; nobody who hires has read it.
- Before that came work on speech, feedback, the first visit and the tests: [CORE_PRODUCT_REPORT.md](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/docs/CORE_PRODUCT_REPORT.md) has what changed, before and after, and what is still weak.
- All the teaching content was read once for technical mistakes, with computer help: three small ones were found and mended ([CONTENT_REVIEW.md](CONTENT_REVIEW.md)). That is not an approval.
- No person has approved the teaching content or compared the feedback with their own judgement. The owner has heard ten of the 2,282 recordings: eight are approved, and two are said wrong and wait to be recorded again, `dbg-3-10-hint` and `ex-compare-1-09` (`content/audio/listening_review.json`).
- What only the owner can decide is in [OWNER_DECISIONS.md](OWNER_DECISIONS.md).

| Ready for | Answer |
|---|---|
| Publishing the source | Done on 24 December 2026, with private security reports, secret scanning and a protected main branch ([PUBLISHING.md](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/docs/PUBLISHING.md)) |
| A private beta | The software and the material are ready ([beta](beta/README.md)). Missing: a place to run it, and people |
| Version 0.9.0, to show the project and run it yourself | Yes |
| Public version 1.0 | Not yet: also needs content review, a check of the feedback by people, and tests on real devices |

## What is in it

| Content | Amount |
|---|---:|
| Coding problems, each with tests, a rubric and a reference solution | 30 |
| Test cases of those problems: 49 shown, 238 hidden | 287 |
| Lessons: 16 course chapters, 30 AlgoHear lessons, 90 interviews | 136 |
| Questions: 287 knowledge, 40 resume, 32 behavioural, 20 system design | 379 |
| Drills, in eight kinds | 350 |
| Example replays | 35 |
| Recorded clips, about 4.6 hours. The files are kept outside the repository; a site that has them plays them to every visitor | 2,282 |

The words are drafts made with AI help. The voices are made by a computer.

| Part of the website | State |
|---|---|
| Accounts, settings, a copy of one's data, deleting the account | Works |
| Continue with Google | Works with a stand-in for Google. With the real one: the owner still has to try it ([MANUAL_TESTING.md](MANUAL_TESTING.md)) |
| Practice room: Python in the browser, tests, notes, history | Works. Anybody can read a problem; working on it needs an account |
| Interview simulator: an interviewer who follows fixed rules and asks about what the learner wrote or said | Works, also without a connection ([release/04](release/04_ADAPTIVE_INTERVIEWER.md)). Whether people find the questions good: not known |
| Recording spoken answers, playing them back, deleting them | Works with artificial sound in Chrome, Safari's engine on a Mac and Firefox. A short recording with a real microphone was stored in Chrome on 26 December 2026; other browsers with a real microphone are not tried |
| Speech to text on one's own server | Works where the model is installed, and needs a bigger server ([SPEECH.md](SPEECH.md)). Elsewhere learners are told that their voice is only for replay. **Not tried with a real voice**, and so neither is the feedback on spoken words |
| Feedback from fixed rules, with a quote for each point and no score | Works; it compares words, not meaning. On sentences it had not seen, 145 of 166 times that it praised were deserved, and it asked about 7 of 10 wrong statements. On 215 newer ones ([audit](audit/2026-12-30/12_FEEDBACK_ENGINE_EVALUATION.md)) it asked about 39 of 82, not quite half. People have not rated it yet ([release/03_FEEDBACK_EVALUATION.md](release/03_FEEDBACK_EVALUATION.md)) |
| Replay of a session | Works |
| Lessons, questions and drills with review dates; dashboard | Works |
| Plan for the weeks before an interview, ticked by what one does | Works. The shares and times in it are the project's own judgement; nobody has followed one yet |
| Guide to internships, common questions | Open to everybody |
| Admin pages | Work, and need a code from an authenticator app. No phone has scanned the code yet |

## Checks

Run on one Mac (Apple M5, 16 GB). The tests, journeys, types, speed and packages: 30 December 2026, except Firefox, Linux, the speech model and the rehearsal, 29 December ([release/19](release/19_REGRESSION_RESULTS.md)). The rest: 22 December, unless it says otherwise.

| Check | Result |
|---|---|
| API tests, with a real database | 1,654 passed on a computer without the speech model, 18 skipped there |
| Website unit tests | 1,026 passed |
| Content and tool tests | 1,464 passed |
| Browser journeys in Chrome | 102 passed on the Mac that has the speech model and a voice; elsewhere the two for spoken words are skipped |
| The same journeys in WebKit, Safari's engine | On the Mac 98 passed, 4 skipped. On Linux 83 passed, 14 skipped: that build cannot record |
| The same journeys in Firefox | On the Mac 98 passed, 4 skipped, on 30 December. In a Linux container 93 passed, 4 skipped ([release/10](release/10_CROSS_BROWSER_TESTING.md) says which and why) |
| Types, lint, format, generated files | Clean |
| Recordings against their list | 2,282 of 2,282 valid by machine; a second recogniser agrees, apart from eight doubtful clips ([MANUAL_TESTING.md](MANUAL_TESTING.md)); ten heard by the owner (eight approved, two to record again), 2,272 heard by nobody |
| Known weaknesses in packages | None in Python; two in the editor's copy of a library, accepted (TT-26) |
| Secrets in the files and the history of this branch | None found, by Gitleaks 8.30.1 and by a search of our own, on 23 December 2026. The commits of 24 December: only by a search of our own |
| Rehearsal: image, https, database, worker, bucket, mail, sound on and off, backup and restore, going back a version | Passed on 23 December 2026, on this Mac, twice; the second time on `ffe4712`. Passed again on 24 December with the core product work. Going back to `17e3baa` needs one more step, `db downgrade 0016`, which was found and rehearsed then. A fourth time on `7fc5dd9`, going back to `7d52e31`: passed. A fifth on `2b3ac04`, going back to `7fc5dd9`: passed. A sixth on 28 December and more on 29 December, going back to `668ed9d`: passed. Since then it also freezes and loses the database, and opens finished interviews after going back. Work in a folder that Docker can see; in a temporary folder it stops at the web server |
| A fresh copy of the repository, without recordings or keys | Set up in one command, passes every check (18 API tests skipped: the optional speech package), and a new learner's way through the site works ([release/19](release/19_REGRESSION_RESULTS.md)) |
| Coverage of the API | 97.4% of lines, 84.2% of branches, measured before the last small changes. The website is not measured |

These were run on this Mac.

**On GitHub:** all six jobs passed on `4bc1a11`, the end of phase 2, on 23 December 2026 (run 51267177510; 67 journeys passed, 1 skipped). Phase 3, `898b4d4`, did not pass the same day (run 51275423744): five jobs passed, and in the sixth 72 journeys passed, 1 was skipped and 1 failed. The cause was in the test and is mended ([FULL_REVIEW.md](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/docs/FULL_REVIEW.md)). With the review, all six jobs passed on the default branch, `3aa1e4c` (run 51366324085), and with the feedback work on `7e41eaf` (run 51370226568), merged as `40eec48` with the same files. Each time 73 journeys passed and 1 was skipped. Pull request 6 followed, `17e3baa`, with all six jobs passed (run 51483289989). The core product work was merged with pull request 7; on the merged commit, `7d52e31`, all six jobs passed on 24 December 2026 (run 51585627754). They passed again on 26 December 2026 with the temporary link, on `2170df7` (run 51998143955). At the merge of pull request 14, `067f466`, every job passed on 29 December 2026 (run 52584816172), for the first time in three engines: Chrome 95 journeys and 2 skipped, Firefox 93 and 4, WebKit 83 and 14.

| Speed | Result |
|---|---|
| API with 20 learners at once | 95 of 100 answers within 20 ms, no errors in 2,148 requests |
| Largest part of a page visible, on a simulated slow phone | 1.4 to 2.3 seconds on eight pages, the middle of three loads; 2.5 is called good and is the limit here ([release/11](release/11_PERFORMANCE.md)) |

## Version 1.0: what is in and what waits

| Feature of the first plan | Decision | Why |
|---|---|---|
| Feedback from a language model | Later | The rules must first be compared with people (TT-14). It would also cost money for each session and send learners' words to someone else |
| Pictures and sounds of algorithms at work | Later | The 30 AlgoHear lessons explain in words. Nothing else depends on this |
| Importing a session | Later | Learners can download all their data. Nobody has asked to bring it back, and imported files are a way to attack |
| Tags on sessions | Later | The history can be filtered already |
| Languages other than Python | Later | Each needs its own safe runner and tests for all 30 problems |
| Text while the learner is still speaking | Later | Needs a server that is always busy. Text after the session works |
| A study of whether practice helps | Later | Needs learners, consent and an ethics review. Until then the site makes no claim about it |
| More questions | No | 379 questions and 350 drills wait for a first review. More would make that worse |

Nothing in this list stops version 1.0.

## Known limits

- The feedback can miss a good explanation in other words, and lets between 3 and 5 of 10 wrong ones pass without a question, depending on how they are worded.
- Tests run in the learner's browser, so results can be faked and hidden tests can be read. Nothing depends on them.
- The recordings are not in the repository. A fresh copy allows sound but has none to play, so it works as text.
- Not tried: a mail service, and a restore on the real host; real phones (left out by the owner's decision); a real voice with speech to text; screen readers; Windows ([ACCESSIBILITY.md](ACCESSIBILITY.md)).
- No outside expert has tested the security ([SECURITY.md](SECURITY.md)).
