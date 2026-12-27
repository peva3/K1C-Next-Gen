#!/bin/bash
# Publish site/ to GitHub Pages of peva3/K1C-Next-Gen, branch gh-pages
# (one commit, replacing what was there). The main branch is not touched.
#
#   tools/publish-site.sh            show what would be published
#   tools/publish-site.sh --push     publish it
#
# Pages serves the branch at https://peva3.github.io/K1C-Next-Gen/.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
REPO="${REPO:-peva3/K1C-Next-Gen}"
SRC="$HERE/site"
[ -f "$SRC/index.html" ] || { echo "STOP: $SRC/index.html missing" >&2; exit 1; }

TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
cp -R "$SRC/." "$TMP/"
touch "$TMP/.nojekyll"   # serve the files as they are
cd "$TMP"
git init -q -b gh-pages
git config user.name "K1C-NG"
git config user.email "peva3@users.noreply.github.com"
git add -A
git commit -q -m "Website from K1C-NG $(git -C "$HERE" rev-parse --short HEAD)"
git ls-files
if [ "${1:-}" = --push ]; then
    git push -q --force "https://github.com/$REPO.git" gh-pages
    echo "== pushed to $REPO gh-pages"
else
    echo "== nothing pushed; run with --push"
fi
