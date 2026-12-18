"""Mock Music Assistant server for tests: python3 tests/mock_ma.py [port]

Usage: python3 tests/mock_ma.py [port] [empty sections...] [offline]
Serves the app at http://127.0.0.1:<port>/app/index.html with a generated config pointing at
itself (token: testtoken). It answers the websocket commands MASS uses, with the message shapes
of the real server (summary listings, partial results, queue events), for albums, radio
stations, podcasts and audiobooks. Test hooks: /_test/play?uri=... starts something "from a
phone", /_test/log returns the last commands received, /_test/next skips a track, /_test/online brings
an offline player back, /_test/flag?no_origin=1 makes later playlist tracks arrive without their origin
(as some players report them).
"""
import asyncio, json, random, sys, pathlib, time
from aiohttp import web, WSMsgType

ROOT = pathlib.Path(__file__).resolve().parent.parent
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8097
EMPTY = set(sys.argv[2:])   # sections to leave empty, e.g.: python3 tests/mock_ma.py 8097 audiobooks podcasts
# 'party': the Party plugin is installed (guest access starts off; /_test/party?on=1 switches it on)
PARTY = {"installed": "party" in EMPTY, "on": False}
EXTRA = {}   # queue position -> the party plugin's marks on that item (party_guest, party_boosted)
OFFLINE = 'offline' in EMPTY   # the player is switched off at start
MULTI = 'players' in EMPTY     # more players: a kitchen speaker and a garden one that is switched off
FLAGS = {"no_origin": False, "slow_pause": False, "no_pause": False, "thin": False}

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
# long names, near the start of the shelf
LONG = [("Aardvark Orchestral Manoeuvres in the Dark", "The Punishment of Luxury (Deluxe Edition, Remastered)"),
        ("Abbey Road Philharmonic and the Very Long Ensemble", "Symphony No. 2 in C Minor \"Resurrection\""),
        ("Absent Friends", "History of Modern Electronic Dance Music, Volume Three"),
        ("Acoustic Ladyland", "Last Chance Disco and Other Very Long Stories"),
        ("Adrian Younge Presents Twelve Reasons to Die", "The Night Comes Down Again Tonight"),
        ("Aeroplane Mode", "English Electric")]
for k, (ar, t) in enumerate(LONG):
    ALB[30 + k].update(name=t, artists=[{"name": ar, "item_id": "x", "provider": "library"}])
# where each album comes from, and its quality
FORMATS = [("filesystem_local", {"content_type": "flac", "sample_rate": 44100, "bit_depth": 16}),
           ("filesystem_local", {"content_type": "flac", "sample_rate": 96000, "bit_depth": 24}),
           ("spotify", {"content_type": "ogg", "sample_rate": 44100, "bit_depth": 16, "bit_rate": 320}),
           ("qobuz", {"content_type": "flac", "sample_rate": 192000, "bit_depth": 24}),
           ("filesystem_local", {"content_type": "mp3", "sample_rate": 44100, "bit_depth": 16, "bit_rate": 256})]
for i, a in enumerate(ALB):
    d, f = FORMATS[i % len(FORMATS)]
    a["provider_mappings"] = [{"item_id": f"{d}-{i}", "provider_domain": d, "provider_instance": d, "available": True, "audio_format": f}]
    if i % 7 == 0:   # also on Spotify
        a["provider_mappings"].append({"item_id": f"sp-{i}", "provider_domain": "spotify", "provider_instance": "spotify--x", "available": True, "audio_format": FORMATS[2][1]})
# like many real libraries: local albums whose own format is unknown ('?'); their tracks know theirs
TRACK_FORMAT = {}
for i, a in enumerate(ALB):
    if i % 5 == 0:
        TRACK_FORMAT[i] = a["provider_mappings"][0]["audio_format"]
        a["provider_mappings"][0]["audio_format"] = {"content_type": "?", "sample_rate": 44100, "bit_depth": 16}
STUCK = {13, 16}   # Spotify albums that Music Assistant only gets after a long wait (Spotify is rate-limiting it)
IMPORTED = {16}    # ...but this one's tracks are already imported into the library
ALB[16].update(name="Hot Fuss", artists=[{"name": "The Killers", "item_id": "x", "provider": "library"}],
               provider_mappings=[{"item_id": "sp-16", "provider_domain": "spotify", "provider_instance": "spotify--x", "available": True, "audio_format": {"content_type": "ogg", "bit_rate": 320}}])
