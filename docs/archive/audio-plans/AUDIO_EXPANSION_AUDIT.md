# Audio expansion: audit and progress report

> **Out of date.** From 14 to 18 December 2026, kept as a record and not updated. What is true now is in [STATUS.md](../../STATUS.md).

Date: 2026-12-14. Covers Phase 2A (audit) and the preparation work for Phases 2B–2O.

> **Update, 2026-12-15 (UTC).** Sections 1–9 below are the 2026-12-14 baseline, before any expansion audio existed. They are kept as the audit record.
>
> Current figures:
> - **Generation.** 976 clips generated and validated (795 from the expansion), 95.7 min measured. 32,420 credits spent on the expansion; the balance is 78,049.
> - **Content.** All 30 problem packs written and passing. 136 of 177 inventory groups written.
> - **Stops.** Generation is paused by the ElevenLabs daily generation limit.
>
> Live tracker: `AUDIO_EXPANSION_STATUS.md`. Counts and gaps: `CONTENT_INVENTORY.md`. Interview audit toward 90: `INTERVIEW_LIBRARY_PLAN.md`. Integration map: `AUDIO_INTEGRATION_PLAN.md`.
>
> Items in §6–§7 that were open on 2026-12-14 and are now done:
> - The last 4 packs.
> - The teaching fields on the 5 original packs.
> - The approval in `inventory.json`.
> - The voice sample.
> - The P0 and P1 scripts.
> - The planning documents.
Every number here comes from a command run on 2026-12-14 or from an ElevenLabs MCP call made that day. Each item is labelled **verified**, **planned** or **not done**.

## 1. Summary

| Item | State |
|---|---|
| Paid audio generated for the expansion | **None.** 0 credits spent on the expansion |
| ElevenLabs balance | **110,469** credits left (verified) |
| Existing audio library (P0) | 181 clips, 21.0 min, all pass integrity checks (verified) |
| Spending safeguards | Built and tested; they block every batch until the budget is approved in the inventory |
| Planned expansion | 1,305 clips, ~3.8 h, 101,390 credits + 8,700 reserve: fits the balance (planned) |
| Problem packs | 26 of 30 written (5 original + 21 new). All 21 new ones pass their tests |
| Test suite | 210 passed, 11 failed, 5 skipped. The failures are the known unfinished items in §6 |
| Phase 3 (web/API bootstrap) | Paused; partly scaffolded, not verified |

## 2. ElevenLabs account (verified 2026-12-14)

| Fact | Value | Source |
|---|---|---|
| Plan | Creator, monthly, active | `account_get_usage` |
| Credits used / limit | 20,531 / 131,000 | same |
| Remaining | 110,469 | same |
| Credits reset (spending deadline) | 2026-12-20 05:24 UTC | same |
| Overage | 0 USD | same |
| Speech price through the MCP | 0.495 credits per character per take, with the 50% MCP discount | `estimate_only` price checks (free) |
| Price by model | The same for `eleven_v4`, `eleven_flash_v2_5`, `eleven_turbo_v2_5` and `eleven_multilingual_v2` | same |

**Where the 20,531 used credits went:**
- 18,900 credits: the P0 run, recorded in `private/ledger.jsonl`.
- 1,631 credits: already used before this project started, as `content/audio/rights.json` records. They are not a missing charge.

**Two consequences:**
- **Takes.** The P0 run asked for 2 takes per clip and paid for both, but only take 1 is used. About 9,450 credits went on unused takes. The expansion uses **1 take per clip**, which roughly doubles the content the credits buy.
- **Model.** The cheaper models cost the same here. So the expansion keeps `eleven_v4`, the best of them and the model the existing clips use.

## 3. Audit of existing assets (Phase 2A, verified)

| Check | Result |
|---|---|
| Script groups / clips | 13 groups, 181 clips, 18,981 spoken characters, all 13 groups approved |
| Clip types | 40 prompt bank, 61 worked interview, 40 contrast/recovery, 30 drill, 10 onboarding |
| Speakers | interviewer 75, candidate 66, coach 30, narrator 10 |
| Ledger | 181 reserved, 181 generated, 0 failed, 0 unresolved, 0 regenerated |
| Credits recorded | 18,900 |
| Measured audio | 20.97 minutes |
| Files | 181 MP3s in `private/audio` (23 MB), none missing |
| Integrity (`validate --assets`) | 181/181 pass |
| Duplicate spoken text | none |
| Backup pack | `private/thinktrace-audio-pack.zip`: 211 files, checksums verified on extraction, no secrets |
| Problems already covered | Pair Sum, Sorted First Match, Balanced Delimiters, Tree Inorder, Shortest Grid Route. Each has a good interview and a recovery interview |
| Git | Branch `phase-0-2/audio-pipeline`, **no commits yet**, everything untracked |

