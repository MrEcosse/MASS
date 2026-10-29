"""End-to-end album tests against tests/mock_ma.py (start it first: python3 tests/mock_ma.py 8097)."""
import asyncio, json, urllib.request
from playwright.async_api import async_playwright
def log(): return json.load(urllib.request.urlopen('http://127.0.0.1:8097/_test/log'))
def cnt(name): return sum(1 for c,a in log() if c==name)
ok=True
def check(label,cond,extra=''):
    global ok; ok&=bool(cond); print(('PASS ' if cond else 'FAIL ')+label,extra)
async def st(pg): return await pg.evaluate('({open:S.open,play:S.playIdx,playing:S.playing,track:S.track})')
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        pg=await b.new_page(viewport={'width':2560,'height':720})
        errs=[]
        pg.on('console',lambda m: errs.append(m.text) if m.type in('error','warning') and 'ERR_TUNNEL' not in m.text else None)
        pg.on('pageerror',lambda e: errs.append('PAGEERR '+str(e)))
        await pg.goto('http://127.0.0.1:8097/app/index.html?browse=3')
        await pg.wait_for_selector('.book'); await pg.wait_for_timeout(1500)
        # 1 tap = browse only
        await pg.locator('.book').nth(8).click(); await pg.wait_for_timeout(1800)
        s=await st(pg); check('tap opens without playing',s['open']==8 and s['play']==-1 and cnt('player_queues/play_media')==0,s)
        check('eyebrow says Browsing',(await pg.text_content('.eyebrow')).startswith('Browsing'))
        check('hint shows return to shelf','shelf' in (await pg.inner_text('.hint')))
        # 2 timeout restacks
        await pg.wait_for_timeout(4200); s=await st(pg); check('idle browse restacks album',s['open']==-1,s)
        # 3 play button
        await pg.locator('.book').nth(8).click(); await pg.wait_for_timeout(1500)
        await pg.locator('.b-play').click(); await pg.wait_for_timeout(1200)
        s=await st(pg); check('play button starts playback',s['play']==8 and s['playing'] and cnt('player_queues/play_media')==1,s)
        check('eyebrow says Now playing',(await pg.text_content('.eyebrow')).startswith('Now playing'))
        check('pill visible',not await pg.evaluate('document.getElementById("nowpill").hidden'))
        # 4 browse another while playing
        await pg.locator('.book').nth(20).click(); await pg.wait_for_timeout(1800)
        s=await st(pg); check('browsing another keeps playing',s['open']==20 and s['play']==8 and s['playing'],s)
        check('no stop sent while browsing',cnt('player_queues/stop')==0)
        check('hint says back to now playing','now playing' in (await pg.inner_text('.hint')).lower())
        # 5 pill jumps back
        await pg.locator('#nowpill').click(); await pg.wait_for_timeout(1800)
        s=await st(pg); check('pill returns to playing album',s['open']==8,s)
        # 6 timeout returns to playing album
        await pg.locator('.book').nth(20).click(); await pg.wait_for_timeout(1500)
        await pg.wait_for_timeout(4200); s=await st(pg); check('idle browse returns to playing album',s['open']==8 and s['play']==8,s)
        # 7 track tap on a browsed album starts that track
        await pg.locator('.book').nth(20).click(); await pg.wait_for_timeout(1800)
        await pg.locator('.row').nth(3).click(); await pg.wait_for_timeout(1500)
        s=await st(pg); idx=[a for c,a in log() if c=='player_queues/play_index'][-1:]
        check('track tap on browsed album plays that track',s['open']==20 and s['play']==20 and s['track']==3 and idx and idx[0]['index']==3,(s,idx))
        # 8 shelve while playing stops
        await pg.locator('.close').click(); await pg.wait_for_timeout(1500)
        s=await st(pg); check('stop & shelve stops and clears pill',s['open']==-1 and s['play']==-1 and cnt('player_queues/stop')==1 and await pg.evaluate('document.getElementById("nowpill").hidden'),s)
        # 9 shelve of a merely-browsed album does not stop
        await pg.locator('.book').nth(30).click(); await pg.wait_for_timeout(1500)
        await pg.locator('.close').click(); await pg.wait_for_timeout(1200)
        check('shelving a browsed album sends no stop',cnt('player_queues/stop')==1)
        # 10 remote start while nothing viewed -> opens
        urllib.request.urlopen('http://127.0.0.1:8097/_test/play?i=300'); await pg.wait_for_timeout(2500)
        s=await st(pg); t=await pg.evaluate('albums[S.open]&&albums[S.open].uri'); check('remote play opens album when not browsing',s['open']>=0 and s['open']==s['play'] and t=='library://album/300',(s,t))
        # 11 remote start while browsing elsewhere -> no yank
        await pg.locator('.book').nth(40).click(); await pg.wait_for_timeout(1200)
        urllib.request.urlopen('http://127.0.0.1:8097/_test/play?i=301'); await pg.wait_for_timeout(700)
        s=await st(pg); check('remote play does not yank a browsed album',s['open']==40 and s['play']>=0 and s['play']!=40,s)
        await pg.wait_for_timeout(4200); s=await st(pg); t=await pg.evaluate('albums[S.open]&&albums[S.open].uri')
        check('...then timeout shows the new playing album',s['open']==s['play'] and t=='library://album/301',(s,t))
        print('console problems:',errs)
        print('ALL OK' if ok else 'SOME FAILED')
        await b.close()
asyncio.run(main())
