"""End-to-end tests for playlists on the cassette deck, against tests/mock_ma.py.
Start the mock first (python3 tests/mock_ma.py 8097), then: python3 tests/e2e_playlists.py [port]"""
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
P = "({kind:MASS.player.item&&MASS.player.item.kind,title:MASS.player.item&&MASS.player.item.title,index:MASS.player.index,playing:MASS.player.playing,active:MASS.active})"
D = '.deck-view '
CTR = "[...document.querySelectorAll('.dk-counter b span:first-child')].map(s=>s.textContent).join('')"
HUB = "document.querySelector('.dk-cass .hubL') && document.querySelector('.dk-cass .hubL').getAttribute('transform')"
NEEDLE = "getComputedStyle(document.querySelector('.dk-vu .nl')).transform"

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 2560, 'height': 720})
        errs = []
        pg.on('console', lambda m: errs.append(m.text) if m.type in ('error', 'warning') and 'ERR_TUNNEL' not in m.text and '404 (Not Found)' not in m.text and 'fonts.g' not in m.text else None)
        pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)))
        await pg.goto(BASE + '/app/index.html?browse=4&section=playlists'); await pg.wait_for_timeout(2000)
        n = await pg.evaluate(f"document.querySelectorAll('{D}.tsp').length")
        check('the rack holds every playlist', n == 6, n)
        check('nothing in the deck to start with', await pg.evaluate(f"document.querySelector('{D}.dk-window').classList.contains('empty')"))
        RACK = f"[Math.round(document.querySelector('{D}.dk-rack').getBoundingClientRect().left), +getComputedStyle(document.querySelector('{D}.dk-inlay')).opacity]"
        r0 = await pg.evaluate(RACK)
        check('with nothing in the deck there is no inlay card, and the rack starts beside the deck', r0[0] < 1300 and r0[1] == 0, r0)
        kinds = await pg.evaluate(f"Object.fromEntries([...document.querySelectorAll('{D}.tsp')].map(t=>[t.querySelector('span').textContent,[t.classList.contains('made')?'made':'shop',t.style.getPropertyValue('--j'),t.querySelector('small').textContent]]))")
        check('playlists you made are handwritten, ones from a service are printed',
              kinds['Sunday Drive'][0] == 'made' and kinds['Night Shift'][0] == 'made' and kinds['Kitchen Disco: Eighties and Nineties Floor Fillers'][0] == 'shop' and kinds['Rainy Day'][0] == 'shop' and kinds['Random tracks'][0] == 'shop', kinds)
        check('the case colour says which service', kinds['Night Shift'][1] == kinds['Kitchen Disco: Eighties and Nineties Floor Fillers'][1] == '#1db954' and kinds['Sunday Drive'][1] == '#2db7ef' and kinds['Rainy Day'][2] == 'TIDAL', kinds)
        await pg.wait_for_timeout(500)
        cut = await pg.evaluate(f"[...document.querySelectorAll('{D}.tsp .j span')].filter(t=>t.scrollHeight>t.clientHeight+1||t.scrollWidth>t.clientWidth+1).map(t=>t.textContent)")
        check('long playlist names fit their cases', not cut, cut)
        font = await pg.evaluate(f"getComputedStyle(document.querySelector('{D}.tsp.made span')).fontFamily")
        check('a handwritten spine is in marker pen', 'Permanent Marker' in font, font)
        await pg.locator(D + '.tsp >> nth=4').click(); await pg.wait_for_timeout(1200)
        title = await pg.text_content(D + '.dk-inlay h1'); s = await pg.evaluate(P)
        check('tapping a case loads it into the deck without playing', title and s['kind'] is None and cnt('player_queues/play_media') == 0, (title, s))
        check('its slot on the rack is empty', await pg.evaluate(f"document.querySelectorAll('{D}.tsp.out').length") == 1)
        r1 = await pg.evaluate(RACK)
        for name in ('Kitchen Disco: Eighties and Nineties Floor Fillers', 'Road Trip Mixtape for the Long Drive Home Again'):
            await pg.locator(D + '.tsp', has_text=name.split(':')[0][:12]).first.click(); await pg.wait_for_timeout(900)
            t = await pg.evaluate(f"(()=>{{const h=document.querySelector('{D}.dk-inlay h1');return [h.textContent, h.scrollHeight<=h.clientHeight+1, Math.round(h.clientHeight/parseFloat(getComputedStyle(h).fontSize)/1.15), parseFloat(getComputedStyle(h).fontSize)]}})()")
            check('a long playlist title fits on the inlay in full, on up to two lines', t[0] == name and t[1] and t[2] <= 2 and t[3] >= 26, t)
        await pg.locator(D + '.tsp >> nth=4').click(); await pg.wait_for_timeout(900)
        check('the rack moves over and the inlay card comes out', r1[0] >= 1790 and r1[1] == 1, r1)
        gap = await pg.evaluate(f"(()=>{{const s=document.querySelector('{D}.tsp.out').getBoundingClientRect();return [Math.round(s.left),Math.round(s.right)]}})()")
        check('the empty slot stays in sight', gap[0] >= 1790 and gap[1] <= 2560, gap)
        rows = await pg.evaluate(f"document.querySelectorAll('{D}.dk-inlay li').length"); check('the inlay lists its tracks', rows >= 8, rows)
        lbl = await pg.evaluate(f"[...document.querySelectorAll('{D}.dk-cass text')].map(t=>t.getAttribute('font-family'))")
        check('a home-made tape has a handwritten label in the deck', 'Permanent Marker' in lbl, lbl)
        check('the LED is off until it plays', not await pg.evaluate(f"document.querySelector('{D}.dk-led').classList.contains('on')"))
        await pg.locator(D + '[data-act=play]').click(); await pg.wait_for_timeout(1500)
        pm = last('player_queues/play_media'); s = await pg.evaluate(P)
        check('Play plays the playlist', pm and pm['media'].startswith('library://playlist/') and s['kind'] == 'playlist' and s['playing'], (pm, s))
        check('the playlist is recognised from the queue, not its tracks\' albums', s['title'] == title, (s['title'], title))
        check('the red LED lights while it plays', await pg.evaluate(f"document.querySelector('{D}.dk-led').classList.contains('on')"))
        dq = await pg.evaluate(f"(document.querySelector('{D}.dk-q .qb')||{{}}).textContent")
        check('the deck shows the stream quality by the counter', dq in ('HQ', 'HR'), dq)
        c0 = await pg.evaluate(CTR); h0 = await pg.evaluate(HUB); n0 = await pg.evaluate(NEEDLE)
        await pg.wait_for_timeout(2600)
        c1 = await pg.evaluate(CTR); h1 = await pg.evaluate(HUB); n1 = await pg.evaluate(NEEDLE)
        check('the counter counts minutes and seconds of the track', len(c1) == 4 and c1 != c0 and c1.startswith('00'), (c0, c1))
        check('the hubs turn while it plays', h0 != h1, (h0, h1))
        check('the VU needles move while it plays', n0 != n1)
        l, r = await pg.evaluate("[getComputedStyle(document.querySelector('.dk-vu .nl')).transform,getComputedStyle(document.querySelector('.dk-vu .nr')).transform]")
        def angle(t):
            import math
            a, bb = [float(x) for x in t[t.index('(') + 1:].split(',')[:2]]; return math.degrees(math.atan2(bb, a))
        check('left and right meters move together', abs(angle(l) - angle(r)) < 4, (round(angle(l), 1), round(angle(r), 1)))
        await pg.locator(D + '.dk-inlay li >> nth=3').click(); await pg.wait_for_timeout(800)
        pi = last('player_queues/play_index'); s = await pg.evaluate(P)
        check('tapping a track on the inlay plays it (by its place in the queue)', pi and (pi['index'] == 3 or str(pi['index']).endswith('_3')), (pi, s))
        check('  and the inlay shows that track playing', s['index'] == 3, s)
        li = pg.locator(D + '.dk-inlay li[data-track] >> nth=5'); box = await li.bounding_box()
        await pg.mouse.move(box['x'] + 60, box['y'] + box['height'] / 2); await pg.mouse.down(); await pg.wait_for_timeout(800); await pg.mouse.up(); await pg.wait_for_timeout(300)
        await pg.locator('#holdMenu button', has_text='Add to end of queue').click(); await pg.wait_for_timeout(800)
        pm = last('player_queues/play_media')
        check('holding a track on the inlay can add it to the end of the queue', pm['option'] == 'add' and pm['media'].startswith('library://track/'), pm)
        check('...without changing what plays', (await pg.evaluate(P))['index'] == 3)
        await pg.locator(D + '[data-act=next]').click(); await pg.wait_for_timeout(800)
        check('▶▶ goes to the next track', cnt('player_queues/next') == 1 and (await pg.evaluate(P))['index'] == 4)
        await pg.locator(D + '[data-act=pause]').click(); await pg.wait_for_timeout(800)
        h2 = await pg.evaluate(HUB); await pg.wait_for_timeout(1000); h3 = await pg.evaluate(HUB)
        check('pause stops the hubs', h2 == h3 and not (await pg.evaluate(P))['playing'], (h2, h3))
        await pg.locator(D + '[data-act=play]').click(); await pg.wait_for_timeout(800)
        check('Play carries on after a pause', (await pg.evaluate(P))['playing'])
        # shuffle: the tape spills out, and Music Assistant is told
        await pg.locator(D + '[data-act=shuffle]').click(); await pg.wait_for_timeout(300)
        spilt = await pg.evaluate(f"document.querySelector('{D}.dk-spill').classList.contains('go')")
        await pg.wait_for_timeout(900)
        sh = last('player_queues/shuffle'); down = await pg.evaluate(f"document.querySelector('{D}[data-act=shuffle]').classList.contains('down')")
        check('Shuffle turns shuffle on in Music Assistant and stays down', sh and sh['shuffle_enabled'] is True and down, (sh, down))
        check('the tape spills out of the deck', spilt)
        LIST = f"[...document.querySelectorAll('{D}.dk-inlay li')].map(l=>l.textContent)"
        before = await pg.evaluate("MASS.views.get('playlists').children.map(t=>t.title)")
        shown = await pg.evaluate(LIST)
        check('the inlay lists the tracks in the order they will play when shuffled',
              await pg.evaluate(f"document.querySelector('{D}.dk-inlay').classList.contains('shuffled')") and [x.split('.', 1)[1].split(' – ')[0] for x in shown] != before
              and sorted(x.split('.', 1)[1].split(' – ')[0] for x in shown) == sorted(before), shown[:4])
        now = await pg.evaluate(f"[...document.querySelectorAll('{D}.dk-inlay li')].findIndex(l=>l.classList.contains('now'))")
        check('the playing track is first in the shuffled order', now == 0, now)
        await pg.locator(D + '.dk-inlay li >> nth=5').click(); await pg.wait_for_timeout(1000)
        pi = last('player_queues/play_index'); now = await pg.evaluate(f"[...document.querySelectorAll('{D}.dk-inlay li')].findIndex(l=>l.classList.contains('now'))")
        check('tapping a shuffled row plays that place in the queue', pi['index'] == 5 and now == 5, (pi, now))
        await pg.locator(D + '[data-act=shuffle]').click(); await pg.wait_for_timeout(1000)
        sh = last('player_queues/shuffle'); down = await pg.evaluate(f"document.querySelector('{D}[data-act=shuffle]').classList.contains('down')")
        check('pressing it again turns shuffle off', sh['shuffle_enabled'] is False and not down, (sh, down))
        shown = await pg.evaluate(LIST)
        check('and the inlay goes back to the playlist order', [x.split('.', 1)[1].split(' – ')[0] for x in shown] == before, shown[:4])
        await pg.locator(D + '[data-act=eject]').click(); await pg.wait_for_timeout(1000)
        s = await pg.evaluate(P)
        check('Eject stops the tape and puts it back on the rack', cnt('player_queues/stop') == 1 and s['kind'] is None and await pg.evaluate(f"document.querySelectorAll('{D}.tsp.out').length") == 0, s)
        check('the LED goes out when the tape is ejected', not await pg.evaluate(f"document.querySelector('{D}.dk-led').classList.contains('on')"))
        await pg.wait_for_timeout(600); r2 = await pg.evaluate(RACK)
        check('ejecting puts the card away and the rack back', r2[0] < 1300 and r2[1] == 0, r2)
        dyn = await pg.evaluate(f"(()=>{{const v=MASS.views.get('playlists');return v.items.findIndex(a=>a.system)}})()")
        await pg.locator(f'{D}.tsp >> nth={dyn}').click(); await pg.wait_for_timeout(1000)
        ol = await pg.text_content(D + '.dk-inlay ol')
        check('Music Assistant\'s own playlists show no track list', 'picks each track' in ol and await pg.evaluate("MASS.views.get('playlists').children.length") == 0, ol)
        lbl = await pg.evaluate(f"[...document.querySelectorAll('{D}.dk-cass text')].map(t=>t.getAttribute('font-family'))")
        check('a shop-bought tape has a printed label', 'Permanent Marker' not in lbl and 'Oswald' in lbl, lbl)
        PACKS = "[...document.querySelectorAll('.dk-cass .packL, .dk-cass .packR')].map(c=>+c.getAttribute('r'))"
        await pg.locator(D + '[data-act=play]').click(); await pg.wait_for_timeout(1500)
        p0 = await pg.evaluate(PACKS)
        for _ in range(3):
            urllib.request.urlopen(BASE + '/_test/next'); await pg.wait_for_timeout(500)
        await pg.wait_for_timeout(800); p1 = await pg.evaluate(PACKS)
        check('a dynamic playlist winds the tape by its place in the queue', p1[0] < p0[0] and p1[1] > p0[1], (p0, p1))
        first = await pg.text_content(D + '.dk-inlay li')
        check('a system playlist\'s inlay shows what is actually playing', first.startswith('▶') and 'Random' in first, first)
        s = await pg.evaluate(P)
        check('its tracks are matched to the playlist, though the queue names it by the builtin id', s['kind'] == 'playlist' and s['title'] == 'Random tracks' and s['active'] == 'playlists', s)
        await pg.locator(D + '[data-act=eject]').click(); await pg.wait_for_timeout(500)
        # a normal playlist: the tape winds by running time through the list
        await pg.locator(D + '.tsp >> nth=0').click(); await pg.wait_for_timeout(1000)
        await pg.locator(D + '[data-act=play]').click(); await pg.wait_for_timeout(1500)
        p0 = await pg.evaluate(PACKS)
        await pg.locator(D + '.dk-inlay li >> nth=6').click(); await pg.wait_for_timeout(2200)
        p1 = await pg.evaluate(PACKS)
        check('the tape winds from the left reel to the right through the playlist', p1[0] < p0[0] - 5 and p1[1] > p0[1] + 5, (p0, p1))
        await pg.locator(D + '[data-act=eject]').click(); await pg.wait_for_timeout(500)
        urllib.request.urlopen(BASE + '/_test/play?uri=library://playlist/1'); await pg.wait_for_timeout(2000)
        s = await pg.evaluate(P); t = await pg.text_content(D + '.dk-inlay h1')
        check('a playlist started elsewhere goes into the deck', s['kind'] == 'playlist' and t == 'Night Shift', (s, t))
        # next tracks reported without where they came from (some players do): stay on the playlist
        urllib.request.urlopen(BASE + '/_test/flag?no_origin=1'); await pg.wait_for_timeout(5000)   # idle, so MASS would follow a change
        for _ in range(2):
            urllib.request.urlopen(BASE + '/_test/next'); await pg.wait_for_timeout(1500)
        s = await pg.evaluate(P)
        check('a track change keeps the screen on the playlist', s['kind'] == 'playlist' and s['title'] == 'Night Shift' and s['active'] == 'playlists' and s['index'] == 2, s)
        urllib.request.urlopen(BASE + '/_test/flag?no_origin=0')
        print('console problems:', [e for e in errs if 'config.js' not in e])
        print('ALL OK' if ok else 'SOME FAILED')
        await b.close()

asyncio.run(main())
