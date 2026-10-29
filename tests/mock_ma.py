"""Mock Music Assistant server for tests: python3 tests/mock_ma.py [port]

Usage: python3 tests/mock_ma.py [port] [empty sections...]
Serves the app at http://127.0.0.1:<port>/app/index.html with a generated config pointing at
itself (token: testtoken). It answers the websocket commands MASS uses, with the message shapes
of the real server (summary listings, partial results, queue events), for albums, radio
stations, podcasts and audiobooks. Test hooks: /_test/play?uri=... starts something "from a
phone", /_test/log returns the last commands received.
"""
import asyncio, json, random, sys, pathlib, time
from aiohttp import web, WSMsgType

ROOT = pathlib.Path(__file__).resolve().parent.parent
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8097
EMPTY = set(sys.argv[2:])   # sections to leave empty, e.g.: python3 tests/mock_ma.py 8097 audiobooks podcasts

random.seed(4)
names = ["Amber", "Hollow", "Velvet", "Paper", "Midnight", "Copper", "Silver", "Quiet", "Wild", "Slow"]
nouns = ["Harbour", "Morning", "Letters", "Engine", "Garden", "River", "Lantern", "Window", "Compass", "Weather"]
def imgs(key): return {"images": [{"type": "thumb", "path": f"/img/{key}", "provider": "filesystem", "remotely_accessible": False, "proxy_id": f"img{key}"}]}

# ---- albums ----
N = 620
arts = [f"{random.choice(names)} {random.choice(nouns)}" for _ in range(160)]
ALB = []
for i in range(N):
    ALB.append({"item_id": str(i), "provider": "library", "media_type": "album", "name": f"{random.choice(names)} {random.choice(nouns)} {i}", "year": 1990 + i % 35,
                "uri": f"library://album/{i}", "artists": [{"name": random.choice(arts), "item_id": "x", "provider": "library"}], "metadata": imgs(f"a{i}")})
# a two-disc set
for k, i in enumerate((10, 11)):
    ALB[i].update(name=f"Lantern Years (Disc {k + 1})", year=2012, artists=[{"name": "Alder Vane", "item_id": "x", "provider": "library"}])
# genres: music genres for albums, spoken-word genres for audiobooks
GENRES = [{"item_id": str(n + 1), "provider": "library", "media_type": "genre", "name": g} for n, g in enumerate(
    ["Indie Rock", "Jazz", "Classical", "Electronic", "Hip-Hop", "Crime Fiction", "Science Fiction", "Biography"])]
ALBUM_GENRE = lambda i: (i % 5) + 1          # every album in one of the first five
BOOK_GENRE = {0: 6, 1: 7, 2: 8}              # some audiobooks have a genre, the rest don't
def genre_filter(lst, a, gid):
    g = a.get("genre")
    if g is None: return lst
    g = set(map(int, g if isinstance(g, list) else [g]))
    return [x for x in lst if gid(int(x["item_id"])) in g]
def tracks(i):
    r = random.Random(i); n = 8 + r.randint(0, 4)
    return [{"name": f"{r.choice(names)} {r.choice(nouns)}", "duration": 150 + r.randint(0, 180), "disc_number": 1, "track_number": k + 1} for k in range(n)]
TR = {}

# ---- radio stations ----
STATIONS = ["Harbour FM", "Northern Gold", "Jazz Lantern", "Talk Coast", "Copper Rock", "Velvet Soul", "Morning Classics", "Wild Country",
            "The River", "Quiet Ambient", "Compass News", "Silver Sixties", "Paper Pop", "Slow Lounge", "Midnight Dance", "Weather Radio",
            "BBC Radio 1", "BBC Radio 2", "BBC Radio 4", "BBC Radio 6 Music", "KEXP 90.3 FM Seattle"]
FAVOURITES = {0, 2, 5, 9, 16, 17, 18, 19, 20}
RADIO = [{"item_id": str(i), "provider": "library", "media_type": "radio", "name": n, "uri": f"library://radio/{i}", "favorite": i in FAVOURITES,
          "metadata": {**imgs("wide" if n.startswith("KEXP") else f"r{i}"), "genres": [["Pop", "Jazz", "Talk", "Rock"][i % 4]]}} for i, n in enumerate(STATIONS)]

# ---- podcasts ----
SHOWS = ["Signal & Noise", "Garden Hour", "The Long Wire", "Deep Time", "Old Houses", "Run Report", "Small Hours", "Field Recordings"]
PODS = [{"item_id": str(i), "provider": "library", "media_type": "podcast", "name": n, "publisher": f"Host {i}" if i % 3 else "", "total_episodes": None if i % 2 else 20 + i,   # some feeds give no count or publisher
         "uri": f"library://podcast/{i}", "metadata": imgs(f"p{i}")} for i, n in enumerate(SHOWS)]
