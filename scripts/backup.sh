#!/usr/bin/env bash
# Back up the website's database, and practise restoring it. docs/DEPLOYMENT.md says when.
#
#   DATABASE_URL=... bash scripts/backup.sh make              writes .local/backups/<time>.dump
#   bash scripts/backup.sh practise .local/backups/<...>.dump
#
# `practise` restores into a new, empty database that is deleted afterwards. It never touches a
# real one. The programs run in a container of the same Postgres version as the site uses.
#
# A backup holds learners' e-mail addresses and answers: keep it somewhere private, and delete it
# when the time in the privacy notice is over.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMAGE=postgres:18.7-alpine
FOLDER="$ROOT/.local/backups"
umask 077

# Every table with its number of rows, and the revision: what a good restore has to match.
COUNTS="SELECT format('%s %s', t.name, (xpath('/row/n/text()', query_to_xml(
  format('SELECT count(*) AS n FROM %I', t.name), false, true, '')))[1]::text)
  FROM (SELECT tablename AS name FROM pg_tables WHERE schemaname = 'public') t
  UNION ALL SELECT 'revision ' || version_num FROM alembic_version ORDER BY 1"

make_backup() {
  : "${DATABASE_URL:?set DATABASE_URL to the database to back up}"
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
  local file
  file="$FOLDER/$(date -u +%Y%m%dT%H%M%SZ).dump"
  # One snapshot for the counts and the copy, so learners who are busy cannot make them differ.
  docker run --rm -i --add-host host.docker.internal:host-gateway \
    -e PGHOST -e PGPORT -e PGUSER -e PGPASSWORD -e PGDATABASE -e PGSSLMODE -e COUNTS="$COUNTS" \
    --entrypoint bash "$IMAGE" -euo pipefail -c '
      coproc KEEP { psql -XqAt -v ON_ERROR_STOP=1; }
      echo "BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY; SELECT pg_export_snapshot();" >&"${KEEP[1]}"
      read -r snapshot <&"${KEEP[0]}"
      pg_dump --format=custom --no-owner --no-privileges --snapshot="$snapshot" >/tmp/dump
      echo "$COUNTS; SELECT '"'end'"';" >&"${KEEP[1]}"
      while read -r line <&"${KEEP[0]}" && [[ "$line" != end ]]; do echo "$line"; done >/tmp/counts
      tar -C /tmp -cf - dump counts
    ' >"$file.part" || { rm -f "$file.part"; echo "No backup was made." >&2; exit 1; }
  mv "$file.part" "$file"
  echo "Wrote $file ($(du -h "$file" | cut -f1 | tr -d ' '))"
}

practise() {
  local file="${1:?name the backup to practise with}" name="thinktrace-restore-$$" work
  work="$(mktemp -d)"
  # shellcheck disable=SC2064  (the values are wanted now)
  trap "docker rm -f '$name' >/dev/null 2>&1 || true; rm -rf '$work'" EXIT
  tar -xf "$file" -C "$work"
  docker run -d --name "$name" -e POSTGRES_PASSWORD=practice --network none \
    --tmpfs /var/lib/postgresql "$IMAGE" >/dev/null
  for _ in $(seq 60); do
    docker exec "$name" pg_isready -q -h 127.0.0.1 -U postgres && break
    sleep 1
  done
  local started=$SECONDS
  docker exec "$name" createdb -U postgres restored
  docker exec -i "$name" pg_restore -U postgres -d restored --no-owner --exit-on-error <"$work/dump"
  docker exec "$name" psql -U postgres -d restored -XqAt -v ON_ERROR_STOP=1 -c "$COUNTS" >"$work/restored"
  if ! diff "$work/counts" "$work/restored"; then
    echo "The restored database is not the same as the one that was backed up." >&2
    exit 1
  fi
  echo "Restored in $((SECONDS - started)) s: $(($(wc -l <"$work/counts") - 1)) tables, the same number of rows in each," \
    "$(grep '^revision ' "$work/counts")."
}

case "${1:-}" in
  make) make_backup ;;
  practise) practise "${2:-}" ;;
  *) sed -n '2,12p' "${BASH_SOURCE[0]}" >&2; exit 2 ;;
esac
