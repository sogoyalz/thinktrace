# ThinkTrace implementation status

> **Out of date.** From 19 December 2026, kept as a record and not updated. What is true now is in [STATUS.md](../STATUS.md).

Updated 2026-12-19 (UTC) · branch `phase-0-2/audio-pipeline` · states: `not-started`, `in-progress`, `blocked`, `done`
Plans: `PROJECT_PLAN.md` (phases §10, gates are quoted from there) and `AUDIO_GENERATION_PLAN.md`.

## Summary

| Phase | Name | State | Blocked on |
|---:|---|---|---|
| 0 | Project audit and requirements | in-progress | owner: account facts; old-repo audit |
| 1 | Emergency speech asset authoring | done | all 13 groups approved 2026-12-14 |
| 2 | Audio generation pipeline and export | in-progress | owner: listening review, two backup copies, rights confirmation |
| 2A–2I | Audio expansion (parallel, deadline 2026-12-20 05:24 UTC) | done (recording) | approved 2026-12-14. 2,282 clips recorded, the last 55 on 2026-12-18 after the owner asked to use all the credits; the account shows 130,918 of 131,000 used. Owner listening is still open. See `AUDIO_EXPANSION_STATUS.md` and `docs/CONTENT_INVENTORY.md` |
| 3 | Repository bootstrap | done | automatic checks on GitHub came with website step 22 |
| 4–30 | App build and later phases | in-progress | followed as the 23 steps of `WEBSITE_BUILD_PLAN.md`; all are built, and nothing is deployed. See `PROJECT_REPORT.md` |

## Phase 0: Project audit and requirements

**Gate:** scope, constraints, rights questions and owner decisions documented; nothing billed or published without approval.

Done (verified 2026-12-14):
- Both plans read in full (from the copies in the repo; the `~/Downloads` copies are blocked by macOS privacy settings for this app).
- Repo origin decision recorded: `docs/adr/0000-reuse.md`. Audio tooling decisions: `docs/adr/0001-audio-tooling.md`.
- Environment: Apple M5, 16 GB RAM, ~528 GB free. Installed: Python 3.12.13 (via uv 0.11.3), Node 26.15.0, pnpm 10.18.3, git 2.56.1.
  **Missing:** ffmpeg/ffprobe (needed for Phase 2 duration checks and Phase 8), whisper.cpp (Phase 11), a local model runner (Phase 14, optional).
- Python dev tools pinned in `uv.lock`: pytest 9.2.0, ruff 0.17.7, mypy 2.4.1.
- `.gitignore` excludes `private/`, audio, zips and `.env`. `.env.example` lists variable names only. `AGENTS.md` added.
- No API calls, no spending, no commits, no pushes.

Open (owner):
- [ ] Remaining ElevenLabs credits, exact end time and time zone, plan name, overage setting, model rate. Record in `content/audio/rights.json`.
- [ ] Rights: commercial use of the chosen stock voices; whether the audio may ship in a public demo (default: private until confirmed).
- [ ] Where the old AI Mock Interview Coach repo is, if an audit is wanted.
- [ ] Install ffmpeg (e.g. `brew install ffmpeg`).

Three user journeys and acceptance criteria: PROJECT_PLAN §1.3 is adopted as journey 1 (practice).
Journey 2 is Learn (listen to a worked interview with captions; works offline, falls back to text).
Journey 3 is Review (seek from a finding to the exact quote and code). Their acceptance criteria are the gates for Phases 9, 13 and 12.

## Phase 1: Emergency speech asset authoring

**Gate:** approved scripts and manifest validate; dry run reports exact estimated spend and remaining reserve; owner authorizes cap before real generation.

Done:
- 13 P0 script groups, 181 clips, 18,981 spoken characters (`content/audio/scripts/`): 40 prompts, 5 worked interviews, 5 recovery interviews, 30 drills/tips, 10 onboarding.
- 5 original problem packs (`content/problems/<id>/{problem,tests,rubric}.json`, `reference.py`): pair-sum, sorted-first-match, balanced-delimiters, shortest-grid-route, tree-inorder.
- Technical review of every script: `docs/audio/SCRIPT_REVIEW.md`. Owner-approved wording fix applied to `sgr-recover-04`.
- Owner decisions (2026-12-14): voices Matilda (interviewer, `XrExE9yKIg1WjnnlVkGX`) and Will (candidate, `bIHbv24MWmeRgasZH58o`); pilot group `sorted-first-match-recover` approved.
- Manifest: `content/audio/manifest.json` (181 entries; digests are null until model and voices are set).
- Validation: `uv run python -m tools.audio.validate --scripts-only` reports 13 groups, 181 clips, 0 approved. Exit 0.
- Tests: references pass all authored cases, match brute-force oracles on 2,000+ seeded random inputs, and a deliberately wrong solution fails for every problem.

