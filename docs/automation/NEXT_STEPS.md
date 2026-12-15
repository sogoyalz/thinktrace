# Next steps

Updated by the scheduled runs. Items marked **owner** need a decision from the project owner.

## Queue (in order)

1. Continue generation: course chapters, AlgoHear lessons (30), the 25 recovery and 5 new strong
   interviews, the 12 exercise prompt sets. Use `private/ops/prep.sh bNN <balance>`.
2. Write the 30 debugging challenges from `private/ops/p2_dbg_draft.py` into `content/debugging/`
   with tests, then scripts dbg-1..3.
3. Write coaching sets coach-1..3.
4. Advanced modules from `AUDIO_EXPANSION_PLAN.md`, then the under-represented areas.

## Owner decisions

- [ ] **owner** Install a local speech-to-text engine (for example `faster-whisper` with a small
      English model) so spoken content can be compared with the transcript. Nothing was installed.
- [ ] **owner** `apps/web` has no `pnpm-lock.yaml` and no installed dependencies, so
      `pnpm -C apps/web test` cannot run. Installing without a lockfile would pull unpinned
      packages; decide when Phase 3 resumes.
- [ ] **owner** Listen to `sgr-weak-02` (20 characters in 3.2 s; flagged slow-for-text) and to a
      sample of every category: `uv run python -m tools.audio.review build`.
- [ ] **owner** Two backups of the audio pack; confirm `rights.json`.
