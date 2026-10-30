"""Checks of serve.py's rules: what the display (this computer) and other computers on the network may do.
Run: python3 tests/test_serve.py   (starts its own server on port 9201 with a temporary settings file)"""
import json, pathlib, subprocess, sys, tempfile, time, urllib.error, urllib.request
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); import serve
PORT = 9201
tmp = tempfile.mkdtemp()
srv = subprocess.Popen([sys.executable, str(ROOT / 'serve.py'), str(PORT), '--settings', tmp + '/s.json'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
LAN, L = serve.lan_address(), '127.0.0.1'   # requests to our own network address arrive as from another computer
def req(host, path, data=None):
    r = urllib.request.Request(f'http://{host}:{PORT}{path}', data=json.dumps(data).encode() if data is not None else None, headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(r) as resp: return resp.status, resp.read()
    except urllib.error.HTTPError as e: return e.code, e.read()
ok = True
def check(label, cond, extra=''):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + label, extra)
try:
    if LAN.endswith('.local') or LAN.startswith('127.'): print('SKIP network checks: this computer has no network address')
    check('the display gets its settings', req(L, '/api/settings')[0] == 200)
    check('the app is served on this computer', req(L, '/index.html')[0] == 200)
    check('settings.json is never served as a file', req(L, '/settings.json')[0] == 404)
    check('from the network: the app is refused', req(LAN, '/index.html')[0] == 403)
    check('from the network: config files are refused', req(LAN, '/config.example.js')[0] == 403)
    check('from the network: the settings API is refused', req(LAN, '/api/settings')[0] == 403)
    check('from the network: saving settings is refused', req(LAN, '/api/settings', {'ma': {'token': 'x'}})[0] == 403)
    check('from the network: making a setup code is refused', req(LAN, '/api/pair', {})[0] == 403)
    check('from the network: the setup page is served', req(LAN, '/setup')[0] == 200)
    check('from the network: the setup API without a code is refused', req(LAN, '/api/setup')[0] == 401)
    code = json.loads(req(L, '/api/pair', {})[1])['code']
    st, b = req(LAN, f'/api/setup?k={code}'); s = json.loads(b)
    check('with the code: the phone gets the settings, never the token', st == 200 and 'token' not in s['ma'], s['ma'])
    st, b = req(LAN, f'/api/setup?k={code}', {'ma': {'server': 'http://ma.local:8095/', 'token': 'secret-token'}})
    check('with the code: the phone saves the connection', st == 200 and json.loads(b)['ma'] == {'server': 'http://ma.local:8095', 'tokenSet': True}, b[:120])
    s = json.loads(req(L, '/api/settings')[1])
    check('the display sees what the phone saved', s['ma']['token'] == 'secret-token' and s['configured'], s['ma'])
    req(LAN, f'/api/setup?k={code}', {'ma': {'server': 'http://ma.local:8095', 'token': ''}})
    check('an empty token from the phone keeps the saved one', json.loads(req(L, '/api/settings')[1])['ma']['token'] == 'secret-token')
    check('an address without http:// is refused', req(LAN, f'/api/setup?k={code}', {'ma': {'server': 'ma.local'}})[0] == 400)
    check('the phone cannot change the radio keys', (req(LAN, f'/api/setup?k={code}', {'radioPresets': ['x']}), json.loads(req(L, '/api/settings')[1])['radioPresets'])[1] is None)
    req(LAN, f'/api/setup?k={code}', {'pin': '4321'})
    s = json.loads(req(L, '/api/settings')[1])
    check('a PIN can be set, and is never sent back', s['pinSet'] and 'pin' not in s)
    check('the PIN is checked', json.loads(req(L, '/api/pin', {'pin': '4321'})[1])['ok'] and not json.loads(req(L, '/api/pin', {'pin': '1111'})[1])['ok'])
    check('a PIN must be 4 to 8 digits', req(LAN, f'/api/setup?k={code}', {'pin': '12'})[0] == 400)
    check('a wrong code is refused', req(LAN, '/api/setup?k=wrong')[0] == 401)
    req(L, '/api/pair', {})
    check('a new code replaces the old one', req(LAN, f'/api/setup?k={code}')[0] == 401)
    mode = oct((pathlib.Path(tmp) / 's.json').stat().st_mode & 0o777)
    check('the settings file is readable only by its owner', mode == '0o600', mode)
finally:
    srv.terminate()
subprocess.run([sys.executable, str(ROOT / 'serve.py'), '--settings', tmp + '/s.json', '--reset-pin'], stdout=subprocess.DEVNULL)
check('--reset-pin removes the PIN', json.loads((pathlib.Path(tmp) / 's.json').read_text())['pin'] is None)
print('ALL OK' if ok else 'SOME FAILED')
