"""Records the animations and stills for the documentation (docs/guide/) from MASS itself, in the demo library
(made-up albums, podcasts, books and stations, generated covers: nothing that belongs to anyone else).

For each section it writes, in docs/media/:
  <name>.mp4   the full 2560x720 clip, H.264, for social media and the website
  <name>.gif   a smaller loop (960 wide, 10 fps) for the README and the guide pages on GitHub
  <name>.jpg   a still of the layout
A white dot shows where a finger touches.

Needs Python with playwright, and ffmpeg. The Room page also uses serve.py, tests/mock_ha.py and tests/mock_ma.py.
Run: python3 tools/record_docs.py [albums playlists podcasts audiobooks radio party room]   (default: all)"""
import asyncio, base64, json, pathlib, shutil, subprocess, sys, tempfile, time, urllib.request
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'docs' / 'media'
PORT = 8790                       # a plain file server for the demo
W, H = 2560, 720

# a finger: a soft dot while touching, a ripple on each tap
FINGER = """
addEventListener('DOMContentLoaded', () => {
  const st = document.createElement('style');
  st.textContent = `#finger{position:fixed;z-index:99999;left:0;top:0;width:64px;height:64px;margin:-32px 0 0 -32px;border-radius:50%;
    background:rgba(255,255,255,.35);box-shadow:0 0 0 3px rgba(255,255,255,.75),0 4px 18px rgba(0,0,0,.5);pointer-events:none;opacity:0;
    transition:opacity .18s,transform .18s;transform:scale(.6)}
    #finger.down{opacity:1;transform:scale(1)}
    .ripple{position:fixed;z-index:99998;width:64px;height:64px;margin:-32px 0 0 -32px;border-radius:50%;border:3px solid rgba(255,255,255,.8);
    pointer-events:none;animation:rip .6s ease-out forwards}
    @keyframes rip{from{transform:scale(.6);opacity:1}to{transform:scale(2.2);opacity:0}}`;
  document.head.appendChild(st);
  const f = document.createElement('div'); f.id = 'finger'; document.body.appendChild(f);
  const at = e => { f.style.left = e.clientX + 'px'; f.style.top = e.clientY + 'px'; };
  addEventListener('pointerdown', e => { at(e); f.classList.add('down');
    const r = document.createElement('div'); r.className = 'ripple'; r.style.left = e.clientX + 'px'; r.style.top = e.clientY + 'px';
    document.body.appendChild(r); setTimeout(() => r.remove(), 700); }, true);
  addEventListener('pointermove', at, true);
  addEventListener('pointerup', () => f.classList.remove('down'), true);
});
"""


class Rec:
    """Frames from Chromium's screencast, with their times, made into a steady 30 fps clip."""
    def __init__(self, pg, cdp, name):
        self.pg, self.cdp, self.name, self.frames, self.on = pg, cdp, name, [], False
        self.dir = pathlib.Path(tempfile.mkdtemp(prefix='rec-' + name + '-'))
        cdp.on('Page.screencastFrame', self.frame)

    def frame(self, p):
        if self.on:
            fn = self.dir / f'{len(self.frames):05d}.jpg'
            fn.write_bytes(base64.b64decode(p['data'])); self.frames.append((fn, p['metadata']['timestamp']))
        asyncio.ensure_future(self.cdp.send('Page.screencastFrameAck', {'sessionId': p['sessionId']}))

    async def start(self):
        await self.cdp.send('Page.startScreencast', {'format': 'jpeg', 'quality': 92, 'maxWidth': W, 'maxHeight': H, 'everyNthFrame': 1})
        await self.pg.wait_for_timeout(300); self.on = True; self.t0 = time.time()

    async def still(self):
        await self.pg.screenshot(path=str(OUT / f'{self.name}.jpg'), type='jpeg', quality=88)

    async def stop(self, hold=0.8):
        await self.pg.wait_for_timeout(int(hold * 1000)); end = time.time()
        self.on = False; await self.cdp.send('Page.stopScreencast')
        # each frame lasts until the next one (the screencast only sends a frame when something changes)
        lst = self.dir / 'list.txt'
        with lst.open('w') as f:
            for i, (fn, t) in enumerate(self.frames):
                nxt = self.frames[i + 1][1] if i + 1 < len(self.frames) else end
                f.write(f"file '{fn}'\nduration {max(0.001, nxt - t):.4f}\n")
            f.write(f"file '{self.frames[-1][0]}'\n")
        mp4, gif = OUT / f'{self.name}.mp4', OUT / f'{self.name}.gif'
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(lst), '-vf', f'fps=30,scale={W}:{H},format=yuv420p',
                        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-movflags', '+faststart', str(mp4)], check=True)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(mp4), '-vf',
                        'fps=10,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle',
                        '-loop', '0', str(gif)], check=True)
        shutil.rmtree(self.dir)
        print(f'{self.name}: {end - self.t0:.1f}s, {len(self.frames)} frames, mp4 {mp4.stat().st_size // 1024} KB, gif {gif.stat().st_size // 1024} KB')


