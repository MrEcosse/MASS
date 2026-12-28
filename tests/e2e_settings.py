"""End-to-end tests of the settings: first-run setup from a phone, the settings on the display, the PIN.
Start the mock with more players first (python3 tests/mock_ma.py 8097 players), then:
python3 tests/e2e_settings.py 8097   (it starts MASS's own server, serve.py, on port 9301 with a temporary settings file)"""
import asyncio, json, pathlib, subprocess, sys, tempfile, time, urllib.request
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
MA_PORT = sys.argv[1] if len(sys.argv) > 1 else '8097'
MA = 'http://127.0.0.1:' + MA_PORT
PORT = 9301
APP = f'http://127.0.0.1:{PORT}/'
tmp = tempfile.mkdtemp()
srv = subprocess.Popen([sys.executable, str(ROOT / 'serve.py'), str(PORT), '--settings', tmp + '/settings.json'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
def log(): return json.load(urllib.request.urlopen(MA + '/_test/log'))
def last(name): return ([a for c, a in log() if c == name] or [None])[-1]
def saved(): return json.load(urllib.request.urlopen(APP + 'api/settings'))
ok = True
def check(label, cond, extra=''):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + label, extra)

async def hold(pg, sel, ms=1000):
    box = await pg.locator(sel).bounding_box()
    await pg.mouse.move(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2); await pg.mouse.down(); await pg.wait_for_timeout(ms); await pg.mouse.up()

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width': 2560, 'height': 720})
        errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)))
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'config.js' not in m.text and '404' not in m.text else None)
        # ---- first start: nothing set up ----
        await pg.goto(APP); await pg.wait_for_timeout(1500)
        url = await pg.text_content('.st.first .st-url')
        check('first start shows a QR code for the phone setup', await pg.locator('.st.first svg.qr').count() == 1 and '/setup?k=' in url, url)
        # ---- the phone (it opens the URL in the QR code, which is this computer's network address) ----
        ph = await b.new_page(viewport={'width': 390, 'height': 844})
        ph.on('pageerror', lambda e: errs.append('PHONE ' + str(e)))
        await ph.goto(url); await ph.wait_for_timeout(1200)
        check('the phone page opens from the network address', 'Not connected yet' in (await ph.text_content('#status')))
        await ph.fill('#server', MA); await ph.fill('#token', 'testtoken'); await ph.click('#save-ma')
        await ph.wait_for_timeout(800)
        seen = await ph.evaluate("fetch('/api/setup'+location.search).then(r=>r.json()).then(j=>j.ma)")
        check('the phone is told a token is saved, never the token', seen == {'server': MA, 'tokenSet': True} and await ph.input_value('#token') == '', seen)
        await pg.wait_for_timeout(5000)
        n = await pg.evaluate("MASS.views.get('albums').count")
        check('the display starts by itself once the phone has saved the connection', n == 620, n)
        await ph.wait_for_timeout(3500)
        st = await ph.text_content('#status')
        check('the phone hears that the display connected, as which account, how many players, and Music Assistant\'s version',
              'Connected as Lounge display · 3 players in Music Assistant 2.11.0' in st, st)
        check('  with the hint on missing music (it shows what that account can see)', await ph.is_visible('#ma-account'))
        # pi/install.sh --player made this Pi a player called Kitchen: the phone points it out until it is This device
        (ROOT / 'pi-player.txt').write_text('Kitchen\n')
        try:
            await ph.reload(); await ph.wait_for_timeout(2500)
            hint = await ph.text_content('#player-hint')
            row = await ph.locator('#player-list .pl', has_text='Kitchen').text_content()
            check("the phone points out this Pi's own player", 'plays music itself, as Kitchen' in hint and ('this Pi' in row or 'this PC' in row), (hint, row))
            await ph.locator('#player-list .pl', has_text='Kitchen').locator('input[name=me]').check(); await ph.click('#save-players')
            await ph.wait_for_timeout(1200)
            hint = await ph.text_content('#player-hint')
            check('  and stops once it is This device', hint.strip() == '' and saved()['players']['thisDevice'] == 'kitchen', (hint, saved()['players']))
            # back as it was, for the tests after this
            await ph.locator('#player-list input[name=me][value=""]').check(); await ph.click('#save-players'); await ph.wait_for_timeout(800)
        finally:
            (ROOT / 'pi-player.txt').unlink()
        names = await ph.evaluate("[...document.querySelectorAll('.pl > div')].map(d=>d.firstChild.textContent.trim())")
        check('the phone lists the players', names[:3] == ['Garden', 'Kitchen', 'Living Room'], names)
        # the garden speaker isn't for this display; the kitchen one is this display's own
        await ph.uncheck('[data-allow=garden]'); await ph.check('[name=me][value=kitchen]'); await ph.click('#save-players')
        await pg.wait_for_timeout(4000)
        s = saved()
        check('the phone saves which players this display may use', s['players'] == {'allowed': ['kitchen', 'player1'], 'thisDevice': 'kitchen'}, s['players'])
        # ---- the settings on the display ----
        await hold(pg, '#gear'); await pg.wait_for_timeout(500)
        cards = await pg.evaluate("[...document.querySelectorAll('.st-pl b')].map(b=>b.textContent)")
        check('holding the gear opens the settings, with the allowed players and This device first', cards == ['This device', 'Living Room'], cards)
        await pg.locator('.st-pl', has_text='This device').click(); await pg.wait_for_timeout(1500)
        stt = await pg.text_content('#status')
        check('choosing a player switches to it', 'THIS DEVICE' in stt.upper() and saved()['player'] == 'kitchen', (stt, saved()['player']))
        stt = await pg.text_content('#status')
        check('the strip no longer says Music Assistant', 'MUSIC ASSISTANT' not in stt.upper(), stt)
        await pg.click('[data-act=close]'); await pg.wait_for_timeout(400)
        # tapping the player's name lists the allowed players; choosing one switches to it
        await pg.click('#playerBtn'); await pg.wait_for_timeout(300)
        opts = await pg.evaluate("[...document.querySelectorAll('#playerPick button b')].map(b=>b.textContent)")
        check('tapping the player name lists the players this display may use', opts == ['This device', 'Living Room'], opts)
        await pg.locator('#playerPick button', has_text='Living Room').click(); await pg.wait_for_timeout(1200)
        check('choosing one switches to it', (await pg.text_content('#playerBtn')).upper() == 'LIVING ROOM' and saved()['player'] == 'player1' and not await pg.evaluate("document.getElementById('playerPick').classList.contains('on')"))
        await pg.click('#playerBtn'); await pg.wait_for_timeout(300)
        await pg.locator('#playerPick button', has_text='This device').click(); await pg.wait_for_timeout(1200)
        await hold(pg, '#gear'); await pg.wait_for_timeout(500)
        await pg.click('[data-tab=sections]'); await pg.wait_for_timeout(300)
        await pg.locator('[data-section=podcasts]').click(); await pg.wait_for_timeout(800)
        modes = await pg.evaluate("[...document.querySelectorAll('#modes button')].map(b=>b.dataset.m)")
        check('turning a section off takes it out of the strip', 'podcasts' not in modes and saved()['sections'].get('podcasts') is False, modes)
        await pg.click('[data-tab=phone]'); await pg.wait_for_timeout(800)
        url2 = await pg.text_content('.st-url')
        check('the phone setup tab shows a new code', await pg.locator('.st-body svg.qr').count() == 1 and url2 != url and '/setup?k=' in url2)
        await ph.wait_for_timeout(3500)
        check('the old code on the phone stops working', 'Scan the code again' in (await ph.text_content('main')))
        await pg.click('[data-act=close]'); await pg.wait_for_timeout(500)
        # ---- playing on the chosen player ----
        await pg.locator('.shelf.active .book >> nth=3').click(); await pg.wait_for_timeout(1500)
        await pg.locator('.shelf.active .book.open .b-play').click(); await pg.wait_for_timeout(1200)
        pm = last('player_queues/play_media')
        check('it plays on the chosen player', pm and pm['queue_id'] == 'kitchen', pm)
        # ---- radio keys are kept on the Pi ----
        await pg.click('#modes button[data-m=radio]'); await pg.wait_for_timeout(800)
        await pg.locator('.dial-view .d-st', has_text='BBC Radio 2').click(); await pg.wait_for_timeout(1200)
        await hold(pg, '.dial-view .pk >> nth=0', 1100); await pg.wait_for_timeout(800)
        rp = saved()['radioPresets']
        check('a saved radio key is kept in the settings on the Pi', rp and rp[0] and rp[0]['title'] == 'BBC Radio 2', rp and rp[0])
        # ---- the PIN, set from the phone ----
        ph2 = await b.new_page(viewport={'width': 390, 'height': 844})
        await ph2.goto(url2); await ph2.wait_for_timeout(1200)
        await ph2.fill('#pin', '2468'); await ph2.click('#save-pin'); await ph2.wait_for_timeout(1000)
        check('the phone sets a PIN', saved()['pinSet'])
        await pg.wait_for_timeout(3500)
        await hold(pg, '#gear'); await pg.wait_for_timeout(500)
        check('with a PIN, the gear asks for it first', await pg.locator('.st-pin').count() == 1 and await pg.locator('.st-nav').count() == 0)
        for d in '1111': await pg.click(f'[data-d="{d}"]')
        await pg.click('[data-d=ok]'); await pg.wait_for_timeout(600)
        check('a wrong PIN keeps the settings shut', await pg.locator('.st-nav').count() == 0)
        for d in '2468': await pg.click(f'[data-d="{d}"]')
        await pg.click('[data-d=ok]'); await pg.wait_for_timeout(600)
        check('the right PIN opens them', await pg.locator('.st-nav').count() == 1)
        await pg.click('[data-tab=radio]'); await pg.wait_for_timeout(300)
        await pg.locator('[data-clear="0"]').click(); await pg.wait_for_timeout(800)
        check('a radio key can be cleared in the settings', saved()['radioPresets'][0] is None)
        await pg.click('[data-tab=about]'); await pg.wait_for_timeout(300)
        about = await pg.text_content('.st-about')
        check('About says where the settings are kept', ('On this Pi' in about or 'On this PC' in about) and MA in about, about[:120])

        # the developer option: seven taps on the big logo, then a warning before following dev. (The update status is
        # pretended, so the test doesn't depend on which branch this copy of MASS is on, and nothing is switched.)
        fake = {'version': '1.0.0', 'check': False, 'checked': 0, 'error': None, 'available': False, 'latest': None, 'busy': None,
                'canUpdate': True, 'branch': None, 'pull': None, 'back': None, 'last': None, 'auto': {}, 'system': None}
        sent = []
        async def upd(route):
            if route.request.method == 'POST': sent.append(json.loads(route.request.post_data)); return await route.fulfill(json={**fake, 'busy': 'restarting', 'ok': True})
            await route.fulfill(json=fake)
        await pg.route('**/api/update', upd)
        await pg.click('[data-tab=player]'); await pg.wait_for_timeout(200); await pg.click('[data-tab=about]'); await pg.wait_for_timeout(500)
        for i in range(3): await pg.click('.st-aboutbox .st-biglogo'); await pg.wait_for_timeout(120)
        check('developer option: from the third tap on the logo, the taps still to go', '4 more taps' in await pg.text_content('#toast'), await pg.text_content('#toast'))
        for i in range(4): await pg.click('.st-aboutbox .st-biglogo'); await pg.wait_for_timeout(120)
        box = await pg.text_content('.st-upd')
        check('  the seventh asks about following dev, with the warning', 'Follow the dev branch?' in box and 'Experimental' in box and 'may break' in box, box[:200])
        await pg.click('[data-up=cancel]'); await pg.wait_for_timeout(300)
        check('  Cancel: back to the updates, nothing sent', 'Follow the dev branch?' not in await pg.text_content('.st-upd') and not sent)
        for i in range(7): await pg.click('.st-aboutbox .st-biglogo'); await pg.wait_for_timeout(120)
        await pg.click('[data-up=follow][data-branch=dev]'); await pg.wait_for_timeout(200)
        check('  Follow dev needs a second tap', not sent and 'Tap again' in await pg.text_content('[data-up=follow][data-branch=dev]'))
        await pg.click('[data-up=follow][data-branch=dev]'); await pg.wait_for_timeout(500)
        check('  and then asks MASS\'s server to follow dev', sent == [{'action': 'follow', 'branch': 'dev'}], sent)
        fake.update(branch='dev', canUpdate=False, pull={'behind': 0, 'ahead': 0, 'changes': [], 'dirty': False}); sent.clear()
        await pg.click('[data-tab=player]'); await pg.wait_for_timeout(200); await pg.click('[data-tab=about]'); await pg.wait_for_timeout(500)
        check('following dev: says so, with Back to the releases', 'Following dev' in await pg.text_content('.st-upd') and await pg.locator('[data-up=follow][data-branch=main]').count() == 1)
        for i in range(7): await pg.click('.st-aboutbox .st-biglogo'); await pg.wait_for_timeout(120)
        check('  the logo taps say it already follows dev', 'already follows dev' in await pg.text_content('#toast'))
        await pg.click('[data-up=follow][data-branch=main]'); await pg.click('[data-up=follow][data-branch=main]'); await pg.wait_for_timeout(500)
        check('  Back to the releases (two taps) asks for main', sent == [{'action': 'follow', 'branch': 'main'}], sent)
        await pg.unroute('**/api/update')
        print('console problems:', errs)
        print('ALL OK' if ok else 'SOME FAILED')
        await b.close()

try: asyncio.run(main())
finally: srv.terminate()
