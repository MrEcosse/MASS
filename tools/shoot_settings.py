"""The pictures of the settings for docs/guide/phone-setup.md: each part of the phone setup page, filled in with an
example (a living room), and the settings on the display. Uses serve.py with tests/mock_ma.py and tests/mock_ha.py.
Run: python3 tools/shoot_settings.py"""
import asyncio, os, json, pathlib, subprocess, sys, tempfile, time, urllib.request
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent; OUT = ROOT / 'docs' / 'media'
tmp = tempfile.mkdtemp()
(pathlib.Path(tmp) / 's.json').write_text(json.dumps({'ma': {'server': 'http://127.0.0.1:8831', 'token': 'testtoken'}, 'player': 'player1',
    'updates': {'check': True, 'auto': {'mass': False, 'os': False, 'sendspin': True}}}))
# a pretend newer release, for the picture of Updates
(pathlib.Path(tmp) / 'latest.json').write_text(json.dumps({'tag_name': 'v0.6.0', 'name': 'MASS 0.6.0', 'html_url': 'https://github.com/MrEcosse/MASS/releases',
    'body': '- Albums: a new way to browse\n- Radio: smoother tuning\n- Fixes'}))
# a pretend Pi set up by the installer: the system helper, and what it found (some OS updates, a newer player, a restart due)
(pathlib.Path(tmp) / 'mass-system').write_text((ROOT / 'pi' / 'mass-system').read_text())
(pathlib.Path(tmp) / 'system.json').write_text(json.dumps({'version': 1, 'checked': int(time.time()) - 3600, 'reboot': True, 'running': None,
    'os': {'count': 12, 'packages': ['chromium', 'chromium-common', 'raspi-firmware', 'linux-image-rpi-2712', 'libc6', 'openssl', 'rpi-eeprom',
                                     'labwc', 'wayfire', 'pipewire', 'python3.13', 'curl']},
    'sendspin': {'installed': '9.1.0', 'latest': '9.2.0'}, 'last': {'job': 'auto', 'at': int(time.time()) - 20000, 'ok': True, 'message': 'Overnight: Installed 3 updates.'}}))
ENV = dict(os.environ, MASS_RELEASES_URL=(pathlib.Path(tmp) / 'latest.json').as_uri(), MASS_UPDATE_FIRST='1',
           MASS_HELPER=str(pathlib.Path(tmp) / 'mass-system'), MASS_SYSTEM_STATE=str(pathlib.Path(tmp) / 'system.json'), MASS_SYSTEMCTL='true')
