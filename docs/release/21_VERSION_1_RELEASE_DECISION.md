# Version 1.0: the decision

29 December 2026. **Not yet. The version stays 0.9.0.**

Recommended: **a small beta by invitation**, on the software as it is, once there is a place to run it. Call it 1.0 when the lines below that wait for people are done, and not before. A release candidate would promise that only faults are missing; what is missing is proof that the feedback and the content are right.

## Engineering

| Criterion | Status | Evidence |
|---|---|---|
| No open P0 | PASS | None found in the audit or since |
| No open P1 | PASS | [19](19_REGRESSION_RESULTS.md), register |
| Critical regression tests pass | PASS | 19 |
| A fresh installation can be repeated | PASS | [18](18_DEVELOPER_SETUP.md), 19 |
| The database keeps its data | PASS | Restart, outage, restore, going back a version ([15](15_MONITORING_AND_BACKUPS.md)) |
| Supported browsers | PARTIALLY VERIFIED | Three engines ([10](10_CROSS_BROWSER_TESTING.md)). Not Safari itself, not Windows |
| Production build | PASS | The container ran in the rehearsal |

## Product

| Criterion | Status | Evidence |
|---|---|---|
| Feedback avoids misleading claims of correctness | PARTIALLY VERIFIED, HUMAN REVIEW REQUIRED | It says "recognised", never "right". But 21 of 166 praises in first runs were not deserved ([03](03_FEEDBACK_EVALUATION.md)) |
| Mistakes are handled with care | PASS on written cases | It asks and never says "wrong"; 1 of 200 right statements was questioned |
| The interview answers to what the learner does | PASS on written candidates, HUMAN REVIEW REQUIRED | Same buttons, other words, other questions ([04](04_ADAPTIVE_INTERVIEWER.md)) |
| Core content is verified | HUMAN REVIEW REQUIRED | Code run, texts read by the author, 0 of 1,086 approved ([05](05_CONTENT_REVIEW.md)) |
| Progress is reliable | PASS | API tests, journeys, 19 |
| The replay is accurate | PASS | Compared with the stored events |

## User experience

| Criterion | Status | Evidence |
|---|---|---|
| Phones | PARTIALLY VERIFIED | Emulated, 14 sizes ([07](07_MOBILE_VALIDATION.md)) |
| Accessibility | PARTIALLY VERIFIED | Programs and keyboard; no screen reader ([12](12_ACCESSIBILITY.md)) |
| Loading | PASS in the laboratory | At most 2.3 s on a simulated slow phone ([11](11_PERFORMANCE.md)) |
| People can recover from ordinary faults | PASS | Lost connection, lost database, ended sign-in, reload: work stays |
| The main ways are understandable | NOT TESTED | Nobody who is new to it has been watched |

## Production

| Criterion | Status |
|---|---|
| Hosting | IMPLEMENTED — EXTERNAL VERIFICATION PENDING |
| Database at a provider | BLOCKED: no account |
| Storage at a provider | BLOCKED: no account |
| E-mails arrive | BLOCKED: no account |
| Sign-in with Google | BLOCKED: no client |
| Backup and restore | PASS here; not on a real host |
| Monitoring | IMPLEMENTED — EXTERNAL VERIFICATION PENDING: nothing asks from outside |

## People

| Criterion | Status |
|---|---|
| Important content reviewed | HUMAN REVIEW REQUIRED |
| Feedback compared with independent judgement | HUMAN REVIEW REQUIRED |
| Real microphones | PARTIALLY VERIFIED: one short recording by the owner on 26 December |
| Real phones | NOT TESTED |
| Beta users have finished real work | NOT TESTED |

## In numbers

Of 30 criteria 13 pass, 4 of those only on this computer or on written cases. The other 17 wait for people, devices or accounts. [20](20_REMAINING_BLOCKERS.md) lists each with who has to do it.

## What would change the decision

1. Hosted, with e-mail, storage, backups and an outside watch, and `preflight` clean.
2. Two reviewers agree with the feedback often enough: decide the number before they start. Suggested: 9 of 10 praises deserved, in their eyes.
3. The 25 starter items approved by name.
4. Ten beta users, judged by the marks in [docs/beta](../beta/README.md).
5. One iPhone, one Android phone, one screen reader.

The owner decides. No program and no report can.
