#!/usr/bin/env python3
"""MASS's server: hands MASS's files to the browser on this computer, keeps the settings, and serves the phone
setup page.

    python3 serve.py                 http://localhost:8000 on this computer; the phone setup page on the network
    python3 serve.py 8080            another port
    python3 serve.py --local-only    nothing on the network (no phone setup)
    python3 serve.py --reset-pin     remove the settings PIN (if it has been forgotten) and exit
    python3 serve.py --settings FILE keep the settings somewhere else (default: settings.json next to this file)

If you choose "IR amp through Home Assistant" for a player, this server also keeps a Home Assistant address and token,
and calls the volume up, volume down and mute entities you chose (scripts or buttons) when the display asks. It calls
nothing else in Home Assistant, and the token never leaves this server: not to the display's browser, not to the phone.

What other computers on the network can reach: only the phone setup page and its API, and the API only with
the one-time code in the QR code the display shows (valid for 30 minutes from its last use). Everything else,
including config.js and the settings with the Music Assistant token, is only served to this computer.

Files are sent with Cache-Control: no-cache, so after updating MASS the browser asks for newer files (an
unchanged file costs a quick "not modified" reply) instead of showing a mix of new and old.
"""
import argparse, base64, glob, select, shutil, subprocess, functools, hashlib, http.server, ipaddress, json, os, pathlib, re, secrets, socket, ssl, struct, threading, time
import urllib.error, urllib.request
from urllib.parse import urlsplit, parse_qs
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import updates   # MASS's own updates (updates.py)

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
    'lang': 'en',                                        # the display's language: en, or a lang/<code>.json (docs/guide/translating.md)
    'radioPresets': None,                                # what the radio keys hold (set by the display)
    'pin': None,                                         # {'salt', 'hash'} when the settings are locked
    'ha': {'server': '', 'token': ''},                   # Home Assistant, only for amps controlled by infrared
    'volume': {},                                        # player id -> {'mode': 'ir', 'up', 'down', 'mute', 'steps'} (missing = Music Assistant)
    'party': True,                                       # show the jukebox while Music Assistant's Party plugin runs a party
    'updates': {'check': False},                         # ask GitHub once a day whether there is a newer MASS (updates.py)
    # the screen sleeps after this long untouched (0 = never): black, black with the backlight down (dim), or switched off
    'sleep': {'minutes': 0, 'awakePlaying': True, 'mode': 'dim', 'show': 'nothing', 'clock': 'mass', 'weather': ''},   # show: on the black screen (nothing, clock, weather: clock and weather)
    'room': {'title': '', 'climate': [], 'switches': [], 'scenes': [], 'covers': [], 'names': {}, 'area': '', 'inverted': []},   # the Room page's Home Assistant entities
    # the Sources page: a WHARP remote (github.com/MrEcosse/wharp). The room's Activity Selector (input_select) and its
    # WHARP - Send Key script; per activity, its layout and extra buttons; a clock or the thermostat on the left
    'wharp': {'selector': '', 'script': '', 'left': 'clock', 'acts': {}},
}
# what an IR amp's volume up / down / mute can be: a script, or a button
ENTITY = re.compile(r'^(script|button|input_button)\.[a-z0-9_]+$')
WEATHER = re.compile(r'^weather\.[a-z0-9_]+$')
# the Room page: which kinds of Home Assistant entity go in which part, and what the display may do to each.
# The display can only touch the entities chosen on the phone, with only these services.
ROOM_PARTS = {'climate': ('climate',), 'switches': ('light', 'switch', 'input_boolean', 'fan'),
              'scenes': ('scene', 'script'), 'covers': ('cover',)}
ROOM_MAX = {'climate': 1, 'switches': 10, 'scenes': 8, 'covers': 4}   # in each part: the essentials, not everything in the room
ROOM_ENTITY = re.compile(r'^[a-z_]+\.[a-z0-9_]+$')
ROOM_SERVICES = {
    'climate': {'set_temperature': {'temperature': float}, 'set_hvac_mode': {'hvac_mode': str}},
    'light': {'toggle': {}, 'turn_on': {'brightness_pct': int}, 'turn_off': {}},
    'switch': {'toggle': {}}, 'input_boolean': {'toggle': {}}, 'fan': {'toggle': {}},
    'scene': {'turn_on': {}}, 'script': {'turn_on': {}},
    'cover': {'open_cover': {}, 'close_cover': {}, 'stop_cover': {}, 'set_cover_position': {'position': int}},
}
ROOM_ATTRS = ('friendly_name', 'current_temperature', 'temperature', 'min_temp', 'max_temp', 'target_temp_step', 'hvac_modes',
              'hvac_action', 'brightness', 'supported_color_modes', 'current_position', 'supported_features', 'device_class',
              'temperature_unit')
MAX_STEPS = 10
# WHARP: the Sources page only presses keys (through the room's WHARP - Send Key script) and chooses activities (by setting
# the Activity Selector). These are the keys its controls send; an activity's extra buttons send the keys chosen for them.
WHARP_LAYOUTS = ('tv', 'box', 'disc', 'volume', 'music')   # Smart TV, Streaming box, Disc player, Volume only, Music Assistant
WHARP_KEYS = {'volume_up', 'volume_down', 'mute', 'channel_up', 'channel_down', 'up', 'down', 'left', 'right', 'ok',
              'menu', 'home', 'back', 'guide', 'play_pause', 'stop', 'eject', 'next', 'previous', 'fast_forward', 'rewind'}
