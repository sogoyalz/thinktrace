# Status

**This is the one document that says where the project stands.** Last changed 22 December 2026. Older reports are in [archive](archive) and are not updated.

## In short

- The website is built and runs on a developer's computer. It has never been deployed.
- An audit on 22 December 2026 found 28 problems. [REMEDIATION_TRACKER.md](REMEDIATION_TRACKER.md) says what became of each.
- No person has approved the teaching content, listened to the recordings, or compared the feedback with their own judgement.
- What only the owner can decide is in [OWNER_DECISIONS.md](OWNER_DECISIONS.md).

| Ready for | Answer |
|---|---|
| Publishing the source | Not yet: the owner's yes to two questions ([RELEASE_READINESS_REPORT.md](RELEASE_READINESS_REPORT.md)) |
| A private beta | Not yet: no hosting. The code and the steps are rehearsed |
| Public version 1.0 | Not yet: also needs content review, a check of the feedback by people, and tests on real devices |

## What is in it

| Content | Amount |
|---|---:|
| Coding problems, each with tests, a rubric and a reference solution | 30 |
| Test cases of those problems: 49 shown, 234 hidden | 283 |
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
| Practice room: Python in the browser, tests, notes, history | Works |
| Interview simulator: an interviewer who follows fixed rules | Works |
| Recording spoken answers, playing them back, deleting them | Works in Chrome; other browsers with a real microphone are not tried |
| Speech to text on one's own server | Works, off by default, needs a bigger server |
| Feedback from fixed rules, with a quote for each point and no score | Works; it compares words, not meaning ([FEEDBACK.md](FEEDBACK.md)) |
| Replay of a session | Works |
| Lessons, questions and drills with review dates; dashboard | Works |
| Admin pages | Work; no second step at sign-in |

## Checks

Run on 22 December 2026 on one Mac (Apple M5, 16 GB).

| Check | Result |
|---|---|
| API tests, with a real database | 1,155 passed |
| Website unit tests | 803 passed |
| Content and tool tests | 1,404 passed |
| Browser journeys in Chrome | All 64 passed; the one for speech to text needs a model that is not in the repository |
| The same journeys in WebKit, Safari's engine | 60 passed in one run before Google sign-in was added; the journeys about accounts and Google passed after it. Speech to text is skipped there. Not run in full on the new look |
| Types, lint, format, generated files | Clean |
| Recordings against their list | 2,282 of 2,282 valid by machine; nobody has listened |
| Known weaknesses in packages | None in Python; two in the editor's copy of a library, accepted (TT-26) |
| Secrets in the files and the history of this branch | None found, by Gitleaks 8.30.1 and by a search of our own |
| Rehearsal: image, https, database, worker, bucket, mail, backup and restore | Passed, on this Mac |
| A fresh copy of the repository, without recordings or keys | Installs, builds, passes its tests (one skipped: the optional speech package) and the browser journeys (60 passed, one skipped: speech to text) |
| Coverage of the API | 97.4% of lines, 84.2% of branches, measured before the last small changes. The website is not measured |

These were run on this Mac.

**On GitHub:** all six jobs passed on `7f97a71`. On `5879473`, the new look, five passed. The sixth, the browser journeys, was ended after 13 minutes by an internal error of GitHub, so it has no result for that commit.

| Speed | Result |
|---|---|
| API with 20 learners at once | 95 of 100 answers within 21 ms, no errors in 2,287 requests |
| Largest part of a page visible, on Lighthouse's simulated slow phone | 2.6 to 3.3 seconds on five pages; 2.5 is called good, the limit here is 4 |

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

- The feedback can miss a good explanation in other words, and accept a false one that uses the right words.
- Tests run in the learner's browser, so results can be faked and hidden tests can be read. Nothing depends on them.
- The recordings are not in the repository. A fresh copy allows sound but has none to play, so it works as text.
- Not tried: a real host, bucket and mail service; real phones; screen readers; Windows ([ACCESSIBILITY.md](ACCESSIBILITY.md)).
- No outside expert has tested the security ([SECURITY.md](SECURITY.md)).
