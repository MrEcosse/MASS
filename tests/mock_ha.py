"""A pretend Home Assistant for the IR amp tests: the REST API's /api/states and /api/services, with a token.
Each script call takes a moment (as sending infrared does). GET /_calls lists the calls; POST /_reset clears them.
Run: python3 tests/mock_ha.py 8123"""
import base64, hashlib, http.server, json, struct, sys, threading, time
TOKEN = 'hatoken'
CALLS = []
STATES = [{'entity_id': e, 'attributes': {'friendly_name': n}} for e, n in [
    ('script.amp_volume_up', 'Amp volume up'), ('script.amp_volume_down', 'Amp volume down'), ('script.amp_mute', 'Amp mute'),
    ('button.amp_power', 'Amp power'), ('light.kitchen', 'Kitchen light')]]
# a living room, for the Room page: states that the services below change
def ent(e, state, **a): return {'entity_id': e, 'state': state, 'attributes': a}
STATES += [
    ent('climate.living_room', 'heat', friendly_name='Living Room', current_temperature=20.5, temperature=21.0, min_temp=7, max_temp=30,
        target_temp_step=0.5, hvac_modes=['off', 'heat'], hvac_action='heating'),
    ent('light.living_room_ceiling', 'on', friendly_name='Living Room Ceiling', supported_color_modes=['onoff']),
    ent('light.living_room_lamps', 'on', friendly_name='Living Room Lamps', supported_color_modes=['brightness'], brightness=153),
    ent('switch.shelf_leds', 'off', friendly_name='Shelf LEDs'),
    ent('input_boolean.fire_glow', 'on', friendly_name='Fire glow'),
    ent('fan.living_room', 'off', friendly_name='Living Room Fan'),
    ent('scene.evening', 'scening', friendly_name='Evening'), ent('scene.movie_night', 'scening', friendly_name='Movie night'),
    ent('script.goodnight', 'off', friendly_name='Goodnight'),
    ent('scene.reading', 'scening', friendly_name='Reading'), ent('scene.all_off', 'scening', friendly_name='All off'),
    ent('cover.bay_curtains', 'open', friendly_name='Bay curtains', device_class='curtain', current_position=60, supported_features=15),
    ent('cover.side_blind', 'open', friendly_name='Side blind', device_class='blind', supported_features=11),
    # WHARP: the room's Activity Selector and its Send Key script (POST /_set changes the activity, as a remote would)
    ent('input_select.wharp_activity', 'Off', friendly_name='WHARP Activity Selector',
        options=['Off', 'TV', 'Fire TV', 'Play a CD', 'Vinyl', 'Music']),
    ent('script.wharp_send_key_lounge', 'off', friendly_name='WHARP Send Key - Lounge'),
    # the weather, for the sleeping screen (its daily forecast comes from weather.get_forecasts, below)
    ent('weather.forecast_home', 'partlycloudy', friendly_name='Forecast Home', temperature=11.6, temperature_unit='°C'),
]
BY = {x['entity_id']: x for x in STATES}
# areas, over the websocket API: the lamps are in the living room through their device, the rest directly
AREAS = [{'area_id': 'living_room', 'name': 'Living Room'}, {'area_id': 'kitchen', 'name': 'Kitchen'}, {'area_id': 'garage', 'name': 'Garage'}]
DEVICES = [{'id': 'dev_lamps', 'area_id': 'living_room'}]
REG = [{'entity_id': e, 'area_id': None if e == 'light.living_room_lamps' else a, 'device_id': 'dev_lamps' if e == 'light.living_room_lamps' else None}
       for e, a in [('light.kitchen', 'kitchen'), ('light.living_room_lamps', None), ('cover.side_blind', 'kitchen')]
       + [(x['entity_id'], 'living_room') for x in STATES if x['entity_id'] not in ('light.kitchen', 'light.living_room_lamps', 'cover.side_blind') and not x['entity_id'].startswith(('script.amp', 'button.'))]]
WS = {'off': False}   # POST /_ws {"off": true}: an older Home Assistant, or no websocket

