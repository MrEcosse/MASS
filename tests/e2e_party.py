"""Party mode: with Music Assistant's Party plugin, MASS shows the jukebox while guest access is on, and only then.
Start the mock with the plugin first (python3 tests/mock_ma.py 8097 party), then: python3 tests/e2e_party.py 8097
Also checks that a server without the plugin never shows it: python3 tests/e2e_party.py 8097 noplugin (mock started without 'party')."""
import asyncio, sys, urllib.request
from playwright.async_api import async_playwright
PORT = sys.argv[1] if len(sys.argv) > 1 else '8097'
NOPLUGIN = 'noplugin' in sys.argv
BASE = 'http://127.0.0.1:' + PORT
ok = True
def check(label, cond, extra=''):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + label, extra)
def hit(path): urllib.request.urlopen(BASE + path).read()

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 2560, 'height': 720})
        errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)))
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' and '404' not in m.text else None)
        await pg.goto(BASE + '/app/index.html?partyCheck=1'); await pg.wait_for_selector('.shelf.active .book')
        hit('/_test/play?i=3'); await pg.wait_for_timeout(2500)
        on = lambda: pg.evaluate("document.body.dataset.party === 'on'")
        check('no party: the shelf, no jukebox', not await on() and await pg.is_visible('#modes'))
        if NOPLUGIN:
            await pg.wait_for_timeout(2500)
            check('without the plugin, MASS never shows the jukebox', not await on() and not await pg.evaluate('MASS.party.on'))
            check('no errors', not errs, errs); await b.close(); return

        hit('/_test/party?on=1'); await pg.wait_for_timeout(3000)
        check('guest access on: the jukebox shows by itself', await on() and await pg.is_visible('#jukebox'))
        check('the section tabs, the letters, the now-playing button and the gear are gone', not await pg.is_visible('#modes') and not await pg.is_visible('#letters')
              and not await pg.is_visible('#nowpill') and not await pg.is_visible('#gear'))
        check('the strip says it is a party', 'Test Party' in (await pg.text_content('#partyTag')))
        check('the QR code is there', await pg.locator('#jukebox .jb-code svg').count() == 1)
        check('the party name and text from the plugin', await pg.text_content('.jb-name') == 'Test Party' and (await pg.text_content('.jb-note')).startswith('Pick a song'))
        check('a local join link says to be on the Wi-Fi', 'Wi-Fi' in await pg.text_content('.jb-note'))
        now = await pg.text_content('.jb-t'); want = await pg.evaluate('MASS.party.now && MASS.party.now.title')
        check('now playing is the party player\'s song', now and now == want, (now, want))
        strips = await pg.evaluate("[...document.querySelectorAll('.jb-ts .t')].map(e => e.textContent)")
        check('titles are the song\'s own, not Music Assistant\'s "Artist - Title"', ' - ' not in now and not any(' - ' in t for t in strips), (now, strips))
        r = await pg.evaluate('''() => { MASS.jukebox.cards({ id: 'x', title: 'The Ballad of the Long Grey Causeway at Half Past Two in the Morning', artist: 'Morag and the Extraordinarily Long-Named Ferry Orchestra of the Isles',
            album: 'Songs From the Harbour Wall: Deluxe Anniversary Edition (Remastered)', year: 2019, dur: 200, guest: true });
          return ['.jb-t', '.jb-a', '.jb-alb'].map(s => { const e = document.querySelector(s); return [parseFloat(e.style.fontSize), getComputedStyle(e).textOverflow]; }); }''')
        check('long names shrink to fit, then end in an ellipsis', all(px < 28 and to == 'ellipsis' for px, to in r), r)
        await pg.evaluate('MASS.jukebox.cards(MASS.party.now)')
        n = await pg.locator('.jb-ts').count()
        check('six songs coming up', n == 6, n)
        label = await pg.evaluate("document.querySelector('.jb-lt').textContent")
        check('the record label carries the song title', label == now.upper(), label)
        s0 = await pg.evaluate("document.querySelector('.jb-rec').style.transform"); await pg.wait_for_timeout(500)
        s1 = await pg.evaluate("document.querySelector('.jb-rec').style.transform")
        check('the record spins while playing', s0 != s1, (s0, s1))
        a0 = await pg.evaluate("parseFloat(document.querySelector('.jb-arm').style.transform.slice(7))"); await pg.wait_for_timeout(3000)
        a1 = await pg.evaluate("parseFloat(document.querySelector('.jb-arm').style.transform.slice(7))")
        check('the tonearm moves in as the song plays', a1 > a0, (a0, a1))

        # a guest's request and a boost
        hit('/_test/request?pos=5'); await pg.wait_for_timeout(1500)
        badges = await pg.evaluate("[...document.querySelectorAll('.jb-ts')].sort((a,b)=>a._i-b._i).map(e=>e.querySelector('.jb-badge').textContent)")
        check('a guest\'s request gets its badge', 'Requested' in badges, badges)
        hit('/_test/request?pos=6&boost=1'); await pg.wait_for_timeout(1500)
        first = await pg.evaluate("[...document.querySelectorAll('.jb-ts')].find(e=>e._i===0).querySelector('.jb-badge').textContent")
        check('a boosted song jumps to the top, with its badge', 'Boosted' in first, first)
        boosted_title = await pg.evaluate("MASS.party.next[0].title")

        # the next song: the record changer
        hit('/_test/next'); await pg.wait_for_timeout(1200)
        check('a new song: first the arm drifts into the run-out groove', await pg.evaluate("document.querySelector('.jb-arm').classList.contains('runout')"))
        await pg.wait_for_timeout(1400)
        check('a new song: the arm lifts', await pg.evaluate("document.querySelector('.jb-lift').classList.contains('up')"))
        await pg.wait_for_timeout(4500)
        check('and the new record is on, with its title', await pg.text_content('.jb-t') == boosted_title and await pg.evaluate("document.querySelector('.jb-lt').textContent") == boosted_title.upper(),
              (await pg.text_content('.jb-t'), boosted_title))
        check('the boosted song now playing says so', 'Boosted' in await pg.text_content('.jb-by'))

        # locked while it runs: the player button does nothing, and nothing times out back to a shelf
        await pg.click('#playerBtn'); await pg.wait_for_timeout(300)
        check('the player button does not open the player list', not await pg.is_visible('#playerPick.on'))

        hit('/_test/party?on=0'); await pg.wait_for_timeout(3000)
        check('guest access off: back to the shelf', not await on() and await pg.is_visible('#modes') and not await pg.is_visible('#jukebox'))
        check('no errors', not errs, errs)
        await b.close()

asyncio.run(main())
print('ALL OK' if ok else 'SOME FAILED')