**Not verified yet:**
- Nobody has listened to the clips. Listening review is the owner's job, and no clip has been reviewed by ear.
- Playback in the app is untested, because the app does not exist yet.
- The technical accuracy of the P0 scripts was checked against the reference tests, but the owner has not reviewed it.

## 4. Pipeline work done (verified by tests)

| Capability | Where | Status |
|---|---|---|
| Dry-run cost report by category | `tools/audio/expansion.py report` | done |
| Gate: owner approval, category limits, total cap, reserve, live balance, duplicate check | `expansion.py gate` | done, tested |
| Reservation written **before** each paid call; an unfinished batch blocks the next one | `gate --reserve`, `record_mcp` | done, tested |
| Closing reservations: not sent costs 0; failed is counted at its estimate | `expansion.py release` | done, tested |
| Next batch in priority order, never skipping ahead | `expansion.py next` | done, tested |
| Notation turned into speech (O(n log n), -1, <=) | `tools/audio/speech.py` | done, tested |
| Turns that replay an existing clip instead of generating a new one | `reuse` in scripts | done, tested |
| New roles and voices (all stock premade) | `config.json`, `rights.json` | done |
| Problem-pack test harness: required teaching fields, every approach runs, brute-force checks on random inputs | `tests/test_problems.py` | done |
| Append-only, fsynced ledger; atomic file writes; checksums; manifest; pack | existing P0 tooling | reused unchanged |

Voice cast:

| Role | Voice | Use |
|---|---|---|
| interviewer | Matilda (existing) | primary interviewer |
| candidate | Will (existing) | candidate A |
| interviewer-b | Eric (new) | second interviewer |
| candidate-b | River (new) | candidate B |
| instructor | Alice (new) | course, AlgoHear, coaching |

Weak and strong versions of the same explanation use the same candidate voice, so voice never signals quality.

## 5. Curriculum and inventory (planned)

`content/audio/expansion/inventory.json`: 176 groups. The dry run below was taken at a balance of 110,469, with 1 take per clip:

| Category | Groups | Clips | Chars | Credits | Ceiling |
|---|---:|---:|---:|---:|---:|
| Complete interviews (variant A) | 20 | 320 | 44,160 | 22,080 | 22,100 |
| Correct code, weak communication (variant B) | 30 | 190 | 33,330 | 16,665 | 16,700 |
| Mistake and recovery (variant C) | 8 | 80 | 14,400 | 7,200 | 7,200 |
| Weak vs strong comparisons | 16 | 48 | 9,600 | 4,800 | 4,800 |
| Interviewer bank (8 generic groups + 30 problem groups) | 38 | 292 | 28,060 | 14,030 | 14,100 |
| Communication course (16 chapters) | 16 | 80 | 23,200 | 11,600 | 11,600 |
| AlgoHear lessons | 30 | 60 | 19,500 | 9,750 | 9,750 |
| Exercises (verbal, complexity, comparison, edge case) | 12 | 120 | 13,200 | 6,600 | 6,600 |
| Debugging challenges | 3 | 90 | 12,330 | 6,165 | 6,200 |
| Coaching feedback | 3 | 25 | 5,000 | 2,500 | 2,500 |
| **Total** | **176** | **1,305** | **202,780** | **101,390** | **101,550** |
| Reserve for retakes | | | | | 8,700 |

The plan plus the reserve comes to 110,090, so it fits the balance with 379 credits to spare. That is about 3.8 hours of new audio, estimated at 150 words a minute. Sizes are targets until scripts are written; after that the report uses real character counts.

**Question bank target (300 unique questions, counted separately from audio files):**

| Content | Target |
|---|---:|
| Coding problems | 30 |
| Problem follow-ups | 120 |
| Verbal reasoning | 50 |
| Debugging | 30 |
| Complexity | 30 |
| Algorithm comparison | 20 |
| Edge cases | 20 |

