# Audio integration plan

> **Out of date.** From 14 to 18 December 2026, kept as a record and not updated. What is true now is in [STATUS.md](../../STATUS.md).

Snapshot: 2026-12-15 (UTC). How the audio library plugs into the app phases in `PROJECT_PLAN.md`.

The app does not exist yet: Phase 3 is paused. So nothing here has been tested in an app.

## 1. Integration map

| Asset | Clips (generated) | Consuming phase | What the phase builds with it | Ready? |
|---|---:|---|---|---|
| P0 prompt bank, onboarding | 50 (50) | 9: scripted interviewer | intro, stage prompts, captions, text fallback | audio yes |
| Generic interviewer lines (`ivb-*`) | 112 (112) | 9, then 16: adaptive policy | stage and hint policy; the selector is in `OFFLINE_INTERVIEWER_PLAN.md` | audio and metadata yes; selector not built |
| Follow-ups and hints (`fu-*`) | 180 (180) | 9, 16 | problem-specific follow-ups scored against `problem.json` `expected` | yes |
| Strong anchor interviews (`*-strong`, `*-good`) | 377 (377): 316 new, 61 P0 | 13: learning module; 10: replay demos | Learn journey: listen with captions; replay with code at time | audio yes; **code snapshots missing** |
| Weak variants (`*-weak`) | 190 (179) | 13; 12 and 17 for feedback examples | strong vs weak view; the coach line as a feedback example | 28 of 30 complete |
| Recoveries (`*-recover`) | 40 P0 (40); 250 P2 | 13, 17 | mistake-and-recovery examples | P0 yes; 17 P2 written, 8 not written |
| Comparisons (`cmp-*`) | 48 (0) | 13, linked from the course | short weak vs strong lines with commentary | written; audio pending (P1) |
| Communication course | 80 (0) | 13 (player), 17 (exercise) | chapter player and spoken exercise | written; audio pending (P1) |
| AlgoHear core | 30 (0) | 13; 18 trace narration | lesson catalog, narration player | written; **no `trace_events`** |
| AlgoHear extra, exercises, debugging, coaching | 265 (0) | 13, 17, 12 | more lessons, drills, debug explanation, feedback narration | not written (P2) |
| Drills (P0) | 30 (30) | 17 | communication drills | yes |
| Voice sample | 8 (8) | none | quality check only, never shipped | n/a |

How the phases use it:
- **Phase 9** gets the most value first. Its whole bank is generated today.
- **Phase 13** is the largest consumer.
- **Phase 18** must not spend credits: tones are programmatic, and only the AlgoHear narration is reused.

## 2. Contract the app reads

`content/audio/manifest.json` is the only file the app should read for audio.

**Per asset it has:**
- `asset_id`, `category`, `lesson_id` (the group), `problem_id`, `order` and `speaker_role`.
- `display_text` (the caption) and `spoken_text`.
- `path` (relative, under `private/audio` until rights are confirmed), `duration_ms` and `file_sha256`.
- `status` (`validated` = generated and checked; `reviewed` = script only, no audio).
- `review_status` (script approval, **not** listening review) and `rights_status`.

**Rules for the app:**
1. Play only `status: validated` assets, and check `file_sha256` on load.
2. Fall back to `display_text` when a file is missing or blocked. Every clip has a transcript.
3. Never call ElevenLabs at runtime.
4. Group turns by `lesson_id` and sort by `order`.
5. Show synthetic interviews with a visible label: a scripted demonstration, not a real candidate.

Scripts in `content/audio/scripts/` hold extra metadata the manifest does not copy, such as interviewer-bank `stage`, `trigger`, `hint_strength` and `cooldown_turns`. Phase 4 (content schemas) should either copy those fields into the manifest or make the app read the scripts. Recommended: copy them into the manifest, so the app has one file to read.

## 3. Work needed before integration (not done)

| Item | Needed by | Notes |
|---|---|---|
| `snapshots.json` per problem, and a `snapshot` id on interview turns | 10, 13 | code at each point the dialogue discusses; must match `reference.py` |
| `trace_events` on AlgoHear lessons | 13, 18 | named steps (`push`, `pop`, `visit`) that the Phase 18 generators emit |
| Replay event sequences for 3–5 demo interviews | 10 | turns into timeline events with code hashes |
| Manifest schema for the new categories and bank metadata | 4 | the current schema version is 1 |
| Listening review | release | none done; record the result in `review_status` or a new field |
| Rights confirmation | anything leaving `private/` | `rights.json` still says verify before redistribution |
| Offline playback check | release | needs the app; ffmpeg is also still missing on this machine |
| Owner decision on drafting-tool names in committed `source` and `disclosure` fields | any push | see `CONTENT_INVENTORY.md` §4 |

## 4. Corrections made on 2026-12-15

- **Phase numbers.** The `integration` notes in 88 scripts cited the wrong phases (13–14 for the interviewer, 17 and 21 for the library). They now match `PROJECT_PLAN.md`. These notes are not part of any audio request, so no generated clip is affected (`validate --assets`: 976/976).
- **Course voices.** The strong demo in each course chapter now uses the same candidate voice as the weak demo. See `COMMUNICATION_COURSE_PLAN.md` §1.

## 5. Recommended order after the audio work

1. Resume Phase 3 (repository bootstrap).
2. Phase 4 with the manifest schema extension.
3. Phase 9 using the complete interviewer bank.
4. Author snapshots and replay events alongside Phases 10 and 13, not before. Their format depends on the replay projector.
