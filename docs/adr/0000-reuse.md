# ADR 0000: Repository origin and reuse

Status: accepted (2026-12-14)

## Context

[PROJECT_PLAN.md](https://github.com/sogoyalz/thinktrace/blob/13cdd7c/PROJECT_PLAN.md) §5 asks for a new private repository unless an audit of the earlier
"AI Mock Interview Coach" project shows strong reusable code under a clear license.
An earlier tool session had already started a `thinktrace` folder inside another tool's
temporary directory (`~/.t3/scratch/...`). That folder held both plans, an audio generator,
a ledger, and 13 drafted P0 script files, with no commits.

## Decision

- The owner chose to copy that folder to `~/Developer/projects/thinktrace` and continue there.
  The original folder is left untouched.
- Work happens on branch `phase-0-2/audio-pipeline`. `main` has no commits yet.
- The old AI Mock Interview Coach repository was **not** located or audited in this session.
  Until it is, nothing is reused from it, and nothing in it is changed.

## Consequences

- The earlier generator code is kept after review and tests (see ADR 0001).
- Auditing the old repository is an open Phase 0 item, not a blocker for Phases 1–2.
