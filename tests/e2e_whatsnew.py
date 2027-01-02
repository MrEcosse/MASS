"""End-to-end tests of "What's new" (core/whatsnew.js): once after an update to a new version, put away with a tap and
not shown again; never on a new install. Start the mock first (python3 tests/mock_ma.py 8097), then:
python3 tests/e2e_whatsnew.py 8097   (it starts serve.py on port 9397, with an update record beside its settings)"""
import asyncio, json, pathlib, re, subprocess, sys, tempfile, time
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
PORT = 9397; APP = f'http://127.0.0.1:{PORT}/'
MA = 'http://127.0.0.1:' + (sys.argv[1] if len(sys.argv) > 1 else '8097')
VERSION = re.search(r"VERSION = '([^']+)'", (ROOT / 'core' / 'version.js').read_text()).group(1)
ok = True
def check(label, cond, extra=''):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + label, extra)

def start(tmp, updated):
    (pathlib.Path(tmp) / 'settings.json').write_text(json.dumps({'ma': {'server': MA, 'token': 'testtoken'}, 'player': 'player1'}))
    if updated:   # (a settled update: MASS came to this version from an older one, and the display came back)
        (pathlib.Path(tmp) / 'update.json').write_text(json.dumps({'status': 'ok', 'from_version': '1.1.1', 'to_version': VERSION, 'at': time.time()}))
    srv = subprocess.Popen([sys.executable, str(ROOT / 'serve.py'), str(PORT), '--settings', tmp + '/settings.json'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5); return srv

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 2560, 'height': 720})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        async def load():
            await pg.goto(APP + '?browse=60'); await pg.wait_for_selector('.shelf.active .book'); await pg.wait_for_timeout(4500)
        tmp = tempfile.mkdtemp(); srv = start(tmp, True)
        try:
            await load()
            card = pg.locator('#whatsnew.on')
            check(f'after an update to {VERSION}: "What\'s new" shows', await card.count() == 1)
            txt = await pg.locator('#whatsnew').inner_text() if await card.count() else ''
            check('...with the version, its lines and a QR code for the community', VERSION in txt and 'Sources' in txt and await pg.locator('#whatsnew svg').count() == 1, txt[:120])
            await pg.locator('#whatsnew .wn-ok').click(); await pg.wait_for_timeout(1000)
            check('a tap puts it away', await pg.locator('#whatsnew').count() == 0)
            s = json.loads((pathlib.Path(tmp) / 'settings.json').read_text())
            check('...and the display remembers it has shown this version', s.get('seen') == VERSION, s.get('seen'))
            await load()
            check('reloaded: not shown again', await pg.locator('#whatsnew').count() == 0)
        finally: srv.terminate(); time.sleep(0.5)
        tmp = tempfile.mkdtemp(); srv = start(tmp, False)
        try:
            await load()
            check('a new install (no update): no "What\'s new"', await pg.locator('#whatsnew').count() == 0)
            # which versions' lines: every one after the version it came from, up to this one
            got = await pg.evaluate("""async () => { const w = await import('/core/whatsnew.js');
              return { old: w.linesFor('1.1.1').length, same: w.linesFor(w.WHATS_NEW && Object.keys(w.WHATS_NEW).sort().pop()).length,
                       now: w.linesFor('99.0.0').length }; }""")
            check('from an older version: the lines of the versions since (1.2.0\'s on the way to ' + VERSION + ')', got['old'] >= 4, got)
            check('from the newest version with lines, or a later one: none', got['same'] == 0 and got['now'] == 0, got)
        finally: srv.terminate()
        check('no page errors', not errs, errs)
        await b.close()
asyncio.run(main())
print('ALL OK' if ok else 'SOME FAILED'); sys.exit(0 if ok else 1)
