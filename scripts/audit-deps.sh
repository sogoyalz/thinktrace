#!/usr/bin/env bash
# Look up every installed package, Python and JavaScript, in the public lists of known security
# problems. Fails when there is one that has not been looked at. Reviewed exceptions, each with
# its reason, are in pnpm-workspace.yaml and docs/SECURITY.md.
# Package names and versions are sent to osv.dev and the npm registry; nothing else is.
set -uo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1
unset VIRTUAL_ENV
failed=0

echo "Audio and content tools"
uv audit --frozen --preview-features audit || failed=1
echo "API"
(cd apps/api && uv audit --frozen --preview-features audit) || failed=1
echo "Website"
pnpm audit || failed=1

exit "$failed"
