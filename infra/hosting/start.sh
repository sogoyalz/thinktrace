#!/usr/bin/env bash
# Start the API, then the website in front of it. If either ends, so does the container, and the
# host starts it again.
set -euo pipefail

# The host says which address it gave the site.
export WEB_ORIGIN="${WEB_ORIGIN:-${RENDER_EXTERNAL_URL:-}}"
export ALLOWED_HOSTS="${ALLOWED_HOSTS:-${WEB_ORIGIN#https://}}"
export SOURCE_COMMIT="${SOURCE_COMMIT:-${RENDER_GIT_COMMIT:-}}"
# One process, whatever the host suggests: there is no memory for more.
export API_HOST=127.0.0.1 API_PORT=8080 WEB_CONCURRENCY=1

# The one other address that pages may play sound from: the start of the bucket's links.
[[ "${S3_ENDPOINT:-}" =~ ^https://[A-Za-z0-9.-]+(:[0-9]+)?$ ]] || {
  echo "S3_ENDPOINT must look like https://name.example, with nothing after the name" >&2
  exit 1
}
sed "s#https://bucket\.invalid#$S3_ENDPOINT#g" /serve/headers.caddy >/tmp/headers.caddy

thinktrace-api serve --prepare &
api=$!
trap 'kill -TERM "$api" ${web:+"$web"} 2>/dev/null || true' TERM INT
# Until the site answers, the host shows visitors its own waiting page. So the website waits for
# the API, or people would see a page that cannot load anything.
until (exec 3<>/dev/tcp/127.0.0.1/8080) 2>/dev/null; do
  kill -0 "$api" 2>/dev/null || { wait "$api"; exit 1; }
  sleep 0.2
done
caddy run --config /serve/Caddyfile --adapter caddyfile &
web=$!

result=0
wait -n "$api" "$web" || result=$?
kill -TERM "$api" "$web" 2>/dev/null || true
wait "$api" "$web" 2>/dev/null || true
exit "$result"