def episodes(i):
    r = random.Random(100 + i); n = 20 + i
    # the episode's podcast reference is the provider's, not the library's: MASS matches it by name
    return [{"item_id": f"ep{i}_{k}", "provider": "podcastfeed", "media_type": "podcast_episode", "name": f"{r.choice(nouns)}: {r.choice(names)} {r.choice(nouns)}",
             "uri": f"podcastfeed://podcast_episode/ep{i}_{k}", "position": k, "episode_number": k, "duration": 1200 + r.randint(0, 2400),
             "fully_played": k < 3, "resume_position_ms": 0, "podcast": {"uri": f"podcastfeed://podcast/feed{i}", "name": SHOWS[i], "item_id": f"feed{i}", "provider": "podcastfeed"}}
            for k in range(1, n + 1)]

# ---- audiobooks ----
BOOKS = ["The Salt Cartographer", "A Winter of Lanterns", "Paper Kingdoms", "The Glass Almanac", "Tidewater", "Gentle Machinery"]
AB = [{"item_id": str(i), "provider": "library", "media_type": "audiobook", "name": n, "authors": [{"name": f"Author {i}", "item_id": "x", "provider": "library"}],
       "narrators": ["A Reader"], "duration": 0, "uri": f"library://audiobook/{i}", "metadata": imgs(f"b{i}")} for i, n in enumerate(BOOKS)]
def audiobook_full(i):
    r = random.Random(200 + i); n = 10 + i * 3; ch = []; start = 0.0
    for k in range(1, n + 1):
        d = 600 + r.randint(0, 1500); ch.append({"position": k, "name": f"Chapter {k}", "start": start, "end": start + d}); start += d
    return {**AB[i], "duration": int(start), "resume_position_ms": int(ch[2]["start"] * 1000) + 5000, "fully_played": False, "metadata": {**AB[i]["metadata"], "chapters": ch}}

Q = {"queue_id": "player1", "active": True, "display_name": "Living Room", "available": True, "items": 0, "state": "idle", "current_index": None, "elapsed_time": 0, "current_item": None}
VOL = 40
LOG = []
clients = set()
cur = {"kind": None, "id": None, "ep": None}

def stamp():
    # like the real server: the queue says when its elapsed time was measured. Time events are not
    # sent every second; clients count on from the last position (the real server sends one on a seek).
    Q["elapsed_time_last_updated"] = time.time()
async def push(event, oid, data):
    if event == "queue_updated": stamp(); data["elapsed_time_last_updated"] = Q["elapsed_time_last_updated"]
    m = json.dumps({"event": event, "object_id": oid, "data": data})
    for ws in list(clients):
        try: await ws.send_str(m)
        except Exception: pass

# ---- playlists: tracks taken from the albums ----
MIXES = ["Sunday Drive", "Night Shift", "Kitchen Disco", "Rainy Day", "Road Trip", "Radio Mix (dynamic)"]
PLAYLISTS = [{"item_id": str(i), "provider": "library", "media_type": "playlist", "name": n, "owner": "Simon", "uri": f"library://playlist/{i}",
              "is_dynamic": n.endswith("(dynamic)"), "metadata": imgs(f"pl{i}")} for i, n in enumerate(MIXES)]
def playlist_tracks(i):
    r = random.Random(300 + i); out = []
    for k in range(8 + i * 2):
        a = r.randrange(N); t = TR.setdefault(a, tracks(a))[r.randrange(len(TR[a]))]
        out.append({"name": t["name"], "duration": t["duration"], "artists": ALB[a]["artists"], "album_id": a, "uri": f"library://track/{a}_{k}"})
    return out
def playlist_item(i, k):
    t = playlist_tracks(i)[k]; a = ALB[t["album_id"]]
    # the track's own album is one of ours too: the queue's origin says it was started from the playlist
    return {"queue_id": "player1", "queue_item_id": f"qp{k}", "name": t["name"], "duration": t["duration"], "index": k,
            "media_item": {"media_type": "track", "name": t["name"], "album": {"uri": a["uri"], "name": a["name"], "item_id": a["item_id"], "provider": "library"}, "artists": a["artists"]},
            "origin": {"container": {"uri": PLAYLISTS[i]["uri"]}}}

def album_item(i, k):
    t = TR.setdefault(i, tracks(i))[k]; a = ALB[i]
    return {"queue_id": "player1", "queue_item_id": f"qi{k}", "name": t["name"], "duration": t["duration"], "index": k,
            "media_item": {"media_type": "track", "name": t["name"], "album": {"uri": a["uri"], "name": a["name"], "item_id": a["item_id"], "provider": "library"}, "artists": a["artists"]},
            "origin": {"container": {"uri": a["uri"]}}}