Remaining: the owner approves the other 12 groups (`review_status`). Code-snapshot anchors (`code_snapshot_id`) are deferred to Phase 13; the manifest field is null for now.

## Phase 2: Audio generation pipeline and export

**Gate:** completed assets downloadable; checksums and manifest validate; no secrets included; rights status clear; content plays offline; incomplete clips explicitly listed.

Done (code + tests):
- `tools/audio/plan.py`: budget report, whole-group fitting under balance/reserve/committed, manifest export.
- `tools/audio/generate.py`: dry-run default. `--execute` requires a cap, a verified model and rate, approved voices, approved scripts and an env key. It writes a ledger record before each request, caches by digest plus checksum, does bounded 429 retries, and stops on any ambiguous charge.
- `tools/audio/validate.py`: scripts, plus generated files (checksum, MP3 header, ffprobe duration, pace flag).
- `tools/audio/pack.py`: private zip with audio, manifest, scripts, transcripts, rights, redacted ledger and SHA256SUMS. It re-verifies by extracting and scans for secrets and absolute paths.
- 64 tests pass (fake API; no network). `ruff check` and `mypy --strict` are clean.

Dry run (2026-12-14, unverified planning rates):

| | clips | chars | credits @0.5/char | credits @1.0/char |
|---|---:|---:|---:|---:|
| All P0 | 181 | 18,981 | 9,531 | 18,981 |
| Pilot: `sorted-first-match-recover` | 8 | 924 | 463 | 924 |

With a 20% reserve: all of P0 fits a balance of ≥12,000 at 0.5/char, or ≥24,000 at 1.0/char.
`--execute` was tried with no key or config, and blocked with zero requests sent.

Blocked on: model and verified rate in `config.json`, an approved pilot cap, the API key in env, and ffmpeg. Voices and the pilot script are done.
Steps: `docs/audio/RUNBOOK.md`.

### Update 2026-12-14: generation via the ElevenLabs MCP

- Owner asked to generate through the connected ElevenLabs MCP (`creative_generate_speech`), which carries a 50% credit discount until Dec 31. No API key is needed.
- Verified via MCP: Creator plan, active, 1,631 of 131,000 credits used (**129,369 left**). Credits reset 2026-12-20 05:24 UTC.
  Matilda `XrExE9yKIg1WjnnlVkGX` and Will `bIHbv24MWmeRgasZH58o` are premade voices.
- Free estimate: 76 chars x 2 takes = 75.99 credits, so 0.5 credits/char/take. Config: `model_id=eleven_v4`, `credits_per_char=1.0` per clip (2 takes).
  All P0 is about 18,981 credits; the pilot about 924.
- ffmpeg 9.1 installed with Homebrew.
- New `tools/audio/record_mcp.py` registers each downloaded MCP take in the ledger (checks: approved group, MP3, ffprobe duration, no duplicates), so validate, manifest and pack work unchanged. 71 tests pass.

### Pilot run 2026-12-14 (MCP, flow `GFENAfnO0oPFz840iSlR`)

All 8 `sorted-first-match-recover` clips generated with eleven_v4, 2 takes each. Charged credits matched the free estimate for every clip.
Take 1 of each is registered in the ledger; take 2 is kept in `private/incoming/<clip>/`.
Downloads are MP3, 44.1 kHz mono. `validate --assets` passes for every registered file.
Not yet done: owner listening review (pronunciation of "order log n", "minus one").

### Full P0 run 2026-12-14 (MCP, flow `6GfMLpK6kkMO5YXc03xu`)

- All 13 P0 groups are generated: **181/181 clips**, 0 failed calls, 0 unresolved ledger attempts.
- Credits recorded in the ledger: **18,900** across all 181 clips, including the pilot. That is under the 20,000 cap; the owner later lifted the cap.
  Every charge matched the free estimate, about 1 credit per character per clip for 2 takes.
