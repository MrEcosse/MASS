"""Screen sleep: black (and the screen switched off) after a while without a touch; a touch only wakes it; it stays awake
while music plays and wakes when music starts. A pretend wlopm stands in for switching the screen off.
Start the mock first (python3 tests/mock_ma.py 8097), then: python3 tests/e2e_sleep.py 8097
(it starts serve.py on port 9331)"""
import asyncio, json, os, pathlib, stat, struct, subprocess, sys, tempfile, time, urllib.request
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
MA = 'http://127.0.0.1:' + (sys.argv[1] if len(sys.argv) > 1 else '8097')
PORT = 9331
APP = f'http://127.0.0.1:{PORT}/'
tmp = pathlib.Path(tempfile.mkdtemp())
(tmp / 'settings.json').write_text(json.dumps({'ma': {'server': MA, 'token': 'testtoken'}, 'player': 'player1'}))
# a pretend wlopm that writes down what it was asked, and a pretend Wayland desktop for it
(tmp / 'bin').mkdir(); (tmp / 'run').mkdir(); (tmp / 'run' / 'wayland-0').write_text('')
w = tmp / 'bin' / 'wlopm'; w.write_text(f'#!/bin/sh\necho "$WAYLAND_DISPLAY $@" >> {tmp}/wlopm.log\n'); w.chmod(w.stat().st_mode | stat.S_IEXEC)
# a pretend touch screen: a pipe standing in for /dev/input/event0 (kept open for writing, so it never reads as ended)
(tmp / 'input').mkdir(); TOUCH = tmp / 'input' / 'event0'; os.mkfifo(TOUCH); touch_fd = os.open(TOUCH, os.O_RDWR)
def finger():   # a finger on the screen: EV_KEY BTN_TOUCH 1, as an input_event
    os.write(touch_fd, struct.pack('llHHi', 0, 0, 1, 0x14a, 1) + struct.pack('llHHi', 0, 0, 0, 0, 0))
