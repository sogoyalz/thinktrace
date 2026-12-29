#!/usr/bin/env bash
# Back up the website's database, and practise restoring it. docs/DEPLOYMENT.md says when.
#
#   DATABASE_URL=... bash scripts/backup.sh make              writes .local/backups/<time>.dump
#   bash scripts/backup.sh practise .local/backups/<...>.dump
#   DATABASE_URL=... bash scripts/backup.sh daily             both, then deletes the old copies
#   bash scripts/backup.sh open <...>.dump.enc <folder>       decrypts and unpacks, for a real restore
#
# `practise` restores into a new, empty database that is deleted afterwards. It never touches a
# real one. The programs run in a container of the same Postgres version as the site uses.
#
# A backup holds learners' e-mail addresses and answers: keep it somewhere private, and delete it
# when the time in the privacy notice is over. Settings, all optional:
#
#   BACKUP_KEY_FILE   a file with a long password: copies are encrypted with it. Keep it apart from
#                     the copies. Without it nobody can read them, you included.
#   BACKUP_DIR        where the copies go, such as a disk of another machine
#   BACKUP_DAYS       how long `daily` keeps them (30, which is what the privacy notice promises)
#   BACKUP_PING_URL   an address `daily` opens after it worked, for a service that sends you an
#                     e-mail when the visit does not come
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMAGE=postgres:18.7-alpine
FOLDER="${BACKUP_DIR:-$ROOT/.local/backups}"
umask 077

# Every table with its number of rows and a sum over what is in them, and the revision: what a good
# restore has to match. The sum does not depend on the order of the rows, and PGTZ makes times read
# the same on both sides.
CONTENTS="SELECT format('%s %s', t.name, (xpath('/row/n/text()', query_to_xml(
  format('SELECT count(*) || '' '' || coalesce(sum(hashtextextended(t::text, 0)::numeric), 0) AS n FROM public.%I t',
  t.name), false, true, '')))[1]::text)
  FROM (SELECT tablename AS name FROM pg_tables WHERE schemaname = 'public') t
  UNION ALL SELECT 'revision ' || version_num FROM alembic_version ORDER BY 1"

lock() { openssl enc -aes-256-cbc -pbkdf2 -iter 600000 -salt -pass "file:$BACKUP_KEY_FILE"; }
unlock() {
  : "${BACKUP_KEY_FILE:?this copy is encrypted: set BACKUP_KEY_FILE}"
  openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -pass "file:$BACKUP_KEY_FILE"
}

make_backup() {
  : "${DATABASE_URL:?set DATABASE_URL to the database to back up}"
  if [[ -n "${BACKUP_KEY_FILE:-}" && ! -s "$BACKUP_KEY_FILE" ]]; then
    echo "BACKUP_KEY_FILE is not a file with a password in it. No backup was made." >&2
    exit 1
  fi
  # As separate variables, so that the password is not in any program's arguments.
  eval "$(python3 - <<'PY'
import os, shlex
from urllib.parse import parse_qs, unquote, urlsplit
url = urlsplit(os.environ["DATABASE_URL"])
host = url.hostname or ""
# From inside the container, this computer has another name.
host = "host.docker.internal" if host in {"127.0.0.1", "localhost"} else host
options = parse_qs(url.query)
for name, value in {
    "PGHOST": host, "PGPORT": str(url.port or 5432), "PGUSER": unquote(url.username or ""),
    "PGPASSWORD": unquote(url.password or ""), "PGDATABASE": url.path.lstrip("/"),
    "PGSSLMODE": options.get("sslmode", ["prefer"])[0],
}.items():
    print(f"export {name}={shlex.quote(value)}")
PY
)"
  mkdir -p "$FOLDER"
  local seal=cat
  made="$FOLDER/$(date -u +%Y%m%dT%H%M%SZ).dump"
  [[ -z "${BACKUP_KEY_FILE:-}" ]] || { made="$made.enc"; seal=lock; }
  # One snapshot for the contents and the copy, so learners who are busy cannot make them differ.
  docker run --rm -i --add-host host.docker.internal:host-gateway \
    -e PGHOST -e PGPORT -e PGUSER -e PGPASSWORD -e PGDATABASE -e PGSSLMODE -e PGTZ=UTC -e CONTENTS="$CONTENTS" \
    --entrypoint bash "$IMAGE" -euo pipefail -c '
      coproc KEEP { psql -XqAt -v ON_ERROR_STOP=1; }
      echo "BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY; SELECT pg_export_snapshot();" >&"${KEEP[1]}"
      read -r snapshot <&"${KEEP[0]}"
      pg_dump --format=custom --no-owner --no-privileges --snapshot="$snapshot" >/tmp/dump
      echo "$CONTENTS; SELECT '"'end'"';" >&"${KEEP[1]}"
      while read -r line <&"${KEEP[0]}" && [[ "$line" != end ]]; do echo "$line"; done >/tmp/contents
      tar -C /tmp -cf - dump contents
    ' | $seal >"$made.part" || { rm -f "$made.part"; echo "No backup was made." >&2; exit 1; }
  mv "$made.part" "$made"
  echo "Wrote $made ($(du -h "$made" | cut -f1 | tr -d ' '))"
}

