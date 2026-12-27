#!/usr/bin/env bash
# Build the website for staging or production. The addresses are fixed into the files, so each
# environment needs its own build:
#
#   VITE_API_BASE_URL=https://api.example.com \
#   VITE_MEDIA_ORIGINS=https://the-address-of-the-bucket \
#   bash scripts/build-site.sh [folder]        (default: apps/web/dist)
#
# Also set VITE_HIDE_FROM_SEARCH=true for staging. Nothing is uploaded.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${1:-$ROOT/apps/web/dist}"
[[ "$OUT" == /* ]] || OUT="$PWD/$OUT"

# `pnpm build` allows a local API. A site that visitors open must not have one.
for name in VITE_API_BASE_URL VITE_MEDIA_ORIGINS; do
  # The website and the API at one address (infra/hosting).
  [[ "$name=${!name:-}" != VITE_API_BASE_URL=same-origin ]] || continue
  if [[ "${!name:-}" != https://* ]]; then
    echo "$name must be set to an address that starts with https://" >&2
    exit 1
  fi
done

cd "$ROOT/apps/web"
pnpm exec tsc -b
pnpm exec vite build --outDir "$OUT" --emptyOutDir

if grep -rqE '127\.0\.0\.1:8765' "$OUT/assets"; then
  echo "The site still points at a local API." >&2
  exit 1
fi
echo "Built in $OUT"
