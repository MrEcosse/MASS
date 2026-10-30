#!/usr/bin/env python3
"""MASS's server: hands MASS's files to the browser on this computer, keeps the settings, and serves the phone
setup page.

    python3 serve.py                 http://localhost:8000 on this computer; the phone setup page on the network
    python3 serve.py 8080            another port
    python3 serve.py --local-only    nothing on the network (no phone setup)
    python3 serve.py --reset-pin     remove the settings PIN (if it has been forgotten) and exit
    python3 serve.py --settings FILE keep the settings somewhere else (default: settings.json next to this file)

What other computers on the network can reach: only the phone setup page and its API, and the API only with
the one-time code in the QR code the display shows (valid for 30 minutes from its last use). Everything else,
including config.js and the settings with the Music Assistant token, is only served to this computer.

Files are sent with Cache-Control: no-cache, so after updating MASS the browser asks for newer files (an
unchanged file costs a quick "not modified" reply) instead of showing a mix of new and old.
"""
import argparse, functools, hashlib, http.server, ipaddress, json, os, pathlib, secrets, socket, threading, time
from urllib.parse import urlsplit, parse_qs

ROOT = pathlib.Path(__file__).resolve().parent
SECTIONS = ('albums', 'playlists', 'podcasts', 'audiobooks', 'radio')
CODE_LIFE = 30 * 60          # seconds a phone setup code stays valid after its last use
MAX_BODY = 256 * 1024

DEFAULTS = {
    'version': 1,
    'ma': {'server': '', 'token': ''},
    'players': {'allowed': None, 'thisDevice': None},   # allowed: None = every player, else a list of player ids
    'player': None,                                      # the player this display controls
    'sections': {},                                      # section id -> False to hide it (missing = shown)
    'browseSeconds': 30,
    'radioPresets': None,                                # what the radio keys hold (set by the display)
    'pin': None,                                         # {'salt', 'hash'} when the settings are locked
}


class Store:
    """The settings file, the phone setup code, and what the display last reported (its players, its status)."""

    def __init__(self, path):
        self.path = pathlib.Path(path)
        self.lock = threading.Lock()
        self.rev = 0
        self.code = None            # {'code', 'expires'}
        self.report = {'players': [], 'status': None, 'at': 0}
        self.bad = []               # times of wrong codes, to slow down guessing
        self.data = json.loads(json.dumps(DEFAULTS))
        if self.path.exists():
            try:
                saved = json.loads(self.path.read_text())
                for k in DEFAULTS:
                    if k in saved: self.data[k] = saved[k]
            except Exception as e:
                print('MASS: could not read', self.path, '-', e)

    def save(self):
        tmp = self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.data, indent=2))
        try: os.chmod(tmp, 0o600)        # the token is in here: only this user can read it
        except OSError: pass
        os.replace(tmp, self.path)
        self.rev += 1

    # what the display gets (on this computer): everything but the PIN's hash
    def for_display(self):
        d = {k: v for k, v in self.data.items() if k != 'pin'}
        d['pinSet'] = bool(self.data.get('pin'))
        d['rev'] = self.rev
        d['configured'] = bool(self.data['ma'].get('server') and self.data['ma'].get('token'))
        return d

    # what the phone gets: no token, only whether one is set
    def for_phone(self):
        d = self.for_display()
        d['ma'] = {'server': self.data['ma'].get('server', ''), 'tokenSet': bool(self.data['ma'].get('token'))}
        d['report'] = self.report
        return d

    def update(self, patch, from_phone):
        """Apply a partial update; returns an error message or None."""
        d = self.data
        if 'ma' in patch:
            ma = patch['ma'] or {}
            if 'server' in ma:
                s = str(ma['server'] or '').strip().rstrip('/')
                if s and not (s.startswith('http://') or s.startswith('https://')):
                    return 'The Music Assistant address should start with http:// or https://'
                if len(s) > 300: return 'That address is too long'
                d['ma']['server'] = s
            if 'token' in ma and (ma['token'] or not from_phone):   # from the phone, an empty token keeps the saved one
                t = str(ma['token'] or '').strip()
                if len(t) > 4096: return 'That token is too long'
                d['ma']['token'] = t
        if 'players' in patch:
            p = patch['players'] or {}
            if 'allowed' in p:
                a = p['allowed']
                if a is not None and not (isinstance(a, list) and all(isinstance(x, str) for x in a)): return 'Bad player list'
                d['players']['allowed'] = a
            if 'thisDevice' in p:
                t = p['thisDevice']
                if t is not None and not isinstance(t, str): return 'Bad player'
                d['players']['thisDevice'] = t
        if 'player' in patch:
            if patch['player'] is not None and not isinstance(patch['player'], str): return 'Bad player'
            d['player'] = patch['player']
        if 'sections' in patch:
            s = patch['sections'] or {}
            if not isinstance(s, dict): return 'Bad sections'
            d['sections'] = {k: bool(v) for k, v in s.items() if k in SECTIONS}
        if 'browseSeconds' in patch:
            try: b = int(patch['browseSeconds'])
            except (TypeError, ValueError): return 'Bad browse time'
            if not 5 <= b <= 600: return 'The browse time should be between 5 and 600 seconds'
            d['browseSeconds'] = b
        if 'radioPresets' in patch and not from_phone:
            d['radioPresets'] = patch['radioPresets']
        if 'pin' in patch:
            pin = str(patch['pin'] or '')
            if pin and not (pin.isdigit() and 4 <= len(pin) <= 8): return 'A PIN is 4 to 8 digits'
            d['pin'] = hash_pin(pin) if pin else None
        self.save()
        return None

    def new_code(self):
        self.code = {'code': secrets.token_urlsafe(9), 'expires': time.time() + CODE_LIFE}
        return self.code

    def check_code(self, code):
        now = time.time()
        self.bad = [t for t in self.bad if now - t < 600]
        if len(self.bad) > 30: return False                      # too many wrong codes: wait a while
        c = self.code
        if c and code and now < c['expires'] and secrets.compare_digest(str(code), c['code']):
            c['expires'] = now + CODE_LIFE                         # in use: stays valid
            return True
        self.bad.append(now)
        return False


