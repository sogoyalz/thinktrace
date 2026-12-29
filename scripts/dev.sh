#!/usr/bin/env bash
# Start the ThinkTrace website for local development:
#   1. the local Postgres container (infra/docker-compose.yml), unless DATABASE_URL names another,
#   2. database migrations and the files in content/, both skipped when nothing changed,
#   3. the API with auto-reload on http://127.0.0.1:8765,
#   4. the web dev server on http://127.0.0.1:5173.
# Ctrl-C stops the API and web server. The database keeps running; stop it with `pnpm db:down`.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
# shellcheck source=scripts/local.sh
source scripts/local.sh

have uv || fail "uv is not installed: https://docs.astral.sh/uv/getting-started/installation/"
[[ -d apps/web/node_modules ]] || fail "The packages are not installed yet. Run: pnpm bootstrap"

for port in 8765 5173; do
  if in_use "$port"; then
    fail "Port $port is taken. Is \`pnpm dev\` running already? Use that one, or stop it first. Nothing was started."
  fi
done

pids=()
# Ends a program and everything it started, whether it wants to or not.
end_tree() {
  local child
  for child in $(pgrep -P "$1" || true); do
    end_tree "$child"
  done
  kill -9 "$1" 2>/dev/null || true
}
cleanup() {
  trap - EXIT INT TERM
  local pid tries=0
  for pid in ${pids[@]+"${pids[@]}"}; do
    kill "$pid" 2>/dev/null || true
  done
  for pid in ${pids[@]+"${pids[@]}"}; do
    while kill -0 "$pid" 2>/dev/null && ((++tries <= 50)); do
      sleep 0.1
    done
    # Two stop signals close together, as after Ctrl-C, can lock uvicorn's reloader for ever: about
    # one time in thirty. It would keep the port.
    if kill -0 "$pid" 2>/dev/null; then
      end_tree "$pid"
    fi
  done
  wait 2>/dev/null || true
}
trap cleanup EXIT
trap 'cleanup; exit 130' INT
trap 'cleanup; exit 143' TERM

start_database
# A mistake in a content file does not keep the website from starting: it is what is being fixed.
load_database || true

echo "Starting the API on http://127.0.0.1:8765..."
# exec: stopping this process must stop the API itself, not only a shell around it.
(cd apps/api && exec uv run thinktrace-api serve --reload) &
pids+=($!)

echo "Starting the web app on http://127.0.0.1:5173..."
(cd apps/web && exec ./node_modules/.bin/vite) &
pids+=($!)

# When one of the two ends, the other is of no use. (macOS has bash 3.2, which has no `wait -n`.)
while kill -0 "${pids[0]}" 2>/dev/null && kill -0 "${pids[1]}" 2>/dev/null; do
  sleep 1 &
  wait $! || true
done
echo "The API or the website stopped by itself, so the other one is stopped too. The reason is above." >&2
exit 1
