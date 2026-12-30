# 08 Python execution in the browser

**Verdict: PASSED for its purpose.** It protects the page from code a learner pastes. It is not a sandbox for hostile code, and the documents say so.

| Check | Result |
|---|---|
| First run, Python starting included | 1.8 s with files from this computer; a real connection must load Python first |
| Later runs | 0.8 s in the middle, 1.3 s at worst, over 121 runs in one page |
| Memory of the page | 13.7 MB at the start, 20.1 MB after 121 runs: no leak seen |
| An endless loop | 20 of 20 keys typed meanwhile were taken within 0.2 s; the run is stopped |
| Too much memory (limit 512 MB), too much output, deep recursion, left-over state, network | Stopped or refused in the journeys `runner.spec.ts` and `security.spec.ts`, in Chrome, WebKit and Firefox |
| Every reference solution of the 30 problems | Passes in the browser |
| The tests themselves | An independent solution for each problem agrees with the stored ones on 25,600 random inputs ([oracle_check.txt](evidence/oracle_check.txt)) |
| Do the tests notice wrong code? | 971 broken versions: 825 noticed, 146 behave the same as the right one, 0 wrong and unnoticed |

A slow answer is told apart from a wrong one: the quadratic Pair Sum passes 8 of 9 and "ran out of time".

Small things left (A-13): in exact comparison `1` counts as `True`, and the list that counts steps does not count some rare operations.

Each run takes about 0.8 s because it starts a fresh interpreter. That is the price of runs that cannot influence each other; keep it.
