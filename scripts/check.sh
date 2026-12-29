#!/usr/bin/env bash
# Every check but the browser journeys, as GitHub runs them (.github/workflows/checks.yml).
# Goes on after a failure and names every one at the end. The output is in .local/check/.
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT" || exit 1
# shellcheck source=scripts/local.sh
source scripts/local.sh
[[ -d apps/web/node_modules ]] || fail "The packages are not installed yet. Run: pnpm bootstrap"

LOGS=.local/check
rm -rf "$LOGS" && mkdir -p "$LOGS"
start_database
# The tests make databases of their own; they never touch the development one.
unset DATABASE_URL
export REQUIRE_DB_TESTS=1

run() { # name, folder, command...
  local name="$1" folder="$2" log="$ROOT/$LOGS/${1// /-}.log" from=$SECONDS
  shift 2
  if (cd "$folder" && "$@") >"$log" 2>&1; then
    echo "ok      $name ($((SECONDS - from)) s)"
  else
    echo "FAILED  $name: $LOGS/$(basename "$log")"
    echo "$name" >>"$LOGS/failed"
  fi
}

web() {
  run 'website format' . pnpm format:check
  run 'website lint' . pnpm lint
  run 'website types' . pnpm typecheck
  run 'website generated files' . pnpm --filter @thinktrace/web check:generated
  run 'website tests' . pnpm test
  run 'website build' . pnpm build
}
api() {
  run 'api lint' apps/api uv run ruff check .
  run 'api format' apps/api uv run ruff format --check .
  run 'api types' apps/api uv run mypy
  # In four parts, each with a database of its own; the largest files are dealt out like cards.
  local part
  for part in 0 1 2 3; do
    # shellcheck disable=SC2046,SC2012 # several names without spaces, each a word of its own
    run "api tests $((part + 1)) of 4" apps/api env TEST_DB_NAME="thinktrace_test_check$part" \
      uv run pytest -q $(cd apps/api && ls -S tests/test_*.py | awk -v part="$part" 'NR % 4 == part') &
  done
  wait
}
tools() {
  run 'tools lint' . uv run ruff check tools tests apps/web/src/lib/runner/harness.py
  run 'tools types' . uv run mypy
  run 'tools tests' . uv run pytest -q
}
web &
api &
tools &
wait

if [[ -s "$LOGS/failed" ]]; then
  echo
  echo "$(wc -l <"$LOGS/failed" | tr -d ' ') of the checks failed. The tests that failed, or the last lines:"
  while read -r name; do
    echo "--- $name"
    grep -E '^(FAILED|ERROR) ' "$LOGS/${name// /-}.log" || tail -n 25 "$LOGS/${name// /-}.log"
  done <"$LOGS/failed"
  exit 1
fi
echo "All checks passed. The browser journeys are separate: pnpm test:e2e"
