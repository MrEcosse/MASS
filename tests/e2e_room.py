"""End-to-end tests of the Room page: heating, lights and switches, scenes and scripts, curtains and blinds, through
MASS's server and a pretend Home Assistant. Set up from the phone; opened from the switch icon beside the gear.
Start the mock first (python3 tests/mock_ma.py 8097), then: python3 tests/e2e_room.py 8097
(it starts serve.py on port 9321 and tests/mock_ha.py on port 9322)"""
import asyncio, json, pathlib, subprocess, sys, tempfile, time, urllib.request
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
MA = 'http://127.0.0.1:' + (sys.argv[1] if len(sys.argv) > 1 else '8097')
PORT, HA_PORT = 9321, 9322
APP, HA = f'http://127.0.0.1:{PORT}/', f'http://127.0.0.1:{HA_PORT}'
SHOTS = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else None
tmp = tempfile.mkdtemp()
(pathlib.Path(tmp) / 'settings.json').write_text(json.dumps({'ma': {'server': MA, 'token': 'testtoken'}, 'player': 'player1',
    'ha': {'server': HA, 'token': 'hatoken'}}))
ha = subprocess.Popen([sys.executable, str(ROOT / 'tests' / 'mock_ha.py'), str(HA_PORT)])
srv = subprocess.Popen([sys.executable, str(ROOT / 'serve.py'), str(PORT), '--settings', tmp + '/settings.json'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
def post(url, body): return json.load(urllib.request.urlopen(urllib.request.Request(url, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})))
def calls(): return [(c['path'][len('/api/services/'):], {k: v for k, v in c['data'].items() if k != 'entity_id'}, c['data'].get('entity_id')) for c in json.load(urllib.request.urlopen(HA + '/_calls'))]
def ha_reset(): post(HA + '/_reset', {})
CODE = post(APP + 'api/pair', {})['code']
def phone(patch): return post(APP + f'api/setup?k={CODE}', patch)
ROOM = {'title': 'Living Room', 'climate': ['climate.living_room'],
        'switches': ['light.living_room_ceiling', 'light.living_room_lamps', 'switch.shelf_leds', 'input_boolean.fire_glow', 'fan.living_room'],
        'scenes': ['scene.evening', 'scene.movie_night', 'script.goodnight', 'scene.reading', 'scene.all_off'], 'covers': ['cover.bay_curtains', 'cover.side_blind']}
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
        check('nothing chosen for the room: no switch icon', await pg.locator('#roomBtn').is_hidden())

        phone({'room': ROOM}); await pg.wait_for_timeout(4000)   # the display follows the phone's settings
        check('set up on the phone: the switch icon appears beside the gear', await pg.locator('#roomBtn').is_visible()
              and await pg.evaluate("document.getElementById('roomBtn').nextElementSibling.id") == 'gear')
        await pg.locator('#roomBtn').click(); await pg.wait_for_timeout(1500)
        check('the icon opens the Room page', await pg.locator('#room').is_visible() and await pg.evaluate("document.body.dataset.room") == 'on')
        H = '#room .rm-heat'
        check('heating: the room\'s temperature and the set point', (await pg.text_content(H + ' .rm-now')) == '20.5°' and (await pg.text_content(H + ' .rm-set')) == 'SET 21.0°')
        check('  heating now: the flame is lit, the lever on HEAT', await pg.locator(H + '.firing.on').count() == 1)
        check('lights and switches: five plates, a dimmer for the lamps', await pg.locator('#room .rm-slot').count() == 5
              and await pg.locator('#room .rm-slot[data-kind=dim]').count() == 1)
        check('  named without the room\'s name', 'Ceiling' == (await pg.text_content('.rm-slot[data-id="light.living_room_ceiling"] .rm-eng'))
              and 'Lamps · 60%' == (await pg.text_content('.rm-slot[data-id="light.living_room_lamps"] .rm-eng')))
        check('scenes and scripts: five buttons', await pg.locator('#room .rm-pb').count() == 5)
        check('curtains (drag) and a blind (buttons)', await pg.locator('.rm-win[data-kind=cp]').count() == 1 and await pg.locator('.rm-win[data-kind=b] .rm-btns3 i').count() == 3)
        check('  the curtains say how open they are', (await pg.text_content('.rm-win[data-id="cover.bay_curtains"] .rm-wn span')) == '60% open')
        # a shorter name, given on the phone
        phone({'room': {**ROOM, 'names': {'light.living_room_ceiling': 'Big light'}}}); await pg.wait_for_timeout(4000)
        check('a name given on the phone is used instead', (await pg.text_content('.rm-slot[data-id="light.living_room_ceiling"] .rm-eng')) == 'Big light')
        # nothing overlaps and everything is on the wall
        boxes = await pg.evaluate("""() => [...document.querySelectorAll('#room .rm-sec')].map(e => { const r = e.getBoundingClientRect(); return [e.className, r.left, r.right, r.top, r.bottom]; })""")
        boxes = await pg.evaluate("""() => [...document.querySelectorAll('#room .rm-sec')].map(e => { const r = e.getBoundingClientRect(),
            b = Math.max(...[...e.querySelectorAll('*')].map(c => c.getBoundingClientRect().bottom)); return [e.className, r.left, r.right, r.top, b]; })""")
        skirt = await pg.evaluate("document.querySelector('#room .rm-skirt').getBoundingClientRect().top")
        inside = all(l >= 0 and r <= 2560 and t >= 0 and bt <= skirt for _, l, r, t, bt in boxes)
        apart = all(boxes[i][2] <= boxes[i + 1][1] for i in range(len(boxes) - 1))
        check('the parts are side by side, above the skirting board, heating left and windows right', inside and apart and 'rm-heat' in boxes[0][0] and 'rm-wins' in boxes[-1][0], boxes)
        if SHOTS: await pg.screenshot(path=str(SHOTS / 'room.png'))

        ha_reset()
        await pg.locator('.rm-slot[data-id="light.living_room_ceiling"] .rm-pl').click(); await pg.wait_for_timeout(300)
        check('a switch plate toggles the light, and shows it at once', await pg.locator('.rm-slot[data-id="light.living_room_ceiling"].on').count() == 0)
        await pg.locator('.rm-slot[data-id="switch.shelf_leds"] .rm-pl').click(); await pg.wait_for_timeout(1200)
        check('  Home Assistant is asked', calls() == [('light/toggle', {}, 'light.living_room_ceiling'), ('switch/toggle', {}, 'switch.shelf_leds')], calls())
        check('  and the plates follow its state', await pg.locator('.rm-slot[data-id="switch.shelf_leds"].on').count() == 1)

        ha_reset()
        k = await pg.locator('.rm-slot[data-id="light.living_room_lamps"] .rm-dim').bounding_box(); cx, cy = k['x'] + k['width'] / 2, k['y'] + k['height'] / 2
        await pg.mouse.move(cx, cy); await pg.mouse.down(); await pg.mouse.move(cx + 40, cy - 30, steps=6); await pg.mouse.up(); await pg.wait_for_timeout(1200)
        c = calls()
        check('a dimmer\'s knob, turned, sets the brightness', len(c) == 1 and c[0][0] == 'light/turn_on' and c[0][1]['brightness_pct'] > 60, c)
        ha_reset()
        await pg.mouse.click(cx, cy); await pg.wait_for_timeout(1200)
        check('  and tapped, turns it off', calls() == [('light/toggle', {}, 'light.living_room_lamps')], calls())

        ha_reset()
        await pg.locator(H + ' .rm-hsw').click(); await pg.wait_for_timeout(1200)
        check('the OFF…HEAT plate turns the heating off', calls() == [('climate/set_hvac_mode', {'hvac_mode': 'off'}, 'climate.living_room')], calls())
        check('  the lever moves to OFF and the flame goes out', await pg.locator(H + '.on').count() == 0 and await pg.locator(H + '.firing').count() == 0)
        await pg.locator(H + ' .rm-hsw').click(); await pg.wait_for_timeout(1200)
        check('  and back on', calls()[-1] == ('climate/set_hvac_mode', {'hvac_mode': 'heat'}, 'climate.living_room') and await pg.locator(H + '.on').count() == 1)
        ha_reset()
        d = await pg.locator(H + ' .rm-dial').bounding_box(); dx, dy, r = d['x'] + d['width'] / 2, d['y'] + d['height'] / 2, d['width'] * .42
        await pg.mouse.move(dx + r * .5, dy - r * .86); await pg.mouse.down()          # at about 22.2 degrees
        await pg.mouse.move(dx - r * .5, dy - r * .86, steps=8)                            # 17.8: rounded to half a degree, 18
        mid = await pg.text_content(H + ' .rm-set'); await pg.mouse.up(); await pg.wait_for_timeout(1200)
        c = calls()
        check('turning the ring shows the set point as it moves', mid == 'SET 18.0°', mid)
        check('  and sets it when let go', c == [('climate/set_temperature', {'temperature': 18.0}, 'climate.living_room')], c)

        ha_reset()
        await pg.locator('.rm-pb[data-id="scene.movie_night"]').click(); await pg.wait_for_timeout(200)
        check('a scene button lights while pressed', await pg.locator('.rm-pb[data-id="scene.movie_night"].lit').count() == 1)
        await pg.wait_for_timeout(1000)
        check('  and runs the scene', calls() == [('scene/turn_on', {}, 'scene.movie_night')], calls())
        post(HA + '/_set', {'entity_id': 'script.goodnight', 'state': 'on'}); await pg.wait_for_timeout(2800)
        check('a script that is running is lit', await pg.locator('.rm-pb[data-id="script.goodnight"].lit').count() == 1
              and 'running' in await pg.text_content('.rm-pb[data-id="script.goodnight"] small'))

        ha_reset()
        await pg.locator('.rm-win[data-id="cover.side_blind"] [data-cv=close]').click(); await pg.wait_for_timeout(1200)
        check('the blind\'s ▼ closes it', calls() == [('cover/close_cover', {}, 'cover.side_blind')] and 'closed' in await pg.text_content('.rm-win[data-id="cover.side_blind"] .rm-wn span'), calls())
        ha_reset()
        f = await pg.locator('.rm-win[data-id="cover.bay_curtains"] .rm-frame').bounding_box()
        await pg.mouse.move(f['x'] + f['width'] * .3, f['y'] + 200); await pg.mouse.down(); await pg.mouse.move(f['x'] + f['width'] * .3 - 40, f['y'] + 200, steps=6); await pg.mouse.up()
        await pg.wait_for_timeout(1200); c = calls()
        check('drawing the curtains back opens them further', len(c) == 1 and c[0][0] == 'cover/set_cover_position' and c[0][1]['position'] > 60, c)

        # a cover whose motor runs the other way, ticked Reversed on the phone
        post(HA + '/_set', {'entity_id': 'cover.bay_curtains', 'state': 'open', 'attributes': {'current_position': 70}})
        post(HA + '/_set', {'entity_id': 'cover.side_blind', 'state': 'open'})
        phone({'room': {**ROOM, 'inverted': ['cover.bay_curtains', 'cover.side_blind']}}); await pg.wait_for_timeout(4000)
        span = lambda e: pg.text_content(f'.rm-win[data-id="{e}"] .rm-wn span')
        check('reversed: what Home Assistant calls open shows closed', await span('cover.side_blind') == 'closed' and await span('cover.bay_curtains') == '30% open',
              (await span('cover.side_blind'), await span('cover.bay_curtains')))
        ha_reset()
        await pg.locator('.rm-win[data-id="cover.side_blind"] [data-cv=open]').click(); await pg.wait_for_timeout(1200)
        check('  and ▲ (open) sends close', calls() == [('cover/close_cover', {}, 'cover.side_blind')], calls())
        ha_reset()
        await pg.mouse.move(f['x'] + f['width'] * .3, f['y'] + 200); await pg.mouse.down(); await pg.mouse.move(f['x'] + f['width'] * .3 - 40, f['y'] + 200, steps=6); await pg.mouse.up()
        await pg.wait_for_timeout(1200); c = calls()
        check('  drawing reversed curtains back sends the position turned round', len(c) == 1 and c[0][1]['position'] < 70, c)   # shown 30% open, opened further: Home Assistant's 70 goes down
        phone({'room': ROOM}); await pg.wait_for_timeout(4000)

        # someone at the wall switch: the page follows
        post(HA + '/_set', {'entity_id': 'input_boolean.fire_glow', 'state': 'off'}); post(HA + '/_set', {'entity_id': 'climate.living_room', 'attributes': {'current_temperature': 19}})
        await pg.wait_for_timeout(2800)
        check('a change made elsewhere shows within a couple of seconds', await pg.locator('.rm-slot[data-id="input_boolean.fire_glow"].on').count() == 0
              and (await pg.text_content(H + ' .rm-now')) == '19.0°')

        # a section's tab closes it; the icon toggles it
        await pg.locator('#modes button').first.click(); await pg.wait_for_timeout(600)
        check('a section tab closes the Room page', await pg.locator('#room').is_hidden() and await pg.locator('.shelf.active .book').first.is_visible())
        await pg.locator('#roomBtn').click(); await pg.wait_for_timeout(400); await pg.locator('#roomBtn').click(); await pg.wait_for_timeout(400)
        check('the icon opens and closes it', await pg.locator('#room').is_hidden())

        # only some parts: the others share the wall
        phone({'room': {'title': '', 'climate': [], 'switches': ['switch.shelf_leds', 'fan.living_room'], 'scenes': [], 'covers': ['cover.side_blind']}})
        await pg.wait_for_timeout(4000); await pg.locator('#roomBtn').click(); await pg.wait_for_timeout(1500)
        check('no heating or scenes chosen: only switches and the blind', await pg.locator('#room .rm-heat').count() == 0 and await pg.locator('#room .rm-pb').count() == 0
              and await pg.locator('#room .rm-slot').count() == 2 and await pg.locator('#room .rm-win').count() == 1)
        check('  and without the room\'s name, the full names', (await pg.text_content('.rm-slot[data-id="fan.living_room"] .rm-eng')) == 'Living Room Fan')
        if SHOTS: await pg.screenshot(path=str(SHOTS / 'room-some.png'))
        phone({'room': {'title': '', 'climate': [], 'switches': [], 'scenes': [], 'covers': []}}); await pg.wait_for_timeout(4000)
        check('nothing chosen any more: the page closes and the icon goes', await pg.locator('#room').is_hidden() and await pg.locator('#roomBtn').is_hidden())

        # the phone's Room card: narrowed to an area, and a box for a shorter name for each ticked one
        ph = await b.new_page(viewport={'width': 400, 'height': 900})
        ph.on('pageerror', lambda e: errs.append('PHONE ' + str(e)))
        phone({'room': {'title': 'Living Room', 'climate': [], 'switches': ['light.living_room_lamps'], 'scenes': [], 'covers': []}})
        await ph.goto(APP + f'setup?k={CODE}'); await ph.wait_for_selector('#ha-link'); await ph.wait_for_timeout(800)
        vis = lambda sel: ph.locator(sel).is_visible()
        check('phone: the main settings have a menu, and Home Assistant set up as one line',
              await vis('#jump') and await vis('#ha-link') and not await vis('#ha-box') and not await vis('#room-link') and not await vis('#volume')
              and (await ph.text_content('#ha-sum')).startswith('Connected · Room page: Living Room'), await ph.text_content('#ha-sum'))
        check('  the players say how volume is done', 'through Music Assistant' in await ph.text_content('#vol-line'))
        check('  the Party mode heading', await vis('#party-h'))
        await ph.click('#jump [data-jump=updates]'); await ph.wait_for_timeout(900)
        check('  the menu jumps to a card and marks it', await ph.get_attribute('#jump [data-jump=updates]', 'class') == 'on'
              and abs(await ph.evaluate("document.getElementById('updates').getBoundingClientRect().top") - await ph.evaluate("document.getElementById('jump').offsetHeight + 8")) < 30)
        check('  every item of the menu is in view, with nothing to scroll',
              await ph.evaluate("[...document.querySelectorAll('#jump a')].every(a => { const r = a.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth; })"))
        await ph.click('#jump [data-jump=ha-link]'); await ph.wait_for_timeout(900)
        check('  at the bottom, the last part is the one marked', await ph.get_attribute('#jump [data-jump=ha-link]', 'class') == 'on')
        await ph.click('#ha-link button'); await ph.wait_for_timeout(400)
        check('  Set up opens Home Assistant set up: the intro, the connection, and a line each for amp volume and the Room page',
              await vis('#ha-intro') and await vis('#ha-box') and await vis('#vol-link') and await vis('#room-link') and not await vis('#ma')
              and (await ph.text_content('#room-sum')) == 'Living Room: 1 light or switch.' and ph.url.endswith('#ha'), await ph.text_content('#room-sum'))
        await ph.click('#open-room'); await ph.wait_for_selector('#room-on:not([hidden])'); await ph.wait_for_timeout(300)
        check('  the Room page opens on its own', await vis('#room') and not await vis('#ha-box') and not await vis('#ma') and ph.url.endswith('#room'))
        await ph.go_back(); await ph.wait_for_timeout(300)
        check('  the phone\'s Back goes up to Home Assistant set up', await vis('#ha-box') and not await vis('#room'))
        await ph.click('#vol-link button'); await ph.wait_for_timeout(300)
        check('  Amp volume opens on its own', await vis('#volume') and not await vis('#ha-box'))
        await ph.click('[data-page=volume] .back'); await ph.wait_for_timeout(300)
        check('  its back link goes up a level', await vis('#ha-box') and ph.url.endswith('#ha'))
        await ph.click('[data-page=ha] .back'); await ph.wait_for_timeout(300)
        check('  and All settings goes back to the main settings', await vis('#ma') and not await vis('#ha-box') and '#' not in ph.url)
        await ph.goto(APP + f'setup?k={CODE}#room'); await ph.wait_for_selector('#room-on:not([hidden])'); await ph.wait_for_timeout(500)
        check('  a link to #room opens it straight away', await vis('#room') and not await vis('#ma'))
        await ph.click('[data-page=room] .back'); await ph.wait_for_timeout(300)
        check('  and its back link still goes up to Home Assistant set up', await vis('#ha-box') and ph.url.endswith('#ha'))
        await ph.goto(APP + f'setup?k={CODE}#room'); await ph.wait_for_selector('#room-on:not([hidden])'); await ph.wait_for_timeout(300)
        ids = lambda part: ph.eval_on_selector_all(f'#room-{part} input[data-part]', 'els => els.map(e => e.value)')
        check('phone: the area named like the room is chosen', await ph.input_value('#room-area') == 'living_room')
        sw = await ids('switches')
        check('  the lists show only that area\'s', 'light.kitchen' not in sw and 'switch.shelf_leds' in sw and 'cover.side_blind' not in await ids('covers'), sw)
        await ph.select_option('#room-area', ''); sw = await ids('switches')
        check('  All areas shows everything', 'light.kitchen' in sw, sw)
        await ph.select_option('#room-area', 'kitchen'); sw = await ids('switches')
        check('  a ticked one from another area stays', sw[0] == 'light.living_room_lamps' and 'light.kitchen' in sw and 'switch.shelf_leds' not in sw, sw)
        await ph.select_option('#room-area', 'living_room')
        check('  a ticked one has a name box, showing what the display would say', await ph.get_attribute('[data-name="light.living_room_lamps"]', 'placeholder') == 'Name on the display: Lamps')
        await ph.check('#room-switches input[value="fan.living_room"]')
        await ph.fill('[data-name="fan.living_room"]', 'Fan'); await ph.click('#save-room'); await ph.wait_for_timeout(500)
        rm = json.load(urllib.request.urlopen(APP + 'api/settings'))['room']
        check('  saved: the ticked ones, the area and the name', rm['switches'] == ['light.living_room_lamps', 'fan.living_room'] and rm['names'] == {'fan.living_room': 'Fan'} and rm['area'] == 'living_room', rm)
        if SHOTS: await ph.locator('#room').screenshot(path=str(SHOTS / 'phone-room.png'))
        # Home Assistant that can't say which area is which: no area choice, the lists as before
        post(HA + '/_ws', {'off': True}); await ph.reload(); await ph.wait_for_selector('#room-on:not([hidden])'); await ph.wait_for_timeout(500)
        check('phone: without areas from Home Assistant, no area choice and every entity listed', await ph.locator('#room-area-box').is_hidden() and 'light.kitchen' in await ids('switches'))
        post(HA + '/_ws', {'off': False})
        check('no errors', not errs, errs)
        await b.close()

try: asyncio.run(main())
finally: srv.terminate(); ha.terminate()
print('ALL OK' if ok else 'SOME FAILED')
