// Music Assistant backend: one websocket connection to the server.
//
// Commands and message shapes follow the official Music Assistant Python client and server
// (music_assistant_client / music_assistant_models). Library listings return slim "summary"
// items, so full details (audiobook chapters) are fetched when an item is opened.

import { hash, norm, sleep } from './util.js';
import { player, applyRemote, applyTime, applyVolume, startClock } from './player.js';
import { bus } from './bus.js';
import { FAMILIES, familyOf } from './genres.js';

const PAGE = 500;
const IMG_SIZES = [80, 160, 256, 512, 1024];   // the image proxy only serves these sizes (0 = original)

export class MABackend {
  constructor(cfg) {
    this.cfg = cfg; this.base = cfg.server;
    this.ws = null; this.pending = new Map(); this.seq = 0;
    this.queueId = cfg.playerId || null; this.playerName = '';
    this.started = false; this.volTimer = 0;
    this.items = () => [];          // set by the app: kind -> loaded items, used to match what the queue plays
  }
  get label() { return (this.playerName ? this.playerName + ' · ' : '') + 'Music Assistant'; }
  wsURL() { return this.base.replace(/^http/, 'ws') + '/ws'; }

  /* ---------- connection ---------- */
  open() {
    return new Promise((resolve, reject) => {
      let ws; try { ws = new WebSocket(this.wsURL()); } catch (e) { reject(e); return; }
      this.ws = ws; let first = true, settled = false;
      const fail = e => { if (!settled) { settled = true; reject(e); } };
      ws.onmessage = async ev => {
        let m; try { m = JSON.parse(ev.data); } catch (e) { return; }
        if (first) {
          first = false; this.info = m;
          try {
            if ((m.schema_version || 0) >= 28) {
              if (!this.cfg.token) throw new Error('This server needs a token. Add one in config.js.');
              await this.cmd('auth', { token: this.cfg.token });
            }
            settled = true; resolve();
          } catch (e) { fail(e); ws.close(); }
          return;
        }
        this.handle(m);
      };
      ws.onerror = () => fail(new Error('Could not open ' + this.wsURL()));
      ws.onclose = () => {
        for (const p of this.pending.values()) p.reject(new Error('Connection closed'));
        this.pending.clear();
        fail(new Error('Connection closed'));
        if (this.started) this.reconnect();
      };
    });
  }
  cmd(command, args = {}) {
    return new Promise((resolve, reject) => {
      if (!this.ws || this.ws.readyState !== 1) { reject(new Error('Not connected')); return; }
      const id = Date.now().toString(36) + (++this.seq);
      const timer = setTimeout(() => { this.pending.delete(id); reject(new Error('Timed out: ' + command)); }, 30000);
      this.pending.set(id, { resolve: v => { clearTimeout(timer); resolve(v); }, reject: e => { clearTimeout(timer); reject(e); }, acc: null });
      this.ws.send(JSON.stringify({ message_id: id, command, args }));
    });
  }
  handle(m) {
    if ('event' in m) { this.onEvent(m); return; }
    const p = this.pending.get(m.message_id); if (!p) return;
    if ('error_code' in m) { this.pending.delete(m.message_id); p.reject(new Error(m.details || ('Server error ' + m.error_code))); return; }
    if ('result' in m) {
      if (m.partial) { p.acc = (p.acc || []).concat(m.result || []); return; }
      this.pending.delete(m.message_id);
      p.resolve(p.acc ? p.acc.concat(m.result || []) : m.result);
    }
  }

  async connect() {
    await this.open();
    // which player (queue) this display controls
    const queues = await this.cmd('player_queues/all') || [];
    let q = queues.find(x => x.queue_id === this.queueId);
    if (!q && this.queueId) throw new Error('No player with id "' + this.queueId + '". Check player_id in config.js.');
    if (!q) q = queues.find(x => x.state === 'playing' && x.available) || queues.find(x => x.active && x.available) || queues.find(x => x.available) || queues[0];
    if (!q) throw new Error('Music Assistant has no players.');
    this.queueId = q.queue_id; this.playerName = q.display_name || ''; this.initialQueue = q;
    try {
      const players = await this.cmd('players/all') || [];
      const p = players.find(x => x.player_id === this.queueId);
      if (p && typeof p.volume_level === 'number') player.volume = p.volume_level;
    } catch (e) { /* volume is optional */ }
  }

