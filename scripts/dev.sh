#!/usr/bin/env bash
# Start the ThinkTrace website for local development:
#   1. the local Postgres container (infra/docker-compose.yml),
#   2. the API with auto-reload, once apps/api has an app (Step 1 of docs/WEBSITE_BUILD_PLAN.md),
#   3. the web dev server on http://127.0.0.1:5173.
# Ctrl-C stops the API and web server. The database keeps running; stop it with `pnpm db:down`.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# --project-directory . makes Compose read the repo-root .env (if present) for POSTGRES_PASSWORD.
COMPOSE=(docker compose --project-directory . -f infra/docker-compose.yml)

if ! docker info >/dev/null 2>&1; then
  echo "Docker is not running. Start it first (for example: colima start), then run this again." >&2
  exit 1
fi

echo "Starting Postgres on 127.0.0.1:5433..."
"${COMPOSE[@]}" up -d --wait

pids=()
cleanup() {
  for pid in "${pids[@]}"; do
    kill "$pid" 2>/dev/null || true
  done
}
trap cleanup EXIT INT TERM

if [[ -f apps/api/thinktrace_api/main.py ]]; then
  echo "Starting the API on http://127.0.0.1:8765..."
  (cd apps/api && uv run thinktrace-api serve --reload) &
  pids+=($!)
else
  echo "The API app is not built yet (Step 1 of docs/WEBSITE_BUILD_PLAN.md); starting the web app only."
fi

echo "Starting the web app on http://127.0.0.1:5173..."
pnpm --filter @thinktrace/web dev &
pids+=($!)

wait
