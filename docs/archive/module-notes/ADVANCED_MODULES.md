# Advanced modules and Reasoning Replay

> **Out of date.** Working notes of 15 to 18 December 2026, kept as they were. Numbers and "not generated yet" are of those days. [STATUS.md](../../STATUS.md) says what is true now.

Written 2026-12-15 under the owner directive of that date (sections 10 and 11). All content is an
AI-assisted draft for ThinkTrace and still needs the owner's review. Audio for the new groups has
**not** been generated yet; the clips are approved scripts in the queue, inside the module ceilings below.

| Module | Content | Tests | New audio (script groups) | Ceiling |
|---|---|---|---|---|
| A Interview Under Pressure | `content/pressure/scenarios.json`: 57 changing-constraint follow-ups, all 30 problems, 9 twist kinds | `tests/test_modules.py` | 57 interviewer prompts, `pressure-1..5`, about 1,864 credits | 2,500 |
| B Multiple Solution Studio | `content/studio/comparisons.json`: 30 comparisons, every approach in every pack | every approach runs against all its tests and is cross-checked on 100 random inputs | 30 summaries, `studio-1..2`, about 1,409 | 1,500 |
| C Branching simulator | `content/simulator/policy.json`, `tools/simulator.py`, 60 golden fixtures in 10 learner paths | `tests/test_simulator.py` | 2 missing branches, `sim-1`, about 92; everything else reuses the 292-clip bank | 1,500 |
| D Communication Gym | `content/gym/exercises.json`: 30 timed drills, 10 kinds, 5 criteria | `tests/test_modules.py` | 30 prompts, `gym-1..2`, about 936 | 1,500 |
| E Speech–code consistency | `content/consistency/scenarios.json`: 60 scenarios, one matched pair per debugging challenge | each label confirmed by running the code snapshot | none: reveals reuse the debugging explanation clips | none (removed 2026-12-18: the module needs no audio) |
| F Behavioural communication | `content/behavioral/prompts.json`: 32 questions with a structure, what to include and what to avoid | no example answers, by design | 33 clips, `behave-1` and `behave-2` (22 added 2026-12-18) | 1,238 |
| G Interruptions and recovery | `content/interruptions/drills.json`: 15 drills | triggers must be observable actions, never feelings | 15 clips, `intr-1`, about 351 | 750 |
| H System design | `content/system_design/topics.json`: 20 topics, each with a short opener and a spoken walkthrough, and one framing clip | `tests/test_modules.py` | 41 clips, `sd-1`, `sd-2`, `sd-3`, `sd-walk-1` and `sd-walk-2` (33 added 2026-12-18) | 10,094 |

All new audio comes to about 5,390 credits. Every module's spoken text passes the same symbol and
bracket checks as the rest of the scripts, and each item's text must equal its script turn.

## Design rules kept

- **No fabricated experience (F).** Behavioural prompts have no model answers. A test fails if one is added.
- **No emotion inference (G and C).** Interruptions are triggered by what the learner is doing, and a test
  rejects feeling words in triggers. In the simulator, long silence only gets a check-in and then
  reassurance; it never raises the hint level or changes stage.
- **Real results only.**
  - Studio approaches, consistency labels and replay test results all come from running the code.
  - In Module A, `answer_approach` is set only where the answer is an implementation that is in the pack
    and tested. It is `null` for new ideas, such as Bloom filters or Morris traversal.

## Branching simulator (C)

- **Stages:** opening, understanding, approach, optimization, implementation, testing, conclusion, done.
- **Events:** 25 observable events. Each rule maps a stage and an event to what the interviewer says and the
  next stage. Wildcard rules apply in any stage.
- **What the interviewer says:** a list of selectors.
  - A clip id plays that clip.
  - `fu:<stage>` plays the problem's first unplayed follow-up for that stage.
  - `hint:next` climbs the hint ladder.
  - `a|b` plays the first alternative that hasn't been played.
- **Hint ladder:** generic nudge, problem hint 1, problem hint 2, then a direct hint that shows the key idea
  as text (`sim-hint-direct`). The level resets when the stage changes.
- **No repeats:** a clip is never played twice in a session.
- **Try it:**

  ```bash
  uv run python -m tools.simulator pair-sum start proposes_brute states_complexity stuck asks_for_hint
  ```

## Reasoning Replay

`tools/replay.py` builds `content/replay/demos.json`. `uv run python -m tools.replay --check` (and a test)
fails if the file is out of date.

- **Demos.**
  - 30 demos: 20 strong full interviews, 5 worked interviews and 5 contrast (flawed-start) interviews.
  - These are every interview of those kinds whose clips are all validated.
  - The 5 strong interviews still waiting for audio are added automatically once generated.
  - No audio is generated or duplicated; each clip appears in exactly one demo.
- **Events:**
  - speech, with the transcript and its speech-recognition check status;
  - annotation (the turn note);
  - approach change: from a baseline to the main idea, or from a flawed start to its correction;
  - code snapshot: the reference function for the approach the interview ends with;
  - test run: the problem's authored tests, run for real.
- **Sync precision is clip-level.**
  - Each turn starts 600 ms after the previous clip ends, using the measured `duration_ms` from the
    manifest.
  - Events sit at clip boundaries. There is no word-level alignment, so a code snapshot appears at the end
    of the turn that describes it, not at the word.
  - Total replay length is the sum of the clip durations plus the gaps (54 to 142 seconds per demo).
- **Feedback.**
  - Each rubric criterion links to the turns that address it (for example, clarification turns for
    assumptions) and says whether the replay has evidence for it.
  - It does not grade quality.
  - Turn phases come from the turn notes by fixed keyword rules. One documented override
    (`tree-inorder-recover`) links its corrected space-cost claim to the complexity criterion.
- **Snapshot basis:** the final approach for each interview is listed in `FINAL_APPROACH`, set by reading
  its implementation turns. The snapshot is the reference implementation of that approach, not code
  transcribed from the audio.

## Budget change

The inventory now gives the eight module categories their ceilings (10,000 in total):

| Module | A | B | C | D | E | F | G | H |
|---|---|---|---|---|---|---|---|---|
| Ceiling | 2,500 | 1,500 | 1,500 | 1,500 | 1,000 | 750 | 750 | 500 |

To make room, the unused headroom of the written categories was lowered. Every ceiling still covers its
planned credits:

| Category | New ceiling |
|---|---|
| full-interview | 19,000 |
| weak-variant | 8,900 |
| recovery-interview | 16,000 |
| comparison | 3,200 |
| interviewer-bank | 9,600 |
| course | 6,700 |
| algohear | 8,400 |
| exercise | 5,200 |

Ceilings total 96,300. With the 7,350 reserve that makes 103,650, within the approved cap of 109,500.
The approval conditions record this.
