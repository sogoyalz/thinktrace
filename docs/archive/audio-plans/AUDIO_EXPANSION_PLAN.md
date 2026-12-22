# ThinkTrace: audio expansion plan (Phases 2A–2I)

> **Out of date.** From 14 to 18 December 2026, kept as a record and not updated. What is true now is in [STATUS.md](../../STATUS.md).

Status: **approved by the owner in chat on 2026-12-14; generation in progress.** Live numbers are in `AUDIO_EXPANSION_STATUS.md`. Section 4 was replaced on 2026-12-14 by the 30-problem inventory. The original 1,174-clip table is kept below it for the record.
Progress is tracked in `AUDIO_EXPANSION_STATUS.md`. This plan extends `AUDIO_GENERATION_PLAN.md` and does not replace it.
Phase 3 onward stays as written in `PROJECT_PLAN.md`. Phase 3 is paused, not abandoned.

## 1. Why, and the hard facts

These figures were verified on 2026-12-14 with the ElevenLabs MCP, not taken from screenshots:

| Fact | Value | Source |
|---|---|---|
| Credits used / limit | 20,531 / 131,000 | `account_get_usage` |
| Remaining | **110,469** | same |
| Credits reset (end of what we can spend) | **2026-12-20 05:24 UTC** | `next_character_count_reset_unix` |
| Overage | 0 USD | same |
| Speech price | **0.495 credits per character per take** for `eleven_v4`, `eleven_flash_v2_5`, `eleven_turbo_v2_5` and `eleven_multilingual_v2`, with the 50% MCP discount | `creative_generate_speech` with `estimate_only` |
| Recorded in our ledger | 18,900 credits (181 clips × 2 takes) | `private/ledger.jsonl` |

Three consequences:

1. **Takes are the biggest lever.** The P0 run asked for 2 takes per clip and paid for both, but used only take 1. With 1 take per clip, the same credits buy twice the content. Plan: **1 take**. Clips that fail listening review are regenerated from the reserve.
2. **Model choice does not save credits here.** Through the MCP every speech model costs the same. So everything uses `eleven_v4`, the best of them and the model the P0 clips used, which keeps the sound consistent.
3. 1,631 used credits are not in our ledger. They are older than the ledger or came from use outside this pipeline. The expansion is reconciled against the account balance before every batch, not against the ledger alone.

The discount applies "while discounted slots last". If a later estimate shows a higher rate, the gate (section 6) uses the new rate and the plan shrinks by priority. It never overspends.

## 2. Requirements

- Original, technically correct educational content only. No copied problem statements, real interview recordings, employer questions or student work. Problem names are our own, for example "Duplicate Check", not a judge site's title.
- Every algorithm claim in a script is backed by a problem pack whose reference solution passes its tests (`tests/test_problems.py`).
- Two stock voices, the same as P0: interviewer and narrator are Matilda, candidate is Will; coach is the same voice as the interviewer. No cloning, no new voices. Voice is never used to signal quality: weak and strong answers use the same voice, and communication quality is never tied to accent, nationality, gender or fluency.
- Generated audio is for playback inside ThinkTrace only. It is never used to train or evaluate AI models. It stays in `private/` until `content/audio/rights.json` confirms the distribution rights.
- No API keys involved (MCP channel). No overage, renewal or plan change. No spending past the approved cap.
- The finished app never calls ElevenLabs at runtime.

## 3. Architecture (reuse, don't rebuild)

The P0 pipeline is reused unchanged except where noted:

```
content/problems/<id>/{problem.json, reference.py, tests.json, rubric.json}   problem packs (2B)
content/audio/expansion/inventory.json      planned groups, ceilings, takes, verified rate, owner approval
content/audio/scripts/<group>.json          same schema as P0; new categories listed below
tools/audio/expansion.py                    NEW: dry-run report + pre-generation gate (hard caps)
tools/audio/{record_mcp,fetch_mcp}.py       register MCP takes in the append-only ledger (unchanged)
tools/audio/{validate,plan,pack}.py         checks, manifest, private backup pack (unchanged)
```

New script categories: `full-interview`, `contrast-pair`, `recovery-interview`, `interviewer-bank`, `course`, `algohear` and `exercise`.