WHARP_KEY = re.compile(r'^[a-z0-9_]{1,24}$')
WHARP_RESERVED = re.compile(r'^activity_\d+$')   # the Router's own activity keys
WHARP_MAX_ACTS, WHARP_MAX_EXTRAS = 12, 8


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
        d['ha'] = {'server': self.data['ha'].get('server', ''), 'tokenSet': bool(self.data['ha'].get('token'))}   # the token stays here
        d['rev'] = self.rev
        d['build'] = UPDATER.build if UPDATER else None   # the commit the server is on: the display reloads when it changes
        d['buildInfo'] = {'branch': UPDATER.branch(), 'date': UPDATER.build_date} if UPDATER else None   # (About: which build of dev)
        d['device'] = updates.System.machine()['device']   # what to call this computer: Pi or PC
        d['configured'] = bool(self.data['ma'].get('server') and self.data['ma'].get('token'))
        return d

    # what the phone gets: no token, only whether one is set
    def for_phone(self):
        d = self.for_display()
        d['ma'] = {'server': self.data['ma'].get('server', ''), 'tokenSet': bool(self.data['ma'].get('token'))}
        d['report'] = self.report
        d['languages'] = languages()
        try: d['piPlayer'] = (ROOT / 'pi-player.txt').read_text().strip()[:100]   # pi/install.sh --player: this Pi's own player
        except OSError: d['piPlayer'] = ''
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
        if 'seen' in patch:   # the version whose "What's new" the display has shown (core/whatsnew.js)
            v = str(patch['seen'] or '')
            if not re.match(r'^\d+\.\d+\.\d+$', v): return 'Bad version'
            d['seen'] = v
        if 'lang' in patch:
            c = str(patch['lang'] or 'en')
            if c != 'en' and c not in languages(): return 'MASS has no translation into that language'
            d['lang'] = c
        if 'room' in patch:
            if not from_phone: return 'The Room page is set up on the phone'
            rm = patch['room']
            if not isinstance(rm, dict): return 'Bad room settings'
            out = {'title': str(rm.get('title') or '').strip()[:40]}
            for part, domains in ROOM_PARTS.items():
                ids = rm.get(part) or []
                if isinstance(ids, str): ids = [ids]
                if not isinstance(ids, list): return 'Bad room settings'
                seen = []
                for e in ids:
                    e = str(e or '').strip()
                    if not e or e in seen: continue
                    if not ROOM_ENTITY.match(e) or e.split('.')[0] not in domains: return f'"{e}" can\'t go there'
                    seen.append(e)
                if len(seen) > ROOM_MAX[part]: return f'Up to {ROOM_MAX[part]} in one part of the room'
                out[part] = seen
            # names to show instead of Home Assistant's, for the chosen entities only
            names = rm.get('names') or {}
            if not isinstance(names, dict): return 'Bad room settings'
            chosen = {e for part in ROOM_PARTS for e in out[part]}
            out['names'] = {e: str(n).strip()[:30] for e, n in names.items() if e in chosen and str(n or '').strip()}
            out['area'] = str(rm.get('area') or '')[:64]
            # covers whose motor runs the other way: the display turns their state round
            inv = rm.get('inverted') or []
            if not isinstance(inv, list): return 'Bad room settings'
            out['inverted'] = [e for e in out['covers'] if e in inv]
            d['room'] = out
        if 'wharp' in patch:
            if not from_phone: return 'The WHARP remote is set up on the phone'
            err = self.set_wharp(patch['wharp'])
            if err: return err
        if 'scanAt' in patch:   # the phone's "Scan for new items": the display looks when this changes
            try: d['scanAt'] = int(patch['scanAt'])
            except (TypeError, ValueError): return 'Bad scan time'
        if 'updates' in patch:
            up = patch['updates'] or {}
            if not isinstance(up, dict): return 'Bad update settings'
            was = d.get('updates') or {}
            new = {'check': bool(up.get('check', was.get('check')))}
            auto = up.get('auto', was.get('auto'))
            if auto is not None:   # what installs by itself overnight: MASS, Raspberry Pi OS (os), the player (sendspin)
                if not isinstance(auto, dict): return 'Bad update settings'
                old = was.get('auto') or {}
                new['auto'] = {k: bool(auto.get(k, old.get(k))) for k in ('mass', 'os', 'sendspin')}
            d['updates'] = new
        if 'party' in patch:
            d['party'] = bool(patch['party'])
        if 'sleep' in patch:
            sl = patch['sleep'] or {}
            if not isinstance(sl, dict): return 'Bad sleep settings'
            out = dict(DEFAULTS['sleep'], **(d.get('sleep') or {}))
            if 'minutes' in sl:
                try: m = int(sl['minutes'])
                except (TypeError, ValueError): return 'Bad sleep time'
                if not 0 <= m <= 240: return 'The sleep time should be between 0 (never) and 240 minutes'
                out['minutes'] = m
            if 'awakePlaying' in sl: out['awakePlaying'] = bool(sl['awakePlaying'])
            if 'mode' in sl:
                if sl['mode'] not in ('black', 'dim', 'off'): return 'Bad sleep mode'
                out['mode'] = sl['mode']
            if 'show' in sl:
                if sl['show'] not in ('nothing', 'clock', 'weather'): return 'Bad sleep screen'
                out['show'] = sl['show']
            if 'clock' in sl:
                if sl['clock'] not in ('mass', 'analog', 'digital'): return 'Bad clock'
                out['clock'] = sl['clock']
            if 'weather' in sl:
                e = str(sl['weather'] or '').strip()
                if e and not WEATHER.match(e): return f'"{e}" is not a weather entity (like weather.home)'
                out['weather'] = e
            out.pop('power', None)   # (before 3 Dec 2026: power on/off, now mode)
            d['sleep'] = out
        if 'ha' in patch:
            ha = patch['ha'] or {}
            if 'server' in ha:
                s = str(ha['server'] or '').strip().rstrip('/')
                if s and not (s.startswith('http://') or s.startswith('https://')):
                    return 'The Home Assistant address should start with http:// or https://'
                if len(s) > 300: return 'That address is too long'
                d['ha']['server'] = s
            if 'token' in ha and (ha['token'] or ha.get('clear')):   # an empty token keeps the saved one
                t = str(ha['token'] or '').strip()
                if len(t) > 4096: return 'That token is too long'
                d['ha']['token'] = t
        if 'volume' in patch:
            v = patch['volume']
            if not isinstance(v, dict): return 'Bad volume settings'
            out = {}
            for pid, a in v.items():
                if not isinstance(pid, str) or not isinstance(a, dict): return 'Bad volume settings'
                if a.get('mode') == 'wharp': out[pid] = {'mode': 'wharp'}; continue   # the room's WHARP remote: volume keys
                if a.get('mode') != 'ir': continue                      # Music Assistant: nothing to keep
                amp = {'mode': 'ir', 'steps': bool(a.get('steps'))}
                for k in ('up', 'down', 'mute'):
                    e = str(a.get(k) or '').strip()
                    if e and not ENTITY.match(e): return f'"{e}" is not a script or button (like script.amp_volume_up)'
                    amp[k] = e
                if not amp['up'] or not amp['down']: return 'An IR amp needs a volume up and a volume down'
                out[pid] = amp
            d['volume'] = out
        if 'radioPresets' in patch and not from_phone:
            d['radioPresets'] = patch['radioPresets']
        if 'pin' in patch:
            pin = str(patch['pin'] or '')
            if pin and not (pin.isdigit() and 4 <= len(pin) <= 8): return 'A PIN is 4 to 8 digits'
            d['pin'] = hash_pin(pin) if pin else None
        self.save()
        return None

    def set_wharp(self, w):
        if not isinstance(w, dict): return 'Bad WHARP settings'
        out = dict(self.data.get('wharp') or DEFAULTS['wharp'])
        for k, dom in (('selector', 'input_select'), ('script', 'script')):
            if k in w:
                e = str(w[k] or '').strip()
                if e and not (ROOM_ENTITY.match(e) and e.split('.')[0] == dom): return f'"{e}" is not {"an Activity Selector (input_select)" if dom == "input_select" else "a script"}'
                out[k] = e
        if 'left' in w:
            if w['left'] not in ('clock', 'stat'): return 'Bad WHARP settings'
            out['left'] = w['left']
        if 'acts' in w:
            acts = w['acts'] or {}
            if not isinstance(acts, dict) or len(acts) > WHARP_MAX_ACTS: return f'Up to {WHARP_MAX_ACTS} activities'
            new = {}
            for name, a in acts.items():
                name = str(name)[:80]
                if not isinstance(a, dict) or a.get('layout') not in WHARP_LAYOUTS: return f'Choose a layout for {name}'
                extras, keys = [], set()
                for x in a.get('extras') or []:
                    if not isinstance(x, dict): return 'Bad extra button'
                    label, key = str(x.get('label') or '').strip()[:24], str(x.get('key') or '').strip()
                    if not label: continue
                    if not WHARP_KEY.match(key): return f'"{key}" is not a WHARP key name (like f12 or red)'
                    if WHARP_RESERVED.match(key): return f'{key} is kept for the Router\'s activity keys'
                    if key in keys: return f'{name}: {key} is used twice'
                    keys.add(key); extras.append({'label': label, 'key': key})
                if len(extras) > WHARP_MAX_EXTRAS: return f'Up to {WHARP_MAX_EXTRAS} extra buttons for each activity'
                # a Music activity's player: picking it plays on that player, and playing on it starts the activity
                pl = a.get('player')
                if pl is not None and (not isinstance(pl, str) or len(pl) > 200): return 'Bad player'
                new[name] = {'layout': a['layout'], 'extras': extras, **({'player': pl} if a['layout'] == 'music' and pl else {})}
            out['acts'] = new
        self.data['wharp'] = out
        return None

    def new_code(self):
        self.code = {'code': secrets.token_urlsafe(9), 'expires': time.time() + CODE_LIFE}
        return self.code

    # a problem report, for the phone (the Help tab's QR code): the display's details, kept here for a while under a code
    # of their own (so it doesn't replace the phone setup's), and readable with it from the network, read-only
    def new_problem(self, text, form):
        self.problem = {'code': secrets.token_urlsafe(9), 'expires': time.time() + CODE_LIFE, 'text': str(text)[:4000], 'form': str(form)[:6000]}
        return self.problem

    def get_problem(self, code):
        r = getattr(self, 'problem', None)
        self.bad = [t for t in self.bad if time.time() - t < 600]
        if len(self.bad) > 30: return None
        if r and code and time.time() < r['expires'] and secrets.compare_digest(str(code), r['code']): return r
        self.bad.append(time.time()); return None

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


