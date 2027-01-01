# 16 Performance

**Verdict: PASSED for a small beta.** One Mac, server and learners on the same machine, other work running. No real network. Raw: [practice_load.txt](benchmarks/practice_load.txt), [pages_and_runs.txt](benchmarks/pages_and_runs.txt).

## Learners who really practise

Starting, sending events, ending, reading the review, deleting. One API process with its worker, 45 s each.

| At once | Answers a second | Half within | 95 of 100 within | 99 of 100 within | Errors | Feedback ready, middle / 95 of 100 | Processor, of one core |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1.5 | 14 ms | 17 ms | 20 ms | 0 | 1.3 / 2.1 s | 2% |
| 5 | 6.9 | 14 | 21 | 23 | 0 | 1.5 / 2.3 | 8% |
| 10 | 14.6 | 13 | 22 | 65 | 0 | 1.5 / 2.1 | 14% |
| 25 | 37.3 | 11 | 32 | 67 | 0 | 1.5 / 2.2 | 26% |
| 50 | 67.9 | 21 | 137 | 275 | 0 | 1.8 / 2.9 | 53% |

7,647 answers, none wrong. The simulated learners act much faster than people. Memory 73 to 137 MB. Above 50 was not tried.

## Pages, Chrome, nothing cached, no slowdown

Largest part shown after 80 to 140 ms, 213 to 298 kB loaded, layout shift 0.077 on the front page and at most 0.012 elsewhere (good is below 0.1). These are floors, not what a visitor gets; the project's own figure on a slowed-down phone profile, 1.6 s, was not repeated.

Start pressed to editor usable: 0.4 to 0.6 s. The editor is the heaviest file, 2.25 MB (580 kB sent), and loads only where code is written (A-18). Runs: [08](08_PYTHON_EXECUTION_ENGINE.md).

No speed was improved by this audit, so there is no before and after.
