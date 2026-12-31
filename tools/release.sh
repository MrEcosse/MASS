#!/bin/bash
# Makes a release of MASS from dev: main only ever holds released code (what new installs and `git pull` get).
#   tools/release.sh 1.0.0
# On dev, with everything committed, and "## Unreleased (on dev)" in CHANGELOG.md saying what changed, this:
#   names that section "## 1.0.0 (today's date)" and sets core/version.js (and checks them: tools/check_version.py),
#   checks MASS starts, commits on dev, merges dev into main, tags v1.0.0, creates the GitHub release with the
#   section as its notes, and brings dev level with main again. Displays with "Check for updates" on see it within a day.
# Needs git and the GitHub CLI (gh), signed in, and the right to push to main (the ruleset's bypass list).
set -e
V="$1"; cd "$(dirname "$0")/.."
[[ "$V" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "Usage: tools/release.sh 1.2.3" >&2; exit 1; }
[ "$(git rev-parse --abbrev-ref HEAD)" = dev ] || { echo "Release from dev (git switch dev && git pull)." >&2; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "Commit or put away your changes first." >&2; exit 1; }
git pull -q --ff-only
git fetch -q --tags origin
git rev-parse -q --verify "refs/tags/v$V" >/dev/null && { echo "v$V is already tagged." >&2; exit 1; }
if ! grep -q "^## $V\b" CHANGELOG.md; then
  grep -qE '^## (Next \(not released yet\)|Unreleased \(on dev\))$' CHANGELOG.md || { echo "CHANGELOG.md has no '## Unreleased (on dev)' (or '## $V') section: write what changed first." >&2; exit 1; }
  sed -i.bak -E "s/^## (Next \(not released yet\)|Unreleased \(on dev\))\$/## $V ($(date '+%-d %b %Y'))/" CHANGELOG.md && rm -f CHANGELOG.md.bak
fi
NOTES="$(awk -v v="$V" '$0 ~ "^## "v"( |$)" {on=1; next} on && /^## / {exit} on {print}' CHANGELOG.md | sed -e '/./,$!d')"
[ -n "$NOTES" ] || { git checkout -q CHANGELOG.md; echo "The '## $V' section in CHANGELOG.md is empty." >&2; exit 1; }
sed -i.bak -E "s/(export const VERSION = ')[^']*'/\1$V'/" core/version.js && rm -f core/version.js.bak
python3 tools/check_version.py "v$V" || { git checkout -q CHANGELOG.md core/version.js; exit 1; }
python3 serve.py --selftest >/dev/null || { git checkout -q CHANGELOG.md core/version.js; echo "MASS doesn't start: no release." >&2; exit 1; }
git diff --quiet || git commit -qam "MASS $V"
git push -q origin dev
git switch -q main && git pull -q --ff-only
git merge -q --no-ff dev -m "MASS $V"
git tag -a "v$V" -m "MASS $V"
git push -q origin main "v$V"
printf '%s\n' "$NOTES" | gh release create "v$V" --title "MASS $V" --notes-file - --latest
git switch -q dev && git merge -q --ff-only main && git push -q origin dev
echo "Released MASS $V. (Back on dev; main is MASS $V.)"