class HAError(Exception): pass

# Home Assistant is on the local network: never through a proxy
_ha_open = urllib.request.build_opener(urllib.request.ProxyHandler({})).open


def ha_request(ha, method, path, data=None, timeout=20):
    if not ha.get('server') or not ha.get('token'): raise HAError('Home Assistant is not set up')
    r = urllib.request.Request(ha['server'] + path, method=method, data=None if data is None else json.dumps(data).encode(),
                               headers={'Authorization': 'Bearer ' + ha['token'], 'Content-Type': 'application/json'})
    try:
        with _ha_open(r, timeout=timeout) as resp: return json.loads(resp.read() or b'null')
    except urllib.error.HTTPError as e:
        if e.code == 401: raise HAError('Home Assistant refused the token')
        if e.code == 400: raise HAError('Home Assistant could not run that (is the entity right?)')
        raise HAError(f'Home Assistant said {e.code}')
    except (urllib.error.URLError, OSError) as e:
        raise HAError('Could not reach Home Assistant: ' + str(getattr(e, 'reason', e)))


def screen_power(on):
    """Switch the screen on or off (its power, not just black), with wlopm on a Wayland desktop such as Raspberry Pi
    OS's. MASS's server runs as a user service, outside the desktop, so it finds the desktop's Wayland socket itself.
    Returns None when done, or why not (no wlopm, no desktop): the display then only goes black."""
    tool = shutil.which('wlopm')
    if not tool: return 'wlopm is not installed'
    env = dict(os.environ)
    if not env.get('WAYLAND_DISPLAY'):
        run = env.get('XDG_RUNTIME_DIR') or f'/run/user/{os.getuid()}'
        socks = sorted(p for p in glob.glob(os.path.join(run, 'wayland-*')) if not p.endswith('.lock'))
        if not socks: return 'No Wayland desktop found'
        env['XDG_RUNTIME_DIR'], env['WAYLAND_DISPLAY'] = run, os.path.basename(socks[0])
    try:
        r = subprocess.run([tool, '--on' if on else '--off', '*'], env=env, capture_output=True, timeout=5)
    except (OSError, subprocess.TimeoutExpired) as e: return str(e)
    return None if r.returncode == 0 else (r.stderr.decode(errors='replace').strip() or 'wlopm failed')


class Backlight:
    """The screen's backlight, over HDMI (DDC/CI), with ddcutil: turned right down while the screen sleeps, and back to
    where it was on waking. The picture (black) carries on, so the touch screen stays alive: some screens switch their
    touch off with their power. The level it was at is kept in backlight.txt, in case MASS restarts while dimmed."""
    def __init__(self): self.bus = None

    def run(self, *args):
        tool = shutil.which('ddcutil')
        if not tool: raise HAError('ddcutil is not installed (sudo apt install ddcutil)')
        if self.bus is None:   # which I2C bus the screen is on, once: much quicker than ddcutil finding it every time
            r = subprocess.run([tool, 'detect', '--brief'], capture_output=True, text=True, timeout=20)
            m = re.search(r'/dev/i2c-(\d+)', r.stdout)
            if not m: raise HAError('ddcutil found no screen it can control' + (': ' + r.stderr.strip()[:200] if r.stderr.strip() else ''))
            self.bus = m.group(1)
        r = subprocess.run([tool, '--bus', self.bus, *args], capture_output=True, text=True, timeout=15)
        if r.returncode: raise HAError((r.stderr or r.stdout).strip()[:300] or 'ddcutil failed')
        return r.stdout

    @staticmethod
    def file(): return DIAG['path'].with_name('backlight.txt') if DIAG['path'] else None

    def down(self):
        try:
            m = re.search(r'VCP 10 C (\d+) (\d+)', self.run('getvcp', '10', '--brief'))
            if not m: return 'ddcutil could not read the brightness'
            f = self.file()
            if f and int(m.group(1)) > 0 and not f.exists(): f.write_text(m.group(1))
            self.run('setvcp', '10', '0')
            return None
        except (HAError, OSError, subprocess.TimeoutExpired) as e: return str(e)

    def up(self):
        """Back to the level it was at, if it was turned down: (error or None, whether it was turned down)."""
        f = self.file()
        if not f or not f.exists(): return None, False
        try:
            self.run('setvcp', '10', f.read_text().strip() or '80'); f.unlink()
            return None, True
        except (HAError, OSError, subprocess.TimeoutExpired) as e: return str(e), True