def apply(domain, service, data):
    """What a service does to the pretend room."""
    x = BY.get(data.get('entity_id')); 
    if not x: return
    a = x['attributes']
    if service == 'toggle': x['state'] = 'off' if x['state'] == 'on' else 'on'
    elif domain == 'light' and service == 'turn_on':
        x['state'] = 'on'
        if 'brightness_pct' in data: a['brightness'] = round(data['brightness_pct'] * 255 / 100)
    elif service == 'turn_off': x['state'] = 'off'
    elif service == 'set_temperature': a['temperature'] = data['temperature']
    elif service == 'set_hvac_mode': x['state'] = data['hvac_mode']; a['hvac_action'] = 'idle' if data['hvac_mode'] == 'off' else 'heating'
    elif service == 'set_cover_position': a['current_position'] = data['position']; x['state'] = 'closed' if data['position'] == 0 else 'open'
    elif service == 'open_cover': x['state'] = 'open'
    elif service == 'close_cover': x['state'] = 'closed'
    elif domain == 'script' and service == 'turn_on': pass
    elif domain == 'input_select' and service == 'select_option': x['state'] = data['option']

class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def reply(self, obj, status=200):
        b = json.dumps(obj).encode(); self.send_response(status)
        self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def authed(self):
        if self.headers.get('Authorization') == 'Bearer ' + TOKEN: return True
        self.reply({'message': '401: Unauthorized'}, 401); return False
    def ws(self):
        if WS['off']: return self.reply({}, 404)
        acc = base64.b64encode(hashlib.sha1((self.headers['Sec-WebSocket-Key'] + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode()).digest()).decode()
        self.send_response(101); self.send_header('Upgrade', 'websocket'); self.send_header('Connection', 'Upgrade')
        self.send_header('Sec-WebSocket-Accept', acc); self.end_headers(); self.wfile.flush()
        def send(obj):
            d = json.dumps(obj).encode(); n = len(d)
            h = bytes([0x81]) + (bytes([n]) if n < 126 else bytes([126]) + struct.pack('>H', n) if n < 65536 else bytes([127]) + struct.pack('>Q', n))
            self.wfile.write(h + d); self.wfile.flush()
        def recv():
            b0, b1 = self.rfile.read(2); n = b1 & 127
            if n == 126: n = struct.unpack('>H', self.rfile.read(2))[0]
            elif n == 127: n = struct.unpack('>Q', self.rfile.read(8))[0]
            m = self.rfile.read(4); d = self.rfile.read(n)
            return json.loads(bytes(c ^ m[i % 4] for i, c in enumerate(d)))
        send({'type': 'auth_required'})
        if recv().get('access_token') != TOKEN: return send({'type': 'auth_invalid'})
        send({'type': 'auth_ok'})
        res = {'config/area_registry/list': AREAS, 'config/device_registry/list': DEVICES, 'config/entity_registry/list': REG}
        try:
            while True:
                m = recv(); t = m.get('type')
                send({'id': m['id'], 'type': 'result', 'success': t in res, 'result': res.get(t)})
        except (ValueError, OSError): pass
    def do_GET(self):
        if self.path == '/api/websocket': return self.ws()
        if self.path == '/_calls': return self.reply(CALLS)
        if not self.authed(): return
        if self.path == '/api/states': return self.reply(STATES)
        if self.path.startswith('/api/states/') and self.path[12:] in BY: return self.reply(BY[self.path[12:]])
        self.reply({}, 404)
    def do_POST(self):
        n = int(self.headers.get('Content-Length') or 0); data = json.loads(self.rfile.read(n) or b'{}') if n else {}
        if self.path == '/_reset': CALLS.clear(); return self.reply({})
        if self.path == '/_ws': WS['off'] = bool(data.get('off')); return self.reply({})
        if self.path == '/_set':   # change a state from outside (someone at the wall switch)
            x = BY.get(data.get('entity_id'))
            if x: x['state'] = data.get('state', x['state']); x['attributes'].update(data.get('attributes') or {})
            return self.reply({})
        if not self.authed(): return
        if self.path.startswith('/api/services/'):
            domain, service = self.path[len('/api/services/'):].split('/', 1)
            if service.startswith('get_forecasts'):   # (?return_response)
                return self.reply({'changed_states': [], 'service_response': {data.get('entity_id'): {'forecast': [
                    {'datetime': '2026-12-29T12:00:00+00:00', 'condition': 'rainy', 'temperature': 13.2, 'templow': 6.4}]}}})
            ent = data.get('entity_id') or f'{domain}.{service}'
            if ent not in [s['entity_id'] for s in STATES]: return self.reply({'message': 'not found'}, 400)
            if domain == 'script' and ent.startswith('script.amp'): time.sleep(0.15)   # an IR press takes a moment; the script returns when it has finished
            CALLS.append({'path': self.path, 'data': data, 'at': time.time()})
            apply(domain, service, data)
            return self.reply([])
        self.reply({}, 404)

if __name__ == '__main__':
    http.server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[1]) if len(sys.argv) > 1 else 8123), H).serve_forever()
