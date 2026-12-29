#!/usr/bin/env bash
# Everything that needs the real speech model: the engine in different conditions, and the two spoken
# journeys in Chrome. Elsewhere these are skipped when the model is missing; here that is a failure.
#   pnpm test:speech              all of it
#   pnpm test:speech --no-browser only the engine
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
# shellcheck source=scripts/local.sh
source scripts/local.sh
export REQUIRE_SPEECH=1

(cd apps/api && uv run --quiet thinktrace-api speech-model) ||
  fail "Install it with: cd apps/api && uv sync --extra speech && uv run thinktrace-api speech-model --download (about 500 MB)"
(cd apps/api && uv run pytest -q tests/test_speech_engine.py tests/test_speech_real.py)
[[ "${1:-}" == --no-browser ]] || pnpm test:e2e /transcript.spec /interviews.spec