BACKLIGHT = Backlight()


class Waker:
    """While the screen is switched off, the desktop gives a touch to no window, so the display's page never hears it.
    So MASS's server listens to the input devices themselves (/dev/input/event*, which the Pi's user may read as a
    member of the input group): the first touch, click or key switches the screen back on, and tells the display
    (which is waiting on GET /api/screen/wait). It only reads: the touch still goes where it would have gone."""
    EV = struct.Struct('llHHi')          # struct input_event: time (2 longs), type, code, value
    WAKE_TYPES = {1, 2, 3}               # EV_KEY (a key or a finger down), EV_REL (a mouse moved), EV_ABS (a touch moved)
    INPUT = os.environ.get('MASS_INPUT', '/dev/input/event*')   # the tests point this elsewhere

    def __init__(self):
        self.cond = threading.Condition(); self.awake = True; self.stop = None; self.names = {}; self.fresh = True

    def devices(self):
        fds, names, refused = [], {}, []
        for p in sorted(glob.glob(self.INPUT)):
            try: fd = os.open(p, os.O_RDONLY | os.O_NONBLOCK)
            except OSError as e: refused.append(f'{os.path.basename(p)} ({e.strerror})'); continue
            fds.append(fd)
            try: names[fd] = os.path.basename(p) + ' ' + pathlib.Path(f'/sys/class/input/{os.path.basename(p)}/device/name').read_text().strip()
            except OSError: names[fd] = os.path.basename(p)
        self.names = names
        diag_write([f'screen sleep: listening to {len(fds)} input devices: {", ".join(names.values()) or "none"}'
                    + (f'; could not open {", ".join(refused)}' if refused else '')])
        return fds

    def off(self, mode='off'):
        """Switch the screen off and listen for a touch; or (dim) only turn its backlight down. Returns None, or why
        not (it then stays as it is, black)."""
        if mode == 'dim':
            err = BACKLIGHT.down()
            diag_write(['screen sleep: backlight turned down' if not err else f'screen sleep: could not turn the backlight down: {err}'])
            return err
        fds = self.devices()
        if not fds: return 'Cannot read the touch screen to wake it (the user MASS runs as needs to be in the input group)'
        err = screen_power(False)
        if err:
            for fd in fds: os.close(fd)
            diag_write([f'screen sleep: could not switch the screen off: {err}'])
            return err
        diag_write(['screen sleep: screen switched off'])
        with self.cond:
            if self.stop: self.stop.set()
            self.awake = False; stop = self.stop = threading.Event()
        threading.Thread(target=self.watch, args=(fds, stop), daemon=True).start()
        return None

    def watch(self, fds, stop):
        try:
            for fd in fds:                      # what was waiting before the screen went off doesn't count
                try:
                    while os.read(fd, 4096): pass
                except OSError: pass
            while not stop.is_set():
                ready, _, _ = select.select(fds, [], [], 0.5)
                for fd in ready:
                    try: data = os.read(fd, 4096)
                    except OSError: data = b''
                    for i in range(0, len(data) - self.EV.size + 1, self.EV.size):
                        ev = self.EV.unpack_from(data, i)
                        if ev[2] in self.WAKE_TYPES:
                            diag_write([f'screen sleep: woken by {self.names.get(fd, fd)} (event type {ev[2]}, code {ev[3]})'])
                            self.on(); return
        finally:
            for fd in fds:
                try: os.close(fd)
                except OSError: pass

    def on(self):
        """Switch the screen on (a touch, or the display asking) and let a waiting display know."""
        with self.cond:
            if self.stop: self.stop.set(); self.stop = None
            was_off = not self.awake or self.fresh; self.awake = True; self.fresh = False; self.cond.notify_all()   # (fresh: MASS may have restarted with the screen off)
        err, dimmed = BACKLIGHT.up()
        if dimmed: diag_write(['screen sleep: backlight back up' if not err else f'screen sleep: could not turn the backlight back up: {err}'])
        if was_off:
            e2 = screen_power(True)
            diag_write(['screen sleep: screen switched on' if not e2 else f'screen sleep: could not switch the screen on: {e2}'])
            err = err or e2
        return err

    def wait(self, timeout=25):
        """Until the screen is woken (True), or the timeout (False)."""
        with self.cond:
            if self.awake: return True
            self.cond.wait_for(lambda: self.awake, timeout)
            return self.awake


WAKER = Waker()


