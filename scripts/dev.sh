#!/usr/bin/env bash
# Start the ThinkTrace website for local development:
#   1. the local Postgres container (infra/docker-compose.yml),
#   2. database migrations, then the API with auto-reload on http://127.0.0.1:8765,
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

# Use the local Docker database unless DATABASE_URL is set in the shell or in .env.
if [[ -z "${DATABASE_URL:-}" ]] && ! grep -qE '^DATABASE_URL=.+' .env 2>/dev/null; then
  export DATABASE_URL="postgresql://thinktrace:${POSTGRES_PASSWORD:-thinktrace_dev}@127.0.0.1:5433/thinktrace"
fi

echo "Applying database migrations..."
(cd apps/api && uv run --quiet thinktrace-api db upgrade)

echo "Starting the API on http://127.0.0.1:8765..."
# exec: stopping this process must stop the API itself, not only a shell around it.
(cd apps/api && exec uv run thinktrace-api serve --reload) &
pids+=($!)

echo "Starting the web app on http://127.0.0.1:5173..."
pnpm --filter @thinktrace/web dev &
pids+=($!)

wait
