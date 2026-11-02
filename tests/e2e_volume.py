"""End-to-end tests of volume and mute: mute through Music Assistant on each screen, then an IR amp through Home Assistant.
Start the mock first (python3 tests/mock_ma.py 8097), then: python3 tests/e2e_volume.py 8097
(it starts MASS's own server, serve.py, on port 9311 and a pretend Home Assistant, tests/mock_ha.py, on port 9312)"""
import asyncio, json, pathlib, subprocess, sys, tempfile, time, urllib.request
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
MA = 'http://127.0.0.1:' + (sys.argv[1] if len(sys.argv) > 1 else '8097')
PORT, HA_PORT = 9311, 9312
APP, HA = f'http://127.0.0.1:{PORT}/', f'http://127.0.0.1:{HA_PORT}'
tmp = tempfile.mkdtemp()
(pathlib.Path(tmp) / 'settings.json').write_text(json.dumps({'ma': {'server': MA, 'token': 'testtoken'}, 'player': 'player1',
    'ha': {'server': HA, 'token': 'hatoken'}}))
ha = subprocess.Popen([sys.executable, str(ROOT / 'tests' / 'mock_ha.py'), str(HA_PORT)])
srv = subprocess.Popen([sys.executable, str(ROOT / 'serve.py'), str(PORT), '--settings', tmp + '/settings.json'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
def post(url, body): return json.load(urllib.request.urlopen(urllib.request.Request(url, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})))
def log(): return json.load(urllib.request.urlopen(MA + '/_test/log'))
def mutes(): return [a['muted'] for c, a in log() if c == 'players/cmd/volume_mute']
def calls(): return [c['path'].rsplit('/', 1)[-1] for c in json.load(urllib.request.urlopen(HA + '/_calls'))]
def ha_reset(): post(HA + '/_reset', {})
ok = True
def check(label, cond, extra=''):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + label, extra)

