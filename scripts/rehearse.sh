#!/usr/bin/env bash
# Rehearse a deployment on this computer: build the image and the site, start everything with
# staging's settings behind https, and go through the same steps as docs/DEPLOYMENT.md. Nothing
# leaves the computer.
#
#   bash scripts/rehearse.sh          run every step, then take it all down
#   bash scripts/rehearse.sh --keep   leave it running, to look at in a browser (which will warn
#                                     about the certificate): https://thinktrace.localhost:8443
#   bash scripts/rehearse.sh --stop   take down what --keep left
#
# BACK_TO=<commit> also rehearses going back: that version's image takes over the database that
# the new one has written to. BACK_DB=<revision> takes the database back first, for the versions
# that need it (docs/DEPLOYMENT.md, "Going back").
#
# The bucket and the e-mail server are stand-ins, so this says nothing about a real provider's.
# `thinktrace-api preflight` checks those once they exist.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
WORK="$ROOT/.local/rehearsal"
COMPOSE=(docker compose --progress quiet -f infra/rehearsal/docker-compose.yml)
REHEARSAL_SESSION_SECRET="$(openssl rand -base64 48)"
export REHEARSAL_SESSION_SECRET

stop() { "${COMPOSE[@]}" down --volumes --remove-orphans >/dev/null 2>&1 || true; }
if [[ "${1:-}" == --stop ]]; then stop; exit; fi
docker info >/dev/null 2>&1 || { echo "Docker is not running. Start it first." >&2; exit 1; }
step() { printf '\n== %s\n' "$1"; }

finish() {
  local result=$?
  if [[ $result -ne 0 ]]; then "${COMPOSE[@]}" logs --tail 40 api worker proxy bucket mail >&2 || true; fi
  if [[ "${KEEP:-}" != 1 ]]; then stop; fi
}
[[ "${1:-}" == --keep ]] && KEEP=1
stop
trap finish EXIT

step "Certificates that only this rehearsal trusts"
rm -rf "$WORK"
mkdir -p "$WORK/certs" "$WORK/mail"
chmod 777 "$WORK/mail"
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 2 -subj "/CN=ThinkTrace rehearsal" \
  -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign" \
  -keyout "$WORK/certs/ca.key" -out "$WORK/certs/ca.pem" 2>/dev/null
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 2 -subj "/CN=thinktrace.localhost" \
  -CA "$WORK/certs/ca.pem" -CAkey "$WORK/certs/ca.key" -addext "basicConstraints=critical,CA:FALSE" \
  -addext "subjectAltName=DNS:thinktrace.localhost,DNS:api.thinktrace.localhost,DNS:files.thinktrace.localhost,DNS:mail" \
  -keyout "$WORK/certs/site.key" -out "$WORK/certs/site.pem" 2>/dev/null

step "Build the image and the website"
commit="$(git rev-parse HEAD)"
[[ -z "$(git status --porcelain)" ]] || commit="$commit+dirty"
docker build -q -f infra/Dockerfile --build-arg SOURCE_COMMIT="$commit" -t thinktrace-api:rehearsal .
docker build -q -f infra/Dockerfile --target stand-ins -t thinktrace-stand-ins:rehearsal .
VITE_API_BASE_URL=https://api.thinktrace.localhost:8443 VITE_MEDIA_ORIGINS=https://files.thinktrace.localhost:8443 \
  VITE_HIDE_FROM_SEARCH=true bash scripts/build-site.sh "$WORK/site" | tail -1
python3 infra/rehearsal/check.py --headers "$WORK" >"$WORK/headers.caddy"

step "Database, private bucket, e-mail"
"${COMPOSE[@]}" up -d --wait --quiet-pull database bucket mail proxy
"${COMPOSE[@]}" exec -T bucket python - <<'PY'
import time
import boto3
from botocore.exceptions import BotoCoreError
s3 = boto3.client("s3", endpoint_url="http://127.0.0.1:9000", aws_access_key_id="x", aws_secret_access_key="x",
                  region_name="us-east-1")
for _ in range(60):
    try:
        s3.create_bucket(Bucket="thinktrace-rehearsal")
        break
    except BotoCoreError:
        time.sleep(0.5)
PY

api() { "${COMPOSE[@]}" run --rm -T "$@"; }
step "Migrations, then content"
api api db upgrade
api api import-content --activate | sed -n '1,2p'

