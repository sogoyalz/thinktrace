# shellcheck shell=bash
# Shared by dev.sh, bootstrap.sh and check.sh: the tools, the local database and its content.
# Sourced, never run. Nothing here deletes data. Expects ROOT.

# --project-directory . makes Compose read the repo-root .env (if present) for POSTGRES_PASSWORD.
COMPOSE=(docker compose --project-directory . -f infra/docker-compose.yml)

fail() {
  echo "$1" >&2
  exit 1
}

have() { command -v "$1" >/dev/null 2>&1; }

# Is something listening on this port of this computer?
in_use() { (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null; }

need_docker() {
  have docker || fail "Docker is not installed. The local database runs in it: https://docs.docker.com/get-started/get-docker/"
  docker info >/dev/null 2>&1 ||
    fail "Docker is not running. Start it first (for example: colima start), then run this again."
}

# Use the local Docker database unless DATABASE_URL is set in the shell or in .env.
own_database() { [[ -n "${DATABASE_URL:-}" ]] || grep -qE '^DATABASE_URL=.+' .env 2>/dev/null; }

start_database() {
  if own_database; then
    echo "Using the database named by DATABASE_URL."
    return
  fi
  need_docker
  echo "Starting Postgres on 127.0.0.1:5433..."
  "${COMPOSE[@]}" up -d --wait ||
    fail "The database did not start. If the message above says that port 5433 is taken, stop the program that uses it (docker ps shows containers), then run this again."
  # Healthy inside Docker is not yet reachable from here: a virtual machine (Colima, Docker Desktop)
  # passes the port on a moment later.
  local tries=0
  until in_use 5433; do
    ((++tries <= 60)) || fail "The database runs, but port 5433 of this computer does not lead to it. Restarting Docker usually helps."
    sleep 0.5
  done
  local password="${POSTGRES_PASSWORD:-}"
  if [[ -z "$password" && -f .env ]]; then
    password="$(sed -n 's/^POSTGRES_PASSWORD=//p' .env | tail -1)"
  fi
  export DATABASE_URL="postgresql://thinktrace:${password:-thinktrace_dev}@127.0.0.1:5433/thinktrace"
}

# Safe to repeat: migrations that ran are skipped, and unchanged content keeps its release.
load_database() {
  echo "Applying database migrations..."
  (cd apps/api && uv run --quiet thinktrace-api db upgrade) ||
    fail "The database could not be brought up to date. Its data is as it was."
  echo "Loading the content..."
  if ! (cd apps/api && uv run --quiet thinktrace-api import-content --activate >/dev/null); then
    echo "The content was not loaded; the website keeps what it showed before. The reason is above." >&2
    return 1
  fi
}
