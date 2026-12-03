"""Long lists (an album's tracks, a podcast's episodes, a book's chapters, a tape's inlay card) can be dragged up and
down: with real touch (the browser scrolls them), and with a touch screen whose touches arrive as a mouse (MASS scrolls
them) — without the drag playing the row it started on.
Start the mock first (python3 tests/mock_ma.py 8097), then: python3 tests/e2e_drag.py 8097
(the lists come from the demo library, so the mock is only there for the address)"""
import asyncio, sys, subprocess, pathlib, time
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
PORT = 9341
files = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', str(ROOT)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
APP = f'http://127.0.0.1:{PORT}/index.html?demo&browse=600'
ok = True
def check(label, cond, extra=''):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + label, extra)

async def touch_drag(cdp, x, y0, y1, steps=12):
    await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y0}]})
    for i in range(1, steps + 1):
        await cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x, 'y': y0 + (y1 - y0) * i / steps}]}); await asyncio.sleep(.02)
    await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})

async def mouse_drag(pg, x, y0, y1, steps=12):
    await pg.mouse.move(x, y0); await pg.mouse.down()
    for i in range(1, steps + 1): await pg.mouse.move(x, y0 + (y1 - y0) * i / steps); await pg.wait_for_timeout(20)
    await pg.mouse.up()

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width': 2560, 'height': 720}, has_touch=True)
        pg = await ctx.new_page(); cdp = await ctx.new_cdp_session(pg)
        errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)))
        await pg.goto(APP); await pg.wait_for_selector('.shelf.active .book'); await pg.wait_for_timeout(1500)
        for sec, sel in (('podcasts', '.shelf.active .book.open .tracks'), ('audiobooks', '.shelf.active .book.open .tracks')):
            await pg.evaluate(f"MASS.setSection('{sec}')"); await pg.wait_for_timeout(1200)
            i = await pg.evaluate(f"MASS.views.get('{sec}').items.findIndex(a => (a.children || []).length > 16)")
            await pg.locator('.shelf.active .book').nth(i).scroll_into_view_if_needed()
            await pg.locator('.shelf.active .book').nth(i).click(); await pg.wait_for_timeout(1800)
            box = await pg.evaluate(f"(() => {{ const r = document.querySelector('{sel}').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }})()")
            top = lambda: pg.evaluate(f"document.querySelector('{sel}').scrollTop")
            await touch_drag(cdp, box[0], box[1] + 80, box[1] - 80); await pg.wait_for_timeout(700)
            t1 = await top()
            check(f'{sec}: a touch drag scrolls the list', t1 > 60, t1)
            await mouse_drag(pg, box[0], box[1] + 80, box[1] - 80); await pg.wait_for_timeout(1200)
            t2 = await top()
            check(f'{sec}: a drag arriving as a mouse scrolls it too', t2 > t1 + 60, (t1, t2))
            check(f'  and plays nothing', not await pg.evaluate('MASS.player.item'))
            await mouse_drag(pg, box[0], box[1] - 80, box[1] + 80); await pg.wait_for_timeout(1200)
            check(f'  and back down', await top() < t2 - 60)
            await pg.mouse.wheel(0, 200); await pg.wait_for_timeout(600)
            check(f'  the mouse wheel still scrolls it', await top() > 0)
            await pg.evaluate(f"MASS.views.get('{sec}').closeOpen(false)"); await pg.wait_for_timeout(800)
        # a flick along the shelf (a drag arriving as a mouse) glides on after letting go, and a touch stops it
        await pg.evaluate("MASS.setSection('albums')"); await pg.wait_for_timeout(1500)
        left = lambda: pg.evaluate("document.querySelector('.shelf.active').scrollLeft")
        await pg.evaluate("document.querySelector('.shelf.active').scrollLeft = 0"); await pg.wait_for_timeout(300)
        await pg.mouse.move(1800, 300); await pg.mouse.down()
        for k in range(1, 9): await pg.mouse.move(1800 - 50 * k, 300); await pg.wait_for_timeout(16)
        await pg.mouse.up(); l0 = await left(); await pg.wait_for_timeout(1500); l1 = await left()
        check('a flick along the shelf glides on after letting go', l1 > l0 + 300, (l0, l1))
        check('  and opens nothing', await pg.evaluate("MASS.views.get('albums').open") == -1)
        await pg.mouse.move(1800, 300); await pg.mouse.down()
        for k in range(1, 9): await pg.mouse.move(1800 - 50 * k, 300); await pg.wait_for_timeout(16)
        await pg.mouse.up(); await pg.wait_for_timeout(150)
        await pg.mouse.move(1200, 300); await pg.mouse.down(); l2 = await left(); await pg.wait_for_timeout(400); l3 = await left(); await pg.mouse.up()
        await pg.wait_for_timeout(600)
        check('  a touch on the shelf stops it, and only stops it (nothing opens)', abs(l3 - l2) < 2 and await pg.evaluate("MASS.views.get('albums').open") == -1, (l2, l3))
        await pg.mouse.move(1500, 300); await pg.mouse.down()
        for k in range(1, 9): await pg.mouse.move(1500 - 30 * k, 300); await pg.wait_for_timeout(16)
        await pg.wait_for_timeout(300); await pg.mouse.up(); l4 = await left(); await pg.wait_for_timeout(800)
        check('  a drag that stopped before letting go doesn\'t glide', abs(await left() - l4) < 2)
        # a tape's inlay card
        await pg.evaluate("MASS.setSection('playlists')"); await pg.wait_for_timeout(1500)
        n = await pg.locator('.deck-view .tsp').count()
        for k in range(n):
            await pg.locator('.deck-view .tsp').nth(k).click(); await pg.wait_for_timeout(1500)
            long = await pg.evaluate("(() => { const o = document.querySelector('.dk-inlay ol'); return o && o.scrollHeight > o.clientHeight + 40; })()")
            if long: break
        box = await pg.evaluate("(() => { const r = document.querySelector('.dk-inlay ol').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
        await mouse_drag(pg, box[0], box[1] + 60, box[1] - 60); await pg.wait_for_timeout(1200)
        check('a tape\'s inlay card scrolls with a drag arriving as a mouse, and plays nothing', await pg.evaluate("document.querySelector('.dk-inlay ol').scrollTop") > 40
              and not await pg.evaluate('MASS.player.playing'))
        await pg.locator('.dk-inlay li').nth(2).click(); await pg.wait_for_timeout(1500)
        check('  a tap on a track still plays it', await pg.evaluate('MASS.player.playing'))
        # A-Z along a long rack of tapes
        await pg.evaluate("(() => { const v = MASS.views.get('playlists'); const many = []; for (let k = 0; k < 8; k++) v.items.forEach(a => many.push({ ...a, key: a.key + k, title: String.fromCharCode(65 + (k * 3 + many.length) % 26) + a.title })); v.setItems(many); })()")
        await pg.wait_for_timeout(500)
        check('the rack has A-Z', await pg.locator('#letters .active button:not(:disabled)').count() > 10)
        await pg.click('#letters .active button[data-l="M"]'); await pg.wait_for_timeout(1200)
        at = await pg.evaluate("(() => { const v = MASS.views.get('playlists'), r = v.spines[v.firstOf.M].getBoundingClientRect(), rr = v.r.rack.getBoundingClientRect(); return Math.round(r.left - rr.left); })()")
        check('  a letter slides the rack to the first tape with it, at the left end, and lights the letter', 0 <= at < 60
              and await pg.evaluate("document.querySelector('#letters .active button.on').dataset.l") == 'M', at)
        check('no errors', not errs, errs)
        await b.close()

try: asyncio.run(main())
finally: files.terminate()
print('ALL OK' if ok else 'SOME FAILED')
