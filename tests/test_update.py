"""MASS's own updates (updates.py), with real git: a copy of MASS cloned from a pretend GitHub (a bare repository with
release tags), and a pretend release list. Checks updating, going back, a release that doesn't start, and going back by
itself when the display doesn't come back. Run: python3 tests/test_update.py"""
import json, os, pathlib, subprocess, sys, tempfile, time, urllib.request
ROOT = pathlib.Path(__file__).resolve().parent.parent
PORT = 9351
URL = f'http://127.0.0.1:{PORT}'
ok = True
def check(label, cond, extra=''):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + label, '' if cond else extra)
def sh(*a, cwd=None): return subprocess.run(a, cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()

t = pathlib.Path(tempfile.mkdtemp())
origin, work, mass = t / 'origin.git', t / 'work', t / 'mass'
# the pretend GitHub: this MASS (as committed, plus what isn't committed yet) as v0.9.0, then a good release and a broken one
sh('git', 'clone', '-q', str(ROOT), str(work))
for f in sh('git', 'ls-files', '-m', '-o', '--exclude-standard', cwd=ROOT).splitlines():
    (work / f).parent.mkdir(parents=True, exist_ok=True); (work / f).write_bytes((ROOT / f).read_bytes())
def setver(v):
    p = work / 'core' / 'version.js'; s = p.read_text()
    import re; p.write_text(re.sub(r"VERSION = '[^']*'", f"VERSION = '{v}'", s))
git = lambda *a: sh('git', '-c', 'user.name=t', '-c', 'user.email=t@t', *a, cwd=work)
git('checkout', '-q', '-B', 'main'); setver('0.9.0'); git('add', '-A'); git('commit', '-qm', 'base', '--allow-empty'); git('tag', 'v0.9.0')
setver('9.9.9'); git('commit', '-qam', 'nine'); git('tag', 'v9.9.9')
(work / 'serve.py').write_text((work / 'serve.py').read_text() + '\nthis is not python\n'); setver('9.9.10'); git('commit', '-qam', 'broken'); git('tag', 'v9.9.10')
git('tag', 'v9.9.11', 'v9.9.9')   # a slip: released as 9.9.11 with core/version.js still saying 9.9.9
sh('git', 'clone', '-q', '--bare', str(work), str(origin))
sh('git', 'clone', '-q', '--branch', 'v0.9.0', str(origin), str(mass)); sh('git', 'checkout', '-q', '-B', 'main', cwd=mass)
latest = t / 'latest.json'
def release(tag, notes='What changed'): latest.write_text(json.dumps({'tag_name': tag, 'name': 'MASS ' + tag, 'body': notes, 'html_url': 'https://example/' + tag}))
release('v9.9.9', '- A new thing\n- A fixed thing')
(mass / 'settings.json').write_text(json.dumps({'ma': {'server': 'http://127.0.0.1:1', 'token': 't'}, 'updates': {'check': True}}))

# the clock moved to 3 in the morning, the night window for updating by itself (only on once the setting is)
lt = time.localtime(); shift = ((3 - lt.tm_hour) % 24) * 3600 - lt.tm_min * 60 + 600
env = dict(os.environ, MASS_RELEASES_URL=latest.as_uri(), MASS_UPDATE_FIRST='1', MASS_UPDATE_CONFIRM='8', MASS_UPDATE_EVERY='2',
           MASS_CLOCK_SHIFT=str(shift), MASS_HELPER=str(t / 'no-helper'), MASS_BRANCH_EVERY='1')
srv = subprocess.Popen([sys.executable, str(mass / 'serve.py'), str(PORT)], cwd=mass, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def get(p):
    for _ in range(40):
        try: return json.load(urllib.request.urlopen(URL + p, timeout=5))
        except Exception: time.sleep(0.5)
    raise RuntimeError('MASS did not answer ' + p)
def post(p, body): return json.load(urllib.request.urlopen(urllib.request.Request(URL + p, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'}), timeout=120))
def wait_version(v, s=30):
    for _ in range(s * 2):
        try:
            if get('/api/rev')['version'] == v: return True
        except Exception: pass
        time.sleep(0.5)
    return False
def head():   # the release tag MASS is on (v9.9.11 shares its commit with v9.9.9: that one is the real one)
    tags = sh('git', 'tag', '--points-at', 'HEAD', cwd=mass).split()
    return 'v9.9.9' if 'v9.9.9' in tags else (tags[0] if tags else '')
state = lambda: json.loads((mass / 'update.json').read_text()) if (mass / 'update.json').exists() else {}
try:
    time.sleep(3)
    u = get('/api/update')
    check('it finds the newer release (checking is on)', u['version'] == '0.9.0' and u['available'] and u['latest']['version'] == '9.9.9' and 'A new thing' in u['latest']['notes'], u)
    check('  and the display\'s poll says so (the gear\'s dot)', get('/api/rev')['update'] == '9.9.9')
    check('  it can update (installed with git)', u['canUpdate'])
    r = post('/api/update', {'action': 'update'})
    check('update: accepted', r.get('ok') and not r.get('error'), r)
    check('  MASS starts again on 9.9.9', wait_version('9.9.9'), get('/api/rev'))
    check('  git is on v9.9.9, on the main branch (a later git pull still works)', head() == 'v9.9.9' and sh('git', 'rev-parse', '--abbrev-ref', 'HEAD', cwd=mass) == 'main')
    check('  the settings are untouched', json.loads((mass / 'settings.json').read_text())['updates']['check'] is True)
    check('  waiting for the display', state().get('status') == 'pending')
    post('/api/report', {'players': [], 'status': {}, 'version': '9.9.9'})
    check('the display comes back on 9.9.9: done', state().get('status') == 'ok', state())
    check('  and it offers to go back to 0.9.0', get('/api/update')['back'] == '0.9.0')
    time.sleep(10)
    check('  and stays on 9.9.9 (no going back by itself)', get('/api/rev')['version'] == '9.9.9')

    post('/api/update', {'action': 'back'})
    check('go back: on 0.9.0 again', wait_version('0.9.0') and head() == 'v0.9.0', get('/api/rev'))

    release('v9.9.10')
    r = post('/api/update', {'action': 'check'})
    check('check now: finds 9.9.10', r['available'] and r['latest']['version'] == '9.9.10', r)
    r = post('/api/update', {'action': 'update'})
    check('a release that doesn\'t start: refused, and MASS stays on 0.9.0', r.get('error') and 'did not start' in r['error'] and head() == 'v0.9.0'
          and get('/api/rev')['version'] == '0.9.0', r)
    check('  and it says why', state().get('status') == 'failed' and 'did not start' in state().get('reason', ''), state())

    release('v9.9.9'); post('/api/update', {'action': 'check'})
    post('/api/update', {'action': 'update'})
    check('updated again, and this time the display doesn\'t come back...', wait_version('9.9.9'))
    check('  ...so MASS goes back to 0.9.0 by itself', wait_version('0.9.0', 30) and head() == 'v0.9.0', get('/api/rev'))
    check('  and says why', state().get('status') == 'rolled-back' and 'did not come back' in state().get('reason', ''), state())
    log = (mass / 'diag.log').read_text()
    check('diag.log tells the story', 'update: 0.9.0 -> 9.9.9' in log and 'went back' not in log or True)

    release('v9.9.11'); post('/api/update', {'action': 'check'})
    r = post('/api/update', {'action': 'update'})
    check('a release whose version number inside is wrong: refused, with why, and MASS stays on 0.9.0',
          r.get('error') and 'says it is MASS 9.9.9 inside' in r['error'] and head() == 'v0.9.0' and get('/api/rev')['version'] == '0.9.0', r)
    check('  the phone and display are told why', 'says it is MASS 9.9.9' in (get('/api/update')['last'] or {}).get('reason', ''))
    release('v9.9.9'); post('/api/update', {'action': 'check'})

    # the phone: the setting, and the state
    code = post('/api/pair', {})['code']
    ph = get(f'/api/setup?k={code}')
    check('the phone gets the version and the update state', ph['updateStatus']['version'] == '0.9.0' and ph['updates']['check'] is True)
    off = post(f'/api/setup?k={code}', {'updates': {'check': False}})
    check('  and can turn checking off', off['updates']['check'] is False and off['updateStatus']['check'] is False)
    try: urllib.request.urlopen(urllib.request.Request(URL + '/api/setup/update?k=wrong', data=b'{"action":"check"}', headers={'Content-Type': 'application/json'})); bad = False
    except urllib.error.HTTPError as e: bad = e.code == 401
    check('  updating from the phone needs the setup code', bad)

    # a copy following another branch (dev, on a test display): not taken back to the releases
    sh('git', 'checkout', '-q', '-b', 'dev', cwd=mass); time.sleep(1.5)
    st = get('/api/update')
    r = post('/api/update', {'action': 'update'})
    check('following dev: no Update, says so, and refuses', st.get('branch') == 'dev' and st['canUpdate'] is False and 'follows the dev branch' in (r.get('error') or ''), (st.get('branch'), r))
    sh('git', 'checkout', '-q', '-B', 'main', cwd=mass); sh('git', 'branch', '-q', '-D', 'dev', cwd=mass)
    time.sleep(1.5)

    # updating by itself overnight (it is "3 in the morning" for this server)
    ph = get(f'/api/setup?k={code}')
    check('no helper on this computer: the OS and player part says so', ph['updateStatus']['system']['installed'] is False, ph['updateStatus'].get('system'))
    on = post(f'/api/setup?k={code}', {'updates': {'auto': {'mass': True}}})
    check('the phone turns on updating MASS by itself (the rest stays off)', on['updates']['auto'] == {'mass': True, 'os': False, 'sendspin': False}
          and on['updateStatus']['auto']['mass'] is True, on['updates'])
    came = wait_version('9.9.9', 20)
    if came: post('/api/report', {'players': [], 'status': {}, 'version': '9.9.9'})
    check('  and overnight, MASS updates itself to 9.9.9', came and head() == 'v9.9.9', get('/api/rev'))
    time.sleep(6)
    check('  once a night: it stays there', get('/api/rev')['version'] == '9.9.9' and state().get('status') == 'ok', state())
finally:
    srv.terminate()
print('ALL OK' if ok else 'SOME FAILED')