env = dict(os.environ, PATH=f"{tmp / 'bin'}:{os.environ['PATH']}", XDG_RUNTIME_DIR=str(tmp / 'run'), MASS_INPUT=str(tmp / 'input' / 'event*')); env.pop('WAYLAND_DISPLAY', None)
srv = subprocess.Popen([sys.executable, str(ROOT / 'serve.py'), str(PORT), '--settings', str(tmp / 'settings.json')], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
def wl():
    try: return (tmp / 'wlopm.log').read_text().split('\n')[:-1]
    except FileNotFoundError: return []
def post(url, body): return json.load(urllib.request.urlopen(urllib.request.Request(url, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})))
def hit(path): return urllib.request.urlopen(MA + path).read()
ok = True
def check(label, cond, extra=''):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + label, extra)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 2560, 'height': 720})
        errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)))
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' and '404' not in m.text else None)
        code = post(APP + 'api/pair', {})['code']
        check('the phone sets the sleep time', post(APP + f'api/setup?k={code}', {'sleep': {'minutes': 10, 'awakePlaying': True, 'power': True}})['sleep'] == {'minutes': 10, 'awakePlaying': True, 'power': True})
        try: post(APP + f'api/setup?k={code}', {'sleep': {'minutes': 999}}); bad = False
        except urllib.error.HTTPError as e: bad = e.code == 400
        check('  a silly sleep time is refused', bad)
        await pg.goto(APP + '?sleep=3&browse=600'); await pg.wait_for_selector('.shelf.active .book'); await pg.wait_for_timeout(500)
        if await pg.evaluate('MASS.player.playing'): await pg.evaluate("MASS.stop()")   # the mock may still be playing from another test
        check('at the start the screen is switched on (in case it was left off)', 'wayland-0 --on *' in wl(), wl())
        asleep = lambda: pg.evaluate("document.body.dataset.asleep === 'on'")
        await pg.wait_for_timeout(4500)
        check('untouched for the sleep time: asleep, black', await asleep() and await pg.evaluate("getComputedStyle(document.getElementById('sleep')).pointerEvents") == 'auto')
        await pg.wait_for_timeout(1800)
        check('  and the screen is switched off (wlopm, on the desktop\'s Wayland socket)', wl()[-1:] == ['wayland-0 --off *'], wl())
        # switched off, the desktop gives a touch to no window: serve.py hears it on the touch screen itself
        await pg.wait_for_timeout(3000)
        check('  switched off, it waits (nothing woke it)', await asleep() and wl()[-1:] == ['wayland-0 --off *'], wl())
        finger(); await pg.wait_for_timeout(800)
        check('a touch on the switched-off screen, heard by serve.py: the screen comes on and the page wakes', not await asleep() and wl()[-1:] == ['wayland-0 --on *'], wl())
        check('  and only wakes it: nothing is taken out', await pg.evaluate("MASS.views.get('albums').open") == -1)
        dl = (tmp / 'diag.log').read_text()
        check('  diag.log says what happened', 'listening to 1 input devices: event0' in dl and 'screen switched off' in dl
              and 'woken by event0 (event type 1, code 330)' in dl and 'screen switched on' in dl, dl[-600:])
        # a touch that does reach the page (the screen only black, or a set-up that delivers it) wakes it too
        await pg.wait_for_timeout(5500); check('asleep again', await asleep())
        await pg.locator('.shelf.active .book').nth(4).click(force=True); await pg.wait_for_timeout(800)
        check('a touch the page hears wakes it too', not await asleep() and wl()[-1:] == ['wayland-0 --on *'], wl())
        check('  and only wakes it: the album touched is not taken out', await pg.evaluate("MASS.views.get('albums').open") == -1)
        await pg.wait_for_timeout(5500)
        await pg.keyboard.press('ArrowRight'); await pg.wait_for_timeout(600)
        check('a key wakes it', not await asleep())
        await pg.locator('.shelf.active .book').nth(4).click(); await pg.wait_for_timeout(1200)
        check('  the next touch works as usual', await pg.evaluate("MASS.views.get('albums').open") == 4)
        await pg.evaluate("MASS.views.get('albums').closeOpen(false)")
        # music playing: it stays awake
        hit('/_test/play?i=2'); await pg.wait_for_timeout(5500)
        check('while music plays it stays awake', not await asleep() and await pg.evaluate('MASS.player.playing'))
        await pg.evaluate("MASS.stop()"); await pg.wait_for_timeout(5000)
        check('music stopped: it sleeps', await asleep())
        hit('/_test/play?i=3'); await pg.wait_for_timeout(1500)
        check('music started (from a phone) wakes it', not await asleep())
        # without the screen switched off: black only
        post(APP + f'api/setup?k={code}', {'sleep': {'power': False, 'awakePlaying': False}}); await pg.wait_for_timeout(3500)
        n = len(wl()); await pg.wait_for_timeout(5000)
        check('with Switch off unticked: black, and the screen left on; and it sleeps while music plays when told to', await asleep() and len(wl()) == n, wl()[n:])
        await pg.mouse.click(1200, 300); await pg.wait_for_timeout(400)
        check('  a touch wakes it', not await asleep())

        # no input device MASS can read: the screen isn't switched off (it couldn't be woken), only black
        srv.terminate(); srv.wait()
        env2 = dict(env, MASS_INPUT=str(tmp / 'nothing' / 'event*'))
        s2 = subprocess.Popen([sys.executable, str(ROOT / 'serve.py'), str(PORT), '--settings', str(tmp / 'settings.json')], env=env2, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            time.sleep(1); post(APP + f'api/setup?k={post(APP + "api/pair", {})["code"]}', {'sleep': {'power': True, 'awakePlaying': False}})
            await pg.goto(APP + '?sleep=3&browse=600'); await pg.wait_for_selector('.shelf.active .book'); n = len(wl())
            await pg.wait_for_timeout(7000)
            check('no touch screen MASS can read: asleep, black, but the screen left on', await asleep() and '--off' not in ' '.join(wl()[n:]), wl()[n:])
            await pg.mouse.click(1200, 300); await pg.wait_for_timeout(400)
            check('  and a touch wakes it', not await asleep())
        finally: s2.terminate()
        check('no errors', not errs, errs)
        await b.close()

try: asyncio.run(main())
finally: srv.terminate()
print('ALL OK' if ok else 'SOME FAILED')