def ha_ws(ha, commands, timeout=10):
    """Some commands over Home Assistant's websocket API, which has what its REST API doesn't (areas, and which area
    each entity is in). A minimal client: sign in, send each command, return the results in order."""
    u = urlsplit(ha['server']); tls = u.scheme == 'https'
    host, port = u.hostname, u.port or (443 if tls else 80)
    try:
        sock = socket.create_connection((host, port), timeout=timeout)
        if tls: sock = ssl.create_default_context().wrap_socket(sock, server_hostname=host)
        key = base64.b64encode(secrets.token_bytes(16)).decode()
        path = (u.path.rstrip('/') or '') + '/api/websocket'
        sock.sendall((f'GET {path} HTTP/1.1\r\nHost: {u.netloc}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
                      f'Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n').encode())
        buf = b''
        while b'\r\n\r\n' not in buf:
            chunk = sock.recv(4096)
            if not chunk: raise HAError('Home Assistant closed the connection')
            buf += chunk
        head, buf = buf.split(b'\r\n\r\n', 1)
        if b' 101 ' not in head.split(b'\r\n', 1)[0]: raise HAError('Home Assistant did not open its websocket')
        def need(n):
            nonlocal buf
            while len(buf) < n:
                chunk = sock.recv(65536)
                if not chunk: raise HAError('Home Assistant closed the connection')
                buf += chunk
            out, buf = buf[:n], buf[n:]; return out
        def recv():
            msg = b''
            while True:
                b0, b1 = need(2); n = b1 & 127
                if n == 126: n = struct.unpack('>H', need(2))[0]
                elif n == 127: n = struct.unpack('>Q', need(8))[0]
                if b1 & 128: need(4)   # a server doesn't mask, but just in case
                data = need(n); op = b0 & 15
                if op == 8: raise HAError('Home Assistant closed the connection')
                if op in (9, 10): continue   # ping / pong
                msg += data
                if b0 & 128: return json.loads(msg)
        def send(obj):
            data = json.dumps(obj).encode(); n = len(data); mask = secrets.token_bytes(4)
            head = bytes([0x81]) + (bytes([128 | n]) if n < 126 else bytes([128 | 126]) + struct.pack('>H', n) if n < 65536 else bytes([128 | 127]) + struct.pack('>Q', n))
            sock.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))
        if recv().get('type') != 'auth_required': raise HAError('Home Assistant did not ask to sign in')
        send({'type': 'auth', 'access_token': ha['token']})
        if recv().get('type') != 'auth_ok': raise HAError('Home Assistant refused the token')
        out = []
        for i, cmd in enumerate(commands, 1):
            send({'id': i, **cmd})
            while True:
                m = recv()
                if m.get('id') == i and m.get('type') == 'result': break
            if not m.get('success'): raise HAError('Home Assistant could not answer ' + cmd.get('type', ''))
            out.append(m.get('result'))
        sock.close()
        return out
    except (OSError, ValueError, struct.error) as e:
        raise HAError('Could not reach Home Assistant: ' + str(e))


def ha_areas(ha):
    """Areas, and which area each entity is in (its own, or its device's): ([{'id', 'name'}], {entity_id: area_id}).
    None if Home Assistant can't say (the lists then aren't narrowed by area)."""
    try: areas, devices, ents = ha_ws(ha, [{'type': 'config/area_registry/list'}, {'type': 'config/device_registry/list'},
                                            {'type': 'config/entity_registry/list'}])
    except HAError: return None
    dev_area = {d.get('id'): d.get('area_id') for d in devices or []}
    where = {e['entity_id']: e.get('area_id') or dev_area.get(e.get('device_id')) for e in ents or [] if e.get('entity_id')}
    return sorted(({'id': a['area_id'], 'name': a.get('name') or a['area_id']} for a in areas or []), key=lambda a: a['name'].lower()), where


def ha_press(ha, entity, steps=1, by_steps=False):
    """Run an IR amp's entity: a script is called directly (Home Assistant answers when it has finished, which keeps
    the presses from piling up); a button is pressed. by_steps: the script repeats itself `steps` times."""
    if not ENTITY.match(entity or ''): raise HAError('No entity set for that')
    domain, name = entity.split('.', 1)
    if domain == 'script':
        if by_steps: return ha_request(ha, 'POST', f'/api/services/script/{name}', {'steps': steps})
        for _ in range(steps): ha_request(ha, 'POST', f'/api/services/script/{name}', {})
    else:
        for _ in range(steps): ha_request(ha, 'POST', f'/api/services/{domain}/press', {'entity_id': entity})


def ha_entities(ha):
    """The scripts and buttons Home Assistant has, for the phone's lists."""
    states = ha_request(ha, 'GET', '/api/states', timeout=10) or []
    out = [{'id': x['entity_id'], 'name': (x.get('attributes') or {}).get('friendly_name') or x['entity_id']}
           for x in states if isinstance(x, dict) and ENTITY.match(str(x.get('entity_id', '')))]
    return sorted(out, key=lambda x: x['name'].lower())


def ha_states(ha):
    states = ha_request(ha, 'GET', '/api/states', timeout=10) or []
    return [x for x in states if isinstance(x, dict) and ROOM_ENTITY.match(str(x.get('entity_id', '')))]


def room_entities(ha):
    """What the phone can choose from for the Room page: by part."""
    out = {part: [] for part in ROOM_PARTS}
    for x in ha_states(ha):
        e = x['entity_id']; dom = e.split('.')[0]
        for part, domains in ROOM_PARTS.items():
            if dom in domains:
                out[part].append({'id': e, 'name': (x.get('attributes') or {}).get('friendly_name') or e})
    for part in out: out[part].sort(key=lambda x: x['name'].lower())
    got = ha_areas(ha)
    if got:   # which area each is in, so the phone can narrow the lists to the room's own
        areas, where = got
        for part in out:
            for x in out[part]: x['area'] = where.get(x['id'])
        used = {x['area'] for part in out for x in out[part]}
        out['areas'] = [a for a in areas if a['id'] in used]
    return out


def room_state(ha, room):
    """The chosen entities' states, with the attributes the Room page uses."""
    want = [e for part in ROOM_PARTS for e in (room.get(part) or [])]
    if not want: return {}
    got = {x['entity_id']: x for x in ha_states(ha)}
    out = {}
    for e in want:
        x = got.get(e)
        if not x: out[e] = {'state': 'unavailable', 'attributes': {}}; continue
        a = x.get('attributes') or {}
        out[e] = {'state': x.get('state'), 'attributes': {k: a[k] for k in ROOM_ATTRS if k in a}}
    return out


def room_act(ha, room, data):
    """Run one of the allowed services on one of the room's entities: {'entity', 'service', 'data'}"""
    e = str(data.get('entity') or ''); service = str(data.get('service') or '')
    if e not in [x for part in ROOM_PARTS for x in (room.get(part) or [])]: raise HAError('That is not one of the room\'s')
    dom = e.split('.')[0]
    allowed = ROOM_SERVICES.get(dom, {}).get(service)
    if allowed is None: raise HAError('That can\'t be done to it')
    body = {'entity_id': e}
    for k, typ in allowed.items():
        v = (data.get('data') or {}).get(k)
        if v is None: continue
        try: v = typ(v)
        except (TypeError, ValueError): raise HAError('Bad value')
        if k == 'brightness_pct' or k == 'position': v = max(0, min(100, v))
        if k == 'temperature' and not (0 <= v <= 40): raise HAError('Bad temperature')
        if k == 'hvac_mode' and v not in ('off', 'heat', 'auto', 'heat_cool', 'cool', 'dry', 'fan_only'): raise HAError('Bad mode')
        body[k] = v
    ha_request(ha, 'POST', f'/api/services/{dom}/{service}', body)


