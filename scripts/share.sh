#!/usr/bin/env bash
# Share the site from this computer with a free, temporary link. docs/SHARING.md explains it.
#
#   bash scripts/share.sh             ONLINE: start a copy for guests, and print its link and an
#                                     invite code. Ctrl-C takes it offline again
#   bash scripts/share.sh --stop      take down what a closed window left running
#   bash scripts/share.sh --delete    also delete the guests' accounts, sessions and recordings
#
# The link comes from Cloudflare's Quick Tunnels: no account, no domain, no cost. Guests get a
# database of their own; the one that `pnpm dev` uses is not touched and cannot be reached.
#
#   SHARE_GUESTS=10    how many people the invite code lets in
#   SHARE_AUDIO=...    folder with the lesson voices (default: .local/storage/audio)
#   CLOUDFLARED=...    the tunnel program (default: .local/bin/cloudflared, or the installed one)
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
WORK="$ROOT/.local/share-link"
PID_FILE="$WORK/tunnel.pid"
export SHARE_PORT="${SHARE_PORT:-8790}"
export SHARE_AUDIO="${SHARE_AUDIO:-$ROOT/.local/storage/audio}"
COMPOSE=(docker compose --progress quiet -f infra/share/docker-compose.yml)

fail() { echo "$1" >&2; exit 1; }

# The way in goes first, then the site.
stop_tunnel() {
  [[ -f "$PID_FILE" ]] || return 0
  local pid
  pid="$(cat "$PID_FILE")"
  # The number may belong to another program by now.
  if [[ "$pid" =~ ^[0-9]+$ ]] && ps -o command= -p "$pid" 2>/dev/null | grep -qF "$WORK/no-config.yml"; then
    kill "$pid" 2>/dev/null || true
    for _ in $(seq 50); do kill -0 "$pid" 2>/dev/null || break; sleep 0.1; done
    kill -9 "$pid" 2>/dev/null || true
  fi
  rm -f "$PID_FILE"
}
take_down() {
  stop_tunnel
  "${COMPOSE[@]}" down --remove-orphans >/dev/null 2>&1
}

case "${1:-}" in
  '') ;;
  --stop)
    take_down || fail "The link is closed, but Docker did not answer, so the copy may still run on this computer."
    echo "Offline. The guests' accounts are kept for the next time."
    exit ;;
  --delete)
    read -r -p "Delete the guests' accounts, sessions and recordings for good? Type delete: " answer
    [[ "$answer" == delete ]] || fail "Nothing was deleted."
    stop_tunnel
    "${COMPOSE[@]}" down --volumes --remove-orphans
    rm -rf .local/share-link
    echo "Deleted. Your own accounts are not touched."
    exit ;;
  *) fail "Unknown: $1. Use --stop, --delete, or nothing." ;;
esac

if [[ -z "${CLOUDFLARED:-}" ]]; then
  CLOUDFLARED="$ROOT/.local/bin/cloudflared"
  [[ -x "$CLOUDFLARED" ]] || CLOUDFLARED="$(command -v cloudflared || true)"
fi
[[ -x "$CLOUDFLARED" ]] || fail "cloudflared is missing. docs/SHARING.md says where to get it."
docker info >/dev/null 2>&1 || fail "Docker is not running. Start it first (for example: colima start)."
[[ -n "$(find "$SHARE_AUDIO" -name '*.mp3' -print -quit 2>/dev/null)" ]] ||
  fail "No lesson voices in $SHARE_AUDIO. Guests would hear nothing. Set SHARE_AUDIO to their folder."
[[ ! -f "$PID_FILE" ]] || fail "It is running already, or a closed window left it. End it: bash scripts/share.sh --stop"
! lsof -nP -iTCP:"$SHARE_PORT" -sTCP:LISTEN >/dev/null 2>&1 || fail "Port $SHARE_PORT is in use. Set SHARE_PORT to another one."

STARTED=
finish() {
  local result=$?
  trap - EXIT INT TERM HUP
  if [[ $result -ne 0 && -z "$STARTED" ]]; then
    echo "It did not start. The last lines of the logs:" >&2
    tail -n 15 "$WORK/tunnel.log" >&2 2>/dev/null || true
    "${COMPOSE[@]}" logs --tail 15 api proxy >&2 2>/dev/null || true
  fi
  printf '\nTaking it offline...\n'
  if take_down; then echo "Offline."; else echo "The link is closed. Docker did not answer: run bash scripts/share.sh --stop" >&2; fi
  exit "$result"
}
trap finish EXIT
trap 'exit 130' INT
trap 'exit 143' TERM HUP

