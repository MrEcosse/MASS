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
        pg.on('console', lambda m: errs.append(m.text) if m.type in ('error', 'warning') and 'ERR_TUNNEL' not in m.text and 'fonts.g' not in m.text else None)
        pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)))
        await pg.goto(BASE + '/app/index.html?browse=4&section=playlists'); await pg.wait_for_timeout(2000)
        n = await pg.evaluate(f"document.querySelectorAll('{D}.tsp').length")
        check('the rack holds every playlist', n == 6, n)
        check('nothing in the deck to start with', await pg.evaluate(f"document.querySelector('{D}.dk-window').classList.contains('empty')"))
        await pg.locator(D + '.tsp >> nth=4').click(); await pg.wait_for_timeout(1200)
        title = await pg.text_content(D + '.dk-inlay h1'); s = await pg.evaluate(P)
        check('tapping a case loads it into the deck without playing', title and s['kind'] is None and cnt('player_queues/play_media') == 0, (title, s))
        check('its slot on the rack is empty', await pg.evaluate(f"document.querySelectorAll('{D}.tsp.out').length") == 1)
        rows = await pg.evaluate(f"document.querySelectorAll('{D}.dk-inlay li').length"); check('the inlay lists its tracks', rows >= 8, rows)
        await pg.locator(D + '[data-act=play]').click(); await pg.wait_for_timeout(1500)
        pm = last('player_queues/play_media'); s = await pg.evaluate(P)
        check('Play plays the playlist', pm and pm['media'].startswith('library://playlist/') and s['kind'] == 'playlist' and s['playing'], (pm, s))
        check('the playlist is recognised from the queue, not its tracks\' albums', s['title'] == title, (s['title'], title))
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
        check('tapping a track on the inlay plays it', pi and pi['index'] == 3 and s['index'] == 3, (pi, s))
        await pg.locator(D + '[data-act=next]').click(); await pg.wait_for_timeout(800)
        check('▶▶ goes to the next track', cnt('player_queues/next') == 1 and (await pg.evaluate(P))['index'] == 4)
        await pg.locator(D + '[data-act=pause]').click(); await pg.wait_for_timeout(800)
        h2 = await pg.evaluate(HUB); await pg.wait_for_timeout(1000); h3 = await pg.evaluate(HUB)
        check('pause stops the hubs', h2 == h3 and not (await pg.evaluate(P))['playing'], (h2, h3))
        await pg.locator(D + '[data-act=play]').click(); await pg.wait_for_timeout(800)
        check('Play carries on after a pause', (await pg.evaluate(P))['playing'])
        await pg.locator(D + '[data-act=eject]').click(); await pg.wait_for_timeout(1000)
        s = await pg.evaluate(P)
        check('Eject stops the tape and puts it back on the rack', cnt('player_queues/stop') == 1 and s['kind'] is None and await pg.evaluate(f"document.querySelectorAll('{D}.tsp.out').length") == 0, s)
        dyn = await pg.evaluate(f"(()=>{{const v=MASS.views.get('playlists');return v.items.findIndex(a=>a.dynamic)}})()")
        await pg.locator(f'{D}.tsp >> nth={dyn}').click(); await pg.wait_for_timeout(1000)
        check('a dynamic playlist says it changes each time', 'changes every time' in (await pg.text_content(D + '.dk-inlay ol')))
        PACKS = "[...document.querySelectorAll('.dk-cass .packL, .dk-cass .packR')].map(c=>+c.getAttribute('r'))"
        await pg.locator(D + '[data-act=play]').click(); await pg.wait_for_timeout(1500)
        p0 = await pg.evaluate(PACKS)
        for _ in range(3):
            urllib.request.urlopen(BASE + '/_test/next'); await pg.wait_for_timeout(500)
        await pg.wait_for_timeout(800); p1 = await pg.evaluate(PACKS)
        check('a dynamic playlist winds the tape by its place in the queue', p1[0] < p0[0] and p1[1] > p0[1], (p0, p1))
        first = await pg.text_content(D + '.dk-inlay li')
        check('a dynamic playlist\'s inlay shows what is actually playing', first.startswith('▶'), first)
        await pg.locator(D + '[data-act=eject]').click(); await pg.wait_for_timeout(500)
        # a normal playlist: the tape winds by running time through the list
        await pg.locator(D + '.tsp >> nth=0').click(); await pg.wait_for_timeout(1000)
        await pg.locator(D + '[data-act=play]').click(); await pg.wait_for_timeout(1500)
        p0 = await pg.evaluate(PACKS)
        await pg.locator(D + '.dk-inlay li >> nth=6').click(); await pg.wait_for_timeout(1200)
        p1 = await pg.evaluate(PACKS)
        check('the tape winds from the left reel to the right through the playlist', p1[0] < p0[0] - 5 and p1[1] > p0[1] + 5, (p0, p1))
        await pg.locator(D + '[data-act=eject]').click(); await pg.wait_for_timeout(500)
        urllib.request.urlopen(BASE + '/_test/play?uri=library://playlist/1'); await pg.wait_for_timeout(2000)
        s = await pg.evaluate(P); t = await pg.text_content(D + '.dk-inlay h1')
        check('a playlist started elsewhere goes into the deck', s['kind'] == 'playlist' and t == 'Night Shift', (s, t))
        print('console problems:', [e for e in errs if 'config.js' not in e])
        print('ALL OK' if ok else 'SOME FAILED')
        await b.close()

asyncio.run(main())
