"""Checks that MASS's version number is set where a release needs it. Run by GitHub on every change to main, on pull
requests and on each release (.github/workflows/version-check.yml), and by hand any time:
  python3 tools/check_version.py           core/version.js matches the newest version in CHANGELOG.md
  python3 tools/check_version.py v0.5.5    ...and is the version this release tag says
Exits non-zero, saying what to change, if not."""
import pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
m = re.search(r"VERSION = '([^']*)'", (ROOT / 'core' / 'version.js').read_text())
version = m.group(1) if m else None
changes = re.findall(r'^## (\d+\.\d+\.\d+)\b', (ROOT / 'CHANGELOG.md').read_text(), re.M)
problems = []
if not version or not re.fullmatch(r'\d+\.\d+\.\d+', version):
    problems.append(f"core/version.js should say VERSION = 'X.Y.Z' (it says {version!r})")
elif changes and changes[0] != version:
    problems.append(f"CHANGELOG.md's newest version is {changes[0]}, but core/version.js says {version}: "
                    f"change core/version.js to VERSION = '{changes[0]}'")
if len(sys.argv) > 1:
    tag = sys.argv[1]
    if not re.fullmatch(r'v\d+\.\d+\.\d+', tag):
        problems.append(f'the release tag should look like v1.2.3 (it is {tag!r})')
    elif tag[1:] != version:
        problems.append(f"the release is {tag} but core/version.js says {version}: change core/version.js to "
                        f"VERSION = '{tag[1:]}', then make the release again with a new version number")
    if tag[1:] not in changes:
        problems.append(f'CHANGELOG.md has no "## {tag[1:]} (date)" section for this release')
for p in problems: print('PROBLEM:', p)
if not problems: print(f'MASS {version}: the version number is set' + (f' for {sys.argv[1]}' if len(sys.argv) > 1 else ''))
sys.exit(1 if problems else 0)