async def tap(pg, sel, wait=900, dx=.5, dy=.5):
    """A finger moving to something and tapping it."""
    b = await pg.locator(sel).first.bounding_box()
    x, y = b['x'] + b['width'] * dx, b['y'] + b['height'] * dy
    await pg.mouse.move(x, y, steps=8); await pg.mouse.down(); await pg.wait_for_timeout(110); await pg.mouse.up()
    await pg.wait_for_timeout(wait)


async def drag(pg, x0, y0, x1, y1, ms=900, steps=40, hold=0):
    await pg.mouse.move(x0, y0, steps=6); await pg.mouse.down(); await pg.wait_for_timeout(120)
    for i in range(1, steps + 1):
        await pg.mouse.move(x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps); await pg.wait_for_timeout(ms // steps)
    await pg.wait_for_timeout(hold); await pg.mouse.up()


OPEN = '.shelf.active .book.open '

async def book(pg, k):
    """The k-th spine that is on screen (from the left), as a selector."""
    i = await pg.evaluate("""k => { const bs = [...document.querySelectorAll('.shelf.active .book')];
      const on = bs.map((b, i) => [i, b.getBoundingClientRect()]).filter(([i, r]) => r.left > 120 && r.right < 2440); return on[Math.min(k, on.length - 1)][0]; }""", k)
    return f'.shelf.active .book >> nth={i}'

async def albums(pg, rec):
    await pg.goto(f'http://127.0.0.1:{PORT}/index.html?demo&browse=600&speed=1'); await pg.wait_for_selector('.shelf.active .book'); await pg.wait_for_timeout(2500)
    await rec.start()
    await pg.wait_for_timeout(800)
    await drag(pg, 1700, 330, 900, 330, ms=1100)                       # along the shelf
    await pg.wait_for_timeout(700)
    await tap(pg, '#letters button[data-l="D"]', 1500)                # jump to D
    await tap(pg, await book(pg, 6), 1800)                             # take one out
    await rec.still()
    await tap(pg, OPEN + '.b-play', 2600)                              # play
    await tap(pg, OPEN + '.row[data-track="3"]', 2600)                 # another track
    await tap(pg, OPEN + '.close', 1500)                               # stop & shelve


async def playlists(pg, rec):
    await pg.goto(f'http://127.0.0.1:{PORT}/index.html?demo&section=playlists&browse=600'); await pg.wait_for_selector('.deck-view .tsp', state='attached'); await pg.wait_for_timeout(2500)
    await rec.start()
    await pg.wait_for_timeout(700)
    await tap(pg, '.deck-view .tsp >> nth=0', 2200)                    # a shop-bought tape, with its cover, into the deck
    await tap(pg, '.deck-view [data-act=play]', 3500)                  # play: reels, counter, VU meters
    await rec.still()
    await tap(pg, '.deck-view .dk-inlay li >> nth=4', 2500)            # a track on the inlay card
    await tap(pg, '.deck-view [data-act=eject]', 1500)
    await tap(pg, '.deck-view .tsp >> nth=6', 2400)                    # a home-made one, with a picture stuck on
    await tap(pg, '.deck-view [data-act=shuffle]', 2600)               # shuffle: the inlay lists the playing order
    await tap(pg, '.deck-view [data-act=shuffle]', 1200)
    await tap(pg, '.deck-view [data-act=eject]', 1800)


async def podcasts(pg, rec):
    await pg.goto(f'http://127.0.0.1:{PORT}/index.html?demo&section=podcasts&browse=600'); await pg.wait_for_selector('.shelf.active .book'); await pg.wait_for_timeout(2500)
    await rec.start()
    await pg.wait_for_timeout(700)
    await tap(pg, await book(pg, 2), 1800)
    await rec.still()
    await tap(pg, OPEN + '.row >> nth=0', 2500)                        # the newest episode
    await tap(pg, OPEN + '[data-act=next]', 1300)                      # forward 30 s
    await tap(pg, OPEN + '[data-act=prev]', 1500)                      # back 15 s
    await tap(pg, OPEN + '.close', 1300)


async def audiobooks(pg, rec):
    await pg.goto(f'http://127.0.0.1:{PORT}/index.html?demo&section=audiobooks&browse=600'); await pg.wait_for_selector('.shelf.active .book'); await pg.wait_for_timeout(2500)
    await rec.start()
    await pg.wait_for_timeout(700)
    await tap(pg, await book(pg, 1), 1800)
    await rec.still()
    await tap(pg, OPEN + '.b-play', 2500)                              # resumes where it was left
    await tap(pg, OPEN + '[data-act=next]', 1800)                      # next chapter
    await tap(pg, OPEN + '.close', 1300)


async def radio(pg, rec):
    await pg.goto(f'http://127.0.0.1:{PORT}/index.html?demo&section=radio&browse=600'); await pg.wait_for_selector('.dial-view .d-st', state='attached'); await pg.wait_for_timeout(2500)
    await rec.start()
    await pg.wait_for_timeout(700)
    await tap(pg, '.dial-view .pk >> nth=6', 3200)                     # a preset key
    await rec.still()
    # drag the scale so that the second station to the right of the needle comes under it, and rest there
    x0, x1, y = await pg.evaluate("""() => { const sc = document.querySelector('.dial-view .d-scroll').getBoundingClientRect(), mid = sc.left + sc.width / 2;
      const xs = [...document.querySelectorAll('.dial-view .d-st')].map(e => { const r = e.getBoundingClientRect(); return r.left + r.width / 2; })
        .filter(x => x > mid + 30).sort((a, b) => a - b);
      return [mid + 200, mid + 200 - (xs[1] - mid), sc.top + sc.height * .6]; }""")
    await drag(pg, x0, y, x1, y, ms=1600, steps=50)
    await pg.wait_for_timeout(3500)
    st = await pg.evaluate("""() => { const on = [...document.querySelectorAll('.dial-view .d-st')].map((e, i) => [i, e.getBoundingClientRect()])
      .filter(([i, r]) => r.left > 300 && r.right < 900); return '.dial-view .d-st >> nth=' + on[0][0]; }""")
    await tap(pg, st, 3500)                                             # tap a station's name
    await tap(pg, '.dial-view .pk.off', 1500)                          # off


async def party(pg, rec):
    await pg.goto(f'http://127.0.0.1:{PORT}/index.html?demo&party&speed=4&partyCheck=1'); await pg.wait_for_selector('body[data-party=on]'); await pg.wait_for_timeout(3000)
    await rec.start()
    await pg.wait_for_timeout(1500); await rec.still()
    await pg.wait_for_timeout(12000)                                    # a song ends: the record changer


async def room(pg, rec):
    # serve.py with a pretend Home Assistant (a living room) and a pretend Music Assistant
    tmp = tempfile.mkdtemp()
    (pathlib.Path(tmp) / 's.json').write_text(json.dumps({'ma': {'server': 'http://127.0.0.1:8791', 'token': 'testtoken'}, 'player': 'player1',
        'ha': {'server': 'http://127.0.0.1:8792', 'token': 'hatoken'}}))
    procs = [subprocess.Popen([sys.executable, str(ROOT / 'tests' / 'mock_ma.py'), '8791'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL),
             subprocess.Popen([sys.executable, str(ROOT / 'tests' / 'mock_ha.py'), '8792']),
             subprocess.Popen([sys.executable, str(ROOT / 'serve.py'), '8793', '--settings', tmp + '/s.json'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)]
    try:
        time.sleep(2)
        for q in procs:
            if q.poll() is not None: raise RuntimeError(f'{q.args} stopped: {q.returncode}')
        post = lambda url, body: json.load(urllib.request.urlopen(urllib.request.Request(url, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})))
        code = post('http://127.0.0.1:8793/api/pair', {})['code']
        post(f'http://127.0.0.1:8793/api/setup?k={code}', {'room': {'title': 'Living Room', 'climate': ['climate.living_room'],
            'switches': ['light.living_room_ceiling', 'light.living_room_lamps', 'switch.shelf_leds', 'input_boolean.fire_glow'],
            'scenes': ['scene.evening', 'scene.movie_night', 'script.goodnight'], 'covers': ['cover.bay_curtains', 'cover.side_blind'],
            'names': {'light.living_room_ceiling': 'Big light'}}})
        await pg.goto('http://127.0.0.1:8793/?browse=600'); await pg.wait_for_selector('#roomBtn:not([hidden])'); await pg.wait_for_timeout(2000)
        await rec.start()
        await pg.wait_for_timeout(600)
        await tap(pg, '#roomBtn', 1600)                                 # the switch icon beside the gear
        await rec.still()
        await tap(pg, '.rm-slot[data-id="light.living_room_ceiling"] .rm-pl', 1000)
        k = await pg.locator('.rm-slot[data-id="light.living_room_lamps"] .rm-dim').bounding_box()
        cx, cy = k['x'] + k['width'] / 2, k['y'] + k['height'] / 2
        await drag(pg, cx, cy, cx + 50, cy - 40, ms=900); await pg.wait_for_timeout(900)   # turn the lamps up
        d = await pg.locator('.rm-heat .rm-dial').bounding_box()
        dx, dy, r = d['x'] + d['width'] / 2, d['y'] + d['height'] / 2, d['width'] * .42
        import math
        await pg.mouse.move(dx + r * math.cos(math.radians(282)), dy + r * math.sin(math.radians(282)), steps=8); await pg.mouse.down()
        for a in range(282, 318, 2):                                   # turn the ring up
            await pg.mouse.move(dx + r * math.cos(math.radians(a)), dy + r * math.sin(math.radians(a))); await pg.wait_for_timeout(45)
        await pg.mouse.up(); await pg.wait_for_timeout(1200)
        await tap(pg, '.rm-pb[data-id="scene.evening"]', 1400)         # a scene
        f = await pg.locator('.rm-win[data-id="cover.bay_curtains"] .rm-frame').bounding_box()
        await drag(pg, f['x'] + f['width'] * .32, f['y'] + 200, f['x'] + f['width'] * .32 - 40, f['y'] + 200, ms=900)   # draw the curtains back
        await pg.wait_for_timeout(1200)
        await tap(pg, '.rm-win[data-id="cover.side_blind"] [data-cv=close]', 1600)
        await tap(pg, '#roomBtn', 1200)                                 # back to the music
    finally:
        for p in procs: p.terminate()


SCENES = {'albums': albums, 'playlists': playlists, 'podcasts': podcasts, 'audiobooks': audiobooks, 'radio': radio, 'party': party, 'room': room}

async def main(names):
    OUT.mkdir(parents=True, exist_ok=True)
    files = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', str(ROOT)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch()
            for n in names:
                ctx = await b.new_context(viewport={'width': W, 'height': H}, device_scale_factor=1)
                await ctx.add_init_script(FINGER)
                pg = await ctx.new_page(); cdp = await ctx.new_cdp_session(pg)
                rec = Rec(pg, cdp, n)
                await SCENES[n](pg, rec)
                await rec.stop()
                await ctx.close()
            await b.close()
    finally:
        files.terminate()

if __name__ == '__main__':
    asyncio.run(main(sys.argv[1:] or list(SCENES)))