def hash_pin(pin, salt=None):
    salt = salt or secrets.token_hex(8)
    return {'salt': salt, 'hash': hashlib.pbkdf2_hmac('sha256', pin.encode(), salt.encode(), 100_000).hex()}


def pin_ok(saved, pin):
    if not saved: return True
    return secrets.compare_digest(hash_pin(str(pin or ''), saved['salt'])['hash'], saved['hash'])


def lan_address():
    """This computer's address on the network, for the QR code (falls back to its .local name)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(('192.0.2.1', 9))      # nothing is sent: this only picks the interface that has a route
            ip = s.getsockname()[0]
            if not ip.startswith('127.'): return ip
    except OSError:
        pass
    return socket.gethostname().split('.')[0] + '.local'


def is_local(addr):
    try:
        ip = ipaddress.ip_address(addr)
        return ip.is_loopback or (ip.version == 6 and ip.ipv4_mapped and ip.ipv4_mapped.is_loopback)
    except ValueError:
        return False


# what other computers may ask for: the phone setup page and its API (the API checks the code itself)
PUBLIC = ('/setup', '/setup/', '/setup/index.html', '/api/setup')
# never served as files, to anyone
PRIVATE_FILES = ('settings.json', 'settings.tmp')


class Handler(http.server.SimpleHTTPRequestHandler):
    store = None
    port = 8000

    def end_headers(self):
        if not getattr(self, '_api', False):
            self.send_header('Cache-Control', 'no-cache')   # may keep a copy, but must ask first whether it changed
        super().end_headers()

    def log_message(self, fmt, *args):   # quiet: only errors
        if args and str(args[1])[:1] in '45':
            super().log_message(fmt, *args)

    # ---------- helpers ----------
    def local(self): return is_local(self.client_address[0])

    def send_json(self, obj, status=200):
        body = json.dumps(obj).encode()
        self._api = True
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def refuse(self, status=403, msg='Not available from other computers'):
        self.send_json({'error': msg}, status)

    def body(self):
        n = int(self.headers.get('Content-Length') or 0)
        if n > MAX_BODY: raise ValueError('too large')
        return json.loads(self.rfile.read(n) or b'{}') if n else {}

    # ---------- requests ----------
    def do_GET(self):
        url = urlsplit(self.path); path = url.path; q = parse_qs(url.query)
        if any(path.rstrip('/').endswith('/' + f) or path.rstrip('/') == '/' + f for f in PRIVATE_FILES):
            return self.refuse(404, 'Not found')
        if path.startswith('/api/'):
            return self.api_get(path, q)
        if not self.local() and path not in PUBLIC:
            return self.refuse()
        if path in ('/setup', '/setup/'):
            self.path = '/setup/index.html'
        return super().do_GET()

    def do_HEAD(self):
        if not self.local(): return self.refuse()
        return super().do_HEAD()

    def do_POST(self):
        path = urlsplit(self.path).path
        q = parse_qs(urlsplit(self.path).query)
        try: data = self.body()
        except Exception: return self.send_json({'error': 'Bad request'}, 400)
        s = self.store
        with s.lock:
            if path == '/api/setup':
                if not s.check_code(self.code_from(q)): return self.send_json({'error': 'This setup link has expired. Scan the QR code on the display again.'}, 401)
                err = s.update(data, from_phone=True)
                return self.send_json({'error': err}, 400) if err else self.send_json(s.for_phone())
            if not self.local(): return self.refuse()
            if path == '/api/settings':
                err = s.update(data, from_phone=False)
                return self.send_json({'error': err}, 400) if err else self.send_json(s.for_display())
            if path == '/api/report':      # the display says which players there are, and whether it is connected
                s.report = {'players': data.get('players') or [], 'status': data.get('status'), 'at': time.time()}
                return self.send_json({'rev': s.rev})
            if path == '/api/pair':
                c = s.new_code()
                return self.send_json({'code': c['code'], 'url': f"http://{lan_address()}:{self.port}/setup?k={c['code']}",
                                       'expires': c['expires']})
            if path == '/api/pin':
                return self.send_json({'ok': pin_ok(s.data.get('pin'), data.get('pin'))})
        return self.send_json({'error': 'Not found'}, 404)

    def code_from(self, q):
        return (q.get('k') or [None])[0] or self.headers.get('X-Mass-Code')

    def api_get(self, path, q):
        s = self.store
        with s.lock:
            if path == '/api/setup':
                if not s.check_code(self.code_from(q)): return self.send_json({'error': 'This setup link has expired. Scan the QR code on the display again.'}, 401)
                return self.send_json(s.for_phone())
            if not self.local(): return self.refuse()
            if path == '/api/settings': return self.send_json(s.for_display())
            if path == '/api/rev': return self.send_json({'rev': s.rev})
        return self.send_json({'error': 'Not found'}, 404)


def main():
    ap = argparse.ArgumentParser(description='MASS server')
    ap.add_argument('port', nargs='?', type=int, default=8000)
    ap.add_argument('--local-only', action='store_true', help='only this computer (no phone setup)')
    ap.add_argument('--settings', default=str(ROOT / 'settings.json'), help='where to keep the settings')
    ap.add_argument('--reset-pin', action='store_true', help='remove the settings PIN and exit')
    a = ap.parse_args()
    store = Store(a.settings)
    if a.reset_pin:
        store.data['pin'] = None; store.save(); print('MASS: the settings PIN has been removed.'); return
    Handler.store, Handler.port = store, a.port
    server = http.server.ThreadingHTTPServer(('127.0.0.1' if a.local_only else '0.0.0.0', a.port),
                                             functools.partial(Handler, directory=str(ROOT)))
    print(f'MASS: http://localhost:{a.port}/  (Ctrl+C to stop)')
    if not a.local_only: print(f'      phone setup is reachable at http://{lan_address()}:{a.port}/setup with the code the display shows')
    try: server.serve_forever()
    except KeyboardInterrupt: pass


if __name__ == '__main__':
    main()
