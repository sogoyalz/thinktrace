#!/usr/bin/env bash
# The API for the browser tests (apps/web/e2e), started by Playwright:
#   - a fresh `thinktrace_e2e` database each run, so accounts and rate limits from earlier runs
#     never get in the way (the development database is not touched);
#   - the practice problems from content/, imported and made active;
#   - one admin account, and one for the journey that deletes its account, with a password that
#     is only for this database;
#   - e-mails written to .local/e2e-outbox, where the tests read the links;
#   - recordings kept in .local/e2e-storage, away from the development ones;
#   - port 8766, allowing only the test web server on http://127.0.0.1:5174.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

COMPOSE=(docker compose --project-directory . -f infra/docker-compose.yml)

if ! docker info >/dev/null 2>&1; then
  echo "Docker is not running. Start it first (for example: colima start)." >&2
  exit 1
fi

"${COMPOSE[@]}" up -d --wait
"${COMPOSE[@]}" exec -T postgres psql -U thinktrace -d postgres -v ON_ERROR_STOP=1 -q \
  -c "DROP DATABASE IF EXISTS thinktrace_e2e WITH (FORCE)" \
  -c "CREATE DATABASE thinktrace_e2e"

export DATABASE_URL="postgresql://thinktrace:${POSTGRES_PASSWORD:-thinktrace_dev}@127.0.0.1:5433/thinktrace_e2e"
export WEB_ORIGIN="http://127.0.0.1:5174"
export EMAIL_BACKEND=console
export EMAIL_OUTBOX_DIR="$ROOT/.local/e2e-outbox"
export STORAGE_LOCAL_DIR="$ROOT/.local/e2e-storage"
export SIGNUP_MODE=open
export AUDIO_PUBLIC=false
# On, so that the pages for it can be tried. Only learners who agree to it are transcribed.
export TRANSCRIPTION_ENABLED=true

cd apps/api
uv run --quiet thinktrace-api db upgrade
uv run --quiet thinktrace-api import-content --activate >/dev/null
# `create-admin` asks for a password on a terminal, which there is none of here.
uv run --quiet python - <<'PY'
import asyncio
import os

from thinktrace_api.auth.passwords import hash_password_sync
from thinktrace_api.cli import _create_admin
from thinktrace_api.db import Database
from thinktrace_api.models import User, UserSettings

PASSWORD = "a long practice passphrase"


async def accounts(url: str) -> None:
    await _create_admin(url, "e2e-admin@example.com", "Test Admin", PASSWORD)
    database = Database.from_url(url)
    async with database.sessions() as session:
        leaver = User(email="e2e-leaver@example.com", display_name="Leaver", password_hash=hash_password_sync(PASSWORD))
        session.add(leaver)
        await session.flush()
        session.add(UserSettings(user_id=leaver.id))
        await session.commit()
    await database.dispose()


asyncio.run(accounts(os.environ["DATABASE_URL"]))
PY
exec uv run thinktrace-api serve --port 8766