SLOW = 12       # seconds
ALB[13].update(name="Black Cherry", artists=[{"name": "Goldfrapp", "item_id": "x", "provider": "library"}],
               provider_mappings=[{"item_id": "sp-13", "provider_domain": "spotify", "provider_instance": "spotify--x", "available": True, "audio_format": {"content_type": "unknown"}}])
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
# a long album: 20 tracks
ALB[12].update(name="Long Player", artists=[{"name": "Alder Vane", "item_id": "x", "provider": "library"}])
TR[12] = [{"name": f"Side {'AB'[k // 10]} Song {k + 1}", "duration": 200 + k, "disc_number": 1, "track_number": k + 1} for k in range(20)]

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

Q = {"queue_id": "player1", "active": True, "display_name": "Living Room", "available": not OFFLINE, "items": 0, "state": "idle", "current_index": None, "elapsed_time": 0,
     "current_item": None, "shuffle_enabled": False, "is_dynamic": False, "sources": []}
ORDER = []   # the queue: which track of the album / playlist is at each position
OTHERS = [{"queue_id": "kitchen", "active": False, "display_name": "Kitchen", "available": True, "items": 0, "state": "idle", "current_index": None, "elapsed_time": 0, "current_item": None},
          {"queue_id": "garden", "active": False, "display_name": "Garden", "available": False, "items": 0, "state": "idle", "current_index": None, "elapsed_time": 0, "current_item": None}] if MULTI else []
VOL = 40
MUTED = False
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
# (name, service, its id there, made by you)
MIXES = [("Sunday Drive", "builtin", "7", True), ("Night Shift", "spotify", "37i9night", True), ("Kitchen Disco: Eighties and Nineties Floor Fillers", "spotify", "37i9disco", False),
         ("Rainy Day", "tidal", "td-rain", False), ("Road Trip Mixtape for the Long Drive Home Again", "builtin", "9", True), ("Random tracks", "builtin", "random_tracks", False)]
PLAYLISTS = [{"item_id": str(i), "provider": "library", "media_type": "playlist", "name": n, "owner": "Simon" if made else ("Music Assistant" if svc == "builtin" else svc.title()),
              "uri": f"library://playlist/{i}", "is_editable": made, "is_dynamic": False, "metadata": imgs(f"pl{i}"),
              "provider_mappings": [{"item_id": pid, "provider_domain": svc, "provider_instance": svc + ("--abc" if svc != "builtin" else ""), "available": True}]}
             for i, (n, svc, pid, made) in enumerate(MIXES)]
SYSTEM = 5   # Music Assistant's "Random tracks": a sample list, but the queue plays other tracks
def playlist_tracks(i):
    r = random.Random(300 + i); out = []
    for k in range(8 + i * 2):
        a = r.randrange(N); t = TR.setdefault(a, tracks(a))[r.randrange(len(TR[a]))]
        out.append({"name": t["name"], "duration": t["duration"], "artists": ALB[a]["artists"], "album_id": a, "uri": f"library://track/{a}_{k}"})
    return out
def system_tracks():
    r = random.Random(999); out = []
    for k in range(25):
        a = r.randrange(N); t = TR.setdefault(a, tracks(a))[r.randrange(len(TR[a]))]
        out.append({"name": "Random " + t["name"], "duration": t["duration"], "artists": ALB[a]["artists"], "album_id": a})
    return out
def playlist_item(i, k):
    t = (system_tracks() if i == SYSTEM else playlist_tracks(i))[k]; a = ALB[t["album_id"]]
    # the track's own album is one of ours too: the queue's origin says it was started from the playlist.
    # Music Assistant's own playlists are named by the builtin provider's id, not the library's.
    m = PLAYLISTS[i]["provider_mappings"][0]
    container = ({"uri": f"builtin://playlist/{m['item_id']}", "media_type": "playlist", "item_id": m["item_id"], "provider": "builtin", "name": PLAYLISTS[i]["name"]}
                 if i == SYSTEM else {"uri": PLAYLISTS[i]["uri"], "media_type": "playlist", "item_id": str(i), "provider": "library", "name": PLAYLISTS[i]["name"]})
    item = {"queue_id": "player1", "queue_item_id": f"qp{k}", "name": qname(a, t), "duration": t["duration"], "index": k, "streamdetails": chain("standard" if MIXES[i][1] == "spotify" else "lossless"),
            "media_item": {"media_type": "track", "name": t["name"], "uri": t.get("uri"), "album": {"uri": a["uri"], "name": a["name"], "item_id": a["item_id"], "provider": "library"}, "artists": a["artists"]}}
    if not (FLAGS["no_origin"] and k > 0): item["origin"] = {"container": container}
    return item

