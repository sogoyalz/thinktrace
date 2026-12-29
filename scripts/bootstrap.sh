#!/usr/bin/env bash
# Make a new copy of the repository ready to run: check the tools, install the packages, start the
# database, load the content. Safe to run again at any time: it never deletes data or a settings file.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
# shellcheck source=scripts/local.sh
source scripts/local.sh

echo "Checking the tools..."
missing=()
have node || missing+=("Node.js 24 or newer: https://nodejs.org")
have pnpm || missing+=("pnpm: https://pnpm.io/installation")
have uv || missing+=("uv, which also brings Python 3.12: https://docs.astral.sh/uv/getting-started/installation/")
if ((${#missing[@]})); then
  echo "These are needed first:" >&2
  printf '  - %s\n' "${missing[@]}" >&2
  exit 1
fi
major="$(node -p 'process.versions.node.split(".")[0]')"
((major >= 24)) || fail "Node.js 24 or newer is needed; this is $(node --version)."
own_database || need_docker
have ffmpeg || echo "Note: without ffmpeg, spoken answers cannot be prepared for playing. Everything else works."

echo "Installing the website's packages..."
pnpm install --frozen-lockfile
echo "Installing the packages of the API and of the content tools..."
# --inexact keeps the optional speech package, if somebody installed it.
(cd apps/api && uv sync --quiet --inexact)
uv sync --quiet --inexact

start_database
load_database

echo
echo "Ready. Start the website with: pnpm dev"
