# Question bank plan

> **Out of date.** From 14 to 18 December 2026, kept as a record and not updated. What is true now is in [STATUS.md](../../STATUS.md).

Snapshot: 2026-12-15 (UTC). The directive's target is 300 unique questions. These are counted separately from audio files: one question can have several clips (prompt, hints, feedback), and many clips are not questions.

## 1. Target and state

| Content | Target | Written | With audio | Where |
|---|---:|---:|---:|---|
| Coding problems | 30 | 30 | 30 (anchor or weak interview for each) | `content/problems/<id>/` |
| Problem follow-ups | 120 | 120 | 120 | `problem.json` `follow_ups` (4 each); audio in `fu-<id>` |
| Verbal reasoning | 50 | 0 | 0 | planned: `ex-verbal-1..5` (P2) |
| Debugging | 30 | 0 | 0 | planned: `dbg-1..3` (P2) |
| Complexity | 30 | 0 | 0 | planned: `ex-complexity-1..3` (P2) |
| Algorithm comparison | 20 | 0 | 0 | planned: `ex-compare-1..2` (P2) |
| Edge cases | 20 | 0 | 0 | planned: `ex-edge-1..2` (P2) |
| **Total** | **300** | **150** | **150** | |

**Not counted as questions:**
- The 60 problem hints (2 per problem): they support the follow-ups.
- The 112 generic interviewer lines.
- The 16 weak vs strong comparisons (`cmp-*`), which are communication contrasts, not algorithm-comparison questions.

## 2. What each question carries

**Problem packs (verified by `tests/test_problems.py`):**
- An original statement, constraints and assumptions, and learning objectives.
- Approaches with complexity, plus a correctness argument.
- Edge cases, common and communication mistakes, 4 follow-ups and 2 hints.
- A reference solution with a brute force, `tests.json`, and a six-criterion rubric.
- Every approach passes every case and agrees with the brute force on 300 seeded random inputs.

**Follow-ups** (`problem.json` and `fu-<id>` turns):
- `stage`: reasoning 30, implementation 20, testing 19, complexity 15, assumption 13, correctness 13, optimization 10.
- `trigger`: the candidate behaviour that prompts the follow-up, for example "candidate gives nested loops".
- `difficulty`, `expected` points with accepted alternatives, and a `rubric` criterion.

**Planned P2 exercises** (only the prompt is audio):
- Text only: the reference answer, accepted alternatives, a rubric, hints and feedback.
- Debugging challenges must ship runnable buggy and fixed code, and a test that fails on the bug and passes on the fix, before any audio is generated.

## 3. Rules for the remaining 150

- Original wording only. No judge-site titles, employer questions or copied statements.
- Each question is tied to the 30-problem curriculum or a named concept, so the course, AlgoHear and the interviewer can link to it.
- Notation is written for speech ("Big O of n squared", not the symbols); `validate --scripts-only` enforces this.
- Complexity answers must match the approach list of the relevant pack.
- Write scripts before generating, keeping P2 order: the remaining 8 recoveries first (see `INTERVIEW_LIBRARY_PLAN.md`), then exercises and debugging, then coaching.

## 4. Open questions for the owner

- Whether verbal-reasoning prompts may reuse problem contexts from the 30 packs. Recommended: yes, it keeps the bank coherent.
- Whether debugging challenges are Python only (the packs are Python), or also need a second language.
