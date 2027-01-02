"""End-to-end tests of the Sources and Room pages together, with WHARP: one button for both, a swipe (or a dot) between
them, and a source of its own (the TV) keeping the display on its controls, without the shelves' tabs, until Music is
chosen, here or elsewhere. A Music activity linked to a player: choosing it goes to that player, and playing on that
player starts the activity first (but never over the TV). Start the mock with more players first
(python3 tests/mock_ma.py 8097 players), then: python3 tests/e2e_avpages.py 8097
(it starts serve.py on port 9361 and tests/mock_ha.py on port 9362)"""
import asyncio, json, pathlib, subprocess, sys, tempfile, time, urllib.request
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
PORT, HA_PORT = 9361, 9362; APP, HA = f'http://127.0.0.1:{PORT}/', f'http://127.0.0.1:{HA_PORT}'
MA = 'http://127.0.0.1:' + (sys.argv[1] if len(sys.argv) > 1 else '8097')
tmp=tempfile.mkdtemp()
(pathlib.Path(tmp)/'settings.json').write_text(json.dumps({'ma':{'server':MA,'token':'testtoken'},'player':'player1','ha':{'server':HA,'token':'hatoken'}}))
ha=subprocess.Popen([sys.executable,str(ROOT/'tests/mock_ha.py'),str(HA_PORT)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
srv=subprocess.Popen([sys.executable,str(ROOT/'serve.py'),str(PORT),'--settings',tmp+'/settings.json'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
time.sleep(1.5)
def post(u,b): return json.load(urllib.request.urlopen(urllib.request.Request(u,data=json.dumps(b).encode(),headers={'Content-Type':'application/json'})))
CODE=post(APP+'api/pair',{})['code']
W={'selector':'input_select.wharp_activity','script':'script.wharp_send_key_lounge','left':'clock',
 'acts':{'TV':{'layout':'tv'},'Fire TV':{'layout':'box'},'Play a CD':{'layout':'disc'},'Vinyl':{'layout':'volume'},'Music':{'layout':'music','player':'kitchen'}}}
post(APP+f'api/setup?k={CODE}',{'wharp':W,'room':{'title':'Living Room','climate':['climate.living_room'],'switches':[],'covers':[],'scenes':['scene.evening','scene.movie_night']}})
ok=True
def calls(): return [(c['path'][len('/api/services/'):], c['data']) for c in json.load(urllib.request.urlopen(HA + '/_calls'))]
def chose(o): return ('input_select/select_option', {'entity_id': 'input_select.wharp_activity', 'option': o}) in calls()
OPEN = '.shelf.active .book.open '
def check(l,c,x=''):
  global ok; ok&=bool(c); print(('PASS ' if c else 'FAIL ')+l,x)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':2560,'height':720})
    errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
    await pg.goto(APP+'?browse=60'); await pg.wait_for_selector('.shelf.active .book'); await pg.wait_for_timeout(3000)
    ds=lambda k: pg.evaluate(f"document.body.dataset.{k}||''")
    check('both set up: one button (Room\'s hidden)', await pg.locator('#sourcesBtn').is_visible() and await pg.locator('#roomBtn').is_hidden())
    await pg.locator('#sourcesBtn').click(); await pg.wait_for_timeout(1200)
    check('the button opens Sources, dots show', await ds('sources')=='on' and await pg.locator('#sources .pg-dots').is_visible())
    # swipe left on an empty part of the page
    await pg.mouse.move(1160,330); await pg.mouse.down(); await pg.mouse.move(860,335,steps=8); await pg.mouse.up(); await pg.wait_for_timeout(800)
    check('swipe left: the Room page', await ds('room')=='on' and await ds('sources')=='', (await ds('room'), await ds('sources')))
    await pg.mouse.move(300,330); await pg.mouse.down(); await pg.mouse.move(600,335,steps=8); await pg.mouse.up(); await pg.wait_for_timeout(800)
    check('swipe right: back to Sources', await ds('sources')=='on' and await ds('room')=='')
    await pg.locator('#sourcesBtn').click(); await pg.wait_for_timeout(600)
    check('the button again, on Sources: back to the shelves', await ds('sources')=='' and await ds('room')=='')
    await pg.locator('#sourcesBtn').click(); await pg.wait_for_timeout(1200)
    await pg.locator('#sources .sr-pb[data-o="TV"]').click(); await pg.wait_for_timeout(2500)
    check('TV on: the tabs go', await ds('av')=='on' and not await pg.locator('#modes').is_visible())
    await pg.locator('#sourcesBtn').click(); await pg.wait_for_timeout(600)
    check('TV on: the button doesn\'t leave the controls', await ds('sources')=='on')
    await pg.locator('#sources .pg-dots i[data-pg=room]').click(); await pg.wait_for_timeout(600)
    check('a dot goes to the Room page', await ds('room')=='on')
    await pg.locator('#sourcesBtn').click(); await pg.wait_for_timeout(600)
    check('TV on: the button from Room goes back to the controls', await ds('sources')=='on' and await ds('room')=='')
    await pg.locator('#sources .sr-pb[data-o="Music"]').click(); await pg.wait_for_timeout(3500)
    check('Music: back to the shelves, with the tabs', await ds('sources')=='' and await ds('av')=='' and await pg.locator('#modes').is_visible())
    post(HA+'/_set',{'entity_id':'input_select.wharp_activity','state':'Fire TV'}); await pg.wait_for_timeout(17000)
    check('Fire TV chosen elsewhere: its controls come up by themselves', await ds('sources')=='on' and await ds('av')=='on')
    post(HA+'/_set',{'entity_id':'input_select.wharp_activity','state':'Music'}); await pg.wait_for_timeout(5000)
    check('Music chosen elsewhere: back to the shelves', await ds('sources')=='' and await ds('av')=='')
    q = lambda: pg.evaluate("window.MASS.backend.queueId")
    check('...and Music, linked to the Kitchen, put the display on the Kitchen', await q() == 'kitchen', await q())
    # everything off; playing on the Kitchen from the shelves starts Music first
    post(HA+'/_set',{'entity_id':'input_select.wharp_activity','state':'Off'}); post(HA+'/_reset',{}); await pg.wait_for_timeout(1000)
    await pg.wait_for_function("!document.body.dataset.sources && !document.body.dataset.room")
    await pg.evaluate("window.__toasts=[]; new MutationObserver(()=>window.__toasts.push(document.getElementById('toast').textContent)).observe(document.getElementById('toast'),{childList:true,characterData:true,subtree:true})")
    await pg.locator('.shelf.active .book').nth(3).click(); await pg.wait_for_timeout(1500)
    await pg.locator(OPEN + '.b-play').click(); await pg.wait_for_timeout(2500)
    check('all off, play on the linked player: the Music activity starts', chose('Music'), calls())
    await pg.locator(OPEN + '.b-play').click(); await pg.wait_for_timeout(1500)   # pause
    # the TV on: playing doesn't switch it off, it says so
    post(HA+'/_set',{'entity_id':'input_select.wharp_activity','state':'TV'}); post(HA+'/_reset',{})
    await pg.evaluate("window.MASS.sources.got({ok:true, options: window.MASS.sources.st.options, off: window.MASS.sources.st.off, state:'TV'})")
    await pg.evaluate("import('./core/player.js').then(m => m.toggle())"); await pg.wait_for_timeout(2500)
    check('the TV on: playing on it doesn\'t switch the TV off', not chose('Music'), calls())
    check('...and says so', any('TV is on' in x for x in await pg.evaluate("window.__toasts")), '')
    # a player with no link: nothing to start
    post(HA+'/_set',{'entity_id':'input_select.wharp_activity','state':'Off'}); post(HA+'/_reset',{})
    await pg.evaluate("window.MASS.sources.got({ok:true, options: window.MASS.sources.st.options, off: window.MASS.sources.st.off, state:'Off'})")
    await pg.evaluate("window.MASS.backend.setPlayer('player1')"); await pg.wait_for_timeout(1500)
    await pg.evaluate("import('./core/player.js').then(m => m.toggle())"); await pg.wait_for_timeout(2500)
    check('a player with no link (Living Room): no activity is started', not chose('Music'), calls())
    # set up before the phone asked which player Music plays on (no link at all): the display's own player goes with it
    W2 = json.loads(json.dumps(W)); W2['acts']['Music'].pop('player')
    post(APP+f'api/setup?k={CODE}', {'wharp': W2}); await pg.wait_for_timeout(4000)
    own = await pg.evaluate("window.MASS.backend.queueId")
    post(HA+'/_set',{'entity_id':'input_select.wharp_activity','state':'Off'}); post(HA+'/_reset',{})
    await pg.evaluate("window.MASS.sources.got({ok:true, options: window.MASS.sources.st.options, off: window.MASS.sources.st.off, state:'Off'})")
    await pg.evaluate("window.MASS.sources.hide(); window.MASS.room && window.MASS.room.hide()"); await pg.wait_for_timeout(600)
    await pg.locator('.shelf.active .book').nth(5).click(); await pg.wait_for_timeout(1500)
    await pg.locator(OPEN + '.b-play').click(); await pg.wait_for_timeout(2500)
    check(f'no player linked to Music: playing on the display\'s own player ({own}) with all off starts Music', chose('Music'), calls())
    check('no page errors', not errs, errs)
    await b.close()
try: asyncio.run(main())
finally:
  for x in (srv,ha): x.terminate()
print('ALL OK' if ok else 'SOME FAILED'); sys.exit(0 if ok else 1)