Turn metadata is optional and extra. The loader ignores keys it does not know, so the P0 schema stays valid. The fields are:

- `snapshot`: the code-snapshot id inside the problem pack (`content/problems/<id>/snapshots.json`) that the turn talks about, so the Learn view can show the code beside the audio.
- `situation`, `triggers` and `follows` are interviewer-bank selection metadata for the offline adaptive interviewer:
  - `situation` is one of `stuck`, `approach`, `assumption`, `optimization`, `correctness`, `implementation`, `testing`, `complexity`, `change-of-approach`, `time-and-support`, `acknowledgment`, `redirect` or `wrap-up`.
  - `triggers` holds rubric signals such as `no-brute-force-mentioned`, `complexity-claimed` or `silent-90s`.
  - `follows` lists the situations it may come after.

  A deterministic state machine picks a clip by (state, rubric signal, problem_id). An optional local language model can only choose among those same ids, so the audio never needs a new generation.
- `mistake` (contrast pairs): which weakness the weak side shows. `commentary` turns hold the coach's explanation.

Duplicate prevention works on three levels:

1. Asset ids are unique across all scripts (loader).
2. Identical spoken text is flagged (audit step).
3. The ledger already holds a generation for the exact digest of voice, model and text (gate).

The ledger is append-only and fsynced, and file writes are atomic: that is existing behaviour, unchanged here.

## 4. Content inventory (`content/audio/expansion/inventory.json`)

### Current inventory (from `expansion report`, 2026-12-15, after the extension to 90 interviews)

Character counts are real where scripts exist, and targets where they do not. Since 2026-12-15 the inventory's `target_chars` for each written group equals its real script size.

| Category | Priority | Groups | Clips | Chars | Credits | Ceiling |
|---|---|---:|---:|---:|---:|---:|
| Complete (strong) interviews | P1, 5 in P2 | 25 | 395 | 37,492 | 18,746 | 19,500 |
| Weak-communication variants | P0/P1 | 30 | 190 | 17,359 | 8,680 | 9,500 |
| Mistake and recovery (17 written, 8 not) | P2 | 25 | 250 | 34,695 | 17,348 | 22,500 |
| Weak vs strong comparisons | P1 | 16 | 48 | 6,210 | 3,105 | 3,600 |
| Interviewer bank (8 generic + 30 problem) | P0/P1 | 38 | 292 | 19,053 | 9,526 | 10,000 |
| Communication course | P1 | 16 | 80 | 13,217 | 6,608 | 7,500 |
| AlgoHear (15 core P1, 15 extra P2) | P1/P2 | 30 | 60 | 17,175 | 8,588 | 9,750 |
| Exercises | P2 | 12 | 120 | 13,200 | 6,600 | 6,600 |
| Debugging challenges | P2 | 3 | 90 | 12,330 | 6,165 | 6,200 |
| Coaching feedback | P2 | 3 | 25 | 5,000 | 2,500 | 2,500 |
| Voice sample | P0 | 1 | 8 | 1,166 | 583 | 600 |
| **Total** | | **199** | **1,558** | **176,897** | **88,448** | **98,250** |
| Reserve for retakes | | | | | | 7,350 |

**Extension to 90 interviews.** The owner approved it in chat on 2026-12-15. It added 5 strong and 17 recovery interviews, so all 30 problems now have one interview of each type (see `docs/INTERVIEW_LIBRARY_PLAN.md`).

**Ceilings.** The recovery ceiling rose from 7,200 to 22,500. The unused headroom of categories whose scripts are written was lowered: full interviews 22,100 to 19,500, weak 16,700 to 9,500, comparisons 4,800 to 3,600, bank 14,100 to 10,000, course 11,600 to 7,500. Ceilings plus reserve went from 109,500 to 105,600, still within the approved cap.

**Credits.** With the 78,049 balance, the remaining plan (55,402) and the reserve leave 15,297 uncommitted.

### Original inventory (2026-12-14, superseded)

Sizes were targets.