def languages():
    """The translations there are: {code: its own name for itself}, from lang/*.json (English is built in). A draft
    (\"_draft\": true, such as an AI draft no one who speaks it has checked yet) says so after its name."""
    out = {}
    for p in sorted((ROOT / 'lang').glob('*.json')):
        if p.stem == 'template' or not re.match(r'^[a-z]{2,3}(-[A-Za-z]{2,4})?$', p.stem): continue
        try:
            d = json.loads(p.read_text(encoding='utf-8'))
            out[p.stem] = str(d.get('_language') or p.stem)[:40] + (' (draft)' if d.get('_draft') else '')
        except (OSError, ValueError): pass
    return out


def wharp_ready(w):
    return bool(w and w.get('selector') and w.get('script'))


def wharp_state(ha, w):
    """The Activity Selector's activities and the one that is on: {'options', 'state', 'off'} (off: the Off option's name)."""
    if not wharp_ready(w): raise HAError('The WHARP remote is not set up')
    x = ha_request(ha, 'GET', f"/api/states/{w['selector']}", timeout=10) or {}
    opts = [str(o) for o in (x.get('attributes') or {}).get('options') or []]
    off = next((o for o in opts if o.strip().lower() == 'off'), None)
    return {'options': opts, 'state': x.get('state'), 'off': off}


def wharp_key(ha, w, key):
    """Press a WHARP key through the room's Send Key script (its Default remote name is the room's Router). Home Assistant
    answers once the script has run, so presses don't pile up."""
    if not wharp_ready(w): raise HAError('The WHARP remote is not set up')
    allowed = WHARP_KEYS | {x['key'] for a in (w.get('acts') or {}).values() for x in a.get('extras') or []}
    if key not in allowed: raise HAError('That key is not on the Sources page')
    ha_request(ha, 'POST', f"/api/services/script/{w['script'].split('.', 1)[1]}", {'key': key})


def wharp_source(ha, w, option):
    """Choose an activity: set the Activity Selector, and WHARP's Start (or Off) Activity does the rest."""
    st = wharp_state(ha, w)
    if option not in st['options']: raise HAError('That is not one of the activities')
    ha_request(ha, 'POST', '/api/services/input_select/select_option', {'entity_id': w['selector'], 'option': option})


def weather_entities(ha):
    """Home Assistant's weather entities (Met.no's weather.forecast_home, say), for the sleeping screen's weather."""
    states = ha_request(ha, 'GET', '/api/states', timeout=10) or []
    out = [{'id': x['entity_id'], 'name': (x.get('attributes') or {}).get('friendly_name') or x['entity_id']}
           for x in states if isinstance(x, dict) and WEATHER.match(str(x.get('entity_id', '')))]
    return sorted(out, key=lambda x: x['name'].lower())


def weather_state(ha, e):
    """The weather now, and today's high and low if Home Assistant has a daily forecast, for the sleeping screen."""
    if not WEATHER.match(e or ''): raise HAError('No weather chosen')
    x = ha_request(ha, 'GET', '/api/states/' + e, timeout=10) or {}
    a = x.get('attributes') or {}
    out = {'condition': x.get('state'), 'temperature': a.get('temperature'), 'unit': a.get('temperature_unit') or '°'}
    try:
        r = ha_request(ha, 'POST', '/api/services/weather/get_forecasts?return_response', {'entity_id': e, 'type': 'daily'}, timeout=10) or {}
        day = (((r.get('service_response') or {}).get(e) or {}).get('forecast') or [None])[0]
        if day: out.update({'high': day.get('temperature'), 'low': day.get('templow')})
    except HAError: pass   # (no daily forecast: just the weather now)
    return out


def wharp_entities(ha):
    """What the phone can choose from for the WHARP remote: Activity Selectors (dropdown helpers, with their options) and
    scripts (WHARP's own first)."""
    sel, scr = [], []
    for x in ha_states(ha):
        e = x['entity_id']; a = x.get('attributes') or {}; name = a.get('friendly_name') or e
        if e.startswith('input_select.'): sel.append({'id': e, 'name': name, 'options': [str(o) for o in a.get('options') or []]})
        elif e.startswith('script.'): scr.append({'id': e, 'name': name})
    wh = lambda x: (0 if 'wharp' in (x['id'] + x['name']).lower() else 1, x['name'].lower())
    return {'selectors': sorted(sel, key=wh), 'scripts': sorted(scr, key=wh)}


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
PUBLIC = ('/setup', '/setup/', '/setup/index.html', '/api/setup', '/report', '/setup/report.html', '/api/problem')
# never served as files, to anyone
PRIVATE_FILES = ('settings.json', 'settings.tmp', 'diag.log', 'backlight.txt', 'update.json', 'update.tmp', 'update.selftest.json', 'update.night')
DIAG_MAX = 256 * 1024     # diag.log is cut back to its newer half past this
DIAG = {'path': None}      # diag.log, beside settings.json (set at start)


