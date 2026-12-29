"""End-to-end tests of the Sources and Room pages together, with WHARP: one button for both, a swipe (or a dot) between
them, and a source of its own (the TV) keeping the display on its controls, without the shelves' tabs, until Music is
chosen, here or elsewhere. Start the mock first (python3 tests/mock_ma.py 8097), then: python3 tests/e2e_avpages.py 8097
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
 'acts':{'TV':{'layout':'tv'},'Fire TV':{'layout':'box'},'Play a CD':{'layout':'disc'},'Vinyl':{'layout':'volume'},'Music':{'layout':'music'}}}
post(APP+f'api/setup?k={CODE}',{'wharp':W,'room':{'title':'Living Room','climate':['climate.living_room'],'switches':[],'covers':[],'scenes':['scene.evening','scene.movie_night']}})
ok=True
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
    check('no page errors', not errs, errs)
    await b.close()
try: asyncio.run(main())
finally:
  for x in (srv,ha): x.terminate()
print('ALL OK' if ok else 'SOME FAILED'); sys.exit(0 if ok else 1)
