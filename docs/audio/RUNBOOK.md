# Audio generation runbook (owner steps)

Every command runs from the repo root. Nothing here contacts ElevenLabs unless the
command includes `--execute`, and `--execute` refuses to run until every blocker below is cleared.

```bash
uv sync
```

## 1. Verify the account (you, in the ElevenLabs dashboard)

Record these in `content/audio/rights.json` (no secrets):

- remaining credit balance and exact subscription end time and time zone
- plan name, and whether overage or usage-based billing is **off** (turn it off yourself if unsure)
- the model you want, and its API credit rate per character (Flash-class models are documented as about 50% cheaper on the API)
- the interviewer and candidate stock voice IDs, and that your plan allows commercial use of them
- whether rolled-over credits disappear when the subscription ends

Then edit `content/audio/config.json`: `model_id`, `credits_per_char`, and `voices.interviewer.voice_id` / `voices.candidate.voice_id`.
Coach and narrator reuse the interviewer voice.

## 2. Budget report

```bash
uv run python -m tools.audio.plan --balance <REMAINING_CREDITS> --reserve-percent 20 --write-manifest
```

## 3. Pilot (one group, both voices, technical terms)

Approve `sorted-first-match-recover` (8 clips, 924 characters). Put the key in your shell
environment only, never on the command line:

```bash
read -rs ELEVENLABS_API_KEY && export ELEVENLABS_API_KEY
```

```bash
uv run python -m tools.audio.generate --group sorted-first-match-recover --max-credits <PILOT_CAP> --execute
```

Then compare the ledger's `actual_credits` (from the `character-cost` header) against the dashboard's usage figure.
Stop if the two disagree with the estimate.

## 4. Validate and listen

```bash
uv run python -m tools.audio.validate --assets
```

Listen to every clip in `private/audio/` (see `SCRIPT_REVIEW.md`).

## 5. Full P0 run

Approve the remaining groups, then:

```bash
uv run python -m tools.audio.generate --priority P0 --max-credits <TOTAL_CAP> --execute
```

The cap is cumulative over the whole ledger, so the pilot's spend counts toward it.
If a run stops as "ambiguous", check the History page in ElevenLabs first.
Then rerun with `--acknowledge-ambiguous`, which keeps the uncertain spend counted.

## 6. Backup (before the subscription ends)

```bash
uv run python -m tools.audio.validate --assets
```

```bash
uv run python -m tools.audio.pack
```

Copy `private/thinktrace-audio-pack.zip` to **two** places you control.
To test the restore, unzip one copy elsewhere, play a few clips with Wi-Fi off, and run `shasum -a 256 -c SHA256SUMS` inside it.
