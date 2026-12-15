#!/usr/bin/env bash
#
# package.sh — produce an S3-ready artifact in dist/.
#
# Deliberately does NOT talk to AWS. It builds, refuses to hand you a broken
# site, and reports what the upload would consist of. The actual sync lives in
# upload-site.sh, which is git-ignored because it carries the bucket name and
# distribution id.
#
#   ./package.sh              sync languages, build strictly, summarise
#   ./package.sh --no-sync    skip the language fetch (offline / no repo changes)
set -euo pipefail
cd "$(dirname "$0")"

PY=".venv/bin/python"
[ -x "$PY" ] || PY="python3"

if [ "${1:-}" != "--no-sync" ]; then
  ./sync-languages.sh
  echo
fi

# --strict makes a broken reference fail the build rather than ship a 404.
"$PY" build.py --strict

echo
echo "── artifact ────────────────────────────────────────────────"
echo "  path:   $(pwd)/dist"
echo "  pages:  $(find dist -name 'index.html' | wc -l | tr -d ' ')"
echo "  files:  $(find dist -type f | wc -l | tr -d ' ')"
echo "  size:   $(du -sh dist | cut -f1)"
echo
echo "Largest items:"
du -sh dist/* 2>/dev/null | sort -rh | head -8 | sed 's/^/  /'
echo
echo "dist/ is ready to sync. Note for whoever wires up hosting:"
echo "  * URLs are directory-style (/intro/), so the origin must serve"
echo "    index.html for a request ending in '/'."
echo "  * search-index.json is regenerated every build; do not cache it hard."