async def centre(pg, sel):
    b = await pg.locator(sel).bounding_box(); return b['x'] + b['width'] / 2, b['y'] + b['height'] / 2

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width': 2560, 'height': 720})
        errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)))
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' and '404' not in m.text else None)
        await pg.goto(APP + '?browse=60'); await pg.wait_for_selector('.shelf.active .book'); await pg.wait_for_timeout(1500)

        # ---- mute through Music Assistant ----
        await pg.locator('.shelf.active .book').nth(3).click(); await pg.wait_for_timeout(1500)
        V = '.shelf.active .book.open .vol'
        check('the CD shelf: the speaker and the slider (no - and +)', await pg.is_visible(V + ' .v-mute') and await pg.is_visible(V + ' input') and not await pg.is_visible(V + ' .v-step'))
        await pg.click(V + ' .v-mute'); await pg.wait_for_timeout(700)
        check('tapping the speaker mutes the player in Music Assistant', mutes()[-1:] == [True], mutes())
        check('the speaker shows it is muted', await pg.evaluate(f"document.querySelector('{V}').classList.contains('muted')") and await pg.is_visible(V + ' .i-off'))
        await pg.click(V + ' .v-mute'); await pg.wait_for_timeout(700)
        check('tapping it again unmutes', mutes()[-1:] == [False] and not await pg.evaluate(f"document.querySelector('{V}').classList.contains('muted')"), mutes())
        # the cassette deck: "Level" is the mute button
        await pg.click('#modes button[data-m=playlists]'); await pg.wait_for_timeout(1500)
        await pg.click('.deck-view.active .dk-mute'); await pg.wait_for_timeout(700)
        lbl = await pg.text_content('.deck-view.active .dk-mute')
        check('the cassette deck: tapping Level mutes, and it says MUTED', mutes()[-1:] == [True] and lbl == 'Muted', (mutes(), lbl))
        await pg.click('.deck-view.active .dk-mute'); await pg.wait_for_timeout(700)
        check('and again unmutes', mutes()[-1:] == [False] and await pg.text_content('.deck-view.active .dk-mute') == 'Level')
        # the radio: a tap on the volume knob mutes; turning it still sets the level
        await pg.click('#modes button[data-m=radio]'); await pg.wait_for_timeout(1500)
        R = '.dial-view.active'
        x, y = await centre(pg, R + ' .kv .kn')
        await pg.mouse.click(x, y); await pg.wait_for_timeout(700)
        dim = await pg.evaluate(f"[document.querySelector('{R}').classList.contains('muted'), document.querySelector('{R} .kv em').textContent]")
        check('the radio: a tap on the volume knob mutes, and the dial dims', mutes()[-1:] == [True] and dim == [True, 'Muted'], (mutes(), dim))
        await pg.mouse.click(x, y); await pg.wait_for_timeout(700)
        check('another tap unmutes', mutes()[-1:] == [False])
        n = len([1 for c, a in log() if c == 'players/cmd/volume_set'])
        await pg.mouse.move(x, y); await pg.mouse.down(); await pg.mouse.move(x + 60, y, steps=6); await pg.mouse.up(); await pg.wait_for_timeout(500)
        check('turning the knob still sets the level (and does not mute)', len([1 for c, a in log() if c == 'players/cmd/volume_set']) > n and mutes()[-1:] == [False])

        # ---- an IR amp for this player ----
        post(APP + 'api/settings', {'volume': {'player1': {'mode': 'ir', 'up': 'script.amp_volume_up', 'down': 'script.amp_volume_down', 'mute': 'script.amp_mute'}}})
        await pg.wait_for_timeout(4000)
        ha_reset(); sets = len([1 for c, a in log() if c == 'players/cmd/volume_set'])
        lbl = await pg.text_content(R + ' .kv em')
        check('the radio follows the phone: the knob shows no level with an IR amp', lbl == 'Volume', lbl)
        await pg.mouse.move(x, y); await pg.mouse.down(); await pg.mouse.move(x + 56, y, steps=8); await pg.wait_for_timeout(900); await pg.mouse.up()
        await pg.wait_for_timeout(1200)
        c = calls()
        check('turning the knob: a step for every 15 degrees (56 px = 45 degrees = 3 ups)', c == ['amp_volume_up'] * 3, c)
        ha_reset()
        await pg.mouse.move(x, y); await pg.mouse.down(); await pg.mouse.move(x - 40, y, steps=8); await pg.mouse.up(); await pg.wait_for_timeout(1000)
        check('turning it back turns the amp down', calls() == ['amp_volume_down'] * 2, calls())
        ha_reset(); await pg.mouse.click(x, y); await pg.wait_for_timeout(700)
        check('a tap on the knob presses the amp\'s mute', calls() == ['amp_mute'] and mutes()[-1:] == [False], calls())
        check('nothing is sent to Music Assistant\'s volume with an IR amp', len([1 for c, a in log() if c == 'players/cmd/volume_set']) == sets)
        # the CD shelf: - and +, press and hold
        await pg.click('#modes button[data-m=albums]'); await pg.wait_for_timeout(1200)
        if not await pg.locator('.shelf.active .book.open').count(): await pg.locator('.shelf.active .book').nth(3).click(); await pg.wait_for_timeout(1500)
        check('the CD shelf: - and + and the mute toggle, no slider', await pg.is_visible(V + ' .v-step') and not await pg.is_visible(V + ' input') and await pg.is_visible(V + ' .v-mute'))
        ha_reset(); await pg.click(V + ' [data-vstep="1"]'); await pg.wait_for_timeout(600)
        check('a tap on + is one step up', calls() == ['amp_volume_up'], calls())
        ha_reset()
        x2, y2 = await centre(pg, V + ' [data-vstep="-1"]')
        await pg.mouse.move(x2, y2); await pg.mouse.down(); await pg.wait_for_timeout(2000); await pg.mouse.up()
        held = len(calls()); await pg.wait_for_timeout(1500); after = len(calls())
        check('holding - keeps turning it down, quicker after the first', held >= 6 and set(calls()) == {'amp_volume_down'}, calls())
        check('letting go stops it within a step', after - held <= 1, (held, after))
        ha_reset(); await pg.click(V + ' .v-mute'); await pg.wait_for_timeout(600)
        check('the speaker presses the amp\'s mute', calls() == ['amp_mute'], calls())
        # the cassette deck: a spring-loaded lever
        await pg.click('#modes button[data-m=playlists]'); await pg.wait_for_timeout(1200)
        D = '.deck-view.active .dk-vol'
        check('the cassette deck: the lever rests in the middle', await pg.evaluate(f"document.querySelector('{D}').classList.contains('jog') && document.querySelector('{D} input').value") == '50')
        ha_reset()
        bx = await pg.locator(D + ' input').bounding_box()
        await pg.mouse.move(bx['x'] + bx['width'] / 2, bx['y'] + bx['height'] / 2); await pg.mouse.down()
        await pg.mouse.move(bx['x'] + bx['width'] - 4, bx['y'] + bx['height'] / 2, steps=5); await pg.wait_for_timeout(1500)
        await pg.mouse.up(); await pg.wait_for_timeout(1200)
        c = calls(); back = await pg.input_value(D + ' input')
        check('pushing the lever right turns the amp up, and it springs back', len(c) >= 4 and set(c) == {'amp_volume_up'} and back == '50', (c, back))
        # back to Music Assistant
        post(APP + 'api/settings', {'volume': {}})
        await pg.wait_for_timeout(4000)
        check('back on Music Assistant: the slider again', not await pg.evaluate(f"document.querySelector('{D}').classList.contains('jog')"))
        check('no errors', not errs, errs)
        await b.close()

try: asyncio.run(main())
finally: srv.terminate(); ha.terminate()
print('ALL OK' if ok else 'SOME FAILED')