def qname(a, t):
    # like the real server: a queue item is named "Artist - Title" (the media item has the title alone)
    return "/".join(x["name"] if isinstance(x, dict) else x for x in a["artists"]) + " - " + t["name"]
def chain(q):
    # what Music Assistant reports for a playing stream: its quality going in, and at each player
    return {"audio_processing": {"input_fidelity": {"quality": q, "bit_perfect": None}, "queue_processing": None,
                                 "outputs": [{"player_ids": ["player1"], "fidelity": {"quality": q, "bit_perfect": True}}]}}
def album_item(i, k):
    t = TR.setdefault(i, tracks(i))[k]; a = ALB[i]
    return {"queue_id": "player1", "queue_item_id": f"qi{k}", "name": qname(a, t), "duration": t["duration"], "index": k, "streamdetails": {**chain("hi_res" if i % 5 in (1, 3) else "lossless"), "provider": ((a.get("provider_mappings") or [{}])[0]).get("provider_instance", "library")},
            "media_item": {"media_type": "track", "name": t["name"], "uri": f"library://track/{i}_{k}", "album": {"uri": a["uri"], "name": a["name"], "item_id": a["item_id"], "provider": "library"}, "artists": a["artists"]},
            "origin": {"container": {"uri": a["uri"]}}}

SONGS = [("Amber Morning", "Copper Engine"), ("Slow River", "Velvet Lantern"), ("Wild Weather", "Paper Compass")]
def radio_item(i, n=0):
    st = RADIO[i]; t, a = SONGS[n % len(SONGS)]
    return {"queue_id": "player1", "queue_item_id": "qr", "name": st["name"], "duration": 0,
            "media_item": {"media_type": "radio", "name": st["name"], "uri": st["uri"], "item_id": st["item_id"], "provider": "library"},
            "streamdetails": {"stream_metadata": {"title": t, "artist": a, **({"image_url": f"http://127.0.0.1:{PORT}/imageproxy/cover{n % len(SONGS)}?size=256"} if n % len(SONGS) != 2 else {})}, "stream_title": f"{a} - {t}", **chain("low")}}

def item_at(pos):
    it = (playlist_item if cur["kind"] == "playlist" else album_item)(cur["id"], ORDER[pos])
    it["queue_item_id"] = f"q{cur['id']}_{ORDER[pos]}"
    it["extra_attributes"] = dict(EXTRA.get(ORDER[pos], {}))
    if FLAGS["thin"]:   # an update that doesn't say which album the track is from
        it.pop("origin", None); it["media_item"] = {k: v for k, v in it["media_item"].items() if k != "album"}
    return it
