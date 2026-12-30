#!/usr/bin/env bash
# The API for the browser tests (apps/web/e2e), started by Playwright:
#   - a fresh `thinktrace_e2e` database each run, so accounts and rate limits from earlier runs
#     never get in the way (the development database is not touched);
#   - the practice problems from content/, imported and made active;
#   - two admin accounts (one of them sets up the second step), one for the journey that deletes
#     its account and one that is connected to Google, with a password that is only for this database;
#   - e-mails written to .local/e2e-outbox, where the tests read the links;
#   - recordings kept in .local/e2e-storage, away from the development ones;
#   - port 8766, allowing only the test web server on http://127.0.0.1:5174;
#   - with E2E_SLOT=1 and so on, ports, a database and folders of that slot's own.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# Set by playwright.config.ts for runs at the same time.
SUFFIX="${E2E_SUFFIX:-}"
DATABASE="thinktrace_e2e${SUFFIX//-/_}"

COMPOSE=(docker compose --project-directory . -f infra/docker-compose.yml)

if ! docker info >/dev/null 2>&1; then
  echo "Docker is not running. Start it first (for example: colima start)." >&2
  exit 1
fi

"${COMPOSE[@]}" up -d --wait
"${COMPOSE[@]}" exec -T postgres psql -U thinktrace -d postgres -v ON_ERROR_STOP=1 -q \
  -c "DROP DATABASE IF EXISTS \"$DATABASE\" WITH (FORCE)" \
  -c "CREATE DATABASE \"$DATABASE\""

export DATABASE_URL="postgresql://thinktrace:${POSTGRES_PASSWORD:-thinktrace_dev}@127.0.0.1:5433/$DATABASE"
export WEB_ORIGIN="http://127.0.0.1:${E2E_WEB_PORT:-5174}"
export EMAIL_BACKEND=console
export EMAIL_OUTBOX_DIR="$ROOT/.local/e2e-outbox$SUFFIX"
export STORAGE_LOCAL_DIR="$ROOT/.local/e2e-storage$SUFFIX"
export SIGNUP_MODE=open
export AUDIO_PUBLIC=false
# Google sign-in against a stand-in that Playwright starts too, never against the real one.
export GOOGLE_STAND_IN="http://127.0.0.1:${E2E_GOOGLE_PORT:-8767}"
export GOOGLE_CLIENT_ID="stand-in.apps.example"
export GOOGLE_CLIENT_SECRET="a stand-in for the secret"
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
        # An administrator who sets up the second step; the other one stays without it.
        careful = User(
            email="e2e-careful@example.com",
            display_name="Careful Admin",
            password_hash=hash_password_sync(PASSWORD),
            role="admin",
        )
        session.add(careful)
        await session.flush()
        session.add(UserSettings(user_id=careful.id))
        for email, name in (
            ("e2e-leaver@example.com", "Leaver"),
            ("e2e-connects@gmail.com", "Connects"),
            ("e2e-retry@example.com", "Tries Again"),
            ("e2e-demo@example.com", "Demo"),
            ("e2e-forgets@example.com", "Forgets"),
            ("e2e-keyboard@example.com", "Keyboard"),
            ("e2e-speaks@example.com", "Speaks"),
            ("e2e-types@example.com", "Types"),
            ("e2e-plans@example.com", "Plans"),
        ):
            user = User(email=email, display_name=name, password_hash=hash_password_sync(PASSWORD))
            session.add(user)
            await session.flush()
            session.add(UserSettings(user_id=user.id))
        await session.commit()
    await database.dispose()


asyncio.run(accounts(os.environ["DATABASE_URL"]))
PY
exec uv run thinktrace-api serve --port "${E2E_API_PORT:-8766}"