**Generation order:**
1. **P0:** follow-ups, hints and weak variants for the 5 original problems, plus the generic interviewer bank.
2. **P1:** complete interviews, follow-ups, comparisons, course and core AlgoHear.
3. **P2:** recoveries, extra AlgoHear, debugging, exercises and coaching.
4. **P3:** extensions from any credits left near the deadline.

## 6. Problem packs (verified by tests)

Each new pack has:
- `problem.json`: an original statement and constraints, assumptions, learning objectives, approaches with complexity, a correctness argument, edge cases, implementation and communication mistakes, 4 follow-ups and 2 hints.
- `reference.py`: the solutions.
- `tests.json`: example and edge cases.
- `rubric.json`: six criteria weighted to 100.

**Written and passing: 21 new packs**

| Area | Packs |
|---|---|
| Hashing | duplicate-check, anagram-check, anagram-groups, product-of-others |
| Search and pointers | sorted-search, rotated-search, sorted-pair-sum, longest-unique-window |
| Stacks and queues | min-stack, recent-requests |
| Linked lists | reverse-list, cycle-check, merge-sorted-lists |
| Trees | tree-depth, valid-search-tree, level-order |
| Graphs | island-count, course-order |
| Dynamic programming | stair-ways, non-adjacent-sum, fewest-coins |

What the tests check for each of the 21:
- Every listed approach (brute force and optimized) passes every authored case.
- The approaches agree on 300 seeded random inputs.
- They don't, for example, modify their input.

The tests caught one error in my own expected values (Product of Others, negatives case). The case was corrected, and the reference solution was right.

**Not done:**
- **4 packs:** merge-intervals, top-k-frequent, all-subsets, lru-cache.
- **The 5 original packs** don't have the new teaching fields (follow-ups, hints, approaches, objectives) yet. They still pass their original tests.
- **The 11 failing tests** come only from those two gaps: 1 curriculum-count test, 5 missing-fields tests and 5 approach tests. The 5 skipped tests are the original packs, which have their own randomized checks instead.

All packs are drafts, written in this workstream and checked by tests. The owner has not reviewed them.

## 7. Not started

- Scripts for the expansion. None are written, so nothing can be generated yet.
- Recording the owner's approval in `inventory.json`. Until then the gate blocks every paid batch.
- The voice and pronunciation sample for the new voices (Phase 2E, about 6 short clips).
- Debugging challenges as runnable buggy and fixed code, AlgoHear trace events, Reasoning Replay event sequences.
- The other documents the directive lists: plan, status, inventory, question bank, interview library, course, offline interviewer, integration plan, final report. The plan and status exist at the repo root as `AUDIO_EXPANSION_PLAN.md` and `AUDIO_EXPANSION_STATUS.md`. On 2026-12-14 the plan still described the earlier 1,174-clip inventory. Its section 4 now shows the current inventory.
- Two backups of the audio pack, by the owner.

## 8. Phase 3 (paused)

**Written but not verified:**
- Root `package.json`, `pnpm-workspace.yaml`, `.nvmrc` and the Prettier config.
- `apps/web`: Vite, React and TypeScript configs, a page that shows whether the API is running, and 5 tests.

**Not verified:**
- `pnpm install` was interrupted. There is a partial `node_modules` and no lockfile.

**Not started:**
- `apps/api` (FastAPI), the scripts, CI and the README.

## 9. Checks run for this report

| Command | Result |
|---|---|
| `uv run pytest` | 210 passed, 11 failed (§6), 5 skipped |
| `uv run ruff check tools tests` | All checks passed |
| `uv run mypy` | no issues in 13 source files |
| `validate --scripts-only` | 13 groups, 181 clips, 18,981 characters, 13 approved |
| `expansion report --balance 110469` | fits; approval not recorded, so no paid generation |

## 10. Decisions and assumptions to confirm

1. **1 take per clip.** I read your directive's goals (no waste, as much useful content as possible) as covering this. It was not stated explicitly.
2. **The three new stock voices** (Eric, River, Alice).
3. **Total cap of about 109,500 credits.** That leaves roughly 1,000 credits of margin under the live balance, which is checked before every batch.
4. **Script review.** Scripts are written and checked in this workstream. You sample and approve each category in the first wave, and listen to the clips afterwards.
5. **Distribution rights.** Not confirmed. `rights.json` still says "partially verified", so audio stays in `private/`.
