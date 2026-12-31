"""End-to-end test of translations: a made-up language file (lang/zz.json), chosen on the phone; the display reloads in
it, untranslated phrases stay English, and placeholders are filled in. Also the tool: new, check, update.
Start the mock first (python3 tests/mock_ma.py 8097), then: python3 tests/e2e_lang.py 8097"""
import asyncio, json, pathlib, subprocess, sys, tempfile, time, urllib.request
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
MA = 'http://127.0.0.1:' + (sys.argv[1] if len(sys.argv) > 1 else '8097')
PORT = 9341; APP = f'http://127.0.0.1:{PORT}/'
ZZ = ROOT / 'lang' / 'zz.json'
ok = True
def check(label, cond, extra=''):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + label, extra)
def tool(*a): return subprocess.run([sys.executable, str(ROOT / 'tools' / 'lang.py'), *a], capture_output=True, text=True)

r = tool('new', 'zz', 'Zedish')
d = json.loads(ZZ.read_text())
check('the tool starts a translation with every phrase, empty', r.returncode == 0 and d['_language'] == 'Zedish'
      and 'Opening the shelf' in d and d['Opening the shelf'] == '' and len(d) > 300)
d.update({'Albums': 'Alben', 'Party': 'Feier', 'Back to the shelf': 'Zurück zum Regal', '{n} min': '{n} Minuten', 'Shelve': 'Wegstellen'})
ZZ.write_text(json.dumps(d, ensure_ascii=False))
check('check counts what is done', '5 of' in tool('check', 'zz').stdout)
d['{name} is back'] = '{nom} ist zurück'; ZZ.write_text(json.dumps(d, ensure_ascii=False))
r = tool('check', 'zz'); check('check catches a changed placeholder', r.returncode == 1 and 'placeholders differ' in r.stdout, r.stdout)
del d['{name} is back']; d['An old phrase'] = 'Ein alter Satz'; del d['Paused']; ZZ.write_text(json.dumps(d, ensure_ascii=False))
tool('update', 'zz'); d2 = json.loads(ZZ.read_text())
check('update adds new phrases and keeps old translations under _unused', 'Paused' in d2 and d2['_unused'] == {'An old phrase': 'Ein alter Satz'}
      and d2['Albums'] == 'Alben')

tmp = tempfile.mkdtemp()
(pathlib.Path(tmp) / 'settings.json').write_text(json.dumps({'ma': {'server': MA, 'token': 'testtoken'}, 'player': 'player1'}))
srv = subprocess.Popen([sys.executable, str(ROOT / 'serve.py'), str(PORT), '--settings', tmp + '/settings.json'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
def post(url, body): return json.load(urllib.request.urlopen(urllib.request.Request(url, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})))
CODE = post(APP + 'api/pair', {})['code']

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 2560, 'height': 720})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(APP + '?browse=60'); await pg.wait_for_selector('.shelf.active .book'); await pg.wait_for_timeout(1000)
        check('English to start with', (await pg.locator('#modes button').first.inner_text()).strip().upper() == 'ALBUMS')
        st = json.load(urllib.request.urlopen(APP + f'api/setup?k={CODE}'))
        check('the phone is told which translations there are', st.get('languages', {}).get('zz') == 'Zedish', st.get('languages'))
        check('...and an AI draft says so after its name', all(v.endswith('(draft)') for k, v in st.get('languages', {}).items() if k in ('de', 'es', 'fr')), st.get('languages'))
        try: post(APP + f'api/setup?k={CODE}', {'lang': 'xx'}); bad = False
        except urllib.error.HTTPError: bad = True
        check('a language with no file is refused', bad)
        post(APP + f'api/setup?k={CODE}', {'lang': 'zz'})
        await pg.wait_for_timeout(6000); await pg.wait_for_selector('.shelf.active .book')
        tab = (await pg.locator('#modes button').first.inner_text()).strip()
        check('chosen on the phone: the display reloads in it', tab.upper() == 'ALBEN' and await pg.evaluate("document.documentElement.lang") == 'zz', tab)
        check('...and what is not translated yet stays English', 'PLAYLISTS' in (await pg.locator('#modes').inner_text()).upper())
        await pg.locator('.shelf.active .book').first.click(); await pg.wait_for_timeout(1200)
        info = await pg.locator('.shelf.active .info').first.inner_text()
        check('placeholders are filled in, in the translation', 'MINUTEN' in info.upper() and 'WEGSTELLEN' in info.upper(), info[:120])
        post(APP + f'api/setup?k={CODE}', {'lang': 'en'}); await pg.wait_for_timeout(6000); await pg.wait_for_selector('.shelf.active .book')
        check('back to English', (await pg.locator('#modes button').first.inner_text()).strip().upper() == 'ALBUMS')
        check('no errors in the page', not errs, errs)
        await b.close()
try: asyncio.run(main())
finally:
    srv.terminate(); ZZ.unlink(missing_ok=True)
print('ALL OK' if ok else 'SOME FAILED')