procs = [subprocess.Popen([sys.executable, 'tests/mock_ma.py', '8831', 'players'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL),
         subprocess.Popen([sys.executable, 'tests/mock_ha.py', '8832'], cwd=ROOT),
         subprocess.Popen([sys.executable, 'serve.py', '8833', '--settings', tmp + '/s.json'], cwd=ROOT, env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)]
time.sleep(2)
B = 'http://127.0.0.1:8833'
post = lambda u, b: json.load(urllib.request.urlopen(urllib.request.Request(B + u, data=json.dumps(b).encode(), headers={'Content-Type': 'application/json'})))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        d = await b.new_page(viewport={'width': 2560, 'height': 720})
        await d.goto(B + '/?browse=600'); await d.wait_for_selector('.shelf.active .book'); await d.wait_for_timeout(1500)
        code = post('/api/pair', {})['code']; k = f'/api/setup?k={code}'
        ph = await b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
        await ph.goto(B + f'/setup?k={code}'); await ph.wait_for_selector('#ma'); await ph.wait_for_timeout(2500)
        async def shot(sel, name):
            await ph.locator(sel).scroll_into_view_if_needed(); await ph.wait_for_timeout(300)
            await ph.locator(sel).screenshot(path=str(OUT / f'phone-{name}.jpg'), type='jpeg', quality=86)
        async def go(sel):   # a Set up › or ‹ back link: another page of the phone setup
            await ph.click(sel); await ph.wait_for_timeout(600)
        # the top of the page: the menu, as it first opens
        nav = await ph.locator('#jump').bounding_box()
        await ph.screenshot(path=str(OUT / 'phone-menu.jpg'), type='jpeg', quality=86, clip={'x': 0, 'y': 0, 'width': 390, 'height': nav['y'] + nav['height'] + 6})
        await ph.add_style_tag(content='.jump{position:static !important}')   # (so it doesn't sit over the parts in their pictures)
        # Music Assistant: as after connecting (an everyday address in the box, for the picture)
        await ph.evaluate("document.getElementById('server').value = 'http://homeassistant.local:8095'")
        await shot('#ma', 'ma')
        # players: Living Room is this display's own
        await ph.wait_for_selector('#player-list input'); await ph.wait_for_timeout(500)
        await ph.locator('#player-list input[name=me][value=player1]').check(); await ph.click('#save-players'); await ph.wait_for_timeout(1500)
        # Home Assistant set up, on its own pages: the connection
        await go('#ha-link button')
        await ph.fill('#ha-server', 'http://127.0.0.1:8832'); await ph.fill('#ha-token', 'hatoken'); await ph.click('#save-ha'); await ph.wait_for_timeout(2500)
        await shot('#ha-intro', 'ha-intro')
        # amp volume: IR amp for the first player
        await go('#vol-link button')
        vp = ph.locator('#vol-list .vp[data-player=player1]'); await vp.locator('select[data-mode]').select_option('ir'); await ph.wait_for_timeout(300)
        await vp.locator('[data-f=up]').fill('script.amp_volume_up'); await vp.locator('[data-f=down]').fill('script.amp_volume_down'); await vp.locator('[data-f=mute]').fill('script.amp_mute')
        await ph.click('#save-volume'); await ph.wait_for_timeout(1500)
        await shot('#volume', 'volume')
        await go('[data-page=volume] .back')
        # the room
        await go('#room-link button')
        await ph.wait_for_selector('#room-on:not([hidden])'); await ph.fill('#room-title', 'Living Room'); await ph.wait_for_timeout(300)
        await ph.select_option('#room-area', 'living_room'); await ph.wait_for_timeout(300)
        for e in ['climate.living_room']: await ph.check(f'#room-climate input[value="{e}"]')
        for e in ['light.living_room_ceiling', 'light.living_room_lamps']: await ph.check(f'#room-switches input[value="{e}"]')
        await ph.fill('[data-name="light.living_room_ceiling"]', 'Big light')
        await ph.check('#room-scenes input[value="scene.evening"]'); await ph.check('#room-covers input[value="cover.bay_curtains"]')
        await ph.click('#save-room'); await ph.wait_for_timeout(1000)
        await ph.evaluate("document.querySelectorAll('#room .rl').forEach(l => l.scrollTop = 0)")
        await shot('#room', 'room')
        await go('[data-page=room] .back')
        # the Home Assistant set up page: amp volume and the Room page, a line each (and the connection, with an
        # everyday address in the box and no token showing)
        await ph.wait_for_timeout(500)
        a, b2 = await ph.locator('#vol-link').bounding_box(), await ph.locator('#room-link').bounding_box()
        await ph.evaluate(f"window.scrollTo(0, {a['y']} + window.scrollY - 20)"); await ph.wait_for_timeout(300)
        a, b2 = await ph.locator('#vol-link').bounding_box(), await ph.locator('#room-link').bounding_box()
        await ph.screenshot(path=str(OUT / 'phone-ha-parts.jpg'), type='jpeg', quality=86, clip={'x': 0, 'y': a['y'] - 8, 'width': 390, 'height': b2['y'] + b2['height'] - a['y'] + 16})
        await ph.fill('#ha-token', ''); await ph.evaluate("document.getElementById('ha-server').value = 'http://homeassistant.local:8123'"); await shot('#ha-box', 'ha')
        await go('[data-page=ha] .back')
        # back on the main settings: the players (with the volume line), Home Assistant set up as one line, and the rest
        await shot('#players', 'players')
        await shot('#display', 'display')
        await shot('#library', 'library')
        await shot('#updates', 'updates')
        await shot('#sys-part', 'updates-system')
        await ph.fill('#pin', '2468'); await ph.click('#save-pin'); await ph.wait_for_timeout(1500); await ph.fill('#pin', '')
        await shot('#lock', 'pin')
        await shot('#ha-link', 'ha-link')
        # an expired link
        ex = await b.new_page(viewport={'width': 390, 'height': 500}, device_scale_factor=2)
        await ex.goto(B + '/setup?k=expired'); await ex.wait_for_timeout(1500)
        await ex.screenshot(path=str(OUT / 'phone-expired.jpg'), type='jpeg', quality=86)
        # the display's own settings: hold the gear
        await d.reload(); await d.wait_for_selector('#gear'); await d.wait_for_timeout(1500)
        g = await d.locator('#gear').bounding_box()
        await d.mouse.move(g['x'] + 20, g['y'] + 20); await d.mouse.down(); await d.wait_for_timeout(1200); await d.mouse.up(); await d.wait_for_timeout(800)
        await d.screenshot(path=str(OUT / 'display-pin.jpg'), type='jpeg', quality=86)
        for n in '2468': await d.click(f'.st-pad [data-d="{n}"]'); await d.wait_for_timeout(150)
        ok = d.locator('.st-pad button').last; await ok.click(); await d.wait_for_timeout(1200)
        await d.screenshot(path=str(OUT / 'display-settings.jpg'), type='jpeg', quality=86)
        await d.click('[data-tab=phone]'); await d.wait_for_timeout(1500)
        await d.screenshot(path=str(OUT / 'display-phone-setup.jpg'), type='jpeg', quality=86)
        # About: a newer version is out (the pretend 1.1.0)
        await d.click('[data-tab=about]'); await d.wait_for_selector('.st-upd [data-up=update]'); await d.wait_for_timeout(500)
        u = await d.locator('.st-upd').bounding_box()
        await d.screenshot(path=str(OUT / 'display-update.jpg'), type='jpeg', quality=88,
                           clip={'x': u['x'] - 40, 'y': u['y'] - 40, 'width': u['width'] + 80, 'height': u['height'] + 80})
        sy = await d.locator('.st-syss').bounding_box()
        await d.screenshot(path=str(OUT / 'display-update-system.jpg'), type='jpeg', quality=88,
                           clip={'x': sy['x'] - 30, 'y': sy['y'] - 20, 'width': sy['width'] + 60, 'height': sy['height'] + 40})
        await b.close()
try: asyncio.run(main())
finally:
    for q in procs: q.terminate()
