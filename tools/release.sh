#!/bin/bash
# Makes a release of MASS: the version in core/version.js, a commit and a tag, and a GitHub release whose notes are the
# version's section of CHANGELOG.md. Displays with "Check for updates" on then see it within a day.
#   tools/release.sh 1.0.0
# Before: write the version's section in CHANGELOG.md ("## 1.0.0 (date)"), on main, with everything else committed.
# Needs git and the GitHub CLI (gh), signed in.
set -e
V="$1"; cd "$(dirname "$0")/.."
[[ "$V" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "Usage: tools/release.sh 1.2.3" >&2; exit 1; }
[ "$(git rev-parse --abbrev-ref HEAD)" = main ] || { echo "Release from main (git checkout main && git pull)." >&2; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "Commit or put away your changes first." >&2; exit 1; }
git pull --ff-only
git rev-parse -q --verify "refs/tags/v$V" >/dev/null && { echo "v$V is already tagged." >&2; exit 1; }
NOTES="$(awk -v v="$V" '$0 ~ "^## "v"( |$)" {on=1; next} on && /^## / {exit} on {print}' CHANGELOG.md | sed -e '/./,$!d')"
[ -n "$NOTES" ] || { echo "CHANGELOG.md has no section '## $V': write what changed first." >&2; exit 1; }
sed -i.bak -E "s/(export const VERSION = ')[^']*'/\1$V'/" core/version.js && rm -f core/version.js.bak
grep -q "VERSION = '$V'" core/version.js || { echo "Could not set the version in core/version.js." >&2; exit 1; }
python3 serve.py --selftest >/dev/null || { git checkout core/version.js; echo "MASS doesn't start: no release." >&2; exit 1; }
git diff --quiet core/version.js || git commit -qam "MASS $V"
git tag -a "v$V" -m "MASS $V"
git push -q origin main "v$V"
printf '%s\n' "$NOTES" | gh release create "v$V" --title "MASS $V" --notes-file -
echo "Released MASS $V."