mkdir -p "$WORK/site" "$WORK/outbox"
chmod 777 "$WORK/outbox" # the API's user in the container is another one than yours
: >"$WORK/headers.caddy"
: >"$WORK/no-config.yml" # so that a cloudflared set up for something else is not used here
: >"$WORK/tunnel.log"

echo "1/4  The server and its database (the first time takes a few minutes)"
commit="$(git rev-parse HEAD 2>/dev/null || echo unknown)"
docker build -q -f infra/Dockerfile --build-arg SOURCE_COMMIT="$commit" -t thinktrace-api:share . >/dev/null
SHARE_SESSION_SECRET="$(openssl rand -base64 48)"
export SHARE_SESSION_SECRET
"${COMPOSE[@]}" up -d --wait database
"${COMPOSE[@]}" run --rm -T prepare
"${COMPOSE[@]}" run --rm -T api db upgrade
"${COMPOSE[@]}" run --rm -T api import-content --activate | sed -n '1,2p'

echo "2/4  The link"
# The address is needed before the website is built, because it is written into the files.
# Nothing answers there yet.
"$CLOUDFLARED" tunnel --config "$WORK/no-config.yml" --no-autoupdate --url "http://127.0.0.1:$SHARE_PORT" \
  >"$WORK/tunnel.log" 2>&1 &
tunnel=$!
echo "$tunnel" >"$PID_FILE"
SHARE_ORIGIN=
for _ in $(seq 120); do
  # Cloudflare's own api.trycloudflare.com stands in the log when it refuses.
  SHARE_ORIGIN="$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$WORK/tunnel.log" | grep -v '//api\.' | head -1 || true)"
  [[ -z "$SHARE_ORIGIN" ]] || break
  kill -0 "$tunnel" 2>/dev/null || fail "Cloudflare gave no link."
  sleep 0.5
done
[[ -n "$SHARE_ORIGIN" ]] || fail "Cloudflare gave no link within a minute."
SHARE_HOST="${SHARE_ORIGIN#https://}"
export SHARE_ORIGIN SHARE_HOST

echo "3/4  The website"
VITE_API_BASE_URL="$SHARE_ORIGIN" VITE_MEDIA_ORIGINS="$SHARE_ORIGIN" VITE_HIDE_FROM_SEARCH=true \
  bash scripts/build-site.sh "$WORK/site" >"$WORK/build.log" 2>&1 || { tail -n 20 "$WORK/build.log" >&2; exit 1; }
python3 infra/rehearsal/check.py --headers "$WORK" >"$WORK/headers.caddy"

echo "4/4  Going online"
invite="$("${COMPOSE[@]}" run --rm -T api create-invite --uses "${SHARE_GUESTS:-10}" --days 7 | tail -1)"
"${COMPOSE[@]}" up -d api proxy
answers=
for _ in $(seq 120); do
  if curl -fsS -o /dev/null -H "Host: $SHARE_HOST" "http://127.0.0.1:$SHARE_PORT/health" 2>/dev/null; then answers=1; break; fi
  sleep 0.5
done
[[ -n "$answers" ]] || fail "The copy does not answer."
STARTED=1
# A sleeping computer is offline. This ends with the script; a closed lid still sends it to sleep.
if command -v caffeinate >/dev/null; then caffeinate -i -w $$ & fi

cat <<TEXT

ONLINE. Anyone who has this link can open the site:

  Link         $SHARE_ORIGIN
  Invite code  $invite     (${SHARE_GUESTS:-10} sign-ups, 7 days)

The link can take a minute to work everywhere. Keep this window open, the lid open and the power
connected. Ctrl-C takes it offline. The next start gives another link.
E-mails are not sent. Password-reset links for guests: .local/share-link/outbox
TEXT

while kill -0 "$tunnel" 2>/dev/null; do sleep 2; done
echo "The tunnel ended by itself. See .local/share-link/tunnel.log" >&2
exit 1
