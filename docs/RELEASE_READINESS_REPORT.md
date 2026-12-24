# Release readiness report

Written on 22 December 2026 and brought up to date the same evening, after the checks on GitHub had run on `739d22e` (`739d22ec9300454e16873ddeca524a9046b6a297`). It is a report of that day; [STATUS.md](STATUS.md) is kept up to date.

> **Since then:** the owner made the repository public on 24 December 2026. The verdict below is the one of 22 December and is not changed. What still has to be done is in [PUBLISHING.md](PUBLISHING.md).

## Verdict on publishing the source: NO-GO until two questions are answered

The code is ready. Two different searches found no secret, no known defect stands in the way, and the licences are in place (TT-18). What is left are two answers only the owner can give, because they cannot be taken back:

| | Question | Where |
|---|---|---|
| 1 | The owner's e-mail address is in every commit: leave it (suggested), rewrite, or start new? | [OWNER_DECISIONS.md](OWNER_DECISIONS.md), 7 |
| 2 | The plan and credits used for the recordings are in the files (TT-20): keep them (harmless), or remove them? | [OWNER_DECISIONS.md](OWNER_DECISIONS.md), 5 |

With both answered and the checks green on the commit to be published, the verdict is **GO**. The checklist is at the end.

## Five separate decisions

| Decision | Answer | Why |
|---|---|---|
| Publishing the source on GitHub | **NO-GO** until two questions are answered | The two above. Nothing else blocks it |
| Private beta | **NO-GO** | No hosting, mail or address exists (TT-21). Real microphones, phones and screen readers are not tried (TT-22). The steps are rehearsed on one Mac |
| Public website | **NO-GO** | The same, and nobody has reviewed the content (TT-15) or compared the feedback with people (TT-14) |
| Public audio | **NO-GO** | The right to hand it out is not settled (TT-17), and nobody has listened to it (TT-16) |
| Portfolio and resume | **GO**, with the words in [PORTFOLIO.md](PORTFOLIO.md) | Each claim there has evidence. A link to the code works only after publishing. No recordings in a public video |

## 1. GitHub Actions

Run 51218068013 of *Checks*, on `739d22e`, the newest commit on GitHub when it ran:

| Job | Result |
|---|---|
| Website | Passed |
| Audio and content tools | Passed |
| API | Passed |
| Server image | Passed |
| Browser journeys | Passed: 60, and 1 skipped (speech to text) |
| Speed limits | Passed |

The run before it, on `632d856`, had failed: two new tests start the API's rules, and the job for the content tools never installed the API's packages. The test of a fresh copy had installed both and so hid it. The job installs them now, and the tool says what to do when they are missing.

*Dependency audit*, a separate workflow that starts only when packages change, was started by hand on the same commit: passed (run 51219668704).

## 2. The 28 findings

| Status | Findings |
|---|---|
| Resolved (13) | TT-01, TT-04 to TT-13, TT-18, TT-27 |
| Mitigated (5) | TT-02, TT-03, TT-22, TT-23, TT-28 |
| Accepted, limits written down (3) | TT-24, TT-25, TT-26 |
| Outstanding (7) | TT-14 to TT-17, TT-19 to TT-21 |

**Changed in this check:** TT-03 was called resolved. The praise is gone, but an interview can still be finished with the buttons alone, so it is mitigated. [REMEDIATION_TRACKER.md](REMEDIATION_TRACKER.md) has the cause, fix, tests and limits of each.

TT-18 was resolved last, when the owner chose the licences. The seven that are outstanding, checked again one by one:

| Finding | True today | Blocks publishing the source |
|---|---|---|
| TT-14 Feedback never compared with people | No annotation exists; the procedure is ready | No. It is said openly |
| TT-15 Content not reviewed by a person | No item is approved | No. It is said openly |
| TT-16 Audio not listened to | No clip is recorded as heard | No. The audio is not in the repository |
| TT-17 Right to publish the audio | Not settled | No, for the same reason |
| TT-19 No address for security reports | The policy is written; GitHub offers its form only to public repositories | No. It is the first step after the switch |
| TT-20 Provider details in the files | No key and no account number | No, but the owner should say yes |
| TT-21 Never deployed | Rehearsed on one Mac | No |

## 3. The defects, reproduced

The same scripts ran against the audited commit `28d9a47` and the current code.

| Finding | Audited commit | Now |
|---|---|---|
| TT-01 A null character in a note, an answer or a search | Error 500, for ever | Saved with a replacement sign, or refused with 422 |
| TT-01 Half of a character pair (a lone surrogate) | Error 500 | Saved, replaced |
| TT-02 Real strong answers, 25 | 16.9 of 18 points | 92.0% of the parts found, no points |
| TT-02 The same words shuffled | 11.9 of 18 points | 0.0% |
| TT-02 Nonsense with the right connecting words | 9.0 of 18 points | 4.4%: still fooled sometimes |
| TT-03 An interview with buttons only | "That sounds solid", "Those are well-chosen tests" | No praise. It still reaches the end |
| TT-04 Open sessions of one account, 60 tried | 60 | 20 |
| TT-04 Data in one session | No limit in the code | Refused as full after about 20 MB |
| TT-05 A job that kills its worker, 3 tries allowed | 12 of 12 rounds, no end | 3, then marked as failed |
| TT-06 Agreeing to terms called "any-old-string" | Account made | Refused |
| TT-07 Three ways of leaving a program | Escaped the judge | Each reported by its name |
| TT-08 A log row eleven years old, after tidying | Kept | Deleted |
| TT-10 Foreign keys without an index | 5 | 0 |
| TT-12 A linear search on the binary search problem | Passes 10 of 10 | Fails 2 of 12 |
| TT-27 API documentation in staging | On | Off |