- Take 1 of every clip is registered and used. Take 2 was downloaded only for the first 4 clips. The rest stay in the ElevenLabs flow, and their signed links expire 2026-12-15 03:00 UTC, but the flow itself keeps them.
- `validate --assets`: 181/181 files pass (checksum, MP3 header, ffprobe duration, pace). Measured audio is 21.0 min.
- `plan --write-manifest` wrote `content/audio/manifest.json` with 181 assets.
- `pack` wrote `private/thinktrace-audio-pack.zip` (211 files, 21.8 MB). It was extracted and re-verified: all checksums match, and no secrets or absolute paths were found.
- Checks: pytest (78) passes, ruff is clean, mypy is clean.

Still open for the Phase 2 gate, all owner actions:
1. Listen to every clip. Automated checks cannot confirm pronunciation or meaning (see `docs/audio/SCRIPT_REVIEW.md`).
   Any clip rejected there can be regenerated on its own.
2. Copy `private/thinktrace-audio-pack.zip` to two places you control before the subscription ends.
3. Confirm the rights fields in `content/audio/rights.json`.

## Phase 3: Repository bootstrap

**Gate (PROJECT_PLAN §10):** a fresh clone can build, lint and test without paid keys; CI green; the local app runs on documented ports; initial commit.

Plan (written 2026-12-14, before coding):

- **Versions.** Checked against the npm registry, PyPI and nodejs.org on 2026-12-14 and pinned in lockfiles.
  Node 26 is Active LTS ("Lithium"), kept in `.nvmrc`. pnpm is 10.18.3 via `packageManager`. Python is 3.12 via uv.
  ESLint stays on 9.39 because `eslint-plugin-jsx-a11y` does not support ESLint 10.
  TypeScript stays on 6.0 because `typescript-eslint` 8.76 supports `<6.1`.
- **Workspace.** Root `package.json` and `pnpm-workspace.yaml` (`apps/*`, `packages/*`), with Prettier.
  Root scripts: `dev`, `build`, `lint`, `typecheck`, `test`, `format:check`, `check`.
- **`apps/web`.** Vite 8, React 19, TypeScript strict (`noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`), and ESLint flat config with `strictTypeChecked`, react-hooks and jsx-a11y.
  Tests use Vitest, jsdom and Testing Library. Dev server: `127.0.0.1:5173` with `strictPort`.
  The minimal UI is a landmarked page with an API status line (`role="status"`) that reads `GET /health`.
- **`apps/api`.** A separate uv project with FastAPI and uvicorn, package `thinktrace/`. It binds `127.0.0.1:8765` and serves `GET /health`.
  `TrustedHostMiddleware` allows only `127.0.0.1` and `localhost`. CORS allows only `ALLOWED_WEB_ORIGIN` (default `http://127.0.0.1:5173`).
  Settings come from the environment and need no secrets. Checks: pytest (with httpx `TestClient`), ruff and mypy strict.
- **Scripts.** `scripts/bootstrap.sh` checks the tools and does frozen installs. `scripts/dev.sh` runs the API and web together and stops both on Ctrl-C. `scripts/check.sh` runs every check, including the audio tools.
- **CI.** `.github/workflows/ci.yml` has a web job (pnpm frozen install, lint, typecheck, test, build) and a python job (tools plus API: ruff, mypy, pytest, scripts-only validate).
  It uses no secrets and has read-only permissions.
- **Docs.** `README.md` (setup, ports, layout, what is private), an issue template and a PR checklist. `.env.example` gains the app's config names.
- **Edge cases tested.** Bad `Host` header gets a 400. A disallowed Origin gets no CORS header. An allowed origin is echoed. The web status shows "unreachable" when the API is down, without crashing.
- **Owner-gated.** The initial commit (no commits exist yet) and pushing to GitHub, which a CI run needs. Locally I run the same commands CI runs, from a fresh clone of the working tree.

**Paused 2026-12-14** at the owner's request, to use the remaining ElevenLabs credits first (see `AUDIO_EXPANSION_PLAN.md`).
State when paused:
- Written: root `package.json`, `pnpm-workspace.yaml`, `.nvmrc`, Prettier config, and `apps/web` (configs, `src/App.tsx`, `src/health.ts`, `src/main.tsx`, tests).
- Not done: `pnpm install` was interrupted, so there is a partial `node_modules` and no `pnpm-lock.yaml`. Nothing is verified yet.
- Not started: `apps/api`, scripts, CI, README.

## Phases 3–30

Each phase gets a written plan (steps, files, tests, edge cases, gate) in this file before coding starts, per AGENTS.md.
The gates are the ones in PROJECT_PLAN §10.

**Since 2026-12-17 the app follows `WEBSITE_BUILD_PLAN.md` instead.** The states below are from before that and are not updated; `PROJECT_REPORT.md` has the current ones.

