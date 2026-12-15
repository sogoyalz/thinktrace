# Interview library plan

Snapshot: 2026-12-15 (UTC). This covers the simulated interviews: what exists, what is planned, and the audit against the directive's "up to 90 interview variants".

Every interview is synthetic. The library must label it as a scripted demonstration in two voices, never as a real student or a real interview.

## 1. Variant types

| Type | What it shows | Group naming | Voices |
|---|---|---|---|
| A: strong | A complete interview: clarify, brute force, optimize, justify, test, state complexity | `*-strong` (new), `*-good` (P0) | interviewer + candidate |
| B: weak communication | Correct code with weak reasoning out loud, then a coach line that names what was missing and points to the strong interview | `*-weak` | interviewer + candidate, plus a coach line (instructor voice for the 25 new problems, the P0 coach role for the original 5) |
| C: mistake and recovery | A wrong start the candidate notices and repairs | `*-recover` | interviewer + candidate |

**Voices.** The voice pairs alternate: Matilda with Will, and Eric with River. Each problem keeps one candidate voice across A, B and C, so voice never signals quality.

**Code.** Weak and strong versions describe the same correct algorithm. The difference is the explanation, not the code.

## 2. Coverage by problem (verified)

"gen" means every clip of the group is generated and validated. "written" means the script exists but some audio is missing.

| Problem | A | B | C |
|---|---|---|---|
| pair-sum, sorted-first-match, balanced-delimiters, tree-inorder, shortest-grid-route (P0) | gen | gen | gen |
| duplicate-check, anagram-check, product-of-others, rotated-search, min-stack, reverse-list, cycle-check, merge-sorted-lists, tree-depth, valid-search-tree, level-order, island-count, course-order, stair-ways, fewest-coins, longest-unique-window, merge-intervals, top-k-frequent | gen | gen | 6 of these planned for P2 (see below) |
| all-subsets | gen | written (1 of 6 clips) | – |
| lru-cache | gen | written (0 of 6 clips) | planned P2 |
| anagram-groups, sorted-search, sorted-pair-sum, recent-requests, non-adjacent-sum | – | gen | – |

**P2 recoveries already in the inventory (not written):** rotated-search, island-count, fewest-coins, lru-cache, valid-search-tree, course-order, longest-unique-window and reverse-list.

**Totals:**

| | A | B | C | All |
|---|---:|---:|---:|---:|
| Planned in the inventory | 25 | 30 | 13 | **68** |
| Fully generated now | 25 | 28 | 5 | **58** |
| After the rest of P1 | 25 | 30 | 5 | 60 |

The anchor interviews (A) average 15.8 clips and 729 credits each. Weak variants (B) average 6.3 clips each.

## 3. Audit against 90

The current plan stops at 68, so 22 interviews are missing. The clean way to reach 90 is **one of each type for all 30 problems**:

| Addition | Problems | Estimate |
|---|---|---:|
| 5 strong interviews (A) | anagram-groups, sorted-search, sorted-pair-sum, recent-requests, non-adjacent-sum | about 3,650 credits, about 80 clips |
| 17 recovery interviews (C) | duplicate-check, anagram-check, anagram-groups, product-of-others, sorted-search, sorted-pair-sum, min-stack, recent-requests, cycle-check, merge-sorted-lists, tree-depth, level-order, stair-ways, non-adjacent-sum, merge-intervals, top-k-frequent, all-subsets | about 15,300 credits, about 170 clips (planned size: 10 clips and 1,800 characters each) |
| **Total** | | **about 18,950 credits, about 250 clips** |

**Does it fit?**
- **Credits.** After the remaining plan and the reserve, 29,427 credits are uncommitted. Adding 18,950 leaves about 10,500.
- **Cap.** Total expansion spend would be about 92,700, under the approved cap of 109,500.
- **Ceiling (needs approval).** The full-interview ceiling (22,100) already has room for the 5 strong interviews. The recovery ceiling (7,200) would have to rise to about 22,500. That changes the reviewed plan, so it needs the owner's approval first.
- **Time.** The generation limit is now a factor as well as credits. All P1, P2 and these additions come to roughly 760 more generations. On 2026-12-15 the limit came after 951 generations had been recorded since 00:32 UTC, but ElevenLabs does not publish the limit or its reset time. Roughly two days of generation should fit before the 2026-12-20 05:24 UTC deadline. Treat that as an estimate, not a measurement.

**Order if approved:**
1. Finish P1.
2. Write the 8 planned P2 recoveries and the 22 additions together, with every algorithm claim checked against its pack.
3. Generate recoveries before exercises. Recoveries are the scarcer teaching material.

## 4. Library metadata each interview needs (not done)

- **Code snapshot per turn** (`snapshot` id into `content/problems/<id>/snapshots.json`): missing for all packs.
- **Replay event sequence** for the demo interviews (see `AUDIO_INTEGRATION_PLAN.md`): not authored.
- **Listening review:** none yet. The owner should at least sample every problem's A, B and C before release.