def diag_write(lines):
    """Notes for working out problems, in diag.log: the display's, and the server's own."""
    p = DIAG['path']
    if not p: return
    try:
        with open(p, 'a', encoding='utf-8') as f:
            for x in lines: f.write(time.strftime('%Y-%m-%d %H:%M:%S ') + str(x).replace('\n', ' ') + '\n')
        if p.stat().st_size > DIAG_MAX:
            keep = p.read_bytes()[-DIAG_MAX // 2:]; p.write_bytes(keep[keep.find(b'\n') + 1:])
    except OSError: pass


class Handler(http.server.SimpleHTTPRequestHandler):
    store = None
    port = 8000
    amp_lock = threading.Lock()     # one call to Home Assistant at a time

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
        if path == '/report': self.path = '/setup/report.html'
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
        if path == '/api/room/act':                   # the Room page: waits for Home Assistant, so not under the lock
            if not self.local(): return self.refuse()
            with s.lock: ha, room = dict(s.data['ha']), dict(s.data.get('room') or {})
            try: room_act(ha, room, data)
            except HAError as e: return self.send_json({'error': str(e)}, 502)
            return self.send_json({'ok': True})
        if path in ('/api/wharp/key', '/api/wharp/source'):   # the Sources page: a key through WHARP, or an activity
            if not self.local(): return self.refuse()
            with s.lock: ha, w = dict(s.data['ha']), dict(s.data.get('wharp') or {})
            try:
                if path == '/api/wharp/key': wharp_key(ha, w, str(data.get('key') or ''))
                else: wharp_source(ha, w, str(data.get('option') or ''))
            except HAError as e: return self.send_json({'error': str(e)}, 502)
            return self.send_json({'ok': True})
        if path == '/api/screen':                     # the screen's power, for sleep: the display only
            if not self.local(): return self.refuse()
            err = WAKER.on() if data.get('on') else WAKER.off(data.get('mode') if data.get('mode') in ('dim', 'off') else 'off')
            return self.send_json({'ok': not err, 'error': err})
        if path in ('/api/update', '/api/setup/update'):   # MASS's own updates: check now, update, go back (updates.py)
            if path == '/api/update' and not self.local(): return self.refuse()
            if path == '/api/setup/update':
                with s.lock: ok = s.check_code(self.code_from(q))
                if not ok: return self.send_json({'error': 'This setup link has expired. Scan the QR code on the display again.'}, 401)
            act = data.get('action')
            if act == 'check':
                err = UPDATER.check()
                if UPDATER.system and UPDATER.system.status().get('installed'): UPDATER.system.start('check')   # the OS and player too
            elif act == 'update': err = UPDATER.update(restart_soon)
            elif act == 'back': err = UPDATER.back(restart_soon)
            elif act == 'pull': err = UPDATER.pull(restart_soon)     # a copy following dev: bring it up to date
            elif act == 'follow': err = UPDATER.follow(data.get('branch'), restart_soon)   # the developer option: dev, or back to main
            elif act in ('os-upgrade', 'player-update', 'reboot', 'system-check'):   # Raspberry Pi OS and the player (pi/mass-system)
                err = UPDATER.system.start({'os-upgrade': 'upgrade', 'player-update': 'sendspin', 'reboot': 'reboot', 'system-check': 'check'}[act])
            else: return self.send_json({'error': 'Unknown action'}, 400)
            st = UPDATER.status()
            return self.send_json({**st, 'error': err} if err else {**st, 'ok': True}, 200)
        if path in ('/api/amp', '/api/setup/amp'):    # these wait for Home Assistant, so not under the settings lock
            if path == '/api/amp' and not self.local(): return self.refuse()
            if path == '/api/setup/amp':
                with s.lock: ok = s.check_code(self.code_from(q))
                if not ok: return self.send_json({'error': 'This setup link has expired. Scan the QR code on the display again.'}, 401)
            return self.amp(data)
        with s.lock:
            if path == '/api/setup':
                if not s.check_code(self.code_from(q)): return self.send_json({'error': 'This setup link has expired. Scan the QR code on the display again.'}, 401)
                err = s.update(data, from_phone=True)
                return self.send_json({'error': err}, 400) if err else self.send_json({**s.for_phone(), 'updateStatus': UPDATER.status()})
            if not self.local(): return self.refuse()
            if path == '/api/settings':
                err = s.update(data, from_phone=False)
                return self.send_json({'error': err}, 400) if err else self.send_json(s.for_display())
            if path == '/api/report':      # the display says which players there are, and whether it is connected
                s.report = {'players': data.get('players') or [], 'status': data.get('status'), 'at': time.time()}
                if data.get('version'): UPDATER.display_says(str(data['version']), str(data.get('build') or '') or None)
                return self.send_json({'rev': s.rev})
            if path == '/api/diag':        # the display's notes on what Music Assistant told it, for working out problems
                diag_write([str(x)[:2000] for x in (data.get('lines') or [])[:50]])
                return self.send_json({'ok': True})
            if path == '/api/problem-code':   # the Help tab: the details, for the phone to copy into a report
                form = str(data.get('form') or '')
                if form and not form.startswith('https://github.com/MrEcosse/MASS/issues/new'): return self.send_json({'error': 'Bad form'}, 400)
                r = s.new_problem(data.get('text') or '', form)
                return self.send_json({'url': f"http://{lan_address()}:{self.port}/report?k={r['code']}", 'expires': r['expires']})
            if path == '/api/pair':
                c = s.new_code()
                return self.send_json({'code': c['code'], 'url': f"http://{lan_address()}:{self.port}/setup?k={c['code']}",
                                       'expires': c['expires']})
            if path == '/api/pin':
                return self.send_json({'ok': pin_ok(s.data.get('pin'), data.get('pin'))})
        return self.send_json({'error': 'Not found'}, 404)

    def amp(self, data):
        """Volume up / down / mute on a player's IR amp: {'player', 'action': 'up'|'down'|'mute', 'steps'}"""
        s = self.store
        with s.lock:
            ha = dict(s.data['ha']); amp = (s.data.get('volume') or {}).get(str(data.get('player') or ''))
            w = dict(s.data.get('wharp') or {})
        action = data.get('action')
        if amp and amp.get('mode') == 'wharp':   # the room's WHARP remote looks after the amp: its volume keys
            if action not in ('up', 'down', 'mute'): return self.send_json({'error': 'Unknown action'}, 400)
            try: steps = 1 if action == 'mute' else max(1, min(MAX_STEPS, int(data.get('steps') or 1)))
            except (TypeError, ValueError): steps = 1
            if not self.amp_lock.acquire(timeout=30): return self.send_json({'error': 'Home Assistant is busy'}, 503)
            try:
                for _ in range(steps): wharp_key(ha, w, {'up': 'volume_up', 'down': 'volume_down', 'mute': 'mute'}[action])
            except HAError as e: return self.send_json({'error': str(e)}, 502)
            finally: self.amp_lock.release()
            return self.send_json({'ok': True})
        if not amp or action not in ('up', 'down', 'mute'): return self.send_json({'error': 'That player has no IR amp set up'}, 400)
        if action == 'mute' and not amp.get('mute'): return self.send_json({'error': 'No mute is set up for this amp'}, 400)
        try: steps = max(1, min(MAX_STEPS, int(data.get('steps') or 1)))
        except (TypeError, ValueError): steps = 1
        if action == 'mute': steps = 1
        if not self.amp_lock.acquire(timeout=30): return self.send_json({'error': 'Home Assistant is busy'}, 503)
        try: ha_press(ha, amp.get(action), steps, amp.get('steps') and action != 'mute')
        except HAError as e: return self.send_json({'error': str(e)}, 502)
        finally: self.amp_lock.release()
        return self.send_json({'ok': True})

    def code_from(self, q):
        return (q.get('k') or [None])[0] or self.headers.get('X-Mass-Code')

    def api_get(self, path, q):
        s = self.store
        if path == '/api/screen/wait':                # the display, asleep, waits here for a touch (not under the lock)
            if not self.local(): return self.refuse()
            return self.send_json({'awake': WAKER.wait()})
        with s.lock:
            if path == '/api/setup':
                if not s.check_code(self.code_from(q)): return self.send_json({'error': 'This setup link has expired. Scan the QR code on the display again.'}, 401)
                return self.send_json({**s.for_phone(), 'updateStatus': UPDATER.status()})
            if path == '/api/problem':
                r = s.get_problem(self.code_from(q))
                if not r: return self.send_json({'error': 'This link has expired. Scan the QR code on the display again.'}, 401)
                return self.send_json({'text': r['text'], 'form': r['form']})
            if path == '/api/setup/ha':
                if not s.check_code(self.code_from(q)): return self.send_json({'error': 'This setup link has expired. Scan the QR code on the display again.'}, 401)
                ha = dict(s.data['ha'])
            elif not self.local(): return self.refuse()
            elif path == '/api/room/state': ha, room = dict(s.data['ha']), dict(s.data.get('room') or {})
            elif path == '/api/wharp/state': ha, w = dict(s.data['ha']), dict(s.data.get('wharp') or {})
            elif path == '/api/weather': ha, wx = dict(s.data['ha']), (s.data.get('sleep') or {}).get('weather') or ''
            elif path == '/api/settings': return self.send_json(s.for_display())
            elif path == '/api/rev':   # (and which version the server is on: after an update, the display reloads)
                up = UPDATER.status()
                news = (up.get('pull') or {}).get('behind')   # on dev: new changes there count as an update, for the gear's dot
                return self.send_json({'rev': s.rev, 'version': up['version'], 'build': UPDATER.build, 'update': up['available'] and up['latest']['version'] or (news and up['branch']), 'busy': up['busy'],
                                       'restart': bool((up.get('system') or {}).get('reboot'))})
            elif path == '/api/update': return self.send_json(UPDATER.status())
            elif path == '/api/details':   # for a problem report (the Help tab's QR code): nothing that identifies the home
                sl, w = s.data.get('sleep') or {}, s.data.get('wharp') or {}
                return self.send_json({'version': UPDATER.version, 'branch': UPDATER.branch(), 'build': UPDATER.build, 'date': UPDATER.build_date,
                                       'device': updates.System.machine()['device'], **updates.System.details(),
                                       'uses': {'ha': bool(s.data['ha'].get('server')), 'room': bool((s.data.get('room') or {}).get('title') or (s.data.get('room') or {}).get('scenes')),
                                                'wharp': bool(w.get('selector')), 'pin': bool(s.data.get('pin')), 'lang': s.data.get('lang') or 'en',
                                                'sleep': sl.get('mode'), 'players': len((s.data.get('players') or {}).get('allowed') or [])}})
            else: return self.send_json({'error': 'Not found'}, 404)
        if path == '/api/room/state':
            try: return self.send_json({'ok': True, 'states': room_state(ha, room)})
            except HAError as e: return self.send_json({'ok': False, 'error': str(e)})
        if path == '/api/wharp/state':
            try: return self.send_json({'ok': True, **wharp_state(ha, w)})
            except HAError as e: return self.send_json({'ok': False, 'error': str(e)})
        if path == '/api/weather':
            try: return self.send_json({'ok': True, **weather_state(ha, wx)})
            except HAError as e: return self.send_json({'ok': False, 'error': str(e)})
        # /api/setup/ha: does Home Assistant answer, and which scripts and buttons does it have (outside the lock: it waits);
        # with ?room=1, also what the Room page can have
        try:
            out = {'ok': True, 'entities': ha_entities(ha)}
            if (q.get('room') or [''])[0]: out['room'] = room_entities(ha)
            if (q.get('wharp') or [''])[0]: out['wharp'] = wharp_entities(ha)
            if (q.get('weather') or [''])[0]: out['weather'] = weather_entities(ha)
            return self.send_json(out)
        except HAError as e: return self.send_json({'ok': False, 'error': str(e)})


UPDATER = None


def restart_soon():
    """Start MASS's server again in place (same process, so systemd and the port are kept), once this reply has gone."""
    def go():
        time.sleep(0.8)
        os.execv(sys.executable, [sys.executable] + sys.argv)
    threading.Thread(target=go, daemon=True).start()


def selftest(settings):
    """serve.py --selftest: start once on a spare port, answer a request, and stop: whether this version works here."""
    store = Store(settings)   # (only read: nothing is saved)
    global UPDATER
    UPDATER = updates.Updater(ROOT, pathlib.Path(settings).with_name('update.selftest.json'), lambda: False)
    Handler.store, Handler.port = store, 0
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]
    for path in ('/api/rev', '/index.html', '/core/app.js'):
        with urllib.request.urlopen(f'http://127.0.0.1:{port}{path}', timeout=10) as r:
            if r.status != 200: raise SystemExit(f'{path}: {r.status}')
    server.shutdown()
    print('MASS', UPDATER.version, 'works')


