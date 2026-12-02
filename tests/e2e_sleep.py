"""Screen sleep: black (and the screen switched off) after a while without a touch; a touch only wakes it; it stays awake
while music plays and wakes when music starts. A pretend wlopm stands in for switching the screen off.
Start the mock first (python3 tests/mock_ma.py 8097), then: python3 tests/e2e_sleep.py 8097
(it starts serve.py on port 9331)"""
import asyncio, json, os, pathlib, stat, subprocess, sys, tempfile, time, urllib.request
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
env = dict(os.environ, PATH=f"{tmp / 'bin'}:{os.environ['PATH']}", XDG_RUNTIME_DIR=str(tmp / 'run')); env.pop('WAYLAND_DISPLAY', None)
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
        await pg.locator('.shelf.active .book').nth(4).click(force=True); await pg.wait_for_timeout(800)
        check('a touch wakes it', not await asleep() and wl()[-1:] == ['wayland-0 --on *'], wl())
        check('  and only wakes it: the album touched is not taken out', await pg.evaluate("MASS.views.get('albums').open") == -1)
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
        check('no errors', not errs, errs)
        await b.close()

try: asyncio.run(main())
finally: srv.terminate()
print('ALL OK' if ok else 'SOME FAILED')
