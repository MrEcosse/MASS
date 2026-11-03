"""Checks of serve.py's rules: what the display (this computer) and other computers on the network may do.
Run: python3 tests/test_serve.py   (starts its own server on port 9201 with a temporary settings file)"""
import json, pathlib, subprocess, sys, tempfile, time, urllib.error, urllib.request
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); import serve
PORT = 9201
tmp = tempfile.mkdtemp()
HA_PORT = 9211
ha = subprocess.Popen([sys.executable, str(ROOT / 'tests' / 'mock_ha.py'), str(HA_PORT)])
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
    check('the jukebox shows during a party unless told not to', json.loads(req(L, '/api/settings')[1])['party'] is True)
    check('the phone can turn the jukebox off', req(LAN, f'/api/setup?k={code}', {'party': False})[0] == 200 and json.loads(req(L, '/api/settings')[1])['party'] is False)
    req(LAN, f'/api/setup?k={code}', {'party': True})
    check('the phone cannot change the radio keys', (req(LAN, f'/api/setup?k={code}', {'radioPresets': ['x']}), json.loads(req(L, '/api/settings')[1])['radioPresets'])[1] is None)
    req(LAN, f'/api/setup?k={code}', {'pin': '4321'})
    s = json.loads(req(L, '/api/settings')[1])
    check('a PIN can be set, and is never sent back', s['pinSet'] and 'pin' not in s)
    check('the PIN is checked', json.loads(req(L, '/api/pin', {'pin': '4321'})[1])['ok'] and not json.loads(req(L, '/api/pin', {'pin': '1111'})[1])['ok'])
    check('a PIN must be 4 to 8 digits', req(LAN, f'/api/setup?k={code}', {'pin': '12'})[0] == 400)
    check('a wrong code is refused', req(LAN, '/api/setup?k=wrong')[0] == 401)
    # ---- an IR amp through Home Assistant ----
    HA = f'http://127.0.0.1:{HA_PORT}'
    def calls(): return json.load(urllib.request.urlopen(HA + '/_calls'))
    def ha_reset(): urllib.request.urlopen(urllib.request.Request(HA + '/_reset', data=b'{}', method='POST'))
    st, b = req(LAN, f'/api/setup?k={code}', {'ha': {'server': HA + '/', 'token': 'hatoken'}})
    check('the phone saves Home Assistant, and is told only that a token is set', st == 200 and json.loads(b)['ha'] == {'server': HA, 'tokenSet': True}, b[:200])
    s = json.loads(req(L, '/api/settings')[1])
    check('the display is not given the Home Assistant token either', s['ha'] == {'server': HA, 'tokenSet': True}, s['ha'])
    check('the Home Assistant token is in the settings file', json.loads((pathlib.Path(tmp) / 's.json').read_text())['ha']['token'] == 'hatoken')
    st, b = req(LAN, f'/api/setup/ha?k={code}'); j = json.loads(b)
    check('the phone gets the scripts and buttons Home Assistant has (nothing else)', j['ok'] and sorted(x['id'] for x in j['entities']) == ['button.amp_power', 'script.amp_mute', 'script.amp_volume_down', 'script.amp_volume_up'], j)
    check('the script list needs the code', req(LAN, '/api/setup/ha?k=wrong')[0] == 401)
    amp = {'mode': 'ir', 'up': 'script.amp_volume_up', 'down': 'script.amp_volume_down', 'mute': 'script.amp_mute'}
    check('a volume entity must be a script or button', req(LAN, f'/api/setup?k={code}', {'volume': {'p1': {**amp, 'up': 'light.kitchen'}}})[0] == 400)
    check('an IR amp needs volume up and down', req(LAN, f'/api/setup?k={code}', {'volume': {'p1': {**amp, 'down': ''}}})[0] == 400)
    st, b = req(LAN, f'/api/setup?k={code}', {'volume': {'p1': amp, 'p2': {'mode': 'ma'}}})
    check('the phone saves an IR amp for a player (Music Assistant ones are not kept)', st == 200 and list(json.loads(b)['volume']) == ['p1'], b[:300])
    ha_reset()
    check('from the network: pressing the amp is refused', req(LAN, '/api/amp', {'player': 'p1', 'action': 'up'})[0] == 403)
    st, _ = req(L, '/api/amp', {'player': 'p1', 'action': 'up', 'steps': 3})
    c = calls()
    check('the display turns the amp up: the script is run once a step', st == 200 and [x['path'] for x in c] == ['/api/services/script/amp_volume_up'] * 3, c)
    ha_reset(); req(L, '/api/amp', {'player': 'p1', 'action': 'mute', 'steps': 4}); c = calls()
    check('mute is one press', [x['path'] for x in c] == ['/api/services/script/amp_mute'], c)
    ha_reset(); req(L, '/api/amp', {'player': 'p1', 'action': 'down', 'steps': 99}); c = calls()
    check('no more than 10 steps at once', len(c) == 10, len(c))
    req(LAN, f'/api/setup?k={code}', {'volume': {'p1': {**amp, 'steps': True, 'down': 'button.amp_power'}}})
    ha_reset(); req(L, '/api/amp', {'player': 'p1', 'action': 'up', 'steps': 3}); req(L, '/api/amp', {'player': 'p1', 'action': 'down', 'steps': 2}); c = calls()
    check('a script that repeats itself gets one call with steps; a button is pressed', [(x['path'], x['data']) for x in c] ==
          [('/api/services/script/amp_volume_up', {'steps': 3}), ('/api/services/button/press', {'entity_id': 'button.amp_power'}), ('/api/services/button/press', {'entity_id': 'button.amp_power'})], c)
    check('a player without an IR amp is refused', req(L, '/api/amp', {'player': 'other', 'action': 'up'})[0] == 400)
    st, _ = req(LAN, f'/api/setup/amp?k={code}', {'player': 'p1', 'action': 'mute'})
    check('the phone can try the amp (with the code)', st == 200 and req(LAN, '/api/setup/amp?k=wrong', {'player': 'p1', 'action': 'up'})[0] == 401)
    req(LAN, f'/api/setup?k={code}', {'ha': {'token': 'wrong'}})
    st, b = req(L, '/api/amp', {'player': 'p1', 'action': 'up'})
    check('a token Home Assistant refuses is reported', st == 502 and 'refused the token' in json.loads(b)['error'], b)
    req(LAN, f'/api/setup?k={code}', {'ha': {'token': '', 'clear': True}})
    check('the phone can remove the Home Assistant token', json.loads(req(L, '/api/settings')[1])['ha']['tokenSet'] is False)
    req(L, '/api/pair', {})
    check('a new code replaces the old one', req(LAN, f'/api/setup?k={code}')[0] == 401)
    mode = oct((pathlib.Path(tmp) / 's.json').stat().st_mode & 0o777)
    check('the settings file is readable only by its owner', mode == '0o600', mode)
finally:
    srv.terminate(); ha.terminate()
subprocess.run([sys.executable, str(ROOT / 'serve.py'), '--settings', tmp + '/s.json', '--reset-pin'], stdout=subprocess.DEVNULL)
check('--reset-pin removes the PIN', json.loads((pathlib.Path(tmp) / 's.json').read_text())['pin'] is None)
print('ALL OK' if ok else 'SOME FAILED')
