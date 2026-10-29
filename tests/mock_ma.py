"""Mock Music Assistant server for tests: python3 tests/mock_ma.py [port]
Serves the app at http://127.0.0.1:<port>/app/index.html with a generated config pointing at itself (token: testtoken)."""
import asyncio, json, random, time, sys, pathlib
ROOT=pathlib.Path(__file__).resolve().parent.parent
PORT=int(sys.argv[1]) if len(sys.argv)>1 else 8097
from aiohttp import web, WSMsgType

N=620
random.seed(4)
ALB=[]
names=["Amber","Hollow","Velvet","Paper","Midnight","Copper","Silver","Quiet","Wild","Slow"]
nouns=["Harbour","Morning","Letters","Engine","Garden","River","Lantern","Window","Compass","Weather"]
arts=[f"{random.choice(names)} {random.choice(nouns)}" for _ in range(160)]
for i in range(N):
    a=random.choice(arts)
    ALB.append({"item_id":str(i),"provider":"library","name":f"{random.choice(names)} {random.choice(nouns)} {i}","year":1990+i%35,
      "uri":f"library://album/{i}","artists":[{"name":a,"item_id":"x","provider":"library"}],
      "metadata":{"images":[{"type":"thumb","path":f"/img/{i}","provider":"filesystem","remotely_accessible":False,"proxy_id":f"img{i}"}]}})
def tracks(i):
    r=random.Random(i); n=8+r.randint(0,4)
    return [{"name":f"{r.choice(names)} {r.choice(nouns)}","duration":150+r.randint(0,180),"disc_number":1,"track_number":k+1} for k in range(n)]
TR={}
Q={"queue_id":"player1","active":True,"display_name":"Living Room","available":True,"items":0,"state":"idle","current_index":None,"elapsed_time":0,"current_item":None}
VOL=40
LOG=[]
clients=set()

def item(i,k):
    t=TR.setdefault(i,tracks(i))[k]; a=ALB[i]
    return {"queue_id":"player1","queue_item_id":f"qi{k}","name":t["name"],"duration":t["duration"],"index":k,
            "media_item":{"name":t["name"],"album":{"uri":a["uri"],"name":a["name"],"item_id":a["item_id"],"provider":"library"},"artists":a["artists"]},
            "origin":{"container":{"uri":a["uri"]}}}
cur={"album":None}
async def push(event,oid,data):
    m=json.dumps({"event":event,"object_id":oid,"data":data})
    for ws in list(clients):
        try: await ws.send_str(m)
        except Exception: pass
async def set_track(k):
    i=cur["album"]; Q["current_index"]=k; Q["current_item"]=item(i,k); Q["elapsed_time"]=0
async def ticker():
    while True:
        await asyncio.sleep(1)
        if Q["state"]=="playing":
            Q["elapsed_time"]+=1
            await push("queue_time_updated","player1",Q["elapsed_time"])
async def handle_cmd(c,a):
    global VOL
    LOG.append((c,a))
    if c=="auth":
        if a.get("token")!="testtoken": raise ValueError("bad token")
        return {"ok":True}
    if c=="music/albums/library_items":
        o=a.get("offset") or 0; l=a.get("limit") or 500
        return ALB[o:o+l]
    if c=="music/albums/album_tracks":
        return TR.setdefault(int(a["item_id"]),tracks(int(a["item_id"])))
    if c=="player_queues/all": return [dict(Q)]
    if c=="players/all": return [{"player_id":"player1","volume_level":VOL}]
    if c=="player_queues/play_media":
        i=int(a["media"].split("/")[-1]); cur["album"]=i; TR.setdefault(i,tracks(i)); Q["items"]=len(TR[i]); Q["state"]="playing"
        await set_track(0); await push("queue_updated","player1",dict(Q)); return None
    if c=="player_queues/play_pause":
        Q["state"]="paused" if Q["state"]=="playing" else "playing"; await push("queue_updated","player1",dict(Q)); return None
    if c=="player_queues/next":
        await set_track((Q["current_index"]+1)%Q["items"]); await push("queue_updated","player1",dict(Q)); return None
    if c=="player_queues/previous":
        await set_track(max(0,Q["current_index"]-1)); await push("queue_updated","player1",dict(Q)); return None
    if c=="player_queues/play_index":
        Q["state"]="playing"; await set_track(int(a["index"])); await push("queue_updated","player1",dict(Q)); return None
    if c=="player_queues/seek":
        Q["elapsed_time"]=a["position"]; await push("queue_updated","player1",dict(Q)); return None
    if c=="player_queues/stop":
        Q["state"]="idle"; Q["current_item"]=None; await push("queue_updated","player1",dict(Q)); return None
    if c=="players/cmd/volume_set":
        VOL=a["volume_level"]; return None
    raise ValueError("unknown command "+c)

async def ws_handler(req):
    ws=web.WebSocketResponse(); await ws.prepare(req); clients.add(ws)
    await ws.send_str(json.dumps({"server_id":"mock","server_version":"2.x","schema_version":30,"min_supported_schema_version":24,"sdk_version":"1","base_url":"http://x"}))
    async for m in ws:
        if m.type!=WSMsgType.TEXT: continue
        msg=json.loads(m.data)
        try:
            res=await handle_cmd(msg["command"],msg.get("args") or {})
            # chunk big results to exercise partial handling
            if isinstance(res,list) and len(res)>300:
                await ws.send_str(json.dumps({"message_id":msg["message_id"],"result":res[:300],"partial":True}))
                await ws.send_str(json.dumps({"message_id":msg["message_id"],"result":res[300:]}))
            else:
                await ws.send_str(json.dumps({"message_id":msg["message_id"],"result":res}))
        except Exception as e:
            await ws.send_str(json.dumps({"message_id":msg["message_id"],"error_code":999,"details":str(e)}))
    clients.discard(ws); return ws

async def img(req):
    if int(req.query.get("size","0")) not in (0,80,160,256,512,1024): return web.Response(status=400,text="Unsupported size")
    pid=req.match_info["pid"]; h=abs(hash(pid))%360
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64"><rect width="64" height="64" fill="hsl({h},60%,35%)"/><circle cx="32" cy="32" r="18" fill="hsl({(h+150)%360},80%,60%)"/></svg>'
    return web.Response(text=svg,content_type="image/svg+xml",headers={"Access-Control-Allow-Origin":"*"})
async def cfgjs(req):
    return web.Response(text="window.SPINE_CONFIG={mode:'music-assistant',server:location.origin,token:'testtoken',player_id:''};",content_type="application/javascript")
async def remote_play(req):
    i=int(req.query["i"]); await handle_cmd("player_queues/play_media",{"media":f"library://album/{i}"}); return web.Response(text="ok")
async def log(req): return web.json_response(LOG[-40:])
async def start(app): app["t"]=asyncio.create_task(ticker())
app=web.Application(); app.on_startup.append(start)
app.add_routes([web.get("/ws",ws_handler),web.get("/imageproxy/{pid}",img),web.get("/app/config.js",cfgjs),
  web.get("/_test/play",remote_play),web.get("/_test/log",log),web.static("/app",str(ROOT))])
web.run_app(app,port=PORT,print=None)
