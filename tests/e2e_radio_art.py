"""A radio station that sends the cover of what is on now: the dial shows it in place of the logo, and the logo comes back
for a song without one. Start the mock first (python3 tests/mock_ma.py 8097), then: python3 tests/e2e_radio_art.py 8097"""
import asyncio, sys, urllib.request
from playwright.async_api import async_playwright
PORT = sys.argv[1] if len(sys.argv) > 1 else '8097'
BASE = 'http://127.0.0.1:' + PORT
ok = True
def check(label, cond, extra=''):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + label, extra)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 2560, 'height': 720})
        errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)))
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' and '404' not in m.text else None)
        await pg.goto(BASE + '/app/index.html?section=radio&tune=1'); await pg.wait_for_selector('.dial-view.active'); await pg.wait_for_timeout(2500)
        await pg.evaluate("MASS.views.get('radio').activate()"); await pg.wait_for_timeout(1500)   # the dial on the station playing
        R = '.dial-view.active .d-logo'
        st = lambda: pg.evaluate(f"({{ art: document.querySelector('{R}').classList.contains('art'), src: (document.querySelector('{R} .d-art') || {{}}).src || '', song: MASS.player.stream && MASS.player.stream.title, img: !!(MASS.player.stream && MASS.player.stream.imageURL) }})")
        s = await st()
        check('a song with a cover: the dial shows it in place of the logo', s['img'] and s['art'] and '/imageproxy/cover' in s['src'], s)
        first = s['src']
        # songs change every 5 seconds in the mock: the second has another cover, the third none
        for _ in range(30):
            await pg.wait_for_timeout(500); s = await st()
            if s['src'] and s['src'] != first: break
        check('the next song: its own cover', s['art'] and s['src'] != first, s)
        for _ in range(30):
            await pg.wait_for_timeout(500); s = await st()
            if not s['img']: break
        await pg.wait_for_timeout(300); s = await st()
        check('a song without one: the station logo again', not s['img'] and not s['art'], s)
        check('no errors', not errs, errs)
        await b.close()

asyncio.run(main())
print('ALL OK' if ok else 'SOME FAILED')
