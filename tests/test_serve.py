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
    check('the display can write notes to diag.log', req(L, '/api/diag', {'lines': ['test note']})[0] == 200)
    check('diag.log is never served, and other computers cannot write to it', req(L, '/diag.log')[0] == 404 and req(LAN, '/api/diag', {'lines': ['x']})[0] == 403)
    check('the phone can ask the display to scan for new items', req(LAN, f'/api/setup?k={code}', {'scanAt': 1234})[0] == 200 and json.loads(req(L, '/api/settings')[1])['scanAt'] == 1234)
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
    check('the phone gets the scripts and buttons Home Assistant has (nothing else)', j['ok'] and sorted(x['id'] for x in j['entities']) == ['button.amp_power', 'script.amp_mute', 'script.amp_volume_down', 'script.amp_volume_up', 'script.goodnight', 'script.wharp_send_key_lounge'], j)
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
    # ---- the Room page ----
    st, b = req(LAN, f'/api/setup/ha?k={code}&room=1'); j = json.loads(b)
    check('the phone gets what the Room page can have, by part', j['ok'] and 'climate.living_room' in [x['id'] for x in j['room']['climate']]
          and 'cover.bay_curtains' in [x['id'] for x in j['room']['covers']] and 'scene.evening' in [x['id'] for x in j['room']['scenes']]
          and 'light.kitchen' in [x['id'] for x in j['room']['switches']], j.get('room'))
    room = {'title': 'Living room', 'climate': ['climate.living_room'], 'switches': ['light.living_room_lamps'], 'scenes': ['scene.evening'], 'covers': ['cover.bay_curtains']}
    check('the display cannot set up the Room page (the phone does)', req(L, '/api/settings', {'room': room})[0] == 400)
    check('an entity in the wrong part is refused', req(LAN, f'/api/setup?k={code}', {'room': {**room, 'covers': ['light.kitchen']}})[0] == 400)
    check('the essentials: up to 4 curtains and blinds', req(LAN, f'/api/setup?k={code}', {'room': {**room, 'covers': [f'cover.c{i}' for i in range(5)]}})[0] == 400)
    check('one thermostat only', req(LAN, f'/api/setup?k={code}', {'room': {**room, 'climate': ['climate.living_room', 'climate.x']}})[0] == 400)
    check('the phone gets the areas, and which area each is in', [a['name'] for a in j['room']['areas']] == ['Kitchen', 'Living Room']
          and {x['id']: x['area'] for x in j['room']['switches']}['light.living_room_lamps'] == 'living_room', j['room'].get('areas'))
    names = {'light.living_room_lamps': '  Lamps by the sofa  ', 'light.kitchen': 'Not chosen', 'scene.evening': ''}
    st, _ = req(LAN, f'/api/setup?k={code}', {'room': {**room, 'names': names, 'area': 'living_room', 'inverted': ['cover.bay_curtains', 'cover.side_blind']}}); got = json.loads(req(L, '/api/settings')[1])['room']
    check('the phone sets up the Room page; shorter names and reversed covers only for chosen ones', st == 200 and got == {**room, 'names': {'light.living_room_lamps': 'Lamps by the sofa'}, 'area': 'living_room', 'inverted': ['cover.bay_curtains']}, got)
    st, b = req(L, '/api/room/state'); j = json.loads(b)
    check('the display gets the room\'s states (only those)', j['ok'] and sorted(j['states']) == sorted(sum((room[k] for k in ('climate', 'switches', 'scenes', 'covers')), []))
          and j['states']['climate.living_room']['attributes']['current_temperature'] == 20.5, j)
    check('from the network: the room\'s states are refused', req(LAN, '/api/room/state')[0] == 403)
    check('from the network: touching the room is refused', req(LAN, '/api/room/act', {'entity': 'light.living_room_lamps', 'service': 'toggle'})[0] == 403)
    ha_reset()
    st, _ = req(L, '/api/room/act', {'entity': 'light.living_room_lamps', 'service': 'turn_on', 'data': {'brightness_pct': 140, 'rgb_color': [1, 2, 3]}}); c = calls()
    check('the display dims a light: only the allowed data, kept in range', st == 200 and [(x['path'], x['data']) for x in c] == [('/api/services/light/turn_on', {'entity_id': 'light.living_room_lamps', 'brightness_pct': 100})], c)
    check('an entity that is not the room\'s is refused', req(L, '/api/room/act', {'entity': 'light.kitchen', 'service': 'toggle'})[0] == 502)
    check('a service that does not suit it is refused', req(L, '/api/room/act', {'entity': 'cover.bay_curtains', 'service': 'toggle'})[0] == 502
          and req(L, '/api/room/act', {'entity': 'climate.living_room', 'service': 'turn_off'})[0] == 502)
    check('a silly temperature is refused', req(L, '/api/room/act', {'entity': 'climate.living_room', 'service': 'set_temperature', 'data': {'temperature': 90}})[0] == 502)
    # ---- a WHARP remote: the Sources page ----
    st, b = req(L, '/api/wharp/state'); j = json.loads(b)
    check('before WHARP is set up, the Sources page says so', not j['ok'] and 'not set up' in j['error'], j)
    st, b = req(LAN, f'/api/setup/ha?k={code}&wharp=1'); j = json.loads(b)
    check('the phone gets Activity Selectors (with their options) and scripts, WHARP\'s first', j['ok']
          and j['wharp']['selectors'][0]['id'] == 'input_select.wharp_activity' and 'Fire TV' in j['wharp']['selectors'][0]['options']
          and j['wharp']['scripts'][0]['id'] == 'script.wharp_send_key_lounge', j.get('wharp'))
    wh = {'selector': 'input_select.wharp_activity', 'script': 'script.wharp_send_key_lounge', 'left': 'stat',
          'acts': {'TV': {'layout': 'tv', 'extras': [{'label': 'Netflix', 'key': 'f12'}, {'label': '', 'key': 'f11'}, {'label': 'Live TV', 'key': 'red'}]},
                   'Vinyl': {'layout': 'volume'}}}
    st, b = req(LAN, f'/api/setup?k={code}', {'wharp': wh}); got = json.loads(req(L, '/api/settings')[1])['wharp']
    check('the phone sets up the WHARP remote; extra buttons without a label are dropped', st == 200 and got['left'] == 'stat'
          and got['acts']['TV']['extras'] == [{'label': 'Netflix', 'key': 'f12'}, {'label': 'Live TV', 'key': 'red'}] and got['acts']['Vinyl'] == {'layout': 'volume', 'extras': []}, (b, got))
    bad = lambda w: req(LAN, f'/api/setup?k={code}', {'wharp': w})[0]
    check('the Router\'s activity keys can\'t be extra buttons', bad({'acts': {'TV': {'layout': 'tv', 'extras': [{'label': 'X', 'key': 'activity_1'}]}}}) == 400)
    check('a key used twice in one activity is refused', bad({'acts': {'TV': {'layout': 'tv', 'extras': [{'label': 'A', 'key': 'f1'}, {'label': 'B', 'key': 'f1'}]}}}) == 400)
    check('a made-up layout, or a non-script, is refused', bad({'acts': {'TV': {'layout': 'jet'}}}) == 400 and bad({'script': 'light.kitchen'}) == 400)
    check('the display cannot set up WHARP', req(L, '/api/settings', {'wharp': {'script': 'script.goodnight'}})[0] == 400)
    st, b = req(L, '/api/wharp/state'); j = json.loads(b)
    check('the display gets the activities, the one that is on, and the Off option', j['ok'] and j['state'] == 'Off' and j['off'] == 'Off' and len(j['options']) == 6, j)
    check('from the network: the Sources page is refused', req(LAN, '/api/wharp/state')[0] == 403 and req(LAN, '/api/wharp/key', {'key': 'ok'})[0] == 403
          and req(LAN, '/api/wharp/source', {'option': 'TV'})[0] == 403)
    ha_reset()
    st, _ = req(L, '/api/wharp/key', {'key': 'volume_up'}); req(L, '/api/wharp/key', {'key': 'f12'}); c = calls()
    check('a key goes through the Send Key script (the Router\'s own remote name is the script\'s default)', st == 200
          and [(x['path'], x['data']) for x in c] == [('/api/services/script/wharp_send_key_lounge', {'key': 'volume_up'}), ('/api/services/script/wharp_send_key_lounge', {'key': 'f12'})], c)
    check('only the page\'s keys and the extra buttons\' keys can be pressed', req(L, '/api/wharp/key', {'key': 'power'})[0] == 502 and req(L, '/api/wharp/key', {'key': 'activity_2'})[0] == 502)
    ha_reset()
    st, _ = req(L, '/api/wharp/source', {'option': 'Fire TV'}); c = calls()
    check('choosing a source sets the Activity Selector', st == 200 and [(x['path'], x['data']) for x in c] == [('/api/services/input_select/select_option', {'entity_id': 'input_select.wharp_activity', 'option': 'Fire TV'})]
          and json.loads(req(L, '/api/wharp/state')[1])['state'] == 'Fire TV', c)
    check('an activity that is not on the selector is refused', req(L, '/api/wharp/source', {'option': 'Jet ski'})[0] == 502)
    req(LAN, f'/api/setup?k={code}', {'volume': {'p1': {'mode': 'wharp'}}}); ha_reset()
    st, _ = req(L, '/api/amp', {'player': 'p1', 'action': 'up', 'steps': 2}); req(L, '/api/amp', {'player': 'p1', 'action': 'mute'}); c = calls()
    check('a player whose volume goes through WHARP: its volume keys', st == 200 and [x['data']['key'] for x in c] == ['volume_up', 'volume_up', 'mute'], c)
    req(LAN, f'/api/setup?k={code}', {'volume': {'p1': {'mode': 'ir', 'up': 'script.amp_volume_up', 'down': 'script.amp_volume_down', 'mute': 'script.amp_mute', 'steps': False}}})
    req(LAN, f'/api/setup?k={code}', {'ha': {'token': 'wrong'}})
    st, b = req(L, '/api/amp', {'player': 'p1', 'action': 'up'})
    check('a token Home Assistant refuses is reported', st == 502 and 'refused the token' in json.loads(b)['error'], b)
    req(LAN, f'/api/setup?k={code}', {'ha': {'token': '', 'clear': True}})
    check('the phone can remove the Home Assistant token', json.loads(req(L, '/api/settings')[1])['ha']['tokenSet'] is False)
    req(L, '/api/pair', {})
    check('a new code replaces the old one', req(LAN, f'/api/setup?k={code}')[0] == 401)
    # the details for a problem report (the Help tab's QR code): this computer only, and nothing about the home
    req(LAN, f'/api/setup?k={code}', {'ha': {'server': 'http://192.168.1.50:8123', 'token': 'ha-secret'}, 'room': {'title': "Simon's Lounge"}})
    st, b = req(L, '/api/details'); d = json.loads(b); flat = json.dumps(d)
    check('the display gets the details for a problem report', st == 200 and d.get('version') and d.get('cores') and 'memMB' in d and d['uses']['ha'] is True, d)
    check('...with no address, token, name or the room\'s title in them', not any(x in flat for x in ('192.168', 'ha-secret', 'secret-token', 'Lounge', LAN, 'ma.local')), flat)
    check('from the network: the details are refused', req(LAN, '/api/details')[0] == 403)
    # Report a problem: the display hands the details to the server under a read-only code of their own, for the phone
    check('from the network: making a report code is refused', req(LAN, '/api/problem-code', {'text': 'x'})[0] == 403)
    st, b = req(L, '/api/problem-code', {'text': 'MASS 9.9.9', 'form': 'https://github.com/MrEcosse/MASS/issues/new?template=bug_report.yml'})
    pc = json.loads(b)
    check('the display gets a short link for the phone', st == 200 and '/report?k=' in pc['url'], pc)
    k = pc['url'].split('k=')[1]
    check('from the network: the report page is served', req(LAN, '/report')[0] == 200)
    st, b = req(LAN, f'/api/problem?k={k}')
    check('...and with the code, the details and the form (read-only)', st == 200 and json.loads(b) == {'text': 'MASS 9.9.9', 'form': 'https://github.com/MrEcosse/MASS/issues/new?template=bug_report.yml'}, b)
    check('...not without it', req(LAN, '/api/problem?k=wrong')[0] == 401)
    check('...and the report code isn\'t a setup code', req(LAN, f'/api/setup?k={k}')[0] == 401)
    check('a report can only link to MASS\'s own report form', req(L, '/api/problem-code', {'text': 'x', 'form': 'https://evil.example/'})[0] == 400)
    mode = oct((pathlib.Path(tmp) / 's.json').stat().st_mode & 0o777)
    check('the settings file is readable only by its owner', mode == '0o600', mode)
finally:
    srv.terminate(); ha.terminate()
subprocess.run([sys.executable, str(ROOT / 'serve.py'), '--settings', tmp + '/s.json', '--reset-pin'], stdout=subprocess.DEVNULL)
check('--reset-pin removes the PIN', json.loads((pathlib.Path(tmp) / 's.json').read_text())['pin'] is None)
print('ALL OK' if ok else 'SOME FAILED')
