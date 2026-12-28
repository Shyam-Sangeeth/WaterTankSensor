#!/bin/sh
# Rebuilds the gh-pages branch from web/ and pushes it. Run build-page.py and commit first.
# GitHub Pages serves that branch at https://shyam-sangeeth.github.io/WaterTankSensor/
set -e
cd "$(dirname "$0")"
site=$(mktemp -d)
git worktree add -q --orphan -B gh-pages "$site/w" 2>/dev/null || git worktree add -q -B gh-pages "$site/w" gh-pages
cd "$site/w"
git rm -q -r --ignore-unmatch . >/dev/null 2>&1 || true
cp -r "$OLDPWD/web/." .
touch .nojekyll
git add -A
git commit -q -m "Build guide from $(git -C "$OLDPWD" rev-parse --short HEAD)" || echo "nothing changed"
git push -q -f origin gh-pages
cd "$OLDPWD"
git worktree remove --force "$site/w"
rm -rf "$site"