  async reconnect() {
    bus.emit('status', { ok: false, text: 'Reconnecting to Music Assistant…' });
    for (let wait = 2000; ; wait = Math.min(wait * 1.6, 15000)) {
      await sleep(wait);
      try {
        await this.open();
        const q = (await this.cmd('player_queues/all') || []).find(x => x.queue_id === this.queueId);
        bus.emit('status', { ok: true });
        if (q) this.applyQueue(q);
        return;
      } catch (e) { /* keep trying */ }
    }
  }

  /* ---------- library ---------- */
  imageURL(item, size) {
    const img = item && item.image; if (!img) return null;
    if (size) size = IMG_SIZES.find(v => v >= size) || 1024;
    if (img.proxy_id) return `${this.base}/imageproxy/${img.proxy_id}?size=${size}`;
    if (img.remotely_accessible && img.path && !size) return img.path;
    return `${this.base}/imageproxy?path=${encodeURIComponent(encodeURIComponent(img.path))}&provider=${encodeURIComponent(img.provider)}&size=${size}`;
  }

  async loadLibrary(kind) {
    const api = { album: 'albums', playlist: 'playlists', podcast: 'podcasts', audiobook: 'audiobooks', radio: 'radios' }[kind];
    if (!api) return [];
    const out = [];
    for (let off = 0; ; off += PAGE) {
      const page = await this.cmd(`music/${api}/library_items`, { limit: PAGE, offset: off });
      for (const raw of page || []) { const it = this.toItem(kind, raw); if (it) out.push(it); }
      if (!page || page.length < PAGE) break;
    }
    return out;
  }

  toItem(kind, raw) {
    if (!raw || raw.media_type === 'collection') return null;
    const imgs = (raw.metadata && raw.metadata.images) || [];
    const image = imgs.find(i => i.type === 'thumb') || imgs[0] || raw.image || null;
    const uri = raw.uri || `${raw.provider}://${kind}/${raw.item_id}`;
    const g = raw.metadata && raw.metadata.genres;   // full items (older servers) carry genre names
    const base = { key: uri, uri, kind, itemId: raw.item_id, provider: raw.provider, title: raw.name || 'Untitled', image, seed: hash(uri),
      favorite: !!raw.favorite, children: null, genres: g && g.length !== 0 ? [...g] : null };
    const names = list => (list || []).map(a => typeof a === 'string' ? a : a && a.name).filter(Boolean);
    if (kind === 'album') return { ...base, artist: names(raw.artists)[0] || 'Various Artists', year: raw.year || null };
    if (kind === 'playlist') return { ...base, artist: raw.owner || '', dynamic: !!raw.is_dynamic };
    if (kind === 'podcast') return { ...base, artist: raw.publisher || '', total: raw.total_episodes || null };
    if (kind === 'audiobook') return { ...base, artist: names(raw.authors).join(', ') || 'Unknown author', narrators: names(raw.narrators),
      duration: raw.duration || 0, resume: raw.fully_played ? 0 : (raw.resume_position_ms || 0) / 1000 };
    if (kind === 'radio') {
      const g = raw.metadata && raw.metadata.genres;
      return { ...base, artist: (g && [...g][0]) || '', genre: (g && [...g][0]) || '' };
    }
    return null;
  }

  // genre families for albums and audiobooks. Library listings don't say an item's genres, so ask
  // Music Assistant for its genres, group them into families, and list each family's items.
  // Returns true when some item got a family. Older servers without genres just leave the items as they are.
  async loadGenres(kind, items) {
    const api = { album: 'albums', audiobook: 'audiobooks' }[kind];
    if (!api || !FAMILIES[kind]) return false;
    let changed = false;
    for (const a of items) if (!a.family && a.genres) { a.family = familyOf(kind, a.genres); changed = changed || !!a.family; }
    if (items.every(a => a.family)) return changed;
    // ask for every genre used by this media type (a plain listing returns only Music Assistant's
    // default music genres, which leaves out audiobook genres); older servers don't know media_type
    const listGenres = async args => {
      const out = [];
      for (let off = 0; ; off += PAGE) {
        const page = await this.cmd('music/genres/library_items', { ...args, limit: PAGE, offset: off });
        out.push(...(page || [])); if (!page || page.length < PAGE) break;
      }
      return out;
    };
    let genres;
    try { genres = await listGenres({ media_type: kind }); }
    catch (e) { try { genres = await listGenres({}); } catch (e2) { return changed; } }
    const ids = new Map(), unmatched = [];
    for (const g of genres) {
      const f = familyOf(kind, [g.name, g.translation_key, ...(g.genre_aliases || [])]);
      if (f) { if (!ids.has(f.id)) ids.set(f.id, []); ids.get(f.id).push(Number(g.item_id)); }
      else unmatched.push(g.name);
    }
    if (unmatched.length) console.info(`Genres: ${kind} genres with no symbol yet:`, unmatched.join(', '));
    const byId = new Map(items.map(a => [String(a.itemId), a]));
    for (const f of FAMILIES[kind]) {   // in priority order: an item in several families keeps the first
      const list = ids.get(f.id); if (!list) continue;
      try {
        for (let off = 0; ; off += PAGE) {
          const page = await this.cmd(`music/${api}/library_items`, { genre: list, limit: PAGE, offset: off });
          for (const raw of page || []) { const a = byId.get(String(raw.item_id)); if (a && !a.family) { a.family = f; changed = true; } }
          if (!page || page.length < PAGE) break;
        }
      } catch (e) { /* this server can't filter by genre */ break; }
    }
    const n = items.filter(a => a.family).length;
    console.info(`Genres: ${genres.length} ${kind} genres in Music Assistant; ${n} of ${items.length} ${kind}s have a genre symbol`);
    return changed;
  }

