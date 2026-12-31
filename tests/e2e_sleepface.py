"""End-to-end tests of the sleeping screen's clock and weather: each clock (MASS, analog, digital) with Home Assistant's
weather, set on the phone; not drawn when the screen is switched off, nor when Nothing is chosen.
Start the mock first (python3 tests/mock_ma.py 8097), then: python3 tests/e2e_sleepface.py 8097
(it starts serve.py on port 9381 and tests/mock_ha.py on port 9382)"""
import asyncio, json, pathlib, subprocess, sys, tempfile, time, urllib.request
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
PORT, HA_PORT = 9381, 9382; APP, HA = f'http://127.0.0.1:{PORT}/', f'http://127.0.0.1:{HA_PORT}'
MA = 'http://127.0.0.1:' + (sys.argv[1] if len(sys.argv) > 1 else '8097')
tmp = tempfile.mkdtemp()
(pathlib.Path(tmp) / 'settings.json').write_text(json.dumps({'ma': {'server': MA, 'token': 'testtoken'}, 'player': 'player1', 'ha': {'server': HA, 'token': 'hatoken'}}))
ha = subprocess.Popen([sys.executable, str(ROOT / 'tests' / 'mock_ha.py'), str(HA_PORT)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
srv = subprocess.Popen([sys.executable, str(ROOT / 'serve.py'), str(PORT), '--settings', tmp + '/settings.json'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
def post(u, b): return json.load(urllib.request.urlopen(urllib.request.Request(u, data=json.dumps(b).encode(), headers={'Content-Type': 'application/json'})))
CODE = post(APP + 'api/pair', {})['code']
def phone(sl): return post(APP + f'api/setup?k={CODE}', {'sleep': {'minutes': 0, **sl}})
ok = True
def check(label, cond, extra=''):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + label, extra)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 2560, 'height': 720})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        async def asleep():
            await pg.goto(APP + '?browse=60&sleep=3'); await pg.wait_for_selector('.shelf.active .book'); await pg.wait_for_timeout(6500)
        try: post(APP + f'api/setup?k={CODE}', {'sleep': {'show': 'bad'}}); bad = False
        except urllib.error.HTTPError: bad = True
        check('the phone can\'t set a sleeping screen MASS doesn\'t have', bad)
        r = phone({'mode': 'black', 'show': 'weather', 'clock': 'mass', 'weather': 'weather.forecast_home'})
        check('the phone sets the clock and the weather', r['sleep']['show'] == 'weather' and r['sleep']['weather'] == 'weather.forecast_home')
        await asleep()
        check('MASS clock: the brass clock on the sleeping screen', await pg.locator('#sleep.on .sf-mass .sr-clock').count() == 1)
        wx = await pg.locator('#sleep .sf-wx').inner_text()
        check('...with the weather: the temperature, the sky, and today\'s high and low', '12°' in wx and 'PARTLY CLOUDY' in wx.upper() and '13°' in wx and '6°' in wx, wx)
        box = await pg.locator('#sleep .sf-box').bounding_box()
        check('...and all of it on the screen', box['x'] >= 0 and box['y'] >= 0 and box['x'] + box['width'] <= 2560 and box['y'] + box['height'] <= 720, box)
        phone({'clock': 'analog'}); await asleep()
        check('Analog: the plain clock, with the date', await pg.locator('#sleep .sf-analog .sf-h').count() == 1 and len(await pg.locator('#sleep .sf-date').inner_text()) > 5)
        phone({'clock': 'digital', 'show': 'clock'}); await asleep()
        t = await pg.locator('#sleep .sf-time').inner_text()
        check('Digital, the time only: the time, and no weather', ':' in t and await pg.locator('#sleep .sf-wx').count() == 0, t)
        await pg.mouse.click(1280, 360); await pg.wait_for_timeout(800)
        check('a touch wakes it, and the clock goes', await pg.evaluate("!document.body.dataset.asleep") and await pg.locator('#sleep .sf-box').count() == 0)
        phone({'mode': 'off'}); await asleep()
        check('switched off: no clock (there is nothing to see)', await pg.locator('#sleep .sf-box').count() == 0)
        phone({'mode': 'black', 'show': 'nothing'}); await asleep()
        check('Nothing: just black', await pg.locator('#sleep .sf-box').count() == 0)
        check('no page errors', not errs, errs)
        await b.close()
try: asyncio.run(main())
finally:
    srv.terminate(); ha.terminate()
print('ALL OK' if ok else 'SOME FAILED'); sys.exit(0 if ok else 1)
