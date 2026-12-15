# Content inventory

Snapshot: 2026-12-15 (UTC), after partial batch b49. Every number below comes from the repo or the ledger at that point.

**Sources of truth:**
- Planned groups: `content/audio/expansion/inventory.json`.
- Generated files: `content/audio/manifest.json` and the ledger in `private/`.
- Problem packs: `content/problems/`.
- To recompute, run `uv run python -m tools.audio.expansion report --balance <live balance>` and `uv run python -m tools.audio.validate --assets`.

The expansion plan and status live at the repo root (`AUDIO_EXPANSION_PLAN.md`, `AUDIO_EXPANSION_STATUS.md`), not in `docs/`.

## 1. Totals

| Item | Value | Basis |
|---|---:|---|
| Problem packs | 30 | `content/problems/`; every reference and brute force passes `tests/test_problems.py` |
| Script groups | 149 written; 177 planned in the expansion inventory, plus 13 original P0 groups | `content/audio/scripts/` |
| Clips with written scripts | 1,145 | manifest `asset_count` |
| Clips generated and validated | 976 | `validate --assets`: 976/976 pass |
| Unique audio files | 951 | 25 clips replay an existing file (identical voice, model and text) |
| Measured audio | 95.7 min | sum of `duration_ms` in the manifest. P0: about 21 min; expansion: 74.8 min |
| Audio on disk | 106 MB | `private/audio`, not committed |
| Written but not generated | 169 clips | all P1: see §3 |
| Planned, not yet written | 41 groups, about 345 clips | all P2: see §3 |
| Listening review | none | no clip has been heard by a reviewer. In the manifest, `review_status: approved` means the script was approved, not the audio |
| Distribution rights | unconfirmed | every clip is `verify-before-redistribution`; audio stays in `private/` |

## 2. By category (clips)

| Category | Priority | Groups | Clips | Generated | Minutes | Notes |
|---|---|---:|---:|---:|---:|---|
| Original P0: prompts, worked and recovery interviews, contrasts, drills, onboarding | P0 | 13 | 181 | 181 | 21.1 | from the first audio phase |
| Voice sample (Eric, River, Alice) | P0 | 1 | 8 | 8 | 1.4 | quality check only, not shipped to learners |
| Interviewer bank: generic (`ivb-*`) | P0 | 8 | 112 | 112 | | see `OFFLINE_INTERVIEWER_PLAN.md` |
| Interviewer bank: follow-ups and hints (`fu-*`) | P0/P1 | 30 | 180 | 180 | | 4 follow-ups and 2 hints per problem |
| Bank subtotal | | 38 | 292 | 292 | 21.0 | |
| Strong anchor interviews (`*-strong`) | P1 | 20 | 316 | 316 | 33.4 | |
| Weak-communication variants (`*-weak`) | P0/P1 | 30 | 190 | 179 | 18.9 | all-subsets-weak 1/6 and lru-cache-weak 0/6 generated |
| Weak vs strong comparisons (`cmp-*`) | P1 | 16 | 48 | 0 | | written and approved |
| Communication course (`course-01..16`) | P1 | 16 | 80 | 0 | | written and approved |
| AlgoHear lessons, core (`ah-*`) | P1 | 15 | 30 | 0 | | written and approved |
| AlgoHear lessons, extra | P2 | 15 | 30 | 0 | | not written |
| Mistake-and-recovery interviews | P2 | 8 | 80 | 0 | | not written |
| Exercises (verbal, complexity, compare, edge case) | P2 | 12 | 120 | 0 | | not written |
| Debugging challenges | P2 | 3 | 90 | 0 | | not written |
| Coaching feedback | P2 | 3 | 25 | 0 | | not written |

## 3. What is left

| Work | Clips | Credits (estimate) | Blocker |
|---|---:|---:|---|
| P1, written and approved: 11 weak-variant lines, 48 comparison, 80 course, 30 AlgoHear | 169 | 13,932 | ElevenLabs daily generation limit (hit 2026-12-15 03:42 UTC) |
| P2, not written: recoveries, extra AlgoHear, exercises, debugging, coaching | about 345 | 27,340 (target sizes) | scripts first, then generation |
| All remaining planned work | about 514 | 41,272 | `expansion report` figure, which counts every clip not yet generated |

The balance is 78,049 credits, from the run log. After the remaining plan (41,272) and the retake reserve (7,350), 29,427 credits are not committed to anything. The reset deadline is 2026-12-20 05:24 UTC.

## 4. Gaps against the plan's acceptance criteria

These are not done. They are listed so nobody assumes them:
- **Code snapshots.** No problem pack has `snapshots.json`, and no interview turn carries a `snapshot` id. The Learn view needs them to show code next to the audio.
- **AlgoHear trace events.** No lesson has `trace_events` yet, so lessons cannot sync to a visualizer.
- **Replay demonstrations.** No Reasoning Replay event sequences exist. The strong interviews are meant to become the demos, but no events have been authored.
- **Interview count.** The plan reaches 68 interview variants, not 90. See `INTERVIEW_LIBRARY_PLAN.md` §3.
- **Drafting-tool names in committed content.** 89 lines in committed files under `content/` (mostly `source` and `disclosure` fields) name the tool that drafted them. The owner's repo rule asks that no LLM names appear in anything pushed to GitHub. This needs an owner decision before any push. Changing those fields does not alter audio digests.
