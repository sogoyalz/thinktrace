# ADR 0001: Offline audio generation tooling

Status: accepted (2026-12-14)

## Decision

- **Standard library HTTP (`urllib`), not the ElevenLabs SDK.** The tool makes one documented call
  (`POST /v1/text-to-speech/{voice_id}`, `xi-api-key` header, `output_format` query).
  It needs no third-party dependency, and an injectable transport lets every failure path be tested with a fake.
  The `character-cost` and `request-id` response headers were checked against current docs on 2026-12-14.
- **One clip per turn**, not dialogue endpoints. This needs no forced alignment and keeps a stable
  ID per turn for code anchors. Any single dialogue showcase stays optional.
- **Append-only JSONL ledger** (`private/ledger.jsonl`) is the source of truth for spend.
  A `reserved` record is fsync'd *before* each request, so a crash leaves an unresolved attempt
  that blocks the next run. Spend is conservative: an unknown outcome counts at its estimate,
  and unknown values stay null.
- **Request digest** = SHA-256 of canonical JSON over text, voice, model, format and settings.
  A cache hit also requires the file's checksum to match.
- **Whole-group budgeting.** A lesson that doesn't fit is skipped, not half-generated
  (unless `--limit` is used for a pilot, or the group sets `allow_partial`).
- **Safety defaults.** Runs are dry-run unless `--execute` is given. `--execute` requires a cap,
  a verified model and rate, approved voices and approved scripts, and the key comes only
  from the environment. There is no automatic resend after a possibly-sent request, and at most
  2 retries for a 429. There are no billing or overage controls in code.
- **Rights** live in `content/audio/rights.json`. Audio, ledger and packs live in gitignored `private/`.

## Consequences

The runtime app (Phase 3+) only reads `content/audio/manifest.json` and local files.
It never needs an ElevenLabs key.
