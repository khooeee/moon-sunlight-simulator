#!/bin/bash
# Put the built map page online at https://khooeee.github.io/moon-sunlight-simulator/
# GitHub Pages serves the gh-pages branch. Each run replaces it with a single commit, so old 11 MB pages don't pile up.
set -euo pipefail
cd "$(dirname "$0")"
page=build/moon-sunlight-simulator.html
[ -s "$page" ] || { echo "Build the page first: uv run python -m moonlight.page" >&2; exit 1; }
tree=$(printf '100644 blob %s\t%s\n' "$(git hash-object -w "$page")" index.html "$(git hash-object -w /dev/null)" .nojekyll | git mktree)
git push --force origin "$(git commit-tree "$tree" -m "Publish the map page"):refs/heads/gh-pages"
