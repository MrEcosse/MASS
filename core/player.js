// The one place that knows what the target player is doing.
//
// Everything on screen reads from `player`. Only the backend (Music Assistant events, or the demo
// simulation) and the actions below change it. The item can come from any section (an album, a
// podcast, an audiobook, a radio station), so switching tabs never loses what is playing.
//
// Events on the bus:
//   'player'          something changed (state, track, item): re-render
//   'time'            elapsed time moved on
//   'player-changed'  a different item is now loaded: { prev } (views decide whether to follow it)
//   'volume'          volume or mute changed
//   'online'          the player went offline or came back: { online, name }

import { bus } from './bus.js';
import { t } from './i18n.js';

export const player = {
  item: null,        // the media item loaded on the player (from any section), or null
  children: [],      // its tracks / episodes / chapters ([] for radio)
  index: 0,          // which child is playing
  elapsed: 0,        // seconds into the item (a whole audiobook) or into the current child (everything else)
  playing: false,
  volume: 55,
  muted: false,      // Music Assistant says the player is muted
  seeking: false,    // while the user drags a seek bar
  stream: null,      // { title, artist, imageURL? } now playing on a radio station, when the station says
  from: null,        // the service the stream comes from (its domain: 'spotify', 'filesystem_local'...), when Music Assistant says
  quality: null,     // { min, max }: the quality tier Music Assistant reports for the stream (core/sources.js TIERS)
  queue: null,       // { index, count, dur, title, artist }: where the server's queue is (it can differ from the item's list: shuffle, dynamic playlists)
  shuffle: false,    // the queue plays in random order
  order: null,       // when shuffled: the queue's tracks in the order they will play [{ title, artist, dur }]
  shuffleLocked: false,   // Music Assistant is choosing the tracks itself (a dynamic mix): shuffle can't be changed
  starting: false,   // asked to play, and Music Assistant hasn't started it yet (a slow service can take a while)
  online: true,      // the player can be reached
  name: '',          // its name
};

let backend = null;
let pendingUntil = 0;   // after we start something, ignore stale queue updates for a moment

// Music Assistant only sends the elapsed time now and then (on a new track, a seek, a pause), and
// expects clients to count on between updates. sync() records a known position; the clock counts on.
let syncedElapsed = 0, syncedAt = 0;
function sync(el) { player.elapsed = el; syncedElapsed = el; syncedAt = performance.now(); }
let clockOn = false;
export function startClock() {
  if (clockOn) return; clockOn = true;
  setInterval(() => {
    const it = player.item;
    if (!it || it.kind === 'radio') return;
    if (!player.playing || player.seeking || player.starting) { syncedElapsed = player.elapsed; syncedAt = performance.now(); return; }
    let el = syncedElapsed + (performance.now() - syncedAt) / 1000;
    if (it.kind !== 'audiobook') { const d = childDuration(); if (d) el = Math.min(el, d); }   // the server moves us to the next track
    player.elapsed = el;
    if (isBook()) { const k = chapterAt(player.children, el); if (k !== player.index) { player.index = k; bus.emit('player'); } }
    bus.emit('time');
  }, 250);
}

export function attachBackend(b) { backend = b; }

/* ---------- reading ---------- */
export const isLoaded = item => !!(item && player.item && player.item.key === item.key);
export const childNow = () => player.children[player.index] || null;
export const isBook = () => player.item && player.item.kind === 'audiobook';

// position inside the current track / episode / chapter
export function childElapsed() {
  const c = childNow();
  return isBook() && c ? Math.max(0, player.elapsed - (c.start || 0)) : player.elapsed;
}
export function childDuration() { const c = childNow(); return (c && c.dur) || 0; }

export function chapterAt(children, sec) {
  let k = 0;
  for (let i = 0; i < children.length; i++) if ((children[i].start || 0) <= sec + 0.5) k = i;
  return k;
}

/* ---------- actions ---------- */
function changed(prev) { bus.emit('player-changed', { prev }); bus.emit('player'); }

const offline = () => new Error(t('{name} is offline', { name: player.name || t('The player') }));

// an item's list, without waiting long: a slow service's list arrives later and is filled in then.
// wait: how long it is worth waiting (podcasts and audiobooks need theirs to play; albums and playlists don't)
async function listSoon(item, wait = 2500) {
  if (item.kind === 'radio') return [];
  if (item.children) return item.children;
  const p = backend.children(item);
  p.then(list => {
    if (player.item !== item || player.children === list) return;
    player.children = list; matchIndex(item); bus.emit('player');
  }).catch(() => {});
  return Promise.race([p.catch(() => []), new Promise(r => setTimeout(() => r(null), wait))]).then(v => v || []);
}

