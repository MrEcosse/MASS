"""The player is offline when MASS starts: the shelves still load, the player is shown as offline, and it
comes back by itself. Start the mock with the player off first (python3 tests/mock_ma.py 8099 offline),
then: python3 tests/e2e_offline.py 8099"""
import asyncio, json, sys, urllib.request
from playwright.async_api import async_playwright
PORT = sys.argv[1] if len(sys.argv) > 1 else '8099'
BASE = 'http://127.0.0.1:' + PORT
def log(): return json.load(urllib.request.urlopen(BASE + '/_test/log'))
def cnt(name): return sum(1 for c, a in log() if c == name)
ok = True
def check(label, cond, extra=''):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + label, extra)
OPEN = '.shelf.active .book.open '

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 2560, 'height': 720})
        errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)))
        await pg.goto(BASE + '/app/index.html'); await pg.wait_for_timeout(2500)
        n = await pg.evaluate("MASS.views.get('albums').count")
        msg = await pg.evaluate("document.getElementById('msg').classList.contains('on')")
        check('the shelves load though the player is offline', n == 620 and not msg, (n, msg))
        st = await pg.text_content('#statusText'); bad = await pg.evaluate("document.getElementById('status').classList.contains('bad')")
        check('the status line says the player is offline', bad and 'Living Room (offline)' in st, st)
        check('it explains in a message', 'offline' in (await pg.text_content('#toast')))
        await pg.locator('.shelf.active .book >> nth=3').click(); await pg.wait_for_timeout(1500)
        await pg.locator(OPEN + '.b-play').click(); await pg.wait_for_timeout(800)
        t = await pg.text_content('#toast')
        check('Play says the player is offline, and sends nothing', 'Living Room is offline' in t and cnt('player_queues/play_media') == 0, t)
        s = await pg.evaluate("MASS.player.item"); check('nothing is shown as playing', s is None, s)
        urllib.request.urlopen(BASE + '/_test/online'); await pg.wait_for_timeout(1200)
        st = await pg.text_content('#statusText'); bad = await pg.evaluate("document.getElementById('status').classList.contains('bad')")
        check('when the player comes back, so does the status line', not bad and 'offline' not in st, st)
        check('and a message says so', 'back' in (await pg.text_content('#toast')))
        await pg.locator(OPEN + '.b-play').click(); await pg.wait_for_timeout(1500)
        s = await pg.evaluate("({kind:MASS.player.item&&MASS.player.item.kind,playing:MASS.player.playing})")
        check('then it plays', cnt('player_queues/play_media') == 1 and s['kind'] == 'album' and s['playing'], s)
        print('console problems:', errs)
        print('ALL OK' if ok else 'SOME FAILED')
        await b.close()

asyncio.run(main())
