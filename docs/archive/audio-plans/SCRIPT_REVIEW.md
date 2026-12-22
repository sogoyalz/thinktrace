# P0 script review sheet

> **Out of date.** From 14 to 18 December 2026, kept as a record and not updated. What is true now is in [STATUS.md](../../STATUS.md).

All 13 P0 groups are approved (owner, 2026-12-14). The generator refuses `--execute` for any
draft group. To approve a group, read it (or listen to its pilot clip), fix anything
below, then set `"review_status": "approved"` in its file under `content/audio/scripts/`.

Changing any spoken text after generation creates a new request digest. That means a new paid clip,
so finish edits **before** approving.

Automated checks already passing: schema, unique IDs, roles, problem references, and
no unspoken code notation (`O(n)`, `-1`, `==`, snake_case, `×` all have spoken forms).

## Needs an owner decision before approval

| Clip | Issue | Suggested fix |
|---|---|---|
| `onb-08`, `onb-09` | Promise replay-linked feedback and disputes. These are planned (Phases 10–12) but not built yet. | Fine to generate now. Only play these once the features exist, or drop them from the onboarding flow until then. |

## Checked, no change needed

| Group | Clips | Technical check |
|---|---:|---|
| prompts | 40 | Matches plan §5 verbatim. |
| pair-sum-good / -recover | 12 / 8 | Contract (distinct indices, ascending order, `[]` when none) matches `content/problems/pair-sum`. Check-before-insert explanation correct. |
| sorted-first-match-good / -recover | 13 / 8 | Half-open lower bound, termination and the `[1,2,2,2,3]` mid=2 counterexample all verified against the reference. |
| balanced-delimiters-good / -recover | 12 / 8 | `([)]` and `)(` counterexamples correct for count-only logic. |
| shortest-grid-route-good | 12 | BFS layer argument and visited-on-enqueue correct. DFS caveat is not overstated. |
| tree-inorder-good / -recover | 12 / 8 | O(h) space, skewed worst case, recursion-limit note correct. |
| drills | 30 | Generic teaching statements. None claim anything about a specific user. |
| onboarding | 10 | `onb-02` carries the "fictional and AI-generated" disclosure. |

## Listening checklist (after the pilot)

For each clip: correct speaker voice, every word present, nothing added, technical terms intelligible
("order log n", "minus one", "complement", "lower bound"), pace natural, no clipping or long silence.
Record each reject in the review notes table below. Never mark a clip approved without listening.

## Review notes

| Date | Clip | Decision | Note |
|---|---|---|---|
| 2026-12-14 | `sorted-first-match-recover` (group) | approved by owner | pilot group; listen after generation |
| 2026-12-14 | all 13 P0 groups (181 clips) | generated, automated checks pass | owner listening review pending for every clip |
| 2026-12-14 | `sgr-recover-04` | text changed | owner approved fix: "queue holds duplicate copies of the same cell" instead of "much larger than the grid" |
| 2026-12-14 | all 12 remaining P0 groups | approved by owner | full P0 run authorised with a cumulative cap of 20,000 credits (ledger, includes the 922-credit pilot) |