// before music starts on this display's player: the Sources page starts the room's Music activity, if that player is
// linked to one (so WHARP switches the amp on and to its input). It doesn't hold the music up.
export const hooks = { beforePlay: null };
const starting = () => { try { const p = hooks.beforePlay && hooks.beforePlay(); if (p && p.catch) p.catch(() => {}); } catch { /* never in the way */ } };

export async function play(item, k = null) {
  if (!player.online) throw offline();
  starting();
  const children = await listSoon(item, item.kind === 'album' || item.kind === 'playlist' ? 0 : 2500);
  const prev = player.item;
  player.item = item; player.children = children; player.stream = null; player.starting = true; player.quality = null;
  player.index = k ?? 0;
  sync(isBook() && k != null ? (children[k] && children[k].start) || 0 : 0);
  if (isBook() && k == null && item.resume) { sync(item.resume); player.index = chapterAt(children, item.resume); }
  player.playing = true;
  // until the server has it, queue updates still describe what played before: don't let them replace it
  pendingUntil = Infinity;
  if (!prev || prev.key !== item.key) changed(prev); else bus.emit('player');
  try { await backend.play(item, k, children); pendingUntil = Date.now() + 6000; }
  catch (e) { pendingUntil = 0; clear(); throw e; }
}

// add an album / playlist (or track k of it) to the queue: how = 'next' (after the current track) or 'add' (at the end)
export async function enqueue(item, how, k = null) {
  if (!player.online) throw offline();
  const t = k != null ? (item.children || [])[k] : null;
  await backend.enqueue(item, how, t);
}

// play another track / episode / chapter of the item that is loaded
export async function jump(k) {
  const it = player.item; if (!it) return;
  const c = player.children[k]; if (!c) return;
  if (it.kind === 'podcast') return play(it, k);
  starting();
  player.index = k; player.playing = true;
  if (it.kind === 'audiobook') { sync(c.start || 0); bus.emit('player'); return backend.seek(player.elapsed); }
  sync(0); bus.emit('player');
  return backend.playTrack ? backend.playTrack(it, k, player.children) : backend.playIndex(k);
}

export async function next() {
  const it = player.item; if (!it) return;
  if (it.kind === 'podcast') return seek(childElapsed() + 30);
  if (it.kind === 'audiobook') return player.index + 1 < player.children.length ? jump(player.index + 1) : undefined;
  return backend.next();
}

export async function prev() {
  const it = player.item; if (!it) return;
  if (it.kind === 'podcast') return seek(Math.max(0, childElapsed() - 15));
  if (it.kind === 'audiobook') return childElapsed() > 3 || player.index === 0 ? seek(0) : jump(player.index - 1);
  return backend.prev();
}

// seconds into the current track / episode / chapter
export async function seek(sec) {
  const c = childNow();
  const dur = childDuration();
  if (dur) sec = Math.min(sec, dur - 1);
  sec = Math.max(0, sec);
  const abs = isBook() && c ? (c.start || 0) + sec : sec;
  sync(abs); bus.emit('time');
  return backend.seek(abs);
}

// play / pause shows at once. Music Assistant's next updates can still say what was true before the player
// acted (playing, while the pause is on its way), so for a few seconds they don't undo it.
let want = null, wantUntil = 0;
export async function toggle() {
  if (!player.item) return;
  player.playing = !player.playing; want = player.playing; wantUntil = Date.now() + 6000;
  if (!want) sync(player.elapsed);   // the time stops here
  else starting();
  bus.emit('player');
  return backend.toggle().catch(e => { wantUntil = 0; throw e; });
}

export async function stop() {
  pendingUntil = 0;
  const p = backend.stop();
  clear();
  return p;
}

export async function setShuffle(on) {
  if (player.shuffleLocked || !backend.setShuffle) return;
  if (!player.online) throw offline();
  player.shuffle = !!on; bus.emit('player');
  try { await backend.setShuffle(player.shuffle); }
  catch (e) { player.shuffle = !on; bus.emit('player'); throw e; }
}

export function setVolume(v) {
  player.volume = Math.round(v); bus.emit('volume');
  backend.setVolume(player.volume);
}
export async function setMute(on) {
  if (!player.online) throw offline();
  player.muted = !!on; bus.emit('volume');
  try { await backend.setMute(player.muted); }
  catch (e) { player.muted = !on; bus.emit('volume'); throw e; }
}

export function clear() {
  const prev = player.item;
  Object.assign(player, { item: null, children: [], index: 0, elapsed: 0, playing: false, stream: null, starting: false, quality: null, from: null });
  if (prev) changed(prev); else bus.emit('player');
}