  async children(item) {
    if (item.children) return item.children;
    const id = { item_id: item.itemId, provider_instance_id_or_domain: item.provider };
    if (item.kind === 'album') {
      const r = await this.cmd('music/albums/album_tracks', { ...id, in_library_only: false });
      item.children = (r || []).slice().sort((x, y) => (x.disc_number || 0) - (y.disc_number || 0) || (x.track_number || 0) - (y.track_number || 0))
        .map(t => ({ title: t.name || 'Track', dur: Math.round(t.duration || 0) }));
    } else if (item.kind === 'playlist') {
      // a page at a time (500 is the server's page size); older servers return the whole list at once
      const all = [];
      for (let off = 0; ; off += PAGE) {
        let r;
        try { r = await this.cmd('music/playlists/playlist_tracks', { ...id, limit: PAGE, offset: off }); }
        catch (e) { if (off) break; r = await this.cmd('music/playlists/playlist_tracks', id); all.push(...(r || [])); break; }
        all.push(...(r || [])); if (!r || r.length < PAGE) break;
      }
      const names = list => (list || []).map(a => typeof a === 'string' ? a : a && a.name).filter(Boolean);
      item.children = all.map(t => ({ title: t.name || 'Track', artist: names(t.artists)[0] || '', dur: Math.round(t.duration || 0) }));
    } else if (item.kind === 'podcast') {
      let r;
      try { r = await this.cmd('music/podcasts/podcast_episodes', { ...id, limit: 200 }); }
      catch (e) { r = await this.cmd('music/podcasts/podcast_episodes', id); }   // older servers don't page episodes
      item.children = (r || []).slice().sort((a, b) => (b.position || 0) - (a.position || 0))   // newest first
        .map(e => ({ title: e.name || 'Episode', dur: Math.round(e.duration || 0), n: e.episode_number || e.position || null, uri: e.uri,
          played: !!e.fully_played, resume: (e.resume_position_ms || 0) / 1000 }));
    } else if (item.kind === 'audiobook') {
      const full = await this.cmd('music/audiobooks/get', id);
      const dur = (full && full.duration) || item.duration || 0;
      const ch = ((full && full.metadata && full.metadata.chapters) || []).slice().sort((a, b) => a.position - b.position);
      item.children = ch.length ? ch.map((c, i) => {
        const end = c.end || (ch[i + 1] ? ch[i + 1].start : dur);
        return { n: c.position, title: c.name || 'Chapter ' + c.position, start: c.start || 0, dur: Math.max(0, Math.round(end - (c.start || 0))) };
      }) : [{ n: 1, title: 'Full book', start: 0, dur }];
      if (full) { item.resume = full.fully_played ? 0 : (full.resume_position_ms || 0) / 1000; item.duration = dur; }
    } else item.children = [];
    return item.children;
  }

  /* ---------- playback ---------- */
  start() { this.started = true; startClock(); if (this.initialQueue) this.applyQueue(this.initialQueue); }
  q(command, args = {}) { return this.cmd('player_queues/' + command, { queue_id: this.queueId, ...args }); }