| Phase | Name | Main files / areas | Key tests | State |
|---:|---|---|---|---|
| 3 | Repository bootstrap | pnpm workspace, `apps/web` (Vite/React/TS strict), `apps/api` (FastAPI), CI | fresh-clone build/lint/test, `/health` | not-started |
| 4 | Content schemas and first problem | `packages/contracts`, Zod + Pydantic from one JSON Schema | malformed fixtures rejected by both; Pair Sum renders | not-started |
| 5 | Local API, storage, session state | SQLAlchemy models, Alembic, capability token, Origin/Host checks | migrations, bad origin rejected, restart persistence | not-started |
| 6 | Editor and execution runner | Monaco, `apps/runner` separate origin, Pyodide worker | pass/fail/syntax/timeout, runner can't reach API | not-started |
| 7 | Event recorder and outbox | clock, seq, snapshots, IndexedDB outbox, batch API | exact final source, dedup, reload gap | not-started |
| 8 | Microphone capture and media | MediaRecorder chunks, upload, ffprobe/ffmpeg | denial fallback, stop on end, duration tolerance | not-started |
| 9 | Scripted interviewer, first vertical slice | prompt player using manifest, text fallback | full session with no model or paid API | not-started |
| 10 | Replay projector and review UI | `packages/timeline`, binary-search code-at-time | 100 random seeks deterministic | not-started |
| 11 | Local transcription | whisper.cpp adapter, job runner | missing model fallback, no network | not-started |
| 12 | Evidence and rule-based coaching (MVP, v0.1) | evidence builder, rubric scoring, findings UI | invalid quotes rejected, score math, silence not penalized | not-started |
| 13 | Learn module | lesson player using generated audio + transcripts | offline playback, missing-audio fallback | not-started |
| 14 | Optional language model evaluation | local model adapter, structured output | injection and invalid JSON fallback | not-started |
| 15 | Speech/code consistency | AST signals, claim-to-snapshot mapping | false-positive measurement | not-started |
| 16 | Adaptive interviewer | gap-based prompt choice, caps | no hint leaks, no default interruptions | not-started |
| 17 | Communication drills | explain-only, debug, trade-off modes | with/without mic | not-started |
| 18 | Algorithm trace and sonification | `packages/algorithm-trace` | property tests, keyboard/transcript parity | not-started |
| 19 | Content expansion | 15–20 problems | every reference passes, wrong ones fail | not-started |
| 20 | Library, progress, export/import | archive format | round trip, traversal/bomb rejected | not-started |
| 21 | Resilience and performance | benchmarks | measured p50/p95 baselines | not-started |
| 22 | Accessibility | all routes | axe + manual VoiceOver | not-started |
| 23 | Privacy and security hardening | threat model, CSP, SECURITY.md | negative suite | not-started |
| 24 | E2E and regression | Playwright with fake mic | stable CI, real vs mocked labeled | not-started |
| 25 | Evaluation harness | gold fixtures, metrics scripts | reproducible metrics | not-started |
| 26 | Docs and developer experience | README, API docs, authoring guide | a fresh person completes one session | not-started |
| 27 | Release and deployment | static demo, separate runner origin | no paid calls, rights audited (needs owner approval) | not-started |
| 28 | Research preparation (optional) | protocol | ethics approval before any study | not-started |
| 29 | Portfolio and handoff | demo recording, write-up | measured numbers only | not-started |
| 30 | Extensions after v1.0 | separate designs | each needs its own review | not-started |

## Risks and open decisions

1. **Deadline.** If the subscription ends before the owner finishes review, generate in this order: prompts, then the pilot lesson, then the other P0 lessons. Drills and onboarding go last. The plan runs whole groups in that order.
2. **Rolled-over credits** may expire with the subscription (the docs say they roll over for up to two months). Confirm in the account.
3. **Model choice** changes the cost by about 2×. Docs on 2026-12-14 list Flash/Turbo (cheaper on the API), Multilingual v2, and v3/v4. The owner picks after hearing the pilot.
4. **Rights** for bundling audio in a public demo are unknown. The default is private, with text fallback everywhere.
5. **ffmpeg missing.** Without it, `validate --assets` cannot measure durations and reports that as a failure.
6. The old AI Mock Interview Coach repo has not been audited (ADR 0000).
7. The `~/Downloads` plan copies could not be read (macOS privacy). The repo copies are assumed identical; check if they were edited later.