async def start(kind, ident, ep=None, elapsed=0):
    cur.update(kind=kind, id=ident, ep=ep, n=0)
    Q["state"] = "playing"; Q["elapsed_time"] = elapsed; Q["current_index"] = 0; Q["items"] = 1
    if kind == "playlist":
        Q["items"] = len(system_tracks() if ident == SYSTEM else playlist_tracks(ident))
    elif kind == "album":
        TR.setdefault(ident, tracks(ident)); Q["items"] = len(TR[ident])
    if kind in ("album", "playlist"):
        ORDER[:] = list(range(Q["items"]))
        if Q["shuffle_enabled"]: rest = ORDER[1:]; random.shuffle(rest); ORDER[1:] = rest
        Q["current_item"] = item_at(0)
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
    global VOL, MUTED
    LOG.append((c, a))
    if c == "auth":
        if a.get("token") != "testtoken": raise ValueError("bad token")
        return {"authenticated": True, "user": {"user_id": "u1", "username": "display", "display_name": "Lounge display", "role": "user"}}   # as Music Assistant answers
    if c == "music/albums/library_items": return page(genre_filter(ALB, a, ALBUM_GENRE), a)
    if c == "music/genres/library_items":
        mt = a.get("media_type")
        if mt == "album": return page(GENRES[:5], a)
        if mt == "audiobook": return page(GENRES[5:], a)
        return page(GENRES[:5], a)   # default genres only: the spoken-word ones from providers are left out
    if c == "music/albums/album_tracks":
        i = int(a["item_id"])
        if a.get("in_library_only"):   # only what is in the library: no service is asked
            if i in STUCK and i not in IMPORTED: return []
            return [{**x, "uri": f"library://track/{i}_{k}"} for k, x in enumerate(TR.setdefault(i, tracks(i)))]
        if i in STUCK: await asyncio.sleep(SLOW)   # the service makes Music Assistant wait
        t = [{**x, "uri": f"library://track/{i}_{k}"} for k, x in enumerate(TR.setdefault(i, tracks(i)))]
        if i in TRACK_FORMAT:
            t = [{**x, "provider_mappings": [{"item_id": f"t{i}_{k}", "provider_domain": "filesystem_local", "provider_instance": "filesystem_local", "available": True, "audio_format": TRACK_FORMAT[i]}]} for k, x in enumerate(t)]
        return t
    if c == "music/playlists/library_items": return page(PLAYLISTS, a, "playlists")
    if c == "music/playlists/playlist_tracks":
        i = int(a["item_id"]); t = playlist_tracks(i)   # for the system playlist this is only a sample: the queue plays others
        o = a.get("offset") or 0; return t[o:o + (a.get("limit") or 500)]
    if c == "music/radios/library_items": return page(RADIO, a, "radio")
    if c == "music/podcasts/library_items": return page(PODS, a, "podcasts")
    if c == "music/podcasts/podcast_episodes":
        eps = sorted(episodes(int(a["item_id"])), key=lambda e: -e["position"]); return eps[:a.get("limit") or 500]
    if c == "music/audiobooks/library_items": return page(genre_filter(AB, a, lambda i: BOOK_GENRE.get(i)), a, "audiobooks")
    if c == "music/audiobooks/get": return audiobook_full(int(a["item_id"]))
    if c == "player_queues/all": return [dict(Q)] + [dict(o) for o in OTHERS]   # elapsed_time_last_updated says how old elapsed_time is
    if c == "player_queues/get": return next((dict(q) for q in [Q] + OTHERS if q["queue_id"] == a.get("queue_id")), None)
    if c == "players/all": return [{"player_id": "player1", "display_name": "Living Room", "available": Q["available"], "volume_level": VOL, "volume_muted": MUTED, "provider": "sendspin"}] + \
        [{"player_id": o["queue_id"], "display_name": o["display_name"], "available": o["available"], "volume_level": 30, "provider": "airplay"} for o in OTHERS]
    if c.startswith("player_queues/") and c not in ("player_queues/all", "player_queues/get") and not Q["available"]:
        raise ValueError("Queue player1 is not available")
    if c == "player_queues/play_media" and a.get("option") in ("add", "next"):
        return None   # added to the queue: what plays now carries on
    if c == "player_queues/play_media":
        if a["media"] in ("library://album/%d" % i for i in STUCK): await asyncio.sleep(SLOW)   # it has to list the album first
        await play_uri(a["media"])
        if a.get("start_item") and cur["kind"] in ("album", "playlist"):
            # as Music Assistant does: the queue starts at that track, and the tracks before it are left out
            k = int(str(a["start_item"]).rsplit("_", 1)[1]); ORDER[:] = ORDER[ORDER.index(k):]; Q["items"] = len(ORDER)
            Q["current_index"] = 0; Q["current_item"] = item_at(0)
            await push("queue_updated", "player1", dict(Q))
        return None
    if c == "player_queues/shuffle":
        if Q["is_dynamic"]: raise ValueError("Cannot change shuffle while the queue is in dynamic mode")
        on = bool(a["shuffle_enabled"]); Q["shuffle_enabled"] = on
        if cur["kind"] in ("album", "playlist") and ORDER:
            now = ORDER[Q["current_index"] or 0]
            if on:   # the playing track stays, the rest are shuffled after it
                rest = [k for k in ORDER if k != now]; random.shuffle(rest); ORDER[:] = [now] + rest; Q["current_index"] = 0
            else: ORDER[:] = sorted(ORDER); Q["current_index"] = now
            await push("queue_items_updated", "player1", dict(Q))
        await push("queue_updated", "player1", dict(Q)); return None
    if c == "player_queues/items":
        if cur["kind"] not in ("album", "playlist"): return []
        o = a.get("offset") or 0; return [item_at(pos) for pos in range(len(ORDER))][o:o + (a.get("limit") or 500)]
    if c == "player_queues/play_pause" and FLAGS["no_pause"] and Q["state"] == "playing":
        # a player that can't pause: Music Assistant stops it instead, remembering where (play resumes there);
        # like a real player, Music Assistant may still say "playing" once before the stop arrives
        Q["resume_pos"] = int(Q["elapsed_time"]); await push("queue_updated", "player1", dict(Q))
        async def stopped():
            await asyncio.sleep(1); Q["state"] = "idle"; Q["elapsed_time"] = 0; await push("queue_updated", "player1", dict(Q))
        asyncio.ensure_future(stopped()); return None
    if c == "player_queues/play_pause" and FLAGS["slow_pause"] and Q["state"] == "playing":
        # like a real player: Music Assistant still says "playing" for a moment, then the pause arrives
        await push("queue_updated", "player1", dict(Q))
        async def later():
            await asyncio.sleep(2.5); Q["state"] = "paused"; await push("queue_updated", "player1", dict(Q))
        asyncio.ensure_future(later()); return None
    if c == "player_queues/play_pause":
        if Q["state"] == "idle" and Q["current_item"]: Q["elapsed_time"] = Q.get("resume_pos") or 0   # as Music Assistant: play after a stop resumes
        Q["state"] = "paused" if Q["state"] == "playing" else "playing"; await push("queue_updated", "player1", dict(Q)); return None
    if c in ("player_queues/next", "player_queues/previous", "player_queues/play_index"):
        if cur["kind"] not in ("album", "playlist"): return None
        k = {"player_queues/next": (Q["current_index"] or 0) + 1, "player_queues/previous": max(0, (Q["current_index"] or 0) - 1)}.get(c, a.get("index"))
        if isinstance(k, str):   # a queue item id, as Music Assistant takes too
            k = next((p for p in range(len(ORDER)) if item_at(p)["queue_item_id"] == k), None)
            if k is None: raise ValueError("Item not found in queue")
        if Q["state"] != "playing":   # from a pause: the queue moves to the new track while the player is still stopped (idle)
            Q["state"] = "idle"; Q["current_index"] = int(k) % Q["items"]; Q["current_item"] = item_at(Q["current_index"]); Q["elapsed_time"] = 0
            await push("queue_updated", "player1", dict(Q)); await asyncio.sleep(.6)
        Q["state"] = "playing"; Q["current_index"] = int(k) % Q["items"]; Q["current_item"] = item_at(Q["current_index"]); Q["elapsed_time"] = 0
        await push("queue_updated", "player1", dict(Q)); return None
    if c == "player_queues/seek":
        Q["elapsed_time"] = a["position"]; await push("queue_time_updated", "player1", Q["elapsed_time"]); await push("queue_updated", "player1", dict(Q)); return None
    if c == "player_queues/stop":
        Q["state"] = "idle"; Q["current_item"] = None; cur.update(kind=None); await push("queue_updated", "player1", dict(Q)); return None
    if c == "players/cmd/volume_set":
        VOL = a["volume_level"]; return None
    if c == "players/cmd/volume_mute":       # as Music Assistant does: the player says it is muted
        MUTED = bool(a["muted"])
        asyncio.get_event_loop().call_later(0.1, lambda: asyncio.ensure_future(push("player_updated", a["player_id"], {"player_id": a["player_id"], "available": True, "volume_level": VOL, "volume_muted": MUTED})))
        return None
    if c.startswith("party/"):
        if not PARTY["installed"]: raise ValueError("Invalid command: " + c)
        if c == "party/url": return f"http://192.168.1.20:8095/?join=MOCKCODE" if PARTY["on"] else None
        if c == "party/player": return "player1"
        if c == "party/config": return {"party_name": "Test Party", "qr_text": "Pick a song", "request_badge_color": "#2f8f5b", "boost_badge_color": "#e8812a", "mode": "venue"}
    raise ValueError("unknown command " + c)

