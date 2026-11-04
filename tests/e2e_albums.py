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
        check('browsing shows the play button ready to play',not await pg.evaluate(f"document.querySelector('{OPEN}.info').classList.contains('is-playing')"))
        check('hint shows return to shelf','shelf' in (await pg.inner_text(OPEN+'.hint')))
        # 2 timeout restacks
        await pg.wait_for_timeout(4200); s=await st(pg); check('idle browse restacks album',s['open']==-1,s)
        # 3 play button
        await pg.locator(BOOK).nth(8).click(); await pg.wait_for_timeout(1500)
        await pg.locator(OPEN+'.b-play').click(); await pg.wait_for_timeout(1200)
        s=await st(pg); check('play button starts playback',s['play']==8 and s['playing'] and cnt('player_queues/play_media')==1,s)
        check('playing shows the pause button',await pg.evaluate(f"document.querySelector('{OPEN}.info').classList.contains('is-playing')"))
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
        s=await st(pg); pm=[a for c,a in log() if c=='player_queues/play_media'][-1:]
        check('track tap on browsed album plays that track (started there directly)',s['open']==20 and s['play']==20 and s['track']==3 and pm and pm[0].get('start_item','').endswith('_3'),(s,pm))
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
        # ---- the line above the title, and holding Play or a track ----
        await pg.goto('http://127.0.0.1:'+PORT+'/app/index.html?browse=60'); await pg.wait_for_selector(BOOK); await pg.wait_for_timeout(1200)
        await pg.locator(BOOK).nth(5).click(); await pg.wait_for_timeout(1800)
        eb=await pg.text_content(OPEN+'.eyebrow')
        check('the line above the title no longer says Browsing or Now playing', 'BROWSING' not in eb.upper() and 'NOW PLAYING' not in eb.upper() and 'tracks' in eb, eb)
        lines=await pg.evaluate(f"(()=>{{const e=document.querySelector('{OPEN}.eyebrow').getBoundingClientRect(),c=document.querySelector('{OPEN}.close').getBoundingClientRect();return [Math.round(e.top+e.height/2),Math.round(c.top+c.height/2)]}})()")
        check('Shelve sits on the same line', abs(lines[0]-lines[1])<=3, lines)
        uri=await pg.evaluate("(()=>{const v=MASS.views.get('albums');return v.items[v.open].uri})()")
        n_before=cnt('player_queues/play_media')
        box=await pg.locator(OPEN+'.b-play').bounding_box()
        await pg.mouse.move(box['x']+box['width']/2,box['y']+box['height']/2); await pg.mouse.down(); await pg.wait_for_timeout(800); await pg.mouse.up(); await pg.wait_for_timeout(300)
        opts=await pg.evaluate("[...document.querySelectorAll('#holdMenu.on button b')].map(b=>b.textContent)")
        check('holding Play offers play now, play next and add to the queue', opts==['Play now','Play next','Add to end of queue'], opts)
        check('...and holding does not also play', cnt('player_queues/play_media')==n_before)
        n0=cnt('player_queues/play_media')
        await pg.locator('#holdMenu button', has_text='Add to end of queue').click(); await pg.wait_for_timeout(800)
        pm=[a for c,a in log() if c=='player_queues/play_media'][-1]
        check('Add to end of queue adds the album', pm['option']=='add' and pm['media']==uri and cnt('player_queues/play_media')==n0+1, pm)
        check('...and says so', 'Added to the queue' in (await pg.text_content('#toast')))
        row=pg.locator(OPEN+'.row[data-track] >> nth=2'); box=await row.bounding_box()
        await pg.mouse.move(box['x']+40,box['y']+box['height']/2); await pg.mouse.down(); await pg.wait_for_timeout(800); await pg.mouse.up(); await pg.wait_for_timeout(300)
        menu_title=await pg.evaluate("document.getElementById('holdMenu').classList.contains('on') && document.querySelector('#holdMenu p').textContent")
        await pg.locator('#holdMenu button', has_text='Play next').click(); await pg.wait_for_timeout(800)
        pm=[a for c,a in log() if c=='player_queues/play_media'][-1]
        check('holding a track and choosing Play next queues that track', pm['option']=='next' and pm['media'].startswith('library://track/') and pm['media'].endswith('_2'), pm)
        # an open album keeps four spines showing to its left
        await pg.locator(OPEN+'.close').click(); await pg.wait_for_timeout(700)
        await pg.locator(BOOK).nth(40).click(); await pg.wait_for_timeout(1800)
        left=await pg.evaluate("(()=>{const sh=document.querySelector('.shelf.active'),r=sh.getBoundingClientRect(),o=sh.querySelector('.book.open').getBoundingClientRect();return [...sh.querySelectorAll('.book:not(.open)')].filter(b=>{const x=b.getBoundingClientRect();return x.right<=o.left+1&&x.left>=r.left+40}).length})()")
        check('an open album keeps four spines showing to its left', left==4, left)
        print('console problems:',errs)
        print('ALL OK' if ok else 'SOME FAILED')
        await b.close()
asyncio.run(main())
