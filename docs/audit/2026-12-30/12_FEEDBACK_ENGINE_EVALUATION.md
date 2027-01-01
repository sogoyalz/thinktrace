# 12 Feedback engine

**Verdict: PARTIALLY VERIFIED.** It keeps its promises now, and its praise is mostly deserved. **It still says nothing about roughly half of the wrong statements when they are worded in a new way.** It must be presented as a mirror with hints, never as a judge.

## How it was measured

215 new statements over the 30 problems were written and labelled, and committed (`7dbb1d6`), before any rule was run on them. 141 were open for finding defects; 74 stayed sealed and were run once on the old rules and once on the mended ones. The labels were made by the audit, not by a person who teaches. That limits every number here.

| | Open, before | Open, after | Sealed, before | Sealed, after | All, after |
|---|---:|---:|---:|---:|---:|
| Agrees with the label | 87 of 141 | 98 of 141 | 44 of 74 | 45 of 74 | 143 of 215, 67% |
| Praise that was deserved | 57 of 67 | 61 of 65 | 30 of 34 | 31 of 35 | 92 of 100 |
| Good statements praised | 57 of 79 | 61 of 79 | 30 of 39 | 31 of 39 | 92 of 118 |
| Good statements warned about | 5 of 79 | 0 of 79 | 2 of 39 | 1 of 39 | 1 of 118 |
| Wrong statements asked about | 26 of 53 | 34 of 53 | 13 of 29 | 13 of 29 | 47 of 82, 57% |

**Read the sealed columns.** The gain on the open set comes from mending what that set showed. On the sealed set 1 case of 74 changed. So the repairs keep promises that were broken; they do **not** show that the engine got better in general. The older sets did not move: 160 of 180, 88 of 91, 91 of 98, 92 of 95.

The project's documents said about 7 of 10 wrong statements are asked about. On these sentences, at first sight, it was 39 of 82. README, STATUS, PORTFOLIO and DEMO now say both.

## Weakest kinds (sealed set, small numbers)

Polished nonsense 0 of 3 (0 of 7 in the open set), contradictions 1 of 3, denials 1 of 3, right words in a wrong sentence 2 of 5. Costs are its best part: 12 of 14 after the repair. **Words that do not fit the code: 0 of 3, also after repair A-02**, which works for the plain ways of saying it and not for these.

## What was repaired

- **A-02:** FEEDBACK.md promises that a described structure is compared with the code. "I store every value in a dictionary" beside code without one passed in silence, as did "O(log n)" beside a loop over everything. Both are asked about now. So are costs that contradict themselves: "every value is kept, so constant space", or a whole that costs less than its part.
- **A-03:** somebody who said something wrong and then corrected it was still asked about what they had taken back.

20 tests hold these promises (`tests/test_feedback_promises.py`), and the rules are at revision 13.

## What to do next

No more patterns. Two people who know algorithms should label the [existing kit](../../evaluation/README.md), and real learners' sentences should replace invented ones. Until then every rate is the project marking its own work. All sentences used here are now seen; a new claim needs a new set.

Repeat it: in `apps/api`, `uv run python ../../docs/audit/2026-12-30/evaluation/run_set.py ../../docs/audit/2026-12-30/evaluation/cases_holdout.json /tmp/out.json`. Cases: [new_cases.txt](evaluation/new_cases.txt).
