"""End-to-end tests for radio, podcasts and audiobooks against tests/mock_ma.py.
Start the mock first (python3 tests/mock_ma.py 8097), then: python3 tests/e2e_sections.py [port]"""
import asyncio, json, sys, urllib.request
from playwright.async_api import async_playwright
PORT = sys.argv[1] if len(sys.argv) > 1 else '8097'
BASE = 'http://127.0.0.1:' + PORT
def log(): return json.load(urllib.request.urlopen(BASE + '/_test/log'))
def last(name): return ([a for c, a in log() if c == name] or [None])[-1]
def cnt(name): return sum(1 for c, a in log() if c == name)
ok = True
def check(label, cond, extra=''):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + label, extra)
P = "({kind:MASS.player.item&&MASS.player.item.kind,title:MASS.player.item&&MASS.player.item.title,index:MASS.player.index,elapsed:Math.round(MASS.player.elapsed),playing:MASS.player.playing,active:MASS.active})"
OPEN = '.shelf.active .book.open '

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 2560, 'height': 720})
        errs = []
        pg.on('console', lambda m: errs.append(m.text) if m.type in ('error', 'warning') and 'ERR_TUNNEL' not in m.text and '404 (Not Found)' not in m.text and 'fonts.g' not in m.text else None)
        pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)))
        await pg.goto(BASE + '/app/index.html?browse=3'); await pg.wait_for_selector('.shelf.active .book'); await pg.wait_for_timeout(1000)
        counts = await pg.evaluate("Object.fromEntries([...MASS.views].map(([k,v])=>[k,v.count]))")
        check('every section loads from Music Assistant', counts == {'albums': 620, 'playlists': 6, 'podcasts': 8, 'audiobooks': 6, 'radio': 21}, counts)

        # ---- long names fit their spines (no '...') ----
        await pg.wait_for_timeout(1500)
        cut = await pg.evaluate("""[...document.querySelectorAll('.shelf.active .book')].slice(0, 40).flatMap(b=>[...b.querySelectorAll('.s-txt>div,.s-t,.s-a')]
          .filter(e=>e.scrollHeight>e.clientHeight+1||e.scrollWidth>e.clientWidth+1).map(e=>e.textContent))""")
        longs = await pg.evaluate("MASS.views.get('albums').items.slice(0,8).map(a=>a.artist+' / '+a.title)")
        check('long titles and artists fit their spines', not cut, (cut, longs[:3]))

        # ---- genre symbols and multi-disc sets ----
        await pg.wait_for_timeout(1500)
        fam = await pg.evaluate("(()=>{const v=MASS.views.get('albums');return v.items.slice(0,20).map(a=>a.family&&a.family.id)})()")
        check('albums get a genre family from Music Assistant', all(fam), fam[:6])
        logo = await pg.evaluate("document.querySelector('.shelf.active .book .s-logo').getAttribute('title')")
        check('the spine symbol says its genre', logo in ('Rock', 'Jazz', 'Classical', 'Electronic', 'Hip hop & R&B'), logo)
        books = await pg.evaluate("MASS.views.get('audiobooks').items.map(a=>[a.title,a.family&&a.family.id])")
        blanks = await pg.evaluate("[...document.querySelectorAll('.shelf')].find(s=>s.getAttribute('aria-label')==='Audiobooks').querySelectorAll('.s-logo svg:empty').length")
        check('audiobooks without a genre show no symbol', blanks == 3, blanks)
        check('audiobooks with a genre get a family', sum(1 for t, f in books if f) == 3 and {f for t, f in books if f} == {'crime', 'scifi', 'history'}, books)
        sets = await pg.evaluate("(()=>{const v=MASS.views.get('albums');const d=v.items.filter(a=>/Lantern Years/.test(a.title));return d.map(a=>({t:a.title,v:a.v,font:a.font[0],glyph:a.glyph,pal:a.pal.join(),cat:a.cat}))})()")
        same = len(sets) == 2 and all(sets[0][k] == sets[1][k] for k in ('v', 'font', 'glyph', 'pal'))
        check('both discs of a set share one spine design', same, sets)

        # ---- a long album lists every track; audiobooks stand at different heights ----
        k = await pg.evaluate("MASS.views.get('albums').items.findIndex(a=>a.title==='Long Player')")
        await pg.evaluate(f"MASS.views.get('albums').openItem({k})"); await pg.wait_for_timeout(1800)
        rows = await pg.evaluate(f"document.querySelectorAll('{OPEN}.row').length")
        more = await pg.evaluate(f"document.querySelectorAll('{OPEN}.more').length")
        scrolls = await pg.evaluate(f"(()=>{{const l=document.querySelector('{OPEN}.tracks');return l.classList.contains('scroll')&&l.scrollHeight>l.clientHeight+20}})()")
        check('an album with 20 tracks lists all 20, in a list that scrolls', rows == 20 and more == 0 and scrolls, (rows, more, scrolls))
        cols = await pg.evaluate(f"[...document.querySelectorAll('{OPEN}.row')].map(r=>Math.round(r.getBoundingClientRect().left))")
        check('in two columns, 1-10 on the left and 11-20 on the right', len(set(cols)) == 2 and cols[9] < cols[10], sorted(set(cols)))
        foot = await pg.evaluate(f"(()=>{{const b=document.querySelectorAll('.shelf.active .book')[{k}];return [b.querySelector('.s-cat .qb').textContent,[...b.querySelectorAll('.s-cat .bars i')].map(i=>i.title)]}})()")
        check('an album spine shows its quality and where it comes from', foot[0] == 'SQ' and foot[1] == ['Spotify'], foot)
        both = await pg.evaluate("(()=>{const v=MASS.views.get('albums');const i=v.items.findIndex(a=>a.itemId==='21');const b=v.books[i];return [b.querySelector('.s-cat .qb').textContent,[...b.querySelectorAll('.s-cat .bars i')].map(i=>i.title)]})()")
        check('an album on two services shows a bar for each, best copy first', both[0] == 'HR' and both[1] == ['Local files', 'Spotify'], both)
        unk = await pg.evaluate("MASS.views.get('albums').items.filter(a=>+a.itemId%5===0).slice(0,40).map(a=>[a.itemId,a.cat])")
        txt = await pg.evaluate("[...document.querySelectorAll('.shelf.active .s-cat')].map(s=>s.textContent)")
        check('an unknown format shows no "?"', all('?' not in t for t in txt), [t for t in txt if '?' in t][:3])
        filled = [c for i, c in unk if c]
        check('albums near the view get their quality from their tracks', len(filled) >= 2 and all(c in ('FLAC 16/44.1', 'OGG 320') for c in filled) and 'FLAC 16/44.1' in filled, unk[:6])
        tiers = await pg.evaluate("MASS.views.get('albums').items.filter(a=>a.quality==='FLAC 16/44.1').slice(0,3).map(a=>MASS.views.get('albums').books[MASS.views.get('albums').index.get(a.key)].querySelector('.s-cat').textContent)")
        check('...and show it as a badge (HQ for CD quality)', tiers and all(t == 'HQ' for t in tiers), tiers)
        # an album played shuffled lists the tracks in the order they will play
        await pg.locator(OPEN + '.b-play').click(); await pg.wait_for_timeout(1500)
        qs = await pg.evaluate(f"[(document.querySelector('{OPEN}.qslot .qb')||{{}}).textContent, (document.querySelector('#nowpill .np-q .qb')||{{}}).textContent]")
        check('what is playing shows the quality Music Assistant reports, in the panel and the pill', qs == ['HQ', 'HQ'], qs)
        await pg.evaluate("import('/app/core/player.js').then(m=>m.setShuffle(true))"); await pg.wait_for_timeout(1500)
        names = await pg.evaluate(f"[...document.querySelectorAll('{OPEN}.row .tt')].map(t=>t.textContent)")
        eb = await pg.text_content(OPEN + '.eyebrow')
        check('a shuffled album lists its tracks in playing order', 'shuffled' in eb.lower() and len(names) == 20 and names != sorted(names, key=lambda n: int(n.split()[-1])), (eb, names[:3]))
        await pg.evaluate("import('/app/core/player.js').then(m=>m.setShuffle(false))"); await pg.wait_for_timeout(1500)
        names = await pg.evaluate(f"[...document.querySelectorAll('{OPEN}.row .tt')].map(t=>t.textContent)")
        check('and in its own order again when shuffle is off', names == sorted(names, key=lambda n: int(n.split()[-1])), names[:3])
        await pg.locator(OPEN + '.close').click(); await pg.wait_for_timeout(600)
        hs = await pg.evaluate("[...document.querySelectorAll('.shelf')].find(s=>s.getAttribute('aria-label')==='Audiobooks').querySelectorAll('.book').length && MASS.views.get('audiobooks').items.map(a=>a._h)")
        check('audiobooks are not all the same height', len(set(hs)) >= 3 and min(hs) >= 500 and max(hs) <= 600, hs)

        # ---- radio ----
        await pg.click('#modes button[data-m=radio]'); await pg.wait_for_timeout(800)
        KEYS = "[...document.querySelectorAll('.dial-view .pk span')].map(s=>s.textContent)"
        keys = await pg.evaluate(KEYS)
        check('preset keys start blank (plus Off)', len(keys) == 8 and all(k == '' for k in keys[:-1]) and keys[-1] == 'Off', keys)
        await pg.locator('.dial-view .pk >> nth=1').click(); await pg.wait_for_timeout(300)
        check('tapping a blank key explains how to save', 'Hold' in (await pg.text_content('#toast')))
        await pg.locator('.dial-view .d-st', has_text='BBC Radio 4').click(); await pg.wait_for_timeout(1500)
        s = await pg.evaluate(P); check('tapping a name on the dial tunes it', s['kind'] == 'radio' and s['title'] == 'BBC Radio 4', s)
        stops = cnt('player_queues/stop')
        box = await pg.locator('.dial-view .pk >> nth=2').bounding_box()
        await pg.mouse.move(box['x'] + 40, box['y'] + 30); await pg.mouse.down(); await pg.wait_for_timeout(1100); await pg.mouse.up(); await pg.wait_for_timeout(300)
        keys = await pg.evaluate(KEYS)
        check('holding a key saves the tuned station on it', keys[2] == 'BBC Radio 4' and keys[0] == '', keys)
        check('a hold does not also act as a press', cnt('player_queues/stop') == stops)
        await pg.reload(); await pg.wait_for_selector('.dial-view .pk', state='attached'); await pg.click('#modes button[data-m=radio]'); await pg.wait_for_timeout(800)
        keys = await pg.evaluate(KEYS); check('saved keys survive a reload', keys[2] == 'BBC Radio 4', keys)
        await pg.locator('.dial-view .pk.off').click(); await pg.wait_for_timeout(800)
        await pg.locator('.dial-view .pk >> nth=2').click(); await pg.wait_for_timeout(1500)
        pm = last('player_queues/play_media'); s = await pg.evaluate(P)
        check('a saved key plays its station', pm and pm['media'].startswith('library://radio/') and s['title'] == 'BBC Radio 4' and s['playing'], (pm, s))
        now1 = await pg.text_content('.dial-view .d-now'); h1 = await pg.text_content('.dial-view h1')
        check('plate shows the station and what is on', h1 == s['title'] and 'Amber Morning' in now1, (h1, now1))
        eye = await pg.evaluate("(document.querySelector('.dial-view .d-eye .qb')||{}).textContent")
        check('the radio plate shows the stream quality', eye == 'LQ', eye)
        inside = await pg.evaluate("(()=>{const e=document.querySelector('.dial-view .d-eye').getBoundingClientRect(),q=document.querySelector('.dial-view .d-eye .qb').getBoundingClientRect();return q.top>=e.top-0.5&&q.bottom<=e.bottom+0.5})()")
        check('the quality badge fits inside its line', inside)
        await pg.wait_for_timeout(5500); now2 = await pg.text_content('.dial-view .d-now')
        check('now playing follows the station', now2 != now1 and len(now2) > 3, now2)
        await pg.locator('.dial-view .pk.off').click(); await pg.wait_for_timeout(800)
        s = await pg.evaluate(P); check('Off stops the radio', cnt('player_queues/stop') > stops and s['kind'] is None, s)

        # ---- podcasts ----
        await pg.click('#modes button[data-m=podcasts]'); await pg.wait_for_timeout(700)
        tags = await pg.evaluate("[...document.querySelectorAll('.shelf.active .book')].map(b=>{const t=b.querySelector('.t-tag');return t?t.textContent:''})")
        check('every show has a sticker, even when the feed gives no count', all(tags) and len(tags) == 8, tags)
        rods = await pg.evaluate("[...document.querySelectorAll('.shelf.active .book')].slice(-1).map(b=>[b.querySelector('.t-rod').getBoundingClientRect().right,b.querySelector('.t-mag').getBoundingClientRect().right])[0]")
        check('the rod reaches past the last magazine', rods[0] >= rods[1] - 1, rods)
        await pg.locator('.shelf.active .book >> nth=0').click(); await pg.wait_for_timeout(1600)
        nums = await pg.evaluate(f"[...document.querySelectorAll('{OPEN}.row .n em')].slice(0,3).map(e=>+e.textContent)")
        check('episodes are listed newest first', nums == sorted(nums, reverse=True) and nums[0] > nums[1], nums)
        played = await pg.evaluate(f"document.querySelectorAll('{OPEN}.row.played').length"); check('played episodes are marked', played == 2, played)
        title = await pg.evaluate("(()=>{const v=MASS.views.get('podcasts');return v.items[v.open].title})()")
        await pg.locator(OPEN + '.row >> nth=1').click(); await pg.wait_for_timeout(1500)
        pm = last('player_queues/play_media'); s = await pg.evaluate(P)
        check('episode row plays that episode', pm and 'podcast_episode' in pm['media'], pm)
        check('the playing episode is matched back to its podcast', s['kind'] == 'podcast' and s['title'] == title and s['index'] == 1, s)
        cls = await pg.evaluate(f"document.querySelectorAll('{OPEN}.row')[1].className"); check('the playing episode is highlighted', 'now' in cls, cls)
        await pg.locator(OPEN + '[data-act=next]').click(); await pg.wait_for_timeout(600)
        sk = last('player_queues/seek'); check('forward button seeks 30 seconds on', sk and sk['position'] >= 30, sk)
        # a show near the right end opens wholly on the screen (podcast spines are wide: fewer stay to its left)
        await pg.locator('.shelf.active .book >> nth=6').click(); await pg.wait_for_timeout(1800)
        fit = await pg.evaluate("(()=>{const sh=document.querySelector('.shelf.active'),r=sh.getBoundingClientRect(),o=sh.querySelector('.book.open').getBoundingClientRect();return [Math.round(o.left-r.left),Math.round(r.right-o.right),[...sh.querySelectorAll('.book:not(.open)')].filter(b=>{const x=b.getBoundingClientRect();return x.right<=o.left+1&&x.right>r.left+20}).length]})()")
        check('a show opened near the right fits on the screen, with a show still to its left', fit[1] >= 0 and fit[2] >= 1, fit)
        # (the mock has too few shows to scroll, so check where any show would be put: its right edge on the screen)
        over = await pg.evaluate("(()=>{const v=MASS.views.get('podcasts'),W=v.root.clientWidth;return v.items.map((_,i)=>v.finalLeft(i,i)-v.openLeft(i)+1500+48-W).filter(d=>d>0)})()")
        check('wherever a show is on the shelf, it opens wholly on the screen', over == [], over)
        left = await pg.evaluate("(()=>{const v=MASS.views.get('podcasts');return v.items.map((_,i)=>v.finalLeft(i,i)-v.openLeft(i)).slice(1).every((d,j)=>d===v.items[j]._w+2)})()")
        check('a show opens with one show to its left (podcast spines are wide)', left)

        # the bottom strip: a long player name and a long title in the now-playing pill both fit on the screen
        fit = await pg.evaluate("""(()=>{
          const $=q=>document.querySelector(q), pill=$('#nowpill');
          $('#playerBtn').textContent='Living Room Speakers Upstairs With A Very Long Name';
          pill.querySelector('.np-t').textContent='Redcar les adorables étoiles (prologue)'; pill.querySelector('.np-a').textContent='Christine and the Queens';
          const st=$('#strip').getBoundingClientRect(), s=$('#status').getBoundingClientRect(), p=pill.getBoundingClientRect(), l=$('#left').getBoundingClientRect(), b=$('#playerBtn');
          return {over: Math.round(s.right - st.right), gapPill: Math.round(s.left - p.right), gapLeft: Math.round(p.left - l.right), nameCut: b.scrollWidth > b.clientWidth, pillShown: !pill.hidden}
        })()""")
        check('the player name stays inside the strip beside a long now-playing title (and does not touch it)', fit['pillShown'] and fit['over'] <= 0 and fit['gapPill'] >= 10 and fit['gapLeft'] >= 10, fit)
        # ---- audiobooks ----
        await pg.click('#modes button[data-m=audiobooks]'); await pg.wait_for_timeout(700)
        s = await pg.evaluate(P); check('switching tab keeps the podcast playing', s['kind'] == 'podcast' and s['playing'], s)
        await pg.locator('.shelf.active .book >> nth=0').click(); await pg.wait_for_timeout(1600)
        rows = await pg.evaluate(f"document.querySelectorAll('{OPEN}.row').length"); check('chapters are listed', rows >= 10, rows)
        await pg.locator(OPEN + '.b-play').click(); await pg.wait_for_timeout(1500)
        pm = last('player_queues/play_media'); s = await pg.evaluate(P)
        check('play resumes the book where it was left (chapter 3)', pm and 'audiobook' in pm['media'] and s['kind'] == 'audiobook' and s['index'] == 2, (pm, s))
        starts = await pg.evaluate("MASS.player.children.map(c=>c.start)")
        await pg.locator(OPEN + '.row >> nth=5').click(); await pg.wait_for_timeout(800)
        sk = last('player_queues/seek'); s = await pg.evaluate(P)
        check('a chapter row seeks to that chapter', sk and abs(sk['position'] - starts[5]) <= 1 and s['index'] == 5, (sk, s))
        await pg.locator(OPEN + '[data-act=next]').click(); await pg.wait_for_timeout(800)
        sk = last('player_queues/seek'); check('next goes to the next chapter', sk and abs(sk['position'] - starts[6]) <= 1, sk)

        # ---- something started from a phone, while the screen is idle ----
        await pg.locator(OPEN + '.close').click(); await pg.wait_for_timeout(500)
        await pg.click('#modes button[data-m=albums]'); await pg.wait_for_timeout(3500)
        urllib.request.urlopen(BASE + '/_test/play?uri=library://radio/3'); await pg.wait_for_timeout(2000)
        s = await pg.evaluate(P); h1 = await pg.text_content('.dial-view h1')
        check('a station started elsewhere brings up the radio', s['kind'] == 'radio' and s['active'] == 'radio' and h1 == 'Talk Coast', (s, h1))

        # a Spotify album that Music Assistant takes a long time to list (Spotify rate-limiting it)
        asked = [x for c, x in log() if c == 'music/albums/album_tracks' and x.get('item_id') == '13']
        check('nothing asks a streaming service for tracks in the background', not asked, asked)
        await pg.goto(BASE + '/app/index.html?browse=90'); await pg.wait_for_selector('.shelf.active .book'); await pg.wait_for_timeout(1000)
        k = await pg.evaluate("MASS.views.get('albums').items.findIndex(a=>a.title==='Black Cherry')")
        await pg.evaluate(f"MASS.views.get('albums').openItem({k})"); await pg.wait_for_timeout(3500)
        txt = await pg.evaluate(f"(document.querySelector('{OPEN}.tracks')||{{}}).textContent")
        check('it opens straight away and says the tracks are on their way', txt and 'Getting the tracks from Spotify' in txt, txt)
        await pg.locator(OPEN + '.b-play').click(); await pg.wait_for_timeout(2000)
        pm = last('player_queues/play_media'); eb = await pg.text_content(OPEN + '.eyebrow'); el0 = await pg.evaluate("MASS.player.elapsed")
        check('Play is sent at once, and says it is starting', pm and pm['media'] == 'library://album/13' and eb.startswith('Starting'), (pm, eb))
        await pg.wait_for_timeout(2000)
        check('the clock waits until it really starts', await pg.evaluate("MASS.player.elapsed") == el0 == 0)
        await pg.wait_for_timeout(10000)
        rows = await pg.evaluate(f"document.querySelectorAll('{OPEN}.row').length"); eb = await pg.text_content(OPEN + '.eyebrow')
        s = await pg.evaluate(P)
        check('the tracks appear when Music Assistant has them', rows >= 8, rows)
        check('and it plays', s['kind'] == 'album' and s['title'] == 'Black Cherry' and s['playing'] and not eb.startswith('Starting'), (s, eb))
        # a Spotify album whose tracks are imported opens at once, without waiting on Spotify
        k = await pg.evaluate("MASS.views.get('albums').items.findIndex(a=>a.title==='Hot Fuss')")
        await pg.evaluate(f"MASS.views.get('albums').openItem({k})"); await pg.wait_for_timeout(1500)
        rows = await pg.evaluate(f"document.querySelectorAll('{OPEN}.row').length")
        asked = [x for c, x in log() if c == 'music/albums/album_tracks' and x.get('item_id') == '16']
        check('an imported Spotify album opens at once from the library', rows >= 8 and all(x.get('in_library_only') for x in asked), (rows, asked))

        print('console problems:', [e for e in errs if 'config.js' not in e])
        print('ALL OK' if ok else 'SOME FAILED')
        await b.close()

asyncio.run(main())
