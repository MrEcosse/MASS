"""Pausing an album keeps it out (even after Music Assistant stops a player paused for 30 seconds), and a tapped
track starts at once without a few notes of track 1 first.
Start the mock first (python3 tests/mock_ma.py 8097), then: python3 tests/e2e_pause.py 8097"""
import asyncio, json, sys, urllib.request
from playwright.async_api import async_playwright
PORT = sys.argv[1] if len(sys.argv) > 1 else '8097'
BASE = 'http://127.0.0.1:' + PORT
OPEN = '.shelf.active .book.open '
ok = True
def check(label, cond, extra=''):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + label, extra)
def hit(path): return urllib.request.urlopen(BASE + path).read().decode()
def log(): return json.loads(hit('/_test/log'))

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 2560, 'height': 720})
        errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)))
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' and '404' not in m.text else None)
        await pg.goto(BASE + '/app/index.html?browse=4'); await pg.wait_for_selector('.shelf.active .book'); await pg.wait_for_timeout(1200)
        st = lambda: pg.evaluate("({ open: MASS.views.get('albums').open, item: MASS.player.item && MASS.player.item.title, playing: MASS.player.playing, index: MASS.player.index, el: MASS.player.elapsed })")

        await pg.locator('.shelf.active .book').nth(5).click(); await pg.wait_for_timeout(1500)
        f = (await pg.text_content(OPEN + '.from')).strip(); src = await pg.evaluate("MASS.views.get('albums').items[5].sources")
        check('under the volume: one badge, where the album comes from', await pg.locator(OPEN + '.from .qb').count() == 1 and f and src, (f, src))
        # a track other than the first: one request that starts there, and the indicator never on track 1
        await pg.locator(OPEN + '.row[data-track="4"]').click()
        seen = set()
        for _ in range(20): seen.add((await st())['index']); await pg.wait_for_timeout(100)
        cmds = [(c, a) for c, a in log() if c.startswith('player_queues/play')]
        pm = [a for c, a in cmds if c == 'player_queues/play_media']
        check('a tapped track is started directly (start_item), with no jump afterwards', pm and pm[-1].get('start_item', '').endswith('_4') and not any(c == 'player_queues/play_index' for c, _ in cmds), cmds[-3:])
        check('the playing-track indicator goes straight to that track', seen == {4}, seen)

        # pause: the album stays out, also after Music Assistant has stopped the paused player
        await pg.wait_for_timeout(2500)
        await pg.locator(OPEN + '.b-play').click(); await pg.wait_for_timeout(1000)
        f = (await pg.text_content(OPEN + '.from')).strip(); fr = await pg.evaluate("MASS.player.from")
        check('while it plays: the service Music Assistant streams it from', fr and await pg.locator(OPEN + '.from .qb').count() == 1, (f, fr))
        s = await st(); check('pause: paused, the album stays out', not s['playing'] and s['open'] >= 0 and s['item'], s)
        el = s['el']
        anim = await pg.evaluate(f"getComputedStyle(document.querySelector('{OPEN}.row.now .eq b')).animationName")
        check('paused: the playing row shows a still pause sign, not dancing bars', anim == 'none', anim)
        check('and it says Paused', 'Paused' in (await pg.text_content(OPEN + '.eyebrow')))
        hit('/_test/autostop'); await pg.wait_for_timeout(6000)   # longer than the browse timeout
        s = await st(); check('after Music Assistant stops the paused player, the album is still out and loaded', s['open'] >= 0 and s['item'] and not s['playing'], s)
        check('and it still says where it was', abs(s['el'] - el) < 2, (el, s['el']))
        check('the close button still says Stop & shelve', (await pg.text_content(OPEN + '.close')).strip().lower().startswith('stop'))
        await pg.locator(OPEN + '.b-play').click(); await pg.wait_for_timeout(1500)
        s = await st(); check('play resumes it', s['playing'] and s['el'] >= el - 1, (el, s))

        # a player that takes a moment to pause: Music Assistant still says playing just after; the bar must stop at once
        hit('/_test/flag?slow_pause=1')
        await pg.locator(OPEN + '.b-play').click(); await pg.wait_for_timeout(300)
        e0 = (await st())['el']; await pg.wait_for_timeout(2000); s = await st()
        check('pause stops the progress at once, even while Music Assistant still says playing', not s['playing'] and abs(s['el'] - e0) < .3, (e0, s))
        await pg.wait_for_timeout(1500); s = await st()
        check('and it stays paused when the pause arrives', not s['playing'], s)
        hit('/_test/flag?slow_pause=0')
        await pg.locator(OPEN + '.b-play').click(); await pg.wait_for_timeout(1500)
        # a player that can't pause (Music Assistant stops it instead): the album stays out, paused, twice over
        hit('/_test/flag?no_pause=1')
        for n in (1, 2):
            k0 = (await st())['index']
            await pg.locator(OPEN + '.b-play').click(); await pg.wait_for_timeout(2500)
            s = await st(); check(f'a player that cannot pause ({n}): the album stays out, paused on its track', s['open'] >= 0 and s['item'] and not s['playing'] and s['index'] == k0, (k0, s))
            check(f'  ({n}) the paused track shows the pause sign', await pg.locator(OPEN + '.row.now').count() == 1)
            e1 = s['el']
            await pg.locator(OPEN + '.b-play').click(); await pg.wait_for_timeout(2000)
            s = await st(); check(f'  ({n}) Play carries on with that track, where it was', s['playing'] and s['index'] == k0 and s['el'] >= e1 - 1, (e1, s))
            pm = [c for c, a in log()[-6:] if c == 'player_queues/play_media']
            check(f'  ({n}) without starting the album again', not pm, log()[-4:])
        hit('/_test/flag?no_pause=0')
        # an update that doesn't say which album the playing track is from: still this album
        hit('/_test/flag?thin=1')
        k0 = (await st())['index']
        await pg.locator(OPEN + '.b-play').click(); await pg.wait_for_timeout(2000)
        s = await st(); check('pause when Music Assistant doesn\'t name the album: it stays out, paused on its track', s['open'] >= 0 and s['item'] and not s['playing'] and s['index'] == k0, (k0, s))
        await pg.locator(OPEN + '.b-play').click(); await pg.wait_for_timeout(1500)
        s = await st(); check('  and Play carries on', s['playing'] and s['item'] and s['index'] == k0, s)
        hit('/_test/flag?thin=0')
        # paused, then another track of the album tapped: the album stays out the whole time, and that track plays
        await pg.locator(OPEN + '.b-play').click(); await pg.wait_for_timeout(1500)
        await pg.evaluate("() => { window._closed = 0; const v = MASS.views.get('albums'), c = v.closeOpen.bind(v); v.closeOpen = (...a) => { window._closed++; return c(...a); }; }")
        await pg.locator(OPEN + '.row[data-track="1"]').click(timeout=5000); await pg.wait_for_timeout(2500)
        s = await st(); closed = await pg.evaluate('window._closed')
        check('paused, another track tapped: the album never closes, and that track plays', closed == 0 and s['open'] >= 0 and s['playing'] and s['index'] == 1, (closed, s))
        # started at a later track, Music Assistant's queue leaves out the tracks before it: a tapped track is still that track
        await pg.locator(OPEN + '.row[data-track="5"]').click(); await pg.wait_for_timeout(2500)
        await pg.locator(OPEN + '.b-play').click(); await pg.wait_for_timeout(1500)
        for k in (8, 6, 2):   # after it, then one before where the queue starts
            await pg.locator(OPEN + f'.row[data-track="{k}"]').click(); await pg.wait_for_timeout(2500)
            s = await st(); np = await pg.evaluate("MASS.player.queue && MASS.player.queue.title"); want = await pg.evaluate(f"MASS.player.children[{k}].title")
            check(f'started at track 6, track {k + 1} tapped: that track plays', s['playing'] and s['index'] == k and np == want, (s, np, want))
        # Stop & shelve still stops it and puts it away
        await pg.locator(OPEN + '.close').click(); await pg.wait_for_timeout(1500)
        s = await st(); check('Stop & shelve stops and closes it', s['open'] == -1 and not s['item'], s)
        # an album on two services: the badge while browsing names the copy Music Assistant then plays
        i = await pg.evaluate("MASS.views.get('albums').items.findIndex(a => a.sources && a.sources.length > 1)")
        await pg.locator('.shelf.active .book').nth(i).click(); await pg.wait_for_timeout(1500)
        before = (await pg.text_content(OPEN + '.from')).strip()
        await pg.locator(OPEN + '.b-play').click(); await pg.wait_for_timeout(2000)
        after = (await pg.text_content(OPEN + '.from')).strip()
        check('on two services: browsing shows the copy that then plays', before and before == after, (before, after))
        check('no errors', not errs, errs)
        await b.close()

asyncio.run(main())
print('ALL OK' if ok else 'SOME FAILED')