step "Start the API and the worker, and run the preflight check"
"${COMPOSE[@]}" up -d api worker
api api preflight

step "Use the site from outside"
for _ in $(seq 60); do
  curl -fsS -o /dev/null --cacert "$WORK/certs/ca.pem" https://api.thinktrace.localhost:8443/health 2>/dev/null && break
  sleep 0.5
done
python3 infra/rehearsal/check.py "$WORK"

step "Practise and record in Chrome, on the built site"
(cd apps/web && pnpm exec playwright test -c playwright.rehearsal.config.ts)

answers() {
  for _ in $(seq 60); do
    curl -fsS -o /dev/null --cacert "$WORK/certs/ca.pem" https://api.thinktrace.localhost:8443/health 2>/dev/null && return
    sleep 0.5
  done
}
sql() { "${COMPOSE[@]}" exec -T database psql -U thinktrace -d thinktrace -XqAt -v ON_ERROR_STOP=1 -c "$1"; }
step "Sound: on, stopped at once with the switch, and off by the setting"
clip="$(sql "SELECT asset_id FROM audio_clips LIMIT 1")"
python3 infra/rehearsal/check.py --sound "$clip" "$WORK"
sql "INSERT INTO feature_flags (key, enabled, updated_at) VALUES ('AUDIO_PUBLIC', false, now())"
python3 infra/rehearsal/check.py --silent "$clip" "$WORK"
sql "DELETE FROM feature_flags WHERE key = 'AUDIO_PUBLIC'"
REHEARSAL_AUDIO_PUBLIC=false "${COMPOSE[@]}" up -d api worker >/dev/null 2>&1
answers
python3 infra/rehearsal/check.py --silent "$clip" "$WORK"

step "Back up the database, and restore the copy"
made="$(DATABASE_URL=postgresql://thinktrace:rehearsal@127.0.0.1:5434/thinktrace bash scripts/backup.sh make)"
echo "$made"
file="$(sed -E 's/^Wrote (.*) \(.*$/\1/' <<<"$made")"
bash scripts/backup.sh practise "$file"
rm "$file"

if [[ -n "${BACK_TO:-}" ]]; then
  step "Go back to $BACK_TO, on the same database"
  docker tag thinktrace-api:rehearsal thinktrace-api:rehearsal-new
  # Only what is in that commit, whatever this folder looks like.
  git archive "$BACK_TO" | docker build -q -f infra/Dockerfile --build-arg SOURCE_COMMIT="$BACK_TO" -t thinktrace-api:rehearsal -
  started=$SECONDS
  if [[ -n "${BACK_DB:-}" ]]; then
    "${COMPOSE[@]}" stop -t 30 api worker >/dev/null 2>&1
    docker tag thinktrace-api:rehearsal thinktrace-api:rehearsal-old
    docker tag thinktrace-api:rehearsal-new thinktrace-api:rehearsal
    api api db downgrade "$BACK_DB" --yes
    docker tag thinktrace-api:rehearsal-old thinktrace-api:rehearsal
  fi
  "${COMPOSE[@]}" up -d api worker >/dev/null 2>&1
  answers
  echo "It answers after $((SECONDS - started)) s"
  python3 infra/rehearsal/check.py --back "$WORK"
  docker tag thinktrace-api:rehearsal-new thinktrace-api:rehearsal
  if [[ -n "${BACK_DB:-}" ]]; then api api db upgrade; fi
  "${COMPOSE[@]}" up -d api worker >/dev/null 2>&1
  answers
  echo "And forward again:"
  python3 infra/rehearsal/check.py --back "$WORK"
fi

step "Stopping takes no longer than it should"
started=$SECONDS
"${COMPOSE[@]}" stop -t 30 api worker >/dev/null 2>&1
[[ $((SECONDS - started)) -lt 20 ]] || { echo "It took $((SECONDS - started)) s: the programs ignore the host's signal." >&2; exit 1; }
echo "$((SECONDS - started)) s"
if [[ "${KEEP:-}" == 1 ]]; then
  "${COMPOSE[@]}" up -d api worker >/dev/null 2>&1
  echo "Still running: https://thinktrace.localhost:8443 (bash scripts/rehearse.sh --stop ends it)"
fi
step "All of it worked"
