#!/usr/bin/env bash
# Fill the free host's database and bucket from this computer. docs/HOSTING.md explains it.
#
#   bash scripts/online.sh                  ask for the four values, make the tables, put the content
#                                           in, upload the lesson voices, and check it all. Safe to
#                                           repeat: what is already there is skipped
#   bash scripts/online.sh --admin EMAIL    make the owner's account
#   bash scripts/online.sh --forget         delete the four values from this computer
#
# The values are secrets. They are not shown while you paste them, and are kept in
# .local/online.env, which only you can read and which git ignores.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
KEPT="$ROOT/.local/online.env"
VOICES="${ONLINE_AUDIO:-$ROOT/.local/storage/audio}"

fail() { echo "$1" >&2; exit 1; }

# ask NAME "question" 'what it must look like' "what to say when it does not"
ask() {
  local name="$1" value
  while true; do
    read -r -s -p "$2: " value || fail "Nothing was entered."
    echo
    value="${value//[[:space:]]/}"
    value="${value#"${4%% *}="}" # pasted with its name in front
    value="${value//\"/}"
    value="${value//\'/}"
    if [[ "$value" =~ $3 ]]; then break; fi
    echo "  That does not look right: ${4#* }"
  done
  printf 'export %s=%q\n' "$name" "$value" >>"$KEPT.new"
}

case "${1:-}" in
  '' | --admin) ;;
  --forget)
    rm -f .local/online.env .local/online.env.new
    echo "Forgotten on this computer. To make them useless everywhere, rotate them at Neon."
    exit ;;
  *) fail "Unknown: $1. Use --admin EMAIL, --forget, or nothing." ;;
esac
[[ "${1:-}" != --admin || -n "${2:-}" ]] || fail "Which address? bash scripts/online.sh --admin you@example.com"
command -v uv >/dev/null || fail "uv is not installed: https://docs.astral.sh/uv/"

if [[ ! -f "$KEPT" ]]; then
  echo "Four values from the Neon console (Connect). Nothing shows while you paste."
  mkdir -p .local
  rm -f .local/online.env.new
  (umask 077 && : >"$KEPT.new")
  ask DATABASE_URL "1/4  Connection string, with pooling off" '^postgres(ql)?://[^@]+@[^/]+/.+' \
    "DATABASE_URL it starts with postgresql:// and has a password in it"
  ask S3_ENDPOINT "2/4  AWS_ENDPOINT_URL_S3" '^https://[A-Za-z0-9.-]+(:[0-9]+)?$' \
    "AWS_ENDPOINT_URL_S3 it starts with https:// and has nothing after the name"
  ask S3_ACCESS_KEY "3/4  AWS_ACCESS_KEY_ID" '^[A-Za-z0-9_-]{8,}$' "AWS_ACCESS_KEY_ID it is one long word"
  ask S3_SECRET_KEY "4/4  AWS_SECRET_ACCESS_KEY" '^[A-Za-z0-9_/+=-]{8,}$' "AWS_SECRET_ACCESS_KEY it is one long word"
  mv "$KEPT.new" "$KEPT"
fi
# shellcheck disable=SC1090
source "$KEPT"

# The same settings as in render.yaml. They win over this computer's own .env file.
export APP_ENV=production STORAGE_BACKEND=s3 S3_BUCKET="${S3_BUCKET:-thinktrace}" S3_REGION="${S3_REGION:-us-east-2}"
export EMAIL_BACKEND=none ALERT_EMAIL='' AUDIO_PUBLIC=true TRANSCRIPTION_ENABLED=false
export GOOGLE_CLIENT_ID='' GOOGLE_CLIENT_SECRET=''
export WEB_ORIGIN="${ONLINE_SITE:-https://thinktrace.onrender.com}"
export ALLOWED_HOSTS="${WEB_ORIGIN#https://}"
# Only this script uses this one. The site has its own.
SESSION_SECRET="$(openssl rand -base64 48)"
export SESSION_SECRET
unset VIRTUAL_ENV
api() { uv run --quiet --project apps/api thinktrace-api "$@"; }

if [[ "${1:-}" == --admin ]]; then
  api create-admin --email "$2" --name "${ONLINE_NAME:-Admin}"
  exit
fi

[[ -d "$VOICES" ]] || fail "No lesson voices in $VOICES. Say where they are with ONLINE_AUDIO=/folder."
printf '\n== The database\n'
api prepare
printf '\n== The lesson voices (the first time takes several minutes)\n'
api upload-audio --from "$VOICES" --yes
printf '\n== Checks\n'
api preflight
printf '\nDone. Next, your own account: bash scripts/online.sh --admin you@example.com\n'
