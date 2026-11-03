"""End-to-end test of the background work after start (colours and text fitting) and of long jumps along the shelf.
Start the mock first (python3 tests/mock_ma.py 8097), then: python3 tests/e2e_warmup.py 8097"""
import asyncio, sys
from playwright.async_api import async_playwright
PORT = sys.argv[1] if len(sys.argv) > 1 else '8097'
URL = f'http://127.0.0.1:{PORT}/app/index.html'
ok = True
def check(label, cond, extra=''):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + label, extra)
BUSY = "(() => { const v = MASS.views.get('albums'); return v.fitBg.length + v.fitNow.length + v.palBg.length + v.palQueue.length + v.palActive })()"

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={'width': 2560, 'height': 720})
        pg = await ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)))
        await pg.goto(URL); await pg.wait_for_selector('.shelf.active .book'); await pg.wait_for_timeout(1500)
        n = await pg.evaluate("MASS.views.get('albums').count")
        # ---- the background work ----
        await pg.wait_for_function(f"{BUSY} === 0", timeout=90000)
        r = await pg.evaluate("""(() => { const v = MASS.views.get('albums'); const over = el => el.scrollHeight > el.clientHeight + 1 || el.scrollWidth > el.clientWidth + 1; let bad = 0;
          for (const b of v.books) { b.style.contentVisibility = 'visible'; if ([...b.querySelectorAll('.s-txt>div,.s-t,.s-a')].some(over)) bad++; b.style.contentVisibility = ''; }
          return { fitted: v.books.filter(b => b._fitted).length, coloured: v.items.filter(a => !a.image || a.palDone).length, overflowing: bad } })()""")
        check('in the background, every spine gets its text fitted (and none is left overflowing)', r['fitted'] == n and r['overflowing'] == 0, (r, n))
        check('in the background, every spine gets the colours of its artwork', r['coloured'] == n, r)
        await pg.wait_for_timeout(3500)
        saved = await pg.evaluate("Object.keys(JSON.parse(localStorage.getItem('mass.pal.1') || '{}')).length")
        check('the colours are kept in the browser', saved >= n - 5, (saved, n))
        # ---- the next start: colours come from what was kept, with no artwork requests for them ----
        pg2 = await ctx.new_page(); reqs = []
        pg2.on('request', lambda rq: reqs.append(rq.url) if '/imageproxy/' in rq.url and 'size=64' in rq.url else None)   # 64px: artwork fetched only to work out colours
        pg2.on('pageerror', lambda e: errs.append('PAGEERR2 ' + str(e)))
        await pg2.goto(URL); await pg2.wait_for_selector('.shelf.active .book')
        c = await pg2.evaluate("(() => { const v = MASS.views.get('albums'); return v.items.filter(a => !a.image || a.palDone).length })()")
        check('at the next start the spines already have their colours', c == n, (c, n))
        await pg2.wait_for_timeout(8000)
        check('...and no artwork is fetched to work them out', len(reqs) == 0, len(reqs))
        # ---- a long jump goes straight to the destination and glides the last stretch ----
        await pg2.wait_for_function(f"{BUSY} === 0", timeout=90000)
        j = await pg2.evaluate("""new Promise(res => { const v = MASS.views.get('albums'), L = 'S', btn = [...document.querySelectorAll('#letters button')].find(b => b.textContent.trim() === L);
          const target = v.finalLeft(v.firstOf[L], -1), from = v.root.scrollLeft; btn.click();
          const first = v.root.scrollLeft; setTimeout(() => res({ target, from, first, last: v.root.scrollLeft }), 1500) })""")
        check('a long jump starts close to the destination (it does not slide past every spine on the way)', abs(j['first'] - j['target']) <= 1600 and abs(j['target'] - j['from']) > 5000, j)
        check('...and ends on it', abs(j['last'] - j['target']) <= 2, j)
        check('no errors', not errs, errs)
        await b.close()
asyncio.run(main())
print('ALL OK' if ok else 'SOME FAILED')
