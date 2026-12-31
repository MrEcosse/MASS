"""Tests tools/release.sh with real git (a bare repo as GitHub) and a stand-in for gh. Run: python3 tests/test_release.py"""
import os, pathlib, shutil, stat, subprocess, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parent.parent
t = pathlib.Path(tempfile.mkdtemp()); origin, work, bin_ = t / 'origin.git', t / 'work', t / 'bin'
ok = True
def check(label, cond, extra=''):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + label, '' if cond else extra)
def sh(*a, cwd=None, env=None, check_=True):
    r = subprocess.run(a, cwd=cwd, env=env, capture_output=True, text=True)
    if check_ and r.returncode: raise SystemExit(f'{a}: {r.stdout}{r.stderr}')
    return r
bin_.mkdir()
(bin_ / 'gh').write_text(f'#!/bin/bash\necho "gh $*" >> {t}/gh.log; cat > {t}/notes.txt\n'); (bin_ / 'gh').chmod(0o755)
env = dict(os.environ, PATH=f'{bin_}:{os.environ["PATH"]}', GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@t')

# a copy of MASS as it is now, released as 0.5.5 on main, with dev a change ahead
ign = shutil.ignore_patterns('.git', 'settings.json', '*.pyc', '__pycache__', 'node_modules', 'docs')
shutil.copytree(ROOT, work, ignore=ign)
g = lambda *a, **k: sh('git', *a, cwd=work, env=env, **k)
g('init', '-q', '-b', 'main'); g('add', '-A'); g('commit', '-qm', 'MASS'); sh('git', 'init', '-q', '--bare', str(origin))
g('remote', 'add', 'origin', str(origin)); g('push', '-q', '-u', 'origin', 'main'); g('switch', '-q', '-c', 'dev')
ch = work / 'CHANGELOG.md'; text = ch.read_text()
if '## Next (not released yet)\n\n' in text:   # (dev usually has one already: the line goes at its top)
    ch.write_text(text.replace('## Next (not released yet)\n\n', '## Next (not released yet)\n\n- Something new.\n', 1))
else:
    first = text.index('\n## ')
    ch.write_text(text[:first] + '\n## Next (not released yet)\n\n- Something new.\n' + text[first:])
g('commit', '-qam', 'something new'); g('push', '-q', '-u', 'origin', 'dev')
ver = lambda ref: sh('git', 'show', f'{ref}:core/version.js', cwd=work).stdout

r = sh('bash', 'tools/release.sh', '0.5.6', cwd=work, env=env, check_=False)
check('release.sh 0.5.6 from dev: it works', r.returncode == 0, r.stdout + r.stderr)
check('  the Next section named 0.5.6 with the date, and the version set', "'0.5.6'" in ver('origin/main') and '## 0.5.6 (' in sh('git', 'show', 'origin/main:CHANGELOG.md', cwd=work).stdout)
check('  main has it, tagged v0.5.6', "'0.5.6'" in ver('v0.5.6') and sh('git', 'rev-parse', 'origin/main^{commit}', cwd=work).stdout == sh('git', 'rev-parse', 'v0.5.6^{commit}', cwd=work).stdout)
check('  the GitHub release, with the section as its notes', 'gh release create v0.5.6 --title MASS 0.5.6' in (t / 'gh.log').read_text() and (t / 'notes.txt').read_text().strip().startswith('- Something new.') and '## ' not in (t / 'notes.txt').read_text(), (t / 'gh.log').read_text())
check('  dev level with main again, and back on dev', sh('git', 'rev-parse', 'origin/dev', cwd=work).stdout == sh('git', 'rev-parse', 'origin/main', cwd=work).stdout
      and g('rev-parse', '--abbrev-ref', 'HEAD').stdout.strip() == 'dev')

r = sh('bash', 'tools/release.sh', '0.5.7', cwd=work, env=env, check_=False)
check('nothing new written: refused, nothing changed', r.returncode and 'Unreleased (on dev)' in r.stderr and not g('tag', '-l', 'v0.5.7').stdout.strip(), r.stderr)
g('switch', '-q', 'main')
r = sh('bash', 'tools/release.sh', '0.5.7', cwd=work, env=env, check_=False)
check('from main: refused (releases come from dev)', r.returncode and 'from dev' in r.stderr, r.stderr)

print('ALL OK' if ok else 'SOME FAILED'); sys.exit(0 if ok else 1)
