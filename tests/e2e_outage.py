"""Music Assistant away for a minute and back: the display keeps to one reconnect loop and picks up again when
Music Assistant returns. Before this fix every failed try started another loop, so an outage of a few minutes
filled the memory and crashed the browser ("Aw, Snap", error code 9)."""
import asyncio, json, pathlib, subprocess, sys, tempfile, time
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
MA, PORT = 8089, 9421; APP = f'http://127.0.0.1:{PORT}/'
def mock(): return subprocess.Popen([sys.executable, str(ROOT / 'tests/mock_ma.py'), str(MA)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
ok = True
def check(name, cond, extra=''):
    global ok
    print(('PASS' if cond else 'FAIL'), name, extra); ok = ok and cond
async def main():
    global m
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 2560, 'height': 720})
        # count the sockets the page opens
        await pg.add_init_script("""(() => { window.__ws = 0;
          window.WebSocket = new Proxy(window.WebSocket, { construct(W, a) { window.__ws++; return new W(...a); } }); })()""")
        await pg.goto(APP + '?browse=60'); await pg.wait_for_selector('.shelf.active .book')
        start = await pg.evaluate('window.__ws')
        m.kill(); m.wait(); await asyncio.sleep(60)
        tries = await pg.evaluate('window.__ws') - start
        # one loop waits 2 s, growing to 15 s: about 8 tries a minute. The doubling loops made thousands.
        check('one reconnect loop while Music Assistant is away', tries <= 15, f'({tries} tries in 60 s)')
        m = mock(); await asyncio.sleep(25);
        bad = await pg.evaluate("document.getElementById('status').classList.contains('bad') ? document.getElementById('statusText').textContent : ''")
        check('reconnects when it comes back', not bad, repr(bad[:60]))
        check('the shelves still work', await pg.locator('.shelf.active .book').count() > 0)
        await b.close()
m = mock(); tmp = tempfile.mkdtemp()
(pathlib.Path(tmp) / 'settings.json').write_text(json.dumps({'ma': {'server': f'http://127.0.0.1:{MA}', 'token': 'testtoken'}, 'player': 'player1'}))
srv = subprocess.Popen([sys.executable, str(ROOT / 'serve.py'), str(PORT), '--settings', tmp + '/settings.json'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(3)
try: asyncio.run(main())
finally: srv.terminate(); m.terminate()
print('ALL PASSED' if ok else 'SOME FAILED')