async def ws_handler(req):
    ws = web.WebSocketResponse(); await ws.prepare(req); clients.add(ws)
    await ws.send_str(json.dumps({"server_id": "mock", "server_version": "2.11.0", "schema_version": 30, "min_supported_schema_version": 24, "sdk_version": "1", "base_url": "http://x"}))
    async def answer(msg):
        try:
            res = await handle_cmd(msg["command"], msg.get("args") or {})
            # big results arrive in parts, like the real server
            if isinstance(res, list) and len(res) > 300:
                await ws.send_str(json.dumps({"message_id": msg["message_id"], "result": res[:300], "partial": True}))
                await ws.send_str(json.dumps({"message_id": msg["message_id"], "result": res[300:]}))
            else:
                await ws.send_str(json.dumps({"message_id": msg["message_id"], "result": res}))
        except Exception as e:
            try: await ws.send_str(json.dumps({"message_id": msg["message_id"], "error_code": 999, "details": str(e)}))
            except Exception: pass
    tasks = set()
    async for m in ws:
        if m.type != WSMsgType.TEXT: continue
        msg = json.loads(m.data)
        # like the real server, a slow command doesn't hold up the others (commands that change the
        # queue still run in the order they arrive: they don't wait on anything)
        t = asyncio.create_task(answer(msg)); tasks.add(t); t.add_done_callback(tasks.discard)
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
async def remote_online(req):
    Q["available"] = True
    await push("player_updated", "player1", {"player_id": "player1", "available": True, "volume_level": VOL})
    await push("queue_updated", "player1", dict(Q)); return web.Response(text="ok")
