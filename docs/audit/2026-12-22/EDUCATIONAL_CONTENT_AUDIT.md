# Educational content audit

**Result:** the amount is met and the code in it is right. No person has reviewed the words (TT-15).

## Amounts

| Content | Goal | Found |
|---|---:|---:|
| Coding problems | 30 | 30 (14 easy, 16 medium, no hard) |
| Questions and exercises | 300 | 379 questions and 350 drills |
| Interview variants | 90 | 90 |
| Course chapters | 16 | 16 |
| AlgoHear lessons | 30 | 30 |
| Offline interviewer | 1 | 1, with 13 paths and 64 fixtures |
| Debugging challenges | | 30 |
| Code review exercises | | 8 |

**Questions:** 287 knowledge, 40 resume, 32 behavioural, 20 system design, with no doubles. **Drills:** 120 spoken, 30 gym, 15 interruptions, 57 under pressure, 30 debugging, 8 code review, 60 consistency, 30 studio.

## Problems and solutions

| Test | Result |
|---|---|
| Reference tests for all 64 approaches | Pass |
| **64,000 random comparisons**: 30 problems, 1,000 inputs each, against solutions written separately for this audit from the problem texts | **0 differences** |
| Test cases | 281: 49 shown, 232 hidden |
| Known slow approaches on large tests | Stopped, as they should be |
| Seven problems without a large test | Harmless for six; not for Sorted First Match (TT-12) |
| Debugging challenges | The broken code fails and the fixed code passes, for all 30 |

## Gaps

- All 30 problems are marked `draft`.
- Knowledge questions have four key points each, common mistakes and no full model answer. 52 of 287 have example code.
- No hard problems. That fits the plan, which asked for easy and medium first.
- The level of the content for real learners was never tested.
- The knowledge texts were not checked against outside sources in this audit. Earlier technical corrections are in the Git history.

## Origin

The texts are original to the project and drafted with AI help. The About page says so. The repository's README does not yet, and should (task H2).
