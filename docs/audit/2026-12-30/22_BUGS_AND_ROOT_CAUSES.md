# 22 Bugs and their causes

Grades follow the brief: P0 loses data or stops the product, P1 breaks or misleads a main workflow, P2 is partial, P3 is small.

## Confirmed and repaired

| Id | Grade | What a user saw | Cause |
|---|---|---|---|
| A-01 | P0, in a very short moment | Typing done just before closing the page was gone | The copy made on closing names the version it builds on. When the edit before it was just being stored and got through, the copy looked outdated and was thrown away |
| A-02 | P1 | A described structure that the code does not have was not asked about, though FEEDBACK.md promises it | The comparison with the code covered only some ways of saying it, and no logarithmic times |
| A-03 | P1 | A learner who corrected a mistake was still asked about it | Each sentence was judged alone, without the later one that takes it back |
| A-04 | P2 | Times with another offset when the database server is not in UTC | No connection asked for a time zone |
| A-05 | P2 | `/practice/pair-sum` was "not found"; the accessibility test checked that error page and passed | The address without its last part was never defined, and the test did not check which page it had |
| A-06 | P3 | 470 to 734 lines of errors when the database is unreachable | The command let the driver's error through |
| A-07 | P3 | An API test failed once in a while | Ids made in the same millisecond have no order, and the test relied on one. Proved by standing the clock still: 2 failures in 12 rounds, then 0 in 12 |
| A-08 | P3 | README, STATUS, PORTFOLIO and DEMO gave feedback rates that new sentences do not reach | Rates from older sets, whose misconceptions repeat |
| A-09 | P3 | Test counts in STATUS were old | Written by hand |

## Known and left open

| Id | Grade | What | Why it is open |
|---|---|---|---|
| A-16 | **P1** | About half of newly worded wrong statements pass without a question; 4 of 29 sealed ones even got praise | Needs human labels and real sentences, not more patterns |
| A-17 | P2 | The interviewer does not follow unusual wording or long answers | The same limit |
| A-10 | P3 | After an outage at the start, the learner must press "Try again" | Small; a design choice |
| A-11 | P3 | A refresh without a connection cannot open the page | Needs a service worker, which brings risks of its own |
| A-12 | P3 | A plan with very little time holds more than asked | The owner decides |
| A-13 | P3 | `1` accepted for `True`; some list operations not counted | Hardly matters |
| A-14 | P3 | Three routes answer 422 before asking whose it is | Gives nothing away |
| A-15 | P3 | Some questions are nearly the same | For the person who reviews the content |
| A-18 | P3 | The editor is 2.25 MB | Loads only where code is written |
| A-19 | P3 | Coverage of the website is unknown | Needs a new development package |

Before the repairs, A-02 and A-08 were claims that were not true. That kind of defect costs trust faster than a crash does.
