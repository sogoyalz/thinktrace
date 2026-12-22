# Technical content audit

> **Out of date.** From 15 December 2026, kept as a record and not updated. What is true now is in [STATUS.md](../../STATUS.md).

Audit of 2026-12-15. This audit has two parts:
1. A full read of every script, generated or queued.
2. Every coding problem and every debugging challenge run in isolated processes.

## 1. Script review

Every script was read, generated or not: 225 groups and 1,892 clips. The scripts went into six bundles, each read by an independent automated review pass, not a person. Each pass:
- checked every clip against the problem's `problem.json`, `reference.py` and `tests.json`;
- recomputed every numeric example by hand;
- checked that every deliberate mistake in a weak or recovery interview is named and corrected within its group.

| Bundle | Content | Clips read | Groups | Critical | Major | Minor | Cosmetic |
|---|---|---|---|---|---|---|---|
| 1 | full strong interviews | 395 | 25 | 0 | 1 | 4 | 1 |
| 2 | recovery interviews | 250 | 25 | 0 | 0 | 3 | 1 |
| 3 | interviewer bank, follow-ups, weak variants | 482 | 68 | 0 | 0 | 7 | 0 |
| 4 | AlgoHear and course | 140 | 46 | 0 | 2 | 6 | 1 |
| 5 | debugging, exercises, worked interviews | 271 | 20 | 0 | 0 | 4 | 1 |
| 6 | comparisons, coaching, modules, onboarding, other | 354 | 41 | 0 | 2 | 4 | 0 |
| **Total** | | **1,892** | **225** | **0** | **5** | **28** | **4** |

I checked every major finding by hand against the problem files before reporting it, and all 5 hold:
- 4 are generated clips, listed in [REGENERATION_REQUIRED.md](REGENERATION_REQUIRED.md) section A.
- 1 is queued (`studio-duplicate-check`).

Four of the five repeat one idea: that "sorting a copy" saves memory compared with a hash set. The best place to fix it is the shared wording in the comparison and course material.

The raw findings, including evidence and suggested text for each, are in `private/audit/script_review/findings1–6.json`. They stay in private because they quote the scripts.

### All findings

| Severity | Asset id | Generated? | Kind | Issue |
|---|---|---|---|---|
| major | ah-priority-queues-02 | yes | misleading | "Max heap of everything costs more when k is small" contradicts linear heapify; n + k log n is not worse than n log k. |
| major | cmp-trade-offs-strong | yes | technical error | "If memory were tight, I'd sort instead". A sorted copy is also O(n) memory. |
| major | course-15-defending-03 | yes | technical error | "Sorting a copy would use less extra space" than the hash map. |
| major | duplicate-check-strong-16 | yes | misleading | Same "sort a copy if memory were tight" error. |
| major | studio-duplicate-check | queued | contradiction | "Sorting uses less memory" against the studio's own O(n) "sort a copy" entry. |
| minor | ah-backtracking-02 | yes | misleading | Permutations called exponential; they are factorial. |
| minor | ah-balanced-trees-02 | yes | incomplete | "Many languages provide a sorted map". Python, the language of every problem, has none in its standard library. |
| minor | ah-binary-search-02 | yes | incomplete | "Three comparisons" depends on the midpoint rounding and on counting probes. |
| minor | ah-heaps-02 | yes | incomplete | The n log n holds only for pushing values one at a time; it skips the space benefit. |
| minor | ah-shortest-paths-02 | yes | incomplete | Bellman-Ford without negative cycles or its cost. |
| minor | all-subsets-recover-10 | yes | misleading | The stated reason supports 2^n, not n·2^n. |
| minor | anagram-check-strong-12 | yes | incomplete | The length check is needed for correctness ("ab" vs "a" with zip), not only for bounds. |
| minor | bd-weak-06 | yes | misleading | The example does not show why per-type counters fail; crossed brackets do. |
| minor | coach-2-07-feedback | queued | technical error | "About half the nodes" holds only for perfect trees. |
| minor | course-09-dynamic-programming-03 | yes | incomplete | The recurrence omits the coin ≤ amount guard and the infinity placeholder. |
| minor | dbg-1-05-explanation | yes | misleading | "Minus one" sounds like the general answer. |
| minor | dbg-1-08-explanation | queued | incomplete | Explains only the first comparison of the off-by-one. |
| minor | dbg-2-08-hint | queued | misleading | Which list runs out depends on the values, not the lengths. |
| minor | ex-edge-2-10 | queued | misleading | Midpoint overflow does not happen in Python. |
| minor | fu-all-subsets-4 | yes | misleading | "Two to the n minus one" is ambiguous when spoken. |
| minor | ivb-conclude-10 | yes | conversation | "That was a good session" can play after a weak session. |
| minor | ivb-support-04 | yes | misleading | The generic hint always points to a hash map. |
| minor | level-order-strong-16 | yes | technical error | The queue can hold slightly more than the widest level. |
| minor | non-adjacent-sum-weak-08 | yes | uncorrected mistake | "Max of the previous two" is wrong, not just unexplained. |
| minor | onb-06 | yes | contradiction | "Never interrupts unless asked" versus the interruption drills. |
| minor | product-of-others-strong-07 | yes | misleading | The two-zeros clause states the output rather than how division fails. |
| minor | sfm-recover-06 | yes | incomplete | The lower-bound fix omits the "one past the end" check. |
| minor | stair-ways-recover-05 | yes | conversation | "The contract says so too", but the spoken contract never said it. |
| minor | top-k-frequent-recover-10 | yes | incomplete | Gives time only, not the total or the space. |
| minor | top-k-frequent-strong-08 | yes | incomplete | Skips the heap fill phase. |
| minor | top-k-frequent-weak-06 | yes | misleading | "Compared once" leaves out the log k replacement cost. |
| minor | valid-search-tree-weak-06 | yes | incomplete | The counterexample's shape is not given. |
| minor | vs-ins-coach | yes | misleading | Explains termination, not correctness. |
| cosmetic | ah-binary-search-trees-02 | yes | other | Height counted in nodes rather than edges. |
| cosmetic | dbg-2-09-explanation | queued | other | "Holding one" is ambiguous when spoken. |
| cosmetic | longest-unique-window-strong-02 | yes | conversation | Asks "contiguous?" right after the statement said so. |
| cosmetic | valid-search-tree-recover-05 | yes | other | "Compares each pair once" is unclear when heard. |

### Not verified by the review

- Product claims made in onboarding, such as privacy and session length ("about forty minutes"). No app code exists to check them against.
- The code that decides when the generic interviewer-bank clips play. It does not exist yet, so the risk in the `ivb-support-04` and `ivb-conclude-10` findings depends on how that code gets written.
- Exercise model answers. Only the prompts are recorded as audio.

## 2. Code audit (isolated execution)

Script: `scripts/audit/code_audit.py`. Output: `private/audit/code_audit.json`. Isolation:
- every pack and every challenge runs in its own `python -I` subprocess;
- with a CPU limit and a wall-clock timeout;
- without the repository's own test helpers.

| Check | Result |
|---|---|
| Problem packs | 30 |
| Approaches | 64, all run on every authored case: 445 case runs, 0 failures |
| Random agreement | 1,000 random inputs per pack, all approaches compared with each other: 0 disagreements |
| Debugging challenges | 30. Each buggy version fails its reveal case with exactly the recorded wrong output and passes at least one other case. Each fixed version passes every case. |

The repository's own test suite checks the same contracts with 300 random inputs. The figures above come from an independent rerun, not a copy of those results.
