"""A pretend Home Assistant for the IR amp tests: the REST API's /api/states and /api/services, with a token.
Each script call takes a moment (as sending infrared does). GET /_calls lists the calls; POST /_reset clears them.
Run: python3 tests/mock_ha.py 8123"""
import http.server, json, sys, threading, time
TOKEN = 'hatoken'
CALLS = []
STATES = [{'entity_id': e, 'attributes': {'friendly_name': n}} for e, n in [
    ('script.amp_volume_up', 'Amp volume up'), ('script.amp_volume_down', 'Amp volume down'), ('script.amp_mute', 'Amp mute'),
    ('button.amp_power', 'Amp power'), ('light.kitchen', 'Kitchen light')]]

class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def reply(self, obj, status=200):
        b = json.dumps(obj).encode(); self.send_response(status)
        self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def authed(self):
        if self.headers.get('Authorization') == 'Bearer ' + TOKEN: return True
        self.reply({'message': '401: Unauthorized'}, 401); return False
    def do_GET(self):
        if self.path == '/_calls': return self.reply(CALLS)
        if not self.authed(): return
        if self.path == '/api/states': return self.reply(STATES)
        self.reply({}, 404)
    def do_POST(self):
        n = int(self.headers.get('Content-Length') or 0); data = json.loads(self.rfile.read(n) or b'{}') if n else {}
        if self.path == '/_reset': CALLS.clear(); return self.reply({})
        if not self.authed(): return
        if self.path.startswith('/api/services/'):
            domain, service = self.path[len('/api/services/'):].split('/', 1)
            ent = data.get('entity_id') or f'{domain}.{service}'
            if ent not in [s['entity_id'] for s in STATES]: return self.reply({'message': 'not found'}, 400)
            time.sleep(0.15)            # an IR press takes a moment; the script returns when it has finished
            CALLS.append({'path': self.path, 'data': data, 'at': time.time()})
            return self.reply([])
        self.reply({}, 404)

if __name__ == '__main__':
    http.server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[1]) if len(sys.argv) > 1 else 8123), H).serve_forever()
