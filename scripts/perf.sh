#!/usr/bin/env bash
# Speed limits (docs/WEBSITE_BUILD_PLAN.md, section 9). Fails when one is broken.
#   bash scripts/perf.sh          both of these, one after the other
#   bash scripts/perf.sh pages    the built site in Chrome, as on a mid-range phone (Lighthouse)
#   bash scripts/perf.sh api      the API's read routes with 20 learners at once (Locust)
# It starts its own API and database, as the browser tests do, so do not run both at once.
# Nothing is sent anywhere: the reports stay in .local/perf.
set -euo pipefail

WHAT="${1:-all}"
case "$WHAT" in all | pages | api) ;; *)
  echo "Use: bash scripts/perf.sh [pages|api]" >&2
  exit 2
  ;;
esac

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
unset VIRTUAL_ENV
OUT="$ROOT/.local/perf"
API="http://127.0.0.1:8766"
SITE="http://127.0.0.1:5174"
mkdir -p "$OUT"

started=()
stop() {
  for pid in ${started[@]+"${started[@]}"}; do
    pkill -TERM -P "$pid" 2>/dev/null || true
    kill "$pid" 2>/dev/null || true
  done
}
trap stop EXIT

wait_for() { # address, log file, process
  for _ in $(seq 1 240); do
    curl -fsS -o /dev/null "$1" 2>/dev/null && return
    kill -0 "$3" 2>/dev/null || break
    sleep 0.5
  done
  echo "$1 did not start. Its output:" >&2
  tail -20 "$2" >&2
  exit 1
}

for address in "$API/health" "$SITE"; do
  if curl -sS -o /dev/null "$address" 2>/dev/null; then
    echo "Something already answers at $address. Stop it first." >&2
    exit 1
  fi
done

bash scripts/e2e-api.sh >"$OUT/api.log" 2>&1 &
started+=($!)
wait_for "$API/health" "$OUT/api.log" "$!"

failed=0
if [ "$WHAT" != api ]; then
  export VITE_API_BASE_URL="$API"
  # A folder of its own, so that this never replaces a build made for something else.
  (cd apps/web && pnpm exec vite build --outDir "$OUT/site" --emptyOutDir) >"$OUT/build.log" 2>&1 ||
    { tail -20 "$OUT/build.log" >&2; exit 1; }
  (cd apps/web && exec node node_modules/vite/bin/vite.js preview --port 5174 --outDir "$OUT/site") \
    >"$OUT/site.log" 2>&1 &
  started+=($!)
  wait_for "$SITE" "$OUT/site.log" "$!"
  # Lighthouse slows the processor down to act like a mid-range phone: 4 times by default. On
  # GitHub it is 2 times: computers there are shared, some are much slower than others, and the
  # same page can take three times as long from one run to the next. The limits are the same.
  slowdown=4
  if [ -n "${CI:-}" ]; then slowdown=2; fi
  (cd apps/web && pnpm exec lhci collect --settings.throttling.cpuSlowdownMultiplier="$slowdown" &&
    pnpm exec lhci assert) || failed=1
  (cd apps/web && pnpm exec lhci upload --target=filesystem --outputDir="$OUT/pages") || true
  python3 - "$OUT/pages" <<'PY' || true
import json
import pathlib
import sys

folder = pathlib.Path(sys.argv[1])
for run in json.loads((folder / "manifest.json").read_text()):
    report = json.loads((folder / pathlib.Path(run["jsonPath"]).name).read_text())
    blocked = report["audits"]["total-blocking-time"]["numericValue"]
    print(
        f"{run['url']}: blocked {blocked:.0f} ms, computer speed {report['environment']['benchmarkIndex']:.0f},"
        f" slowed {report['configSettings']['throttling']['cpuSlowdownMultiplier']} times"
    )
PY
fi
if [ "$WHAT" != api ]; then
  # Lighthouse estimates; this waits for a truly slow connection, and signs in.
  (cd apps/web && SITE="$SITE" API_URL="$API" node scripts/paint.ts | tee "$OUT/paint.log"
    exit "${PIPESTATUS[0]}") || failed=1
fi
if [ "$WHAT" != pages ]; then
  (cd apps/api && uv run --quiet --group load locust -f load/reads.py --headless --only-summary \
    --host "$API" --users 20 --spawn-rate 10 --run-time 90s --stop-timeout 5 --csv "$OUT/reads") || failed=1
fi
exit "$failed"