unpack() { # copy, folder
  if [[ "$1" == *.enc ]]; then unlock <"$1" | tar -xf - -C "$2"; else tar -xf "$1" -C "$2"; fi ||
    { echo "$1 could not be opened: another password, or a damaged file." >&2; exit 1; }
}

practise() {
  local file="${1:?name the backup to practise with}" name="thinktrace-restore-$$" work
  work="$(mktemp -d)"
  # The values are wanted now, not when it ends.
  # shellcheck disable=SC2064
  trap "docker rm -f '$name' >/dev/null 2>&1 || true; rm -rf '$work'" EXIT
  unpack "$file" "$work"
  if [[ ! -s "$work/contents" ]]; then
    echo "This copy was made before 29 December 2026, by a version that did not note what is in it. That version can practise with it." >&2
    exit 1
  fi
  docker run -d --name "$name" -e POSTGRES_PASSWORD=practice -e PGTZ=UTC --network none \
    --tmpfs /var/lib/postgresql "$IMAGE" >/dev/null
  for _ in $(seq 60); do
    docker exec "$name" pg_isready -q -h 127.0.0.1 -U postgres && break
    sleep 1
  done
  local started=$SECONDS
  docker exec "$name" createdb -U postgres restored
  docker exec -i "$name" pg_restore -U postgres -d restored --no-owner --exit-on-error <"$work/dump"
  docker exec "$name" psql -U postgres -d restored -XqAt -v ON_ERROR_STOP=1 -c "$CONTENTS" >"$work/restored"
  if ! diff "$work/contents" "$work/restored" >"$work/different"; then
    echo "The restored database is not the same as the one that was backed up. Different:" >&2
    awk '/^[<>]/ {print $2}' "$work/different" | sort -u >&2
    exit 1
  fi
  echo "Restored in $((SECONDS - started)) s: $(($(wc -l <"$work/contents") - 1)) tables with the same rows and the same contents," \
    "$(grep '^revision ' "$work/contents")."
}

tidy() { # Only files that this program named, and never the newest.
  local old
  while IFS= read -r old; do
    [[ "$old" == "$made" ]] || { rm -- "$old"; echo "Deleted $old"; }
  done < <(find "$FOLDER" -maxdepth 1 -type f \( -name '20??????T??????Z.dump' -o -name '20??????T??????Z.dump.enc' \) \
    -mtime "+$((${BACKUP_DAYS:-30} - 1))")
}

made=""
case "${1:-}" in
  make) make_backup ;;
  practise) practise "${2:-}" ;;
  daily)
    make_backup
    (practise "$made")
    tidy
    [[ -z "${BACKUP_PING_URL:-}" ]] || curl -fsS -m 10 --retry 3 -o /dev/null "$BACKUP_PING_URL"
    ;;
  open)
    mkdir -p "${3:?name the folder to unpack into}"
    unpack "${2:?name the copy}" "$3"
    echo "$3/dump is ready for pg_restore."
    ;;
  *) sed -n '2,20p' "${BASH_SOURCE[0]}" >&2; exit 2 ;;
esac
