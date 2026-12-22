# Offline interviewer plan

> **Out of date.** From 14 to 18 December 2026, kept as a record and not updated. What is true now is in [STATUS.md](../../STATUS.md).

Snapshot: 2026-12-15 (UTC).

**Goal.** A practice interviewer that speaks only prerecorded clips, never calls ElevenLabs at runtime, and works with the network off.

**Audio.** All of its audio is generated and validated: 292 clips, 21.0 min, Matilda's voice (the `interviewer` role).

**Selector.** Not built yet. It belongs to Phase 9 (scripted interviewer) and Phase 16 (adaptive interviewer policy) in `PROJECT_PLAN.md`.

## 1. The bank

| Part | Groups | Clips | Content |
|---|---:|---:|---|
| Generic lines (`ivb-*`) | 8 | 112 | 14 per stage: opening, understanding, reasoning, optimization, implementation, testing, support, conclusion |
| Problem follow-ups (`fu-<id>`) | 30 | 120 | 4 per problem, each tied to a candidate behaviour |
| Problem hints (`fu-<id>`) | 30 | 60 | 2 per problem, light then stronger |

## 2. Metadata already in the scripts

**Generic lines** (`ivb-*` turns):

| Field | Values in the bank | Used for |
|---|---|---|
| `stage` | the 8 stages above | which lines can be picked now |
| `intent` | 109 intents, e.g. `greet`, `brute-cost`, `invariant`, `hint-light`, `move-on` | what the line does |
| `trigger` | 100 distinct triggers, e.g. "after statement", "candidate coding silently", "end of session" | the event that makes it eligible |
| `hint_strength` | 0 (none): 48, 1: 49, 2: 14, 3: 1 | escalate help gradually |
| `cooldown_turns` | 10, 15, 20, 30, or 99 (once per session) | avoid repeating a line |

**Follow-ups and hints** (`fu-<id>` turns):
- `kind`: follow-up or hint.
- `stage`, `trigger` and `rubric`: the rubric criterion the answer is scored on.
- The matching entry in `problem.json` adds `expected` points, accepted alternatives and `difficulty`.

Plan section 3 of `AUDIO_EXPANSION_PLAN.md` describes `situation`, `triggers` and `follows`. The bank was written with the fields above instead. **This document is the authoritative schema.**

## 3. Selection policy (to build)

A deterministic state machine. Same session events in, same lines out:
1. The state is the interview stage plus recent events: silence length, code changes, tests run, rubric signals from rule-based coaching (Phase 12).
2. Eligible lines: right stage, trigger matches, not in cooldown, `hint_strength` at most one above the last hint given.
3. Problem follow-ups come before generic lines when their trigger matches.
4. Ties are broken by a fixed order, so sessions can be replayed and tested.
5. Optional (Phase 14): a local model may *choose among the eligible clip ids*. It never writes new text, so no new audio is ever needed.

## 4. Gaps

- **No `follows` ordering.** Lines that need a previous line (for example a strong hint after a light one) depend on `hint_strength` only. That is enough for v1.
- **One voice.** Follow-ups use the `interviewer` voice even for problems whose demo interviews use Eric. This is fine for practice, but the library should not present them as the same interviewer.
- **Rubric signals do not exist yet.** They come from Phase 12. Until then, triggers are matched from simple events: time, silence, code run and test run.
- **No listening review yet.**
