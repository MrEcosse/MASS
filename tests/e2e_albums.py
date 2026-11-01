"""End-to-end album tests against tests/mock_ma.py (start it first: python3 tests/mock_ma.py 8097)."""
import asyncio, json, sys, urllib.request
PORT=sys.argv[1] if len(sys.argv)>1 else '8097'
from playwright.async_api import async_playwright
def log(): return json.load(urllib.request.urlopen('http://127.0.0.1:'+PORT+'/_test/log'))
def cnt(name): return sum(1 for c,a in log() if c==name)
ok=True
def check(label,cond,extra=''):
    global ok; ok&=bool(cond); print(('PASS ' if cond else 'FAIL ')+label,extra)
async def st(pg): return await pg.evaluate("(()=>{const v=MASS.views.get('albums');return{open:v.open,play:v.playIdx(),playing:MASS.player.playing,track:MASS.player.index}})()")
BOOK='.shelf.active .book'
OPEN='.shelf.active .book.open '
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        pg=await b.new_page(viewport={'width':2560,'height':720})
        errs=[]
        pg.on('console',lambda m: errs.append(m.text) if m.type in('error','warning') and 'ERR_TUNNEL' not in m.text and '404 (Not Found)' not in m.text else None)
        pg.on('pageerror',lambda e: errs.append('PAGEERR '+str(e)))
        # the start-up animation: shown first, then it gives way to the shelf
        await pg.goto('http://127.0.0.1:'+PORT+'/app/index.html?splash'); await pg.wait_for_timeout(600)
        sp0=await pg.evaluate("[!document.getElementById('splash').classList.contains('gone'), document.querySelector('#splash img').complete && document.querySelector('#splash img').naturalWidth>0, getComputedStyle(document.getElementById('splashMsg')).opacity]")
        await pg.wait_for_timeout(3000)
        early=await pg.evaluate("[!!(window.MASS&&MASS.views.size), document.getElementById('splash').classList.contains('gone')]")
        check('nothing is built while the animation plays', early==[False,False], early)
        await pg.wait_for_function("document.getElementById('splash').classList.contains('loading')", timeout=8000)
        lg=await pg.evaluate("[document.querySelector('#splash .sp-logo').naturalWidth>0, document.getElementById('splash').classList.contains('gone')]")
        check('when it has played, the MASS logo shows while the library loads', lg==[True,False], lg)
        await pg.wait_for_function("getComputedStyle(document.getElementById('splash')).visibility==='hidden'", timeout=15000)
        sp1=await pg.evaluate("[getComputedStyle(document.getElementById('splash')).visibility, MASS.views.get('albums').count]")
        check('the start-up animation shows first, without the loading line', sp0[0] and sp0[1] and float(sp0[2])==0, sp0)
        check('then it gives way to the shelf', sp1==['hidden',620], sp1)
        await pg.goto('http://127.0.0.1:'+PORT+'/app/index.html?browse=3')
        await pg.wait_for_selector(BOOK); await pg.wait_for_timeout(1500)
        # 1 tap = browse only
        await pg.locator(BOOK).nth(8).click(); await pg.wait_for_timeout(1800)
        s=await st(pg); check('tap opens without playing',s['open']==8 and s['play']==-1 and cnt('player_queues/play_media')==0,s)
        check('eyebrow says Browsing',(await pg.text_content(OPEN+'.eyebrow')).startswith('Browsing'))
        check('hint shows return to shelf','shelf' in (await pg.inner_text(OPEN+'.hint')))
        # 2 timeout restacks
        await pg.wait_for_timeout(4200); s=await st(pg); check('idle browse restacks album',s['open']==-1,s)
        # 3 play button
        await pg.locator(BOOK).nth(8).click(); await pg.wait_for_timeout(1500)
        await pg.locator(OPEN+'.b-play').click(); await pg.wait_for_timeout(1200)
        s=await st(pg); check('play button starts playback',s['play']==8 and s['playing'] and cnt('player_queues/play_media')==1,s)
        check('eyebrow says Now playing',(await pg.text_content(OPEN+'.eyebrow')).startswith('Now playing'))
        check('pill visible',not await pg.evaluate('document.getElementById("nowpill").hidden'))
        # 4 browse another while playing
        await pg.locator(BOOK).nth(20).click(); await pg.wait_for_timeout(1800)
        s=await st(pg); check('browsing another keeps playing',s['open']==20 and s['play']==8 and s['playing'],s)
        check('no stop sent while browsing',cnt('player_queues/stop')==0)
        check('hint says back to now playing','now playing' in (await pg.inner_text(OPEN+'.hint')).lower())
        # 5 pill jumps back
        await pg.locator('#nowpill').click(); await pg.wait_for_timeout(1800)
        s=await st(pg); check('pill returns to playing album',s['open']==8,s)
        # 6 timeout returns to playing album
        await pg.locator(BOOK).nth(20).click(); await pg.wait_for_timeout(1500)
        await pg.wait_for_timeout(4200); s=await st(pg); check('idle browse returns to playing album',s['open']==8 and s['play']==8,s)
        # 7 track tap on a browsed album starts that track
        await pg.locator(BOOK).nth(20).click(); await pg.wait_for_timeout(1800)
        await pg.locator(OPEN+'.row').nth(3).click(); await pg.wait_for_timeout(1500)
        s=await st(pg); idx=[a for c,a in log() if c=='player_queues/play_index'][-1:]
        check('track tap on browsed album plays that track',s['open']==20 and s['play']==20 and s['track']==3 and idx and idx[0]['index']==3,(s,idx))
        # 8 shelve while playing stops
        await pg.locator(OPEN+'.close').click(); await pg.wait_for_timeout(1500)
        s=await st(pg); check('stop & shelve stops and clears pill',s['open']==-1 and s['play']==-1 and cnt('player_queues/stop')==1 and await pg.evaluate('document.getElementById("nowpill").hidden'),s)
        # 9 shelve of a merely-browsed album does not stop
        await pg.locator(BOOK).nth(30).click(); await pg.wait_for_timeout(1500)
        await pg.locator(OPEN+'.close').click(); await pg.wait_for_timeout(1200)
        check('shelving a browsed album sends no stop',cnt('player_queues/stop')==1)
        # 10 remote start while nothing viewed -> opens
        urllib.request.urlopen('http://127.0.0.1:'+PORT+'/_test/play?uri=library://album/300'); await pg.wait_for_timeout(2500)
        s=await st(pg); t=await pg.evaluate("(()=>{const v=MASS.views.get('albums');return v.items[v.open]&&v.items[v.open].uri})()"); check('remote play opens album when not browsing',s['open']>=0 and s['open']==s['play'] and t=='library://album/300',(s,t))
        # 11 remote start while browsing elsewhere -> no yank
        await pg.locator(BOOK).nth(40).click(); await pg.wait_for_timeout(1200)
        urllib.request.urlopen('http://127.0.0.1:'+PORT+'/_test/play?uri=library://album/301'); await pg.wait_for_timeout(700)
        s=await st(pg); check('remote play does not yank a browsed album',s['open']==40 and s['play']>=0 and s['play']!=40,s)
        await pg.wait_for_timeout(4200); s=await st(pg); t=await pg.evaluate("(()=>{const v=MASS.views.get('albums');return v.items[v.open]&&v.items[v.open].uri})()")
        check('...then timeout shows the new playing album',s['open']==s['play'] and t=='library://album/301',(s,t))
        print('console problems:',errs)
        print('ALL OK' if ok else 'SOME FAILED')
        await b.close()
asyncio.run(main())
