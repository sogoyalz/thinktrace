# Next steps

> **Out of date.** From 15 December 2026, kept as a record and not updated. What is true now is in [STATUS.md](../../STATUS.md).

Updated 2026-12-15 16:25 UTC (owner's interactive session). Items marked **owner** need the project owner.

## Queue (in order)

1. **Generate the rest of the written queue.**
   - 588 clips remain, about 38,286 credits: 22 AlgoHear lessons, the recovery and remaining strong interviews, 12 exercise sets, dbg-1..3 and coach-1..3.
   - Run `private/ops/prep.sh bNN <live balance>`; the next batch is b62.
   - Expected balance after b61 is 65,594: 62,143 from the live reading at 16:13 UTC, plus 1,249 for b60 and 2,014 for b61, both fetched with exact charges. Read the live value again before the next batch.
2. **Voice the advanced modules** (written and tested; see `docs/ADVANCED_MODULES.md`).
   - 153 approved clips, about 5,390 credits, in groups pressure-1..5, studio-1..2, sim-1, gym-1..2, behave-1, intr-1 and sd-1.
   - Each module has its own inventory ceiling, and the gate enforces it. Generate them after the written queue, or interleave by priority (all P2).
   - Afterwards, rebuild the manifest and run `uv run python -m tools.replay --check`. The replay only changes when new interview audio arrives.
3. **Reasoning Replay:** done. 30 demos are in `content/replay/demos.json`. The 5 strong interviews still waiting for audio join automatically: run `uv run python -m tools.replay` after they are generated.
4. **apps/web:** dependencies with a lockfile, tests, then the playback component. This is non-billable; do it when generation is paused.

## Owner decisions

- [ ] **owner** Listen to the three clips that both recognizers disagree with. They are the first in the review page's sample; details are in `TRANSCRIPT_REVIEW.md`:
  - `ivb-open-14`: "I'm following" heard as "Unfollowing";
  - `fu-sorted-first-match-1`: the variable `hi` heard as "he";
  - `merge-intervals-strong-12`: "sort a copy" heard as "sort of copy".
  - Also `sgr-weak-02` and `drill` clips flagged slow-for-text.
  - Flag any real defect in the page. Only then can a regeneration be paid from the quality reserve.
- [ ] **owner** Spot-listen across every category and voice: `uv run python -m tools.audio.review build`, then open `private/review/index.html`. Export the decisions and run `uv run python -m tools.audio.review apply <file>`.
- [x] **owner** Audience: decided 2026-12-15. The initial release is for adults of 18 and over (`docs/AUDIENCE.md`). Check the provider terms again before ever considering younger users.
- [ ] **owner** Distribution rights are still unconfirmed, so all audio stays private (`content/audio/rights.json`).
- [ ] **owner** Review the new written content before it is voiced:
  - `content/debugging/` (contracts and the rubric are now complete);
  - `content/coaching/feedback.json`;
  - the advanced modules in `content/pressure`, `studio`, `simulator`, `gym`, `consistency`, `behavioral`, `interruptions` and `system_design`, and `content/replay/demos.json`, before their audio is generated.

## Done 2026-12-15 (no owner action needed)

- b58 timeouts resolved: both clips were generated again in b59. The 252 credits charged for them are recorded in `CREDIT_RECONCILIATION.md`.
- A local speech-to-text engine is installed in an isolated environment group, and all 1,151 files were transcribed and compared with their scripts.
- Backups are verified in `private/backups/` and `~/ThinkTraceBackups/`; the latest was taken at 16:21 UTC.