Not run side by side: TT-09 (reading files in pieces) and TT-11 (unused code) are covered by the current tests and a reading of the code. TT-13 is documents. In both versions, 107 routes were probed: no change without a CSRF token, all 27 admin routes refuse a learner, and nine ways into another learner's session answer 404.

## 4. Secrets and private things

| Looked at | Result |
|---|---|
| All 3,211 file versions in 212 commits, 1,235 current files, all commit messages | No key, token, private key, card or phone number |
| Kinds of files ever committed | No sound, database, archive, log or certificate. One settings file: `.env.example`, without secrets |
| Passwords found | Only those of the local and test database, meant to be read |
| `private/`, `.env`, `.local/`, backups, sound files, archives and database copies | Ignored by git and never committed |
| Pictures | Three, with test accounts at `example.com` |
| Logs of old workflow runs | Nothing private in the 20 that still exist |

**Gitleaks 8.30.1**, a tool made for this, read a fresh copy from GitHub: all files and all 213 commits. With its own rules it reported 1,572 places, all of one kind: names of saved transcripts in `docs/automation/TRANSCRIPT_VERIFICATION.json`, which look like keys. All 1,018 different ones were calculated again from the hash they come from, and all agree. `.gitleaks.toml` now names this one exception, for one rule, one file and one shape. With it, both searches find nothing, and planted false keys are still found, also in that file.

**The files of old workflow runs.** All 14 were opened, with the archives inside them. Nothing private; nothing worth keeping:

| What | Holds |
|---|---|
| 12 speed reports, about 4 to 5 MB each | Lighthouse pages of the site, times, and logs of a temporary server at `127.0.0.1` |
| 2 reports of failed browser journeys, 6 and 22 MB | Pictures and requests of test accounts at `example.com`, their sign-in cookies for a database that ended with the run, and three short recordings of Chrome's made-up microphone. Gitleaks points at one 12-character token in them, of the development server |

No recording of the content is among them. They run out by themselves within a week of each run.

**Limits.** Tools lower the risk; they do not prove that nothing is there.

**What does become public:** an e-mail address in every commit, the name and contact address in the legal pages, the hidden tests and answers of the problems, and the plan and credits used for the recordings.

## 5. Tests and checks

Run in a fresh copy of `ea1cc02` without recordings, settings file or keys, on one Mac (Apple M5).

| Check | Result |
|---|---|
| API, with a real database | 1,067 passed, 1 skipped (the optional speech package) |
| Website units | 771 passed |
| Content and tools | 1,404 passed |
| Browser journeys, Chrome | 60 passed, 1 skipped (speech to text needs a voice and a model) |
| The same journeys in WebKit, Safari's engine | 60 passed, 1 skipped, in one full run |
| Lint, format, types, generated files, notices, website build | Clean |
| Import of the content, as a trial | Valid, 444 files |
| Known weaknesses in packages | Python 0; JavaScript 2, accepted (TT-26) |
| Recordings against their list (in the owner's folder) | 2,282 of 2,282 valid by machine |
| Deployment rehearsal | Passed: image, https, database, worker, bucket, mail, two journeys, backup and restore of 40 tables |
| Speed | Within the limits. 20 learners at once: 95 of 100 answers within 22 ms, 2,241 requests, none failed. Largest part of a page visible on a simulated slow phone: 2.5 to 3.1 s on five pages (2.5 is called good, the limit here is 4) |

WebKit ran in the older build that is installed on this Mac, not the one this version of Playwright expects. The speed check, the rehearsal and the recordings check used the working copy, which has the same code. **Never run:** Firefox, a real phone, a real microphone, a screen reader used by a person.

The fresh copy was made from the local repository. The checks on GitHub have since built and tested `739d22e` from GitHub itself.

## 6. Documents and pictures

- `README.md`, its pictures and the project description on GitHub agree with what the site does. The licence section says what [LICENSING.md](LICENSING.md) explains.
- The security policy now sends people to GitHub's private form. The contributing guide no longer calls the project private.
- Two outdated descriptions of the content modules and two generation logs moved to [archive](archive); nothing was deleted, and the history is unchanged.
- `AGENTS.md` and short notes on decisions "in chat" inside audio scripts are working notes. They are harmless, but look unfinished to a visitor. They were left as they are.

## 7. What only a person can do

[MANUAL_TESTING.md](MANUAL_TESTING.md) is the list: listening, a real microphone, phones, keyboard and VoiceOver, reading. None of it has been done.

## 8. The checklist for publishing

Before:

- [x] The licences are chosen and applied.
- [ ] Owner: leave the e-mail address in the history, or choose B or C.
- [ ] Owner: keep or remove the provider details.
- [ ] Owner: delete the files of old workflow runs, or let them run out.
- [ ] All six jobs of *Checks* green, and *Dependency audit* started by hand and green, on the commit to be published.
- [ ] `gitleaks git .` and `gitleaks dir .` find nothing in a fresh copy of that commit.
- [ ] `git ls-remote --heads origin` shows one branch.

The switch, by the owner: Settings, General, Danger Zone, Change visibility.

Right after, in this order:

- [ ] Turn on private vulnerability reports, because the security policy points to them.
- [ ] Turn on secret scanning with push protection, and dependency alerts.
- [ ] Protect the main branch: no forced push, no deletion, the checks required.
- [ ] Look at the page without being signed in: README, pictures, links, licence.

[PUBLISHING.md](PUBLISHING.md) has the same steps with the commands.