def main():
    ap = argparse.ArgumentParser(description='MASS server')
    ap.add_argument('port', nargs='?', type=int, default=8000)
    ap.add_argument('--local-only', action='store_true', help='only this computer (no phone setup)')
    ap.add_argument('--settings', default=str(ROOT / 'settings.json'), help='where to keep the settings')
    ap.add_argument('--reset-pin', action='store_true', help='remove the settings PIN and exit')
    ap.add_argument('--selftest', action='store_true', help='start once, answer a request, and exit (used before an update)')
    ap.add_argument('--auto-updates', choices=('on', 'off'), help='install updates by themselves overnight (MASS, Raspberry Pi OS, the player), and exit')
    a = ap.parse_args()
    if a.selftest: return selftest(a.settings)
    store = Store(a.settings)
    DIAG['path'] = pathlib.Path(store.path).with_name('diag.log')
    if a.reset_pin:
        store.data['pin'] = None; store.save(); print('MASS: the settings PIN has been removed.'); return
    if a.auto_updates:   # (pi/install.sh asks, and sets it with this)
        on = a.auto_updates == 'on'
        store.data['updates'] = {'check': on or bool((store.data.get('updates') or {}).get('check')), 'auto': {'mass': on, 'os': on, 'sendspin': on}}
        store.save(); print('MASS: updates by themselves overnight:', a.auto_updates); return
    Handler.store, Handler.port = store, a.port
    global UPDATER
    UPDATER = updates.Updater(ROOT, pathlib.Path(store.path).with_name('update.json'),
                              lambda: (store.data.get('updates') or {}).get('check'), diag_write,
                              auto=lambda: (store.data.get('updates') or {}).get('auto'), system=updates.System(ROOT))
    UPDATER.restart_fn = restart_soon
    UPDATER.run()
    server = http.server.ThreadingHTTPServer(('127.0.0.1' if a.local_only else '0.0.0.0', a.port),
                                             functools.partial(Handler, directory=str(ROOT)))
    print(f'MASS: http://localhost:{a.port}/  (Ctrl+C to stop)')
    if not a.local_only: print(f'      phone setup is reachable at http://{lan_address()}:{a.port}/setup with the code the display shows')
    try: server.serve_forever()
    except KeyboardInterrupt: pass


if __name__ == '__main__':
    main()