| Phase | Category | Groups | Clips | Chars | Credits (0.5/char) | Ceiling |
|---|---|---:|---:|---:|---:|---:|
| 2C | Complete interviews: 20 problems × ~20 turns | 20 | 400 | 60,000 | 30,000 | 30,000 |
| 2D | Weak vs strong pairs with coach commentary | 20 | 180 | 39,960 | 19,980 | 20,000 |
| 2D | Wrong start, good recovery | 4 | 40 | 8,000 | 4,000 | 4,000 |
| 2E | Interviewer bank: 13 generic situations × 14, plus 25 problems × 8 | 38 | 382 | 35,816 | 17,908 | 18,000 |
| 2F | Communication course: 16 chapters × 5 clips | 16 | 80 | 28,000 | 14,000 | 14,000 |
| 2G | AlgoHear lessons: 16 × 2 clips | 16 | 32 | 16,000 | 8,000 | 8,000 |
| 2H | Speaking exercises: 6 kinds × 10 | 6 | 60 | 12,000 | 6,000 | 6,000 |
| | **Total** | **120** | **1,174** | **199,776** | **99,888** | **100,000** |
| 2I | Reserve: retakes after listening review, corrections | | | | | 10,469 |

That is about 3.7 hours of new audio (an estimate at 150 words a minute), on top of the 21 minutes from P0.

**Problems (2B).** 30 problem packs in total:

- **5 existing.** Pair Sum, Sorted First Match, Balanced Delimiters, Tree Inorder and Shortest Grid Route. They already cover the two-sum, binary-search bounds, bracket-matching, traversal and grid-shortest-path ideas from the requested list, so those are not written again.
- **25 new.**
  - **Wave 1** (complete interviews): Duplicate Check, Anagram Check, Product of Others, Rotated Search, Min-Tracking Stack, Reverse a Linked List, Tree Depth, Island Count, Stair Ways, Merge Intervals.
  - **Wave 2** (complete interviews): Anagram Groups, Cycle Check, Merge Sorted Lists, Valid Search Tree, Level Order, Course Order, Fewest Coins, Longest Unique Window, Top K Frequent, LRU Cache.
  - **Packs, contrast and bank only** (no complete interview): Non-adjacent Sum, Common Subsequence, All Subsets, All Orderings, Prefix Tree.

Each new pack has:

- An original statement, constraints and assumptions.
- A brute-force and an optimized reference, both run against `tests.json`.
- Edge cases, a complexity note and a rubric with expected facts.
- Common mistakes and follow-up questions.
- `snapshots.json`: the code at each stage the dialogue discusses.

**Course chapters (2F):**

1. Opening
2. Clarifying
3. Initial approach
4. Thinking aloud
5. Brute force
6. Optimizing
7. Choosing data structures
8. Recursion
9. Dynamic programming
10. Mathematical reasoning
11. Complexity
12. Edge cases
13. Recovering from a mistake
14. When you don't know
15. Defending a solution
16. Closing

Each chapter has narration, a short two-voice demonstration and one spoken exercise.

**AlgoHear (2G).** Hash maps, binary search, recursion, tree traversal, BFS vs DFS, dynamic programming, heaps, backtracking, stacks and queues, linked lists, two pointers, sliding window, sorting, prefix sums, tries and topological sort.

Each lesson records:

- Learning objectives.
- A transcript.
- Algorithm metadata.
- `trace_events`: named points such as `push`, `pop` or `visit` that a later visualizer can sync to.

**Exercises (2H).** Explain a complexity, explain buggy code, find the missing edge cases, defend a choice, compare structures, explain why a proposal fails. Only the prompt is audio. The reference explanation, accepted alternatives, rubric, hints and feedback stay as text, which costs nothing.

## 5. Order of work (deadline 2026-12-20 05:24 UTC)

| When | Work | Planned credits |
|---|---|---:|
| Dec 15 | Wave 1 (P1): generic interviewer bank, 10 problem packs, then their interviews, contrasts, 2 recoveries and banks, course 1–8, AlgoHear 1–8, all exercises | ~55,960 |
| Dec 16–18 | Wave 2 (P2): the other 15 packs, then their interviews, contrasts, recoveries and banks, course 9–16, AlgoHear 9–16 | ~43,930 |
| Dec 18–19 | Owner listening review and retakes from the reserve. Validate, manifest, pack and two backups | ≤ 10,469 |
| Dec 19 | Stop generating with at least 12 hours to spare. Read the final balance and reconcile | – |