SONGS = [("Amber Morning", "Copper Engine"), ("Slow River", "Velvet Lantern"), ("Wild Weather", "Paper Compass")]
def radio_item(i, n=0):
    st = RADIO[i]; t, a = SONGS[n % len(SONGS)]
    return {"queue_id": "player1", "queue_item_id": "qr", "name": st["name"], "duration": 0,
            "media_item": {"media_type": "radio", "name": st["name"], "uri": st["uri"], "item_id": st["item_id"], "provider": "library"},
            "streamdetails": {"stream_metadata": {"title": t, "artist": a}, "stream_title": f"{a} - {t}"}}

async def start(kind, ident, ep=None, elapsed=0):
    cur.update(kind=kind, id=ident, ep=ep, n=0)
    Q["state"] = "playing"; Q["elapsed_time"] = elapsed; Q["current_index"] = 0; Q["items"] = 1
    if kind == "playlist":
        Q["items"] = len(playlist_tracks(ident)); Q["current_item"] = playlist_item(ident, 0)
    elif kind == "album":
        TR.setdefault(ident, tracks(ident)); Q["items"] = len(TR[ident]); Q["current_item"] = album_item(ident, 0)
    elif kind == "radio": Q["current_item"] = radio_item(ident)
    elif kind == "podcast_episode":
        e = ep; Q["current_item"] = {"queue_id": "player1", "queue_item_id": "qe", "name": e["name"], "duration": e["duration"], "media_item": e}
    elif kind == "audiobook":
        b = audiobook_full(ident); Q["current_item"] = {"queue_id": "player1", "queue_item_id": "qb", "name": b["name"], "duration": b["duration"],
                                                         "media_item": {"media_type": "audiobook", "name": b["name"], "uri": b["uri"], "item_id": b["item_id"], "provider": "library"}}
    await push("queue_updated", "player1", dict(Q))

