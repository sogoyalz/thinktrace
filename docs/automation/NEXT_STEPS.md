# Next steps

Updated by the scheduled runs. Items marked **owner** need a decision from the project owner.

## Queue (in order)

1. **Blocked: owner** b58 timeouts. `course-08-recursion-01` (160 credits) and
   `course-09-dynamic-programming-03` (92) timed out. The account shows both were charged, but their
   generation ids were never returned. Generation stays paused, because `expansion next` stops at the
   first of them: its failed attempt counts as the first take, so a new call would be a retake.
   Options:
   - (a) Find the two generations on flow VXQyxxYy4thq4lTLcu3q in the ElevenLabs canvas, generated
     around 14:28-14:43 and 15:00-15:15 UTC on 2026-12-15. Record them through `record_mcp`/`fetch_mcp`
     with no new charge.
   - (b) Approve one retake each (252 credits) with `expansion gate --retake`.
   - (c) Defer both clips and let generation continue past them.
2. Then continue the course from course-11 (balance 70,190 from the API at 15:20 UTC), then the
   AlgoHear lessons, 25 recovery and 5 strong interviews, the 12 exercise sets, dbg-1..3 (90 clips,
   about 5,474 credits) and coach-1..3 (25 clips, about 2,458 credits). Use `private/ops/prep.sh bNN <balance>`;
   the next batch is b59. The written plan still to generate is 42,916 credits, plus a reserve of 7,350.
   About 19,900 is uncommitted.
3. **owner** Advanced modules (pressure scenarios, multiple-solution studio, branching simulator,
   communication gym, replay demos, speech-code consistency) and the under-represented areas need
   new inventory categories and ceilings. None exist, so no scripts were written for them. Approve
   ceilings from the uncommitted ~19,900 (keeping the 3,000 floor) and they can be written next run.

## Owner decisions

- [ ] **owner** b58 timeouts: option (a), (b) or (c) above.
- [ ] **owner** Ceilings for the advanced modules and under-represented areas (item 3).
- [ ] **owner** Install a local speech-to-text engine (for example `faster-whisper` with a small
      English model) so spoken content can be compared with the transcript. Nothing was installed.
- [ ] **owner** `apps/web` has no `pnpm-lock.yaml` and no installed dependencies, so
      `pnpm -C apps/web test` cannot run. Installing without a lockfile would pull unpinned
      packages; decide when Phase 3 resumes.
- [ ] **owner** Listen to `sgr-weak-02` (20 characters in 3.2 s; flagged slow-for-text) and to a
      sample of every category: `uv run python -m tools.audio.review build`.
- [ ] **owner** Review the new written content before it is voiced: `content/debugging/` (5 draft
      defects were corrected, listed in AUTOMATION_PROGRESS) and `content/coaching/feedback.json`.
- [ ] **owner** Two backups of the audio pack; confirm `rights.json`.

## Notes

- Generation calls were slow this run: about 15 minutes between the first and second call of b58,
  and the first call of each 8-call message timed out. If this recurs, send smaller messages
  (4 calls) and check the account after each message.
- `private/ops/p2_dbg_draft.py` is superseded by `content/debugging/`; edit the content, not the draft.