Within a wave, the order is: write the script, then automated checks, then approval, then gate, then generate, then fetch and register, then validate. Generation runs in batches of at most ~10 clips. If time runs out, the rest of Wave 2 is dropped whole, by group, never half an interview. The aim is to use nearly all the credits on valuable, reviewed assets, not to reach zero for its own sake.

## 6. Spending controls

- **Approval.** `inventory.json` field `approval` stays false until the owner approves, in chat, a cap (`max_credits`) and the takes setting. `gate` refuses every batch until then.
- **Pre-batch gate.** Before every batch: `account_get_usage` for the live balance, then `python -m tools.audio.expansion gate --balance <live> <asset ids>`. It blocks on any of these:
  - Missing approval or an unapproved group.
  - An unknown asset or a duplicate digest.
  - An unresolved ledger attempt.
  - A category ceiling or the total cap being passed.
  - The reserve being passed (retakes are flagged with `--retake`).
  - The batch costing more than the live balance.
- **Generation.** `generations_count` equals `takes_per_clip` (1). A call is never repeated to retry, because that charges twice. A failed or ambiguous generation is recorded and reconciled before the next batch.
- **Pricing.** If an `estimate_only` check shows a different rate, the inventory's `verified` block is updated first, and the report and gate recompute.

## 7. Quality requirements and validation

Before approval, every script must:

- Pass `validate --scripts-only`: TTS-safe text, no code notation, no brackets, at most 2,500 characters per clip.
- Have every algorithm and complexity claim match its pack. `test_problems.py` runs every reference against its tests, including the edge cases the dialogue mentions.
- Sound like a real interview: clarifications, a brute force first, revisions, natural transitions. It should not be flawless. A weak and a strong side of a contrast describe the same correct code.

After generation, every clip must:

- Pass `validate --assets`: decodes, mono, sample rate, a plausible duration for its length, a SHA-256 checksum, and a transcript (the script text) kept in the manifest.
- Be listened to by the owner, at least a sample of every group in Wave 1 and every clip they choose. Rejected clips are retaken from the reserve.

At the end:

- `plan --write-manifest` and `pack`: the pack is extracted and verified, with no secrets or absolute paths.
- Two backup copies, made by the owner.
- An offline playback check: the manifest plays from local files with the network off.

## 8. Acceptance criteria

1. Every generated clip is in the ledger, the manifest and the pack, and passes `validate --assets`. Zero unresolved attempts.
2. Total expansion spend is ≤ the approved cap, every category is ≤ its ceiling, and the account shows no overage.
3. All 25 new problem packs pass `test_problems.py`, and every scripted complexity claim matches its pack.
4. Each category has the metadata its feature needs:
   - Interviews have turn ids and code snapshots.
   - Bank clips have situation, triggers and follows.
   - AlgoHear lessons have trace events.
   - Exercises have a rubric and a reference answer.
5. Two backups exist, and `rights.json` records the rights status before anything leaves `private/`.
6. `AUDIO_EXPANSION_STATUS.md` shows final credits, clip counts, failures and open review items.

## 9. Integration into the app (later phases, no new phases needed)

| Feature | Uses | Where |
|---|---|---|
| Learn / Listen | complete interviews and AlgoHear, with code snapshots and captions | Learn journey, Phase 9 |
| Compare | contrast pairs and recoveries, with commentary | Learn journey |
| Practice (offline voice interviewer) | interviewer bank, picked by state machine and rubric signals | Practice journey, Phase 13 |
| Train | course chapters and speaking exercises, scored by the existing rubric | Practice journey |
| Review | snapshots and turn ids line up with the reasoning replay | Review journey, Phase 12 |

## 10. Owner decisions needed now

1. Approve the cap: up to **110,000 credits**. That is the plan of 99,888, plus retakes from the 10,469 reserve, minus a small margin.
2. Approve **1 take per clip** instead of 2.
3. Script approval. Owner review of every one of ~200k characters before Dec 20 is not realistic. Proposal:
   - Each group is written in this workstream and must pass every automated check above.
   - The owner reads or listens to a sample of each category in Wave 1, and approves or rejects the category.
   - Later groups in an approved category are marked approved when they pass the same checks.
   - Every clip still gets owner listening review afterwards, with retakes from the reserve.
