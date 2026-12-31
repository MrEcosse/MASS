"""End-to-end tests of the Sources page: MASS as a WHARP remote, through MASS's server and a pretend Home Assistant
(an Activity Selector and a WHARP - Send Key script). Set up from the phone; opened from the remote icon.
Start the mock first (python3 tests/mock_ma.py 8097), then: python3 tests/e2e_sources.py 8097 [folder for pictures]
(it starts serve.py on port 9331 and tests/mock_ha.py on port 9332)"""
import asyncio, json, pathlib, subprocess, sys, tempfile, time, urllib.request
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
MA = 'http://127.0.0.1:' + (sys.argv[1] if len(sys.argv) > 1 else '8097')
PORT, HA_PORT = 9331, 9332
APP, HA = f'http://127.0.0.1:{PORT}/', f'http://127.0.0.1:{HA_PORT}'
SHOTS = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else None
tmp = tempfile.mkdtemp()
(pathlib.Path(tmp) / 'settings.json').write_text(json.dumps({'ma': {'server': MA, 'token': 'testtoken'}, 'player': 'player1',
    'ha': {'server': HA, 'token': 'hatoken'}}))
ha = subprocess.Popen([sys.executable, str(ROOT / 'tests' / 'mock_ha.py'), str(HA_PORT)])
srv = subprocess.Popen([sys.executable, str(ROOT / 'serve.py'), str(PORT), '--settings', tmp + '/settings.json'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
def post(url, body): return json.load(urllib.request.urlopen(urllib.request.Request(url, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})))
def calls(): return [(c['path'][len('/api/services/'):], c['data']) for c in json.load(urllib.request.urlopen(HA + '/_calls'))]
def keys(): return [d['key'] for p, d in calls() if p.startswith('script/wharp')]
def ha_reset(): post(HA + '/_reset', {})
CODE = post(APP + 'api/pair', {})['code']
def phone(patch): return post(APP + f'api/setup?k={CODE}', patch)
WHARP = {'selector': 'input_select.wharp_activity', 'script': 'script.wharp_send_key_lounge', 'left': 'clock',
         'acts': {'TV': {'layout': 'tv', 'extras': [{'label': 'Live TV', 'key': 'f12'}, {'label': 'Netflix', 'key': 'f11'}, {'label': 'BBC iPlayer', 'key': 'f10'}, {'label': 'HDMI 2 · Fire TV', 'key': 'f9'}, {'label': 'YouTube', 'key': 'red'}]},
                  'Fire TV': {'layout': 'box', 'extras': [{'label': 'Netflix', 'key': 'f12'}, {'label': 'BBC iPlayer', 'key': 'f11'}, {'label': 'YouTube', 'key': 'f10'}, {'label': 'Prime Video', 'key': 'f9'}, {'label': 'Disney+', 'key': 'f8'}]},
                  'Play a CD': {'layout': 'disc'}, 'Vinyl': {'layout': 'volume'}, 'Music': {'layout': 'music'}}}
ok = True
def check(label, cond, extra=''):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + label, extra)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width': 2560, 'height': 720})
        errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)))
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' and '404' not in m.text else None)
        await pg.goto(APP + '?browse=60'); await pg.wait_for_selector('.shelf.active .book'); await pg.wait_for_timeout(1500)
        check('no WHARP remote set up: no remote icon', await pg.locator('#sourcesBtn').is_hidden())

        phone({'wharp': WHARP, 'room': {'title': 'Living Room', 'climate': ['climate.living_room'], 'switches': [], 'covers': [],
                                        'scenes': ['scene.evening', 'scene.movie_night', 'script.goodnight']}})
        await pg.wait_for_timeout(4000)
        check('set up on the phone: the remote icon appears, before the Room icon (hidden: with both, one button)', await pg.locator('#sourcesBtn').is_visible()
              and await pg.locator('#roomBtn').is_hidden()
              and await pg.evaluate("document.getElementById('sourcesBtn').nextElementSibling.id") == 'roomBtn')
        await pg.locator('#sourcesBtn').click(); await pg.wait_for_timeout(1500)
        S = '#sources'
        check('the icon opens the Sources page', await pg.locator(S).is_visible() and await pg.evaluate("document.body.dataset.sources") == 'on')
        names = await pg.locator(f'{S} .sr-pb b').all_inner_texts()
        check('a button for each of the Activity Selector\'s activities, Off last', [n.upper() for n in names] == ['TV', 'FIRE TV', 'PLAY A CD', 'VINYL', 'MUSIC', 'OFF'], names)
        check('off: the plate says to choose a source, and nothing is lit', 'CHOOSE A SOURCE' in (await pg.locator(f'{S} .sr-ctl').inner_text()).upper()
              and await pg.locator(f'{S} .sr-pb.lit').count() == 0)
        check('the clock (the room\'s name on its face) and the scenes', await pg.locator(f'{S} .sr-clock').count() == 1
              and 'LIVING ROOM' in await pg.locator(f'{S} .sr-clock').inner_html() and await pg.locator(f'{S} .sr-scenes .rm-pb').count() == 3)
        if SHOTS: await pg.screenshot(path=str(SHOTS / 'sources-off.png'))

        ha_reset()
        await pg.locator(f'{S} .sr-pb[data-o="TV"]').click(); await pg.wait_for_timeout(500)
        check('a source button sets the Activity Selector', ('input_select/select_option', {'entity_id': 'input_select.wharp_activity', 'option': 'TV'}) in calls(), calls())
        check('...lights at once, and the drum turns', await pg.locator(f'{S} .sr-pb.lit').get_attribute('data-o') == 'TV'
              and await pg.evaluate("!!getComputedStyle(document.querySelector('.sr-drum')).transform"))
        await pg.wait_for_timeout(2500)
        ang = await pg.evaluate("MASS.sources.ang")
        check('...and settles with TV in the window', abs(ang % 360) < .5, ang)
        ctl = (await pg.locator(f'{S} .sr-ctl').inner_text()).upper()
        check('Smart TV: volume, the channel rocker, the D-pad, menu/home/back/guide and the TV\'s apps',
              all(x in ctl for x in ('MUTE', 'CH', 'OK', 'MENU', 'HOME', 'GUIDE', 'INPUTS AND APPS ON THE TV', 'NETFLIX'))
              and await pg.locator(f'{S} .sr-a').count() == 4)
        if SHOTS: await pg.screenshot(path=str(SHOTS / 'sources-tv.png'))
        box = await pg.locator(f'{S} .sr-plate').bounding_box()
        check('the plate stands clear of the skirting board', box['y'] + box['height'] < 600, box)

        ha_reset()
        for sel in ('[data-k=ok]', '.sr-a.up', '[data-k=channel_down]', '[data-k=guide]', '.sr-app:has-text("Netflix")', '[data-k=mute]'):
            await pg.locator(f'{S} {sel}').click(); await pg.wait_for_timeout(250)
        check('each control presses its WHARP key through the Send Key script', keys() == ['ok', 'up', 'channel_down', 'guide', 'f11', 'mute'], keys())
        lit = await pg.locator(f'{S} .sr-mute.on').count(); await pg.wait_for_timeout(1000)
        check('mute flashes its lamp, which then goes out (the amp\'s mute state isn\'t known)', lit == 1 and await pg.locator(f'{S} .sr-mute.on').count() == 0)
        ha_reset()
        vol = pg.locator(f'{S} [data-k=volume_up]'); vb = await vol.bounding_box()
        await pg.mouse.move(vb['x'] + vb['width'] / 2, vb['y'] + vb['height'] / 2); await pg.mouse.down(); await pg.wait_for_timeout(1400); await pg.mouse.up()
        n = len(keys()); await pg.wait_for_timeout(800)
        check('holding volume up repeats it, and letting go stops it', n >= 4 and keys() == ['volume_up'] * len(keys()) and len(keys()) <= n + 1, keys())

        post(HA + '/_set', {'entity_id': 'input_select.wharp_activity', 'state': 'Fire TV'}); await pg.wait_for_timeout(3500)
        check('the room\'s remote chose Fire TV: the page follows', await pg.locator(f'{S} .sr-pb.lit').get_attribute('data-o') == 'Fire TV'
              and 'APPS ON FIRE TV' in (await pg.locator(f'{S} .sr-ctl').inner_text()).upper())
        if SHOTS: await pg.screenshot(path=str(SHOTS / 'sources-fire.png'))
        ha_reset()
        await pg.locator(f'{S} [data-k=play_pause]').click(); await pg.locator(f'{S} [data-k=back]').click(); await pg.wait_for_timeout(400)
        check('Streaming box: transport keys', keys() == ['play_pause', 'back'], keys())

        await pg.locator(f'{S} .sr-pb[data-o="Play a CD"]').click(); await pg.wait_for_timeout(2500)
        ctl = (await pg.locator(f'{S} .sr-ctl').inner_text()).upper()
        check('Disc player: transport with stop and eject', 'EJECT' in ctl and 'STOP' in ctl and await pg.locator(f'{S} .sr-apps').count() == 0)
        if SHOTS: await pg.screenshot(path=str(SHOTS / 'sources-cd.png'))
        await pg.locator(f'{S} .sr-pb[data-o="Vinyl"]').click(); await pg.wait_for_timeout(2500)
        check('Volume only: the turntable\'s plate', 'ON THE TURNTABLE' in (await pg.locator(f'{S} .sr-ctl').inner_text()).upper())
        if SHOTS: await pg.screenshot(path=str(SHOTS / 'sources-vinyl.png'))

        ha_reset()
        await pg.locator(f'{S} .sr-scenes .rm-pb[data-id="scene.movie_night"]').click(); await pg.wait_for_timeout(400)
        check('a scene button turns the scene on', ('scene/turn_on', {'entity_id': 'scene.movie_night'}) in calls(), calls())

        await pg.locator(f'{S} .sr-pb[data-o="Music"]').click(); await pg.wait_for_timeout(3200)
        check('Music: chooses the activity, then back to the shelves', await pg.locator(S).is_hidden()
              and json.load(urllib.request.urlopen(APP + 'api/wharp/state'))['state'] == 'Music')

        phone({'wharp': {**WHARP, 'left': 'stat'}}); await pg.wait_for_timeout(4000)
        await pg.locator('#sourcesBtn').click(); await pg.wait_for_timeout(2500)
        check('the thermostat instead of the clock, reading the room\'s', await pg.locator(f'{S} .sr-stat').count() == 1
              and (await pg.locator(f'{S} .sr-now').text_content()) == '20.5°')
        await pg.locator(f'{S} .sr-stat').click(); await pg.wait_for_timeout(800)
        check('tapping it opens the Room page (where it is set)', await pg.locator('#room').is_visible() and await pg.locator(S).is_hidden())
        await pg.locator('#sourcesBtn').click(); await pg.wait_for_timeout(800)
        check('...and the remote icon brings the Sources page back over it', await pg.locator(S).is_visible() and await pg.locator('#room').is_hidden())
        await pg.locator('#modes button').first.click(); await pg.wait_for_timeout(600)
        check('a section tab closes it', await pg.locator(S).is_hidden())

        phone({'volume': {'player1': {'mode': 'wharp'}}}); await pg.wait_for_timeout(4000)
        ha_reset()
        from_shelf = await pg.evaluate("import('./core/amp.js').then(m => { m.step(1); return m.irMode(); })"); await pg.wait_for_timeout(600)
        check('the shelf\'s volume can go through WHARP too', from_shelf and keys() == ['volume_up'], keys())

        # ---- the phone: Home Assistant set up → WHARP remote ----
        phone({'wharp': {'selector': '', 'script': '', 'acts': {}}, 'volume': {}})
        ph = await b.new_page(viewport={'width': 400, 'height': 860}, device_scale_factor=2)
        ph.on('pageerror', lambda e: errs.append('PHONE ' + str(e)))
        await ph.goto(APP + f'setup?k={CODE}#wharp'); await ph.wait_for_timeout(2500)
        check('phone: the WHARP page suggests WHARP\'s selector and script', await ph.locator('#wharp-sel').input_value() == 'input_select.wharp_activity'
              and await ph.locator('#wharp-script').input_value() == 'script.wharp_send_key_lounge')
        layouts = await ph.eval_on_selector_all('#wharp-acts [data-layout]', 'els => els.map(e => e.closest("[data-act]").dataset.act + "=" + e.value)')
        check('phone: an activity for each option but Off, its layout guessed from its name', layouts == ['TV=tv', 'Fire TV=box', 'Play a CD=disc', 'Vinyl=volume', 'Music=music'], layouts)
        add = ph.locator('[data-addfor="TV"]')
        for n in ('Live TV', 'Netflix', 'BBC iPlayer'): await add.fill(n); await add.press('Enter'); await ph.wait_for_timeout(150)
        await ph.locator('[data-act="Fire TV"] [data-addfor]').fill('YouTube'); await ph.locator('[data-act="Fire TV"] [data-add]').click()
        note = await ph.locator('[data-act="TV"] p.status').inner_text()
        check('phone: extra buttons get spare keys from f12 down, and it says what to map', 'f12, f11 and f10' in note, note)
        ph.once('dialog', lambda d: asyncio.ensure_future(d.accept('red')))
        await ph.locator('[data-act="TV"] [data-key="0"]').click(); await ph.wait_for_timeout(300)
        await ph.locator('[data-act="Vinyl"] [data-layout]').select_option('volume')
        await ph.locator('label:has([name=wharp-left][value=stat])').click()
        if SHOTS: await ph.screenshot(path=str(SHOTS / 'phone-wharp.png'), full_page=True)
        await ph.locator('#save-wharp').click(); await ph.wait_for_timeout(800)
        w = json.load(urllib.request.urlopen(APP + 'api/settings'))['wharp']
        check('phone: saved', w['selector'] == 'input_select.wharp_activity' and w['left'] == 'stat'
              and w['acts']['TV']['extras'] == [{'label': 'Live TV', 'key': 'red'}, {'label': 'Netflix', 'key': 'f11'}, {'label': 'BBC iPlayer', 'key': 'f10'}]
              and w['acts']['Fire TV']['extras'] == [{'label': 'YouTube', 'key': 'f12'}], w)
        await ph.goto(APP + f'setup?k={CODE}#volume'); await ph.wait_for_timeout(2500)
        opts = await ph.eval_on_selector_all('.vp [data-mode] option', 'els => els.map(e => e.value)')
        check('phone: with WHARP, a player\'s volume can go through WHARP (and IR amp isn\'t offered)', 'wharp' in opts and 'ir' not in opts, opts)
        await ph.locator('.vp [data-mode]').first.select_option('wharp'); await ph.locator('#save-volume').click(); await ph.wait_for_timeout(800)
        check('phone: saved as WHARP volume', 'wharp' in [a.get('mode') for a in json.load(urllib.request.urlopen(APP + 'api/settings'))['volume'].values()])
        await ph.goto(APP + f'setup?k={CODE}#ha'); await ph.wait_for_timeout(2500)
        sm = await ph.locator('#wharp-sum').inner_text()
        check('phone: the Home Assistant page sums it up', '5 sources' in sm and 'Volume goes through WHARP' in sm, sm)
        if SHOTS: await ph.screenshot(path=str(SHOTS / 'phone-ha.png'), full_page=True)
        await ph.close()

        phone({'wharp': {'selector': '', 'script': ''}}); await pg.wait_for_timeout(4000)
        check('WHARP taken away on the phone: no icon', await pg.locator('#sourcesBtn').is_hidden())
        check('no errors in the page', not errs, errs)
        await b.close()

try: asyncio.run(main())
finally: srv.terminate(); ha.terminate()
print('ALL OK' if ok else 'SOME FAILED')
