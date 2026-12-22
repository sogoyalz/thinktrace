# Interview library plan

> **Out of date.** From 14 to 18 December 2026, kept as a record and not updated. What is true now is in [STATUS.md](../../STATUS.md).

Snapshot: 2026-12-15 (UTC). This covers the simulated interviews: what exists, what is planned, and how the library reaches the directive's 90 interview variants.

Every interview is synthetic. The library must label it as a scripted demonstration in two voices, never as a real student or a real interview.

## 1. Variant types

| Type | What it shows | Group naming | Voices |
|---|---|---|---|
| A: strong | A complete interview: clarify, brute force, optimize, justify, test, state complexity | `*-strong` (new), `*-good` (P0) | interviewer + candidate |
| B: weak communication | Correct code with weak reasoning out loud, then a coach line that names what was missing and points to the strong interview | `*-weak` | interviewer + candidate, plus a coach line (instructor voice for the 25 new problems, the P0 coach role for the original 5) |
| C: mistake and recovery | A plausible wrong start; a concrete input exposes it; the candidate traces it, names the broken assumption, fixes it and re-tests | `*-recover` | interviewer + candidate |

**Voices.** The voice pairs alternate: Matilda with Will, and Eric with River. Each problem keeps one candidate voice across A, B and C, so voice never signals quality. The writer script checks this for every new group.

**Code.** Weak and strong versions describe the same correct algorithm. The difference is the explanation, not the code. Each recovery's wrong start is one of the `common_mistakes` listed in that problem's pack, and the fix is the pack's tested approach.

## 2. Target: 90 (approved by the owner in chat on 2026-12-15)

The plan before that approval reached 68 interviews. The owner approved 22 more, so all 30 problems now have one interview of each type:
- 5 strong interviews, for the problems that had none: anagram-groups, sorted-search, sorted-pair-sum, recent-requests and non-adjacent-sum.
- 17 recovery interviews: duplicate-check, anagram-check, anagram-groups, product-of-others, sorted-search, sorted-pair-sum, min-stack, recent-requests, cycle-check, merge-sorted-lists, tree-depth, level-order, stair-ways, non-adjacent-sum, merge-intervals, top-k-frequent and all-subsets.

**Budget change.** The recovery ceiling rose from 7,200 to 22,500 credits. Categories whose scripts are written had their unused headroom lowered, so ceilings plus reserve are now 105,600, within the approved 109,500 cap. Inventory targets for written groups now equal their real script sizes.

| | A | B | C | All |
|---|---:|---:|---:|---:|
| Planned | 30 | 30 | 30 | **90** |
| Written and approved | 30 | 30 | 22 | 82 |
| Fully generated now | 25 | 28 | 5 | 58 |
| After the rest of P1 | 25 | 30 | 5 | 60 |

The 8 recoveries not yet written were already in the plan: rotated-search, island-count, fewest-coins, lru-cache, valid-search-tree, course-order, longest-unique-window and reverse-list.

## 3. The 22 added scripts

**Sizes.** The 17 recoveries have 10 clips each, 1,111 to 1,310 characters. The 5 strong interviews have 15 or 16 clips, 1,585 to 1,732 characters. That is about 14,100 credits in total, below the 18,950 estimated before writing.

**Already generated.** 15 of the lines, such as "What would you test?" in the same voice, match clips that already exist. They will not be generated again.

**Recovery mistakes:**

| Problem | Wrong start | What exposes it |
|---|---|---|
| duplicate-check | add to the set, then check | one, two, three returns true |
| anagram-check | compare sets of letters | a a b against a b b |
| anagram-groups | store each group in a set | eat, tea, eat loses a word |
| product-of-others | update the prefix product before storing it | trace of one, two, three, four |
| sorted-search | low set to the middle | the target three in one, three loops forever |
| sorted-pair-sum | move both pointers at once | one, two, five, ten with a target of six |
| min-stack | one global minimum | push five, push two, pop |
| recent-requests | exclusive window boundary | window ten, times one and eleven |
| cycle-check | repeated values mean a cycle | one, two, one without a cycle |
| merge-sorted-lists | leftover list not attached | one, two, three merged with four |
| tree-depth | a missing child counts as one | a single node |
| level-order | level size not fixed before the inner loop | a root with two children |
| stair-ways | zero steps has zero ways | n equals two |
| non-adjacent-sum | take every other locker | five, one, one, five |
| merge-intervals | merged end taken from the new interval only | one to ten, then two to three |
| top-k-frequent | heap with the largest count on top | k equals one |
| all-subsets | append the path, not a copy | one and two gives four empty lists |

**Review.** Every worked example in these scripts was traced by hand against the pack's statement and correctness argument. The owner has not reviewed the scripts or heard any audio.

## 4. Generation order

`expansion next` follows inventory order. The new groups sit after the 8 planned recoveries and before the P2 AlgoHear, debugging, exercise and coaching groups. So after P1, the next generations are the 17 recoveries, then the 5 strong interviews. The 8 planned recoveries are skipped until they are written.

## 5. Library metadata each interview needs (not done)

- **Code snapshot per turn** (`snapshot` id into `content/problems/<id>/snapshots.json`): missing for all packs.
- **Replay event sequence** for the demo interviews (see `AUDIO_INTEGRATION_PLAN.md`): not authored.
- **Listening review:** none yet. The owner should at least sample every problem's A, B and C before release.