  async play(item, k, children) {
    if (item.kind === 'podcast') {
      const ep = children[k ?? 0];
      return this.q('play_media', { media: ep ? ep.uri : item.uri, option: 'replace' });
    }
    await this.q('play_media', { media: item.uri, option: 'replace' });
    if ((item.kind === 'album' || item.kind === 'playlist') && k > 0) await this.q('play_index', { index: k });
    // a chosen chapter: the server resumes the book itself, so move to the chapter once it is playing
    if (item.kind === 'audiobook' && k != null) { await sleep(1500); await this.seek(children[k].start || 0); }
  }
  playIndex(k) { return this.q('play_index', { index: k }); }
  next() { return this.q('next'); }
  prev() { return this.q('previous'); }
  seek(sec) { return this.q('seek', { position: Math.round(sec) }); }
  toggle() { return this.q('play_pause'); }
  stop() { return this.q('stop'); }
  setVolume(v) {
    clearTimeout(this.volTimer);
    this.volTimer = setTimeout(() => this.cmd('players/cmd/volume_set', { player_id: this.queueId, volume_level: Math.round(v) })
      .catch(e => bus.emit('toast', e.message)), 120);
  }

  /* ---------- events ---------- */
  onEvent(m) {
    if (m.object_id !== this.queueId) return;
    if (m.event === 'queue_updated' && m.data) this.applyQueue(m.data);
    else if (m.event === 'queue_time_updated') applyTime(m.data);
    else if (m.event === 'player_updated' && m.data) applyVolume(m.data.volume_level);
  }

  // work out which of our items the queue is playing
  applyQueue(q) {
    const it = q.current_item;
    const live = (q.state === 'playing' || q.state === 'paused') && it;
    if (!live) { applyRemote(null); return; }
    const mi = it.media_item || {};
    const type = mi.media_type || it.media_type;
    const playing = q.state === 'playing';
    // the position was true when the server last measured it; while playing, add the time since then
    let elapsed = q.elapsed_time || 0;
    const age = q.elapsed_time_last_updated ? Date.now() / 1000 - q.elapsed_time_last_updated : 0;
    if (playing && age > 0 && age < 6 * 3600) elapsed += age * (q.playback_speed || 1);
    const base = { elapsed, playing };
    if (type === 'podcast_episode') {
      applyRemote({ ...base, item: this.match('podcast', mi.podcast), childUri: mi.uri });
    } else if (type === 'audiobook') {
      applyRemote({ ...base, item: this.match('audiobook', mi) });
    } else if (type === 'radio') {
      applyRemote({ ...base, item: this.match('radio', mi), stream: streamOf(it) });
    } else {
      // a track: from one of our playlists (the queue says where it was started from), else from an album
      const cu = it.origin && it.origin.container && it.origin.container.uri;
      const pl = cu ? this.items('playlist').find(x => x.uri === cu) : null;
      const mi2 = it.media_item || {}, ar = mi2.artists && mi2.artists[0];
      const queue = { index: q.current_index || 0, count: q.items || 0, dur: it.duration || mi2.duration || 0, title: it.name || mi2.name || '', artist: (ar && (ar.name || ar)) || '' };
      applyRemote({ ...base, item: pl || this.albumFor(it), trackName: it.name, queueIndex: q.current_index, queue });
    }
  }
  match(kind, ref) {
    if (!ref) return null;
    const list = this.items(kind);
    return list.find(x => ref.uri && x.uri === ref.uri)
      || list.find(x => ref.item_id && x.itemId === ref.item_id && x.provider === ref.provider)
      || (ref.name ? list.find(x => norm(x.title) === norm(ref.name)) : null)
      || null;
  }
  albumFor(it) {
    const albums = this.items('album');
    const mi = it.media_item || {}, alb = mi.album || {}, cu = it.origin && it.origin.container && it.origin.container.uri;
    let a = cu && albums.find(x => x.uri === cu);
    if (!a && alb.uri) a = albums.find(x => x.uri === alb.uri);
    if (!a && alb.item_id) a = albums.find(x => x.itemId === alb.item_id && x.provider === alb.provider);
    if (!a && alb.name) {
      const n = norm(alb.name), art = norm(mi.artists && mi.artists[0] && mi.artists[0].name);
      a = albums.find(x => norm(x.title) === n && (!art || norm(x.artist) === art));
    }
    return a || null;
  }
}

// what a radio station says is on now
function streamOf(it) {
  const sd = it.streamdetails || {};
  const md = sd.stream_metadata;
  if (md && md.title) return { title: md.title, artist: md.artist || '' };
  const t = sd.stream_title;
  if (t) { const [a, b] = t.includes(' - ') ? t.split(' - ', 2) : ['', t]; return { title: b, artist: a }; }
  return null;
}
