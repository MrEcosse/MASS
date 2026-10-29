"""With Music Assistant, now-playing and elapsed time must come from the server alone.
Start the mock first (python3 tests/mock_ma.py 8097), then: python3 tests/e2e_live.py [port]"""
import asyncio, sys, urllib.request
from playwright.async_api import async_playwright
PORT = sys.argv[1] if len(sys.argv) > 1 else '8097'
BASE = 'http://127.0.0.1:' + PORT
SONGS = ['Amber Morning', 'Slow River', 'Wild Weather']   # what the mock's stations say is on
ok = True
def check(label, cond, extra=''):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + label, extra)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 2560, 'height': 720})
        await pg.goto(BASE + '/app/index.html?section=radio&tune=0'); await pg.wait_for_timeout(2500)
        seen = set()
        for _ in range(26):   # longer than the demo's 20-second now-playing change
            seen.add(await pg.text_content('.dial-view .d-now')); await pg.wait_for_timeout(1000)
        bad = [t for t in seen if not any(t.startswith(s) for s in SONGS)]
        check('radio now-playing only shows what the station sends', not bad, sorted(seen))

        urllib.request.urlopen(BASE + '/_test/play?uri=library://album/5'); await pg.wait_for_timeout(1500)
        e0 = await pg.evaluate('MASS.player.elapsed'); await pg.wait_for_timeout(8000); e1 = await pg.evaluate('MASS.player.elapsed')
        check('album time moves at the server\'s pace', 6 <= e1 - e0 <= 10, round(e1 - e0, 1))
        print('ALL OK' if ok else 'SOME FAILED')
        await b.close()

asyncio.run(main())
