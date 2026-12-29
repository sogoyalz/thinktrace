# The earlier repairs, checked again

The register is `docs/audit/20_BUG_REGISTER_AND_FIXES.md`. The tests that came with the repairs were run against the code from before the audit (`668ed9d`), where they have to fail, and on this branch, where they have to pass.

| ID | On the old code | On this branch | Status |
|---|---|---|---|
| BUG-001 Time zone at sign-up | Its tests fail | Pass. Accounts from before are now asked (09_AUTHENTICATION.md) | FIXED AND VERIFIED |
| BUG-002 Practice time | Fail | Pass | FIXED AND VERIFIED |
| BUG-003 "We sent you an e-mail" | Fail | Pass | FIXED AND VERIFIED |
| BUG-004 "Weaker than the others" | Fail | Pass | FIXED AND VERIFIED |
| BUG-005 Speech journey without a model | Not applicable: a journey | Without the model it is skipped. So that skipping hides nothing, `pnpm test:speech` runs all speech tests with the real model and **fails** when the model is missing: 52 tests and 4 journeys passed | FIXED AND VERIFIED |
| BUG-006 Database outage | Fail | Pass | FIXED AND VERIFIED |
| BUG-007 Focus in Safari | Fail | Pass, and the replay journey passes in WebKit | FIXED AND VERIFIED |
| BUG-008 Journeys tied to Chrome | Not applicable: journeys | Pass in WebKit 27.2 | FIXED AND VERIFIED |
| BUG-009 Sign-in ends while a page is open | Fail | Pass | FIXED AND VERIFIED |
| BUG-010 Site storage off | Fail | Pass | FIXED AND VERIFIED |
| BUG-011 API left running | Fails when the old fault is put back | `tests/test_local_scripts.py`; there was no test before | FIXED AND VERIFIED |

In numbers: on the old code, 11 API tests in 5 files and 7 website tests in 5 files fail, all of them about these repairs.

All journeys at commit `1368366`: Chrome 85 passed; WebKit 81 passed, 4 skipped (their two files need Chrome's pretend microphone; one of the four only types, and could run). A first WebKit run is not counted: the browser was not installed, so no test started.

## Found since

| ID | Severity | What happened | Repair | Found by | Status |
|---|---|---|---|---|---|
| BUG-012 | P3 | Eight data files were not formatted, which would have failed the checks on GitHub | Formatted | `pnpm check` | FIXED AND VERIFIED |
| BUG-013 | P2 | In recordings turned into text, a sentence before a pause ended after the pause, up to 10 seconds late, so the replay marked the wrong moment | A sentence ends where the voice does | speech tests with pauses | FIXED AND VERIFIED |
| BUG-014 | P1 | **Work could be lost.** Leaving the practice room and coming straight back showed the notes and code from when it was first opened, and typing replaced the newer ones | The room opens again with the work as it is | a new journey | FIXED AND VERIFIED: the journey fails on the old code |
| BUG-015 | P2 | Feedback warned about a right sentence with "because then" in it | Read as a reason, not as an order | 67 casual sentences | FIXED AND VERIFIED |
| BUG-016 | P2 | "Getting started" can be opened again, and then replaced a time zone chosen in Settings with the browser's | It no longer sends one | reading the code for the time zone question | FIXED AND VERIFIED by a unit test on what is sent |
| BUG-017 | P3 | Whoever changed the time zone from UTC could not choose UTC again: browsers leave it out of their list | It is always offered | a new journey | FIXED AND VERIFIED |

BUG-014 is older than the audit, and the audit did not find it.