/* ---------- updates from the backend ---------- */
// r: null when the player is idle, else { item, elapsed, playing, stream?, childUri?, trackName?, queueIndex? }
let applyToken = 0;
export async function applyRemote(r) {
  if (!r || !r.item) { if (Date.now() > pendingUntil && player.item) clear(); return; }
  if (Date.now() < pendingUntil && player.item && r.item.key !== player.item.key) return;   // our own request has not reached the queue yet
  const tok = ++applyToken;
  let prev = null, isNew = false;
  if (!player.item || r.item.key !== player.item.key) {
    const children = await listSoon(r.item);
    if (tok !== applyToken) return;
    prev = player.item; isNew = true;
    player.item = r.item; player.children = children;
  }
  player.starting = false; lastRemote = r;
  matchIndex(r.item, r);
  const held = Date.now() < wantUntil && !!r.playing !== want;
  if (!held) { wantUntil = 0; player.playing = !!r.playing; if (!player.seeking) sync(r.elapsed || 0); }
  player.stream = r.stream || null;
  player.queue = r.queue || null;
  player.quality = r.quality || null;
  player.from = r.from || null;
  if (isNew) changed(prev); else bus.emit('player');
}

// which of the item's tracks / episodes / chapters is playing (r: the last word from the server)
let lastRemote = null;
function matchIndex(item, r = lastRemote) {
  if (!r || !r.item || r.item.key !== item.key) return;
  const ch = player.children;
  if (r.item.kind === 'audiobook') player.index = chapterAt(ch, r.elapsed || 0);
  else if (r.item.kind === 'podcast') { const k = ch.findIndex(c => c.uri && c.uri === r.childUri); if (k >= 0) player.index = k; }
  else if (r.item.kind === 'album' || r.item.kind === 'playlist') {
    const nm = String(r.trackName || '').toLowerCase().trim(), same = t => String(t.title).toLowerCase().trim() === nm;
    const qi = r.queueIndex || 0;
    let k = r.trackUri ? ch.findIndex(t => t.uri && t.uri === r.trackUri) : -1;   // the track's own uri, when both have one
    // when the queue holds exactly the item's list, its position is the answer (names can repeat)
    if (k >= 0) { /* found */ }
    else if (r.queue && r.queue.count === ch.length && ch[qi] && (!nm || same(ch[qi]))) k = qi;
    else { k = ch.findIndex(same); if (k < 0) k = Math.min(qi, Math.max(0, ch.length - 1)); }
    player.index = k;
  }
}

export function applyTime(sec) {
  if (!player.item || player.seeking || typeof sec !== 'number') return;
  sync(sec);
  if (isBook()) {
    const k = chapterAt(player.children, sec);
    if (k !== player.index) { player.index = k; bus.emit('player'); }
  }
  bus.emit('time');
}

export function applyShuffle(q) {
  const sh = !!q.shuffle_enabled, lock = !!q.is_dynamic;
  if (sh === player.shuffle && lock === player.shuffleLocked) return;
  player.shuffle = sh; player.shuffleLocked = lock; bus.emit('player');
}

export function applyOrder(list) {
  player.order = list && list.length ? list : null;
  bus.emit('player');
}

// the rows to show for an item: its own list, or, while it plays shuffled, the order it will play in.
// Each row says which queue position to play (q) when tapped.
export function rowsFor(item, children) {
  if (isLoaded(item) && (item.kind === 'album' || item.kind === 'playlist') && player.shuffle && player.order)
    return { shuffled: true, rows: player.order.map((t, q) => ({ ...t, q })), now: player.queue ? player.queue.index : -1 };
  return { shuffled: false, rows: children.map((t, k) => ({ ...t, q: k })), now: isLoaded(item) ? player.index : -1 };
}

// play a position in the queue (a row of the shuffled order)
export async function jumpQueue(q) {
  if (!player.item) return;
  if (player.queue) player.queue.index = q;
  starting();
  player.playing = true; sync(0); bus.emit('player');
  return backend.playIndex(q);
}

export function applyOnline(on, name) {
  player.online = !!on; player.name = name;
  if (!on) { pendingUntil = 0; if (player.item) clear(); }
  bus.emit('online', { online: player.online, name });
}

export function applyVolume(v, muted) {
  const vol = typeof v === 'number' && v !== player.volume, mu = typeof muted === 'boolean' && muted !== player.muted;
  if (!vol && !mu) return;
  if (vol) player.volume = v;
  if (mu) player.muted = muted;
  bus.emit('volume');
}