async def play_uri(uri):
    kind, ident = uri.split("://")[1].split("/")
    if kind == "album": await start("album", int(ident))
    elif kind == "playlist": await start("playlist", int(ident))
    elif kind == "radio": await start("radio", int(ident))
    elif kind == "audiobook": await start("audiobook", int(ident), elapsed=audiobook_full(int(ident))["resume_position_ms"] // 1000)
    elif kind == "podcast_episode":
        p, k = ident[2:].split("_"); await start("podcast_episode", int(p), ep=episodes(int(p))[int(k) - 1])
    else: raise ValueError("cannot play " + uri)

async def ticker():
    n = 0
    while True:
        await asyncio.sleep(1); n += 1
        if Q["state"] == "playing":
            Q["elapsed_time"] += 1; stamp()
            if cur["kind"] == "radio":                    # the station's now-playing changes every 5 seconds
                cur["n"] = cur.get("n", 0) + 1
                if cur["n"] % 5 == 0: Q["current_item"] = radio_item(cur["id"], cur["n"] // 5); await push("queue_updated", "player1", dict(Q))

def page(lst, a, kind=""):
    if kind in EMPTY: return []
    o = a.get("offset") or 0; l = a.get("limit") or 500
    return lst[o:o + l]

async def handle_cmd(c, a):
    global VOL
    LOG.append((c, a))
    if c == "auth":
        if a.get("token") != "testtoken": raise ValueError("bad token")
        return {"ok": True}
    if c == "music/albums/library_items": return page(genre_filter(ALB, a, ALBUM_GENRE), a)
    if c == "music/genres/library_items":
        mt = a.get("media_type")
        if mt == "album": return page(GENRES[:5], a)
        if mt == "audiobook": return page(GENRES[5:], a)
        return page(GENRES[:5], a)   # default genres only: the spoken-word ones from providers are left out
    if c == "music/albums/album_tracks": return TR.setdefault(int(a["item_id"]), tracks(int(a["item_id"])))
    if c == "music/playlists/library_items": return page(PLAYLISTS, a, "playlists")
    if c == "music/playlists/playlist_tracks":
        i = int(a["item_id"]); t = [] if PLAYLISTS[i]["is_dynamic"] else playlist_tracks(i)
        o = a.get("offset") or 0; return t[o:o + (a.get("limit") or 500)]
    if c == "music/radios/library_items": return page(RADIO, a, "radio")
    if c == "music/podcasts/library_items": return page(PODS, a, "podcasts")
    if c == "music/podcasts/podcast_episodes":
        eps = sorted(episodes(int(a["item_id"])), key=lambda e: -e["position"]); return eps[:a.get("limit") or 500]
    if c == "music/audiobooks/library_items": return page(genre_filter(AB, a, lambda i: BOOK_GENRE.get(i)), a, "audiobooks")
    if c == "music/audiobooks/get": return audiobook_full(int(a["item_id"]))
    if c == "player_queues/all": return [dict(Q)]   # elapsed_time_last_updated says how old elapsed_time is
    if c == "players/all": return [{"player_id": "player1", "volume_level": VOL}]
    if c == "player_queues/play_media":
        await play_uri(a["media"]); return None
    if c == "player_queues/play_pause":
        Q["state"] = "paused" if Q["state"] == "playing" else "playing"; await push("queue_updated", "player1", dict(Q)); return None
    if c in ("player_queues/next", "player_queues/previous", "player_queues/play_index"):
        if cur["kind"] not in ("album", "playlist"): return None
        k = {"player_queues/next": (Q["current_index"] or 0) + 1, "player_queues/previous": max(0, (Q["current_index"] or 0) - 1)}.get(c, a.get("index"))
        Q["state"] = "playing"; Q["current_index"] = int(k) % Q["items"]; Q["current_item"] = (playlist_item if cur["kind"] == "playlist" else album_item)(cur["id"], Q["current_index"]); Q["elapsed_time"] = 0
        await push("queue_updated", "player1", dict(Q)); return None
    if c == "player_queues/seek":
        Q["elapsed_time"] = a["position"]; await push("queue_time_updated", "player1", Q["elapsed_time"]); await push("queue_updated", "player1", dict(Q)); return None
    if c == "player_queues/stop":
        Q["state"] = "idle"; Q["current_item"] = None; cur.update(kind=None); await push("queue_updated", "player1", dict(Q)); return None
    if c == "players/cmd/volume_set":
        VOL = a["volume_level"]; return None
    raise ValueError("unknown command " + c)

async def ws_handler(req):
    ws = web.WebSocketResponse(); await ws.prepare(req); clients.add(ws)
    await ws.send_str(json.dumps({"server_id": "mock", "server_version": "2.x", "schema_version": 30, "min_supported_schema_version": 24, "sdk_version": "1", "base_url": "http://x"}))
    async for m in ws:
        if m.type != WSMsgType.TEXT: continue
        msg = json.loads(m.data)
        try:
            res = await handle_cmd(msg["command"], msg.get("args") or {})
            # big results arrive in parts, like the real server
            if isinstance(res, list) and len(res) > 300:
                await ws.send_str(json.dumps({"message_id": msg["message_id"], "result": res[:300], "partial": True}))
                await ws.send_str(json.dumps({"message_id": msg["message_id"], "result": res[300:]}))
            else:
                await ws.send_str(json.dumps({"message_id": msg["message_id"], "result": res}))
        except Exception as e:
            await ws.send_str(json.dumps({"message_id": msg["message_id"], "error_code": 999, "details": str(e)}))
    clients.discard(ws); return ws

async def img(req):
    if int(req.query.get("size", "0")) not in (0, 80, 160, 256, 512, 1024): return web.Response(status=400, text="Unsupported size")
    pid = req.match_info["pid"]; h = abs(hash(pid)) % 360
    if "wide" in pid:   # a station logo that isn't square, like many from Radio Browser
        svg = '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="70"><rect width="240" height="70" fill="none"/><text x="120" y="56" text-anchor="middle" font-family="Impact,sans-serif" font-size="64" fill="#111">KEXP</text></svg>'
        return web.Response(text=svg, content_type="image/svg+xml", headers={"Access-Control-Allow-Origin": "*"})
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64"><rect width="64" height="64" fill="hsl({h},60%,35%)"/><circle cx="32" cy="32" r="18" fill="hsl({(h+150)%360},80%,60%)"/></svg>'
    return web.Response(text=svg, content_type="image/svg+xml", headers={"Access-Control-Allow-Origin": "*"})
async def cfgjs(req):
    return web.Response(text="window.MASS_CONFIG={mode:'music-assistant',server:location.origin,token:'testtoken',player_id:''};", content_type="application/javascript")
async def remote_play(req):
    uri = req.query.get("uri") or f"library://album/{req.query['i']}"
    await play_uri(uri); return web.Response(text="ok")
async def log(req): return web.json_response(LOG[-60:])
async def remote_next(req): await handle_cmd("player_queues/next", {}); return web.Response(text="ok")
async def on_start(app): app["t"] = asyncio.create_task(ticker())
app = web.Application(); app.on_startup.append(on_start)
app.add_routes([web.get("/ws", ws_handler), web.get("/imageproxy/{pid}", img), web.get("/app/config.js", cfgjs),
                web.get("/_test/play", remote_play), web.get("/_test/next", remote_next), web.get("/_test/log", log), web.static("/app", str(ROOT))])
web.run_app(app, port=PORT, print=None)
