# Release readiness report

Written on 22 December 2026 about commit `ea1cc02`, which follows the last pushed commit `632d856`. It is a report of that day; [STATUS.md](STATUS.md) is kept up to date.

## Verdict on publishing the source: NO-GO today

Nothing was found that must be hidden, and no known defect in the code stands in the way. Three things do:

| | What is missing | Who | What ends it |
|---|---|---|---|
| 1 | The checks on GitHub failed on `632d856`. The correction is made and tested here, but has not run there | Owner allows a push | All six jobs of *Checks* green on the commit to be published |
| 2 | `LICENSE` says "This repository is private". That becomes false with the switch | Owner approves a scope | [LICENSING_PROPOSAL.md](LICENSING_PROPOSAL.md), four answers |
| 3 | An e-mail address of the owner is in every commit and becomes public, as do the provider details (TT-20) | Owner accepts it or chooses another way | [OWNER_DECISIONS.md](OWNER_DECISIONS.md), 5 and 7 |

When these three are done, the verdict is **GO**. The steps are in [PUBLISHING.md](PUBLISHING.md); private vulnerability reports must be turned on at once after the switch.

## Five separate decisions

| Decision | Answer | Why |
|---|---|---|
| Publishing the source on GitHub | **NO-GO** today | The three points above |
| Private beta | **NO-GO** | No hosting, mail or address exists (TT-21). Real microphones, phones and screen readers are not tried (TT-22). The steps are rehearsed on one Mac |
| Public website | **NO-GO** | The same, and nobody has reviewed the content (TT-15) or compared the feedback with people (TT-14) |
| Public audio | **NO-GO** | The right to hand it out is not settled (TT-17), and nobody has listened to it (TT-16) |
| Portfolio and resume | **GO**, with the words in [PORTFOLIO.md](PORTFOLIO.md) | Each claim there has evidence. A link to the code works only after publishing. No recordings in a public video |

## 1. GitHub Actions

| Commit | Workflow | Result |
|---|---|---|
| `632d856`, the last pushed | Checks | **Failed.** Website, API and Server image passed. *Audio and content tools* failed in 2 tests. *Browser journeys* and *Speed limits* did not run |
| `22c9c02`, `5b9f348` | Checks | Cancelled by newer pushes |
| `28d9a47`, the audited commit | Checks, Dependency audit | Passed. The last commit that is green in full |

**Cause.** Two new tests start the API's rules, and that job never installed the API's packages. The test of a fresh copy had installed both and so hid it. **Correction:** the job installs them, and the tool says what to do when they are missing. The new browser journeys and speed limits have therefore not run on GitHub for any commit since the audit.

## 2. The 28 findings

| Status | Findings |
|---|---|
| Resolved (12) | TT-01, TT-04 to TT-13, TT-27 |
| Mitigated (5) | TT-02, TT-03, TT-22, TT-23, TT-28 |
| Accepted, limits written down (3) | TT-24, TT-25, TT-26 |
| Outstanding (8) | TT-14 to TT-21 |

**Changed in this check:** TT-03 was called resolved. The praise is gone, but an interview can still be finished with the buttons alone, so it is mitigated. [REMEDIATION_TRACKER.md](REMEDIATION_TRACKER.md) has the cause, fix, tests and limits of each.

Of the outstanding ones, only TT-18 (licence), TT-19 (security contact) and TT-20 (provider details) concern publishing the source. TT-19 is prepared.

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
| `private/`, `.env`, `.local/`, backups | Ignored by git and never committed |
| Pictures | Three, with test accounts at `example.com` |
| Logs of old workflow runs | Nothing private in the 20 that still exist |

**The limits.** The search used patterns written for this project, not a second tool such as gitleaks, which is not installed. It lowers the risk; it does not prove that nothing is there. The 14 files stored by old workflow runs were not opened: delete them before the switch.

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

The fresh copy was made from the local repository. A copy from GitHub itself is only the same after a push.

## 6. Documents and pictures

- `README.md`, its pictures and the project description on GitHub agree with what the site does. The licence section waits for decision 2.
- The security policy now sends people to GitHub's private form. The contributing guide no longer calls the project private.
- Two outdated descriptions of the content modules and two generation logs moved to [archive](archive); nothing was deleted, and the history is unchanged.
- `AGENTS.md` and short notes on decisions "in chat" inside audio scripts are working notes. They are harmless, but look unfinished to a visitor. They were left as they are.

## 7. What only a person can do

[MANUAL_TESTING.md](MANUAL_TESTING.md) is the list: listening, a real microphone, phones, keyboard and VoiceOver, reading. None of it has been done.
