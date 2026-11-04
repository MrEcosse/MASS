"""New items in Music Assistant's library show up on the display by themselves (no keyboard, no F5).
Start the mock first (python3 tests/mock_ma.py 8097), then: python3 tests/e2e_library.py 8097"""
import asyncio, sys, urllib.request
from playwright.async_api import async_playwright
PORT = sys.argv[1] if len(sys.argv) > 1 else '8097'
BASE = 'http://127.0.0.1:' + PORT
ok = True
def check(label, cond, extra=''):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + label, extra)
def hit(path): return urllib.request.urlopen(BASE + path).read().decode()

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 2560, 'height': 720})
        errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)))
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' and '404' not in m.text else None)
        await pg.goto(BASE + '/app/index.html?idle=2'); await pg.wait_for_selector('.shelf.active .book'); await pg.wait_for_timeout(1500)
        count = lambda: pg.evaluate("MASS.views.get('albums').count")
        n0 = await count()
        # scroll along the shelf a bit: the shelf should stay there when the new album comes in
        await pg.evaluate("document.querySelector('.shelf.active').scrollLeft = 4000"); await pg.wait_for_timeout(300)
        key0 = await pg.evaluate("(() => { const v = MASS.views.get('albums'), l = v.root.scrollLeft; let i = 0; while (i + 1 < v.x.length && v.x[i + 1] <= l) i++; return v.items[i].key; })()")

        hit('/_test/add_album?title=Zebra%20Crossing&artist=Aardvark%20Brass%20Band&event=1')
        await pg.wait_for_timeout(26000)   # an added item: looked for 20 s after Music Assistant says so
        check('an album added in Music Assistant appears by itself', await count() == n0 + 1, (n0, await count()))
        check('it is on the shelf, in its place', await pg.evaluate("MASS.views.get('albums').items.some(a => a.title === 'Zebra Crossing')"))
        key1 = await pg.evaluate("(() => { const v = MASS.views.get('albums'), l = v.root.scrollLeft; let i = 0; while (i + 1 < v.x.length && v.x[i + 1] <= l) i++; return v.items[i].key; })()")
        check('the shelf stays where it was', key0 == key1, (key0, key1))

        hit('/_test/add_album?title=After%20the%20Sync')
        await pg.wait_for_timeout(9000)    # a finished sync: looked for 5 s after
        check('albums from a finished sync appear by themselves', await pg.evaluate("MASS.views.get('albums').items.some(a => a.title === 'After the Sync')"))

        # someone using the shelf: it waits until the display is left alone
        hit('/_test/play?i=3'); await pg.wait_for_timeout(1500)
        await pg.locator('.shelf.active .book').nth(9).click(); await pg.wait_for_timeout(800)   # browsing an album
        n2 = await count(); hit('/_test/add_album?title=While%20Browsing')
        await pg.wait_for_timeout(8000)
        check('not while someone is browsing', await count() == n2, (n2, await count()))

        # Scan for new items, in the settings
        await pg.evaluate("MASS.views.get('albums').closeOpen(false)"); await pg.wait_for_timeout(2500)
        hit('/_test/add_album?title=Asked%20For&event=0')   # a sync event too, but the button finds it at once
        r = await pg.evaluate("MASS.rescan(true).then(r => r && r.added.map(([s, n]) => s.id + ':' + n))")
        check('Scan for new items finds what is new', await pg.evaluate("MASS.views.get('albums').items.some(a => a.title === 'Asked For')"), r)
        check('no errors', not errs, errs)
        await b.close()

asyncio.run(main())
print('ALL OK' if ok else 'SOME FAILED')