async def remote_flag(req):
    for k in FLAGS: 
        if k in req.query: FLAGS[k] = req.query[k] == "1"
    return web.Response(text="ok")
async def remote_add(req):
    # a new album in the library: announced one by one (event=1), or quietly as part of a sync that then says it finished
    i = len(ALB); title = req.query.get("title", f"Zebra Crossing {i}")
    ALB.append({"item_id": str(i), "provider": "library", "media_type": "album", "name": title, "year": 2026,
                "uri": f"library://album/{i}", "artists": [{"name": req.query.get("artist", "Aardvark Brass Band"), "item_id": "x", "provider": "library"}], "metadata": imgs(f"a{i}")})
    if req.query.get("event") == "1": await push("media_item_added", f"library://album/{i}", {"media_type": "album", "uri": f"library://album/{i}", "name": title})
    else: await push("music_sync_completed", None, None)
    return web.Response(text=str(i))
async def remote_autostop(req):
    # as Music Assistant does to a player paused for 30 seconds: stop it, keeping the queue and where it was
    if Q["state"] == "paused":
        Q["state"] = "idle"; Q["resume_pos"] = int(Q["elapsed_time"]); Q["elapsed_time"] = 0
        await push("queue_updated", "player1", dict(Q))
    return web.Response(text="ok")
async def remote_party(req):
    PARTY["on"] = req.query.get("on") == "1"; return web.Response(text="ok")
async def remote_request(req):
    # a guest asks for the track at queue position pos (boost=1: pushes it to play next, as the plugin does)
    pos = int(req.query["pos"]); k = ORDER[pos]
    if req.query.get("boost") == "1":
        EXTRA[k] = {"party_guest": True, "party_boosted": True}
        ORDER.pop(pos); ORDER.insert((Q["current_index"] or 0) + 1, k)
    else: EXTRA[k] = {"party_guest": True}
    await push("queue_items_updated", "player1", dict(Q)); return web.Response(text="ok")
async def on_start(app): app["t"] = asyncio.create_task(ticker())
app = web.Application(); app.on_startup.append(on_start)
async def img_path(req):
    # a cover by its address (a station's now-playing art): a coloured square
    seed = sum(map(ord, req.query.get("path", ""))) % 360
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256"><rect width="256" height="256" fill="hsl({seed},60%,45%)"/><circle cx="128" cy="128" r="70" fill="hsl({(seed + 180) % 360},70%,70%)"/></svg>'
    return web.Response(text=svg, content_type="image/svg+xml", headers={"Access-Control-Allow-Origin": "*"})
app.add_routes([web.get("/ws", ws_handler), web.get("/imageproxy/{pid}", img), web.get("/imageproxy", img_path), web.get("/app/config.js", cfgjs),
                web.get("/_test/play", remote_play), web.get("/_test/next", remote_next), web.get("/_test/online", remote_online), web.get("/_test/flag", remote_flag), web.get("/_test/log", log), web.get("/_test/party", remote_party), web.get("/_test/autostop", remote_autostop), web.get("/_test/add_album", remote_add), web.get("/_test/request", remote_request), web.static("/app", str(ROOT))])
web.run_app(app, port=PORT, print=None)
