"""Sections with nothing in them are not offered. Start the mock with empty sections first:
python3 tests/mock_ma.py 8097 audiobooks podcasts   then: python3 tests/e2e_empty.py [port]"""
import asyncio, sys
from playwright.async_api import async_playwright
PORT = sys.argv[1] if len(sys.argv) > 1 else '8097'
ok = True
def check(label, cond, extra=''):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + label, extra)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 2560, 'height': 720})
        await pg.goto(f'http://127.0.0.1:{PORT}/app/index.html?section=audiobooks'); await pg.wait_for_timeout(2500)
        modes = await pg.evaluate("[...document.querySelectorAll('#modes button')].map(b=>b.dataset.m)")
        check('empty sections get no button', modes == ['albums', 'playlists', 'radio'], modes)
        active = await pg.evaluate('MASS.active'); check('asking for an empty section opens albums instead', active == 'albums', active)
        print('ALL OK' if ok else 'SOME FAILED'); await b.close()
asyncio.run(main())
