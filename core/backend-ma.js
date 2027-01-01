// Music Assistant backend: one websocket connection to the server.
//
// Commands and message shapes follow the official Music Assistant Python client and server
// (music_assistant_client / music_assistant_models). Library listings return slim "summary"
// items, so full details (audiobook chapters) are fetched when an item is opened.

import { t } from './i18n.js';
import { hash, norm, sleep } from './util.js';
import { player, applyRemote, applyTime, applyVolume, applyOnline, applyShuffle, applyOrder, startClock, clear } from './player.js';
import { bus } from './bus.js';
import { FAMILIES, familyOf } from './genres.js';
import { playlistOrigin, albumOrigin, bestOf, isOwnSource, streamTier, playFrom } from './sources.js';
import { partySong } from './party.js';
import { diag } from './config.js';

const PAGE = 500;
const LIBRARY_TYPES = new Set(['album', 'playlist', 'podcast', 'audiobook', 'radio']);   // what MASS has shelves for
const IMG_SIZES = [80, 160, 256, 512, 1024];   // the image proxy only serves these sizes (0 = original)

export class MABackend {
  constructor(cfg) {
    this.cfg = cfg; this.base = cfg.server;
    this.ws = null; this.pending = new Map(); this.seq = 0;
    this.queueId = cfg.playerId || null; this.playerName = ''; this.online = null;   // null until connect() knows
    this.players = [];             // every Music Assistant player that can play (has a queue): { id, name, available, provider, volume }
    this.started = false; this.volTimer = 0;
    this.items = () => [];          // set by the app: kind -> loaded items, used to match what the queue plays
  }
  get label() { return (this.playerName || t('No player')) + (this.online ? '' : ' (' + t('offline') + ')'); }
  wsURL() { return this.base.replace(/^http/, 'ws') + '/ws'; }

  /* ---------- connection ---------- */
  open() {
    return new Promise((resolve, reject) => {
      let ws; try { ws = new WebSocket(this.wsURL()); } catch (e) { reject(e); return; }
      this.ws = ws; let first = true, settled = false;
      const fail = e => { if (!settled) { settled = true; clearTimeout(slow); reject(e); } };
      // no answer in 15 s: give up and let the caller try again, rather than wait minutes for a connection that went
      // out before the network was ready (the browser's own limit is far longer)
      const slow = setTimeout(() => { fail(new Error(t('No answer from {address}', { address: this.wsURL() }))); try { ws.close(); } catch (e) {} }, 15000);
      ws.onmessage = async ev => {
        let m; try { m = JSON.parse(ev.data); } catch (e) { return; }
        if (first) {
          first = false; this.info = m;
          try {
            if ((m.schema_version || 0) >= 28) {
              if (!this.cfg.token) throw new Error('This server needs a token. Add one in config.js.');
              // who the token belongs to: MASS sees that account's music (from Music Assistant 2.11, a member's own
              // playlists and music accounts are theirs unless shared), so the phone page says which account it is
              const a = await this.cmd('auth', { token: this.cfg.token });
              const u = a && a.user;
              this.user = u ? { name: u.display_name || u.username || '', username: u.username || '', role: u.role || '' } : null;
            }
            settled = true; clearTimeout(slow); resolve();
          } catch (e) { fail(e); ws.close(); }
          return;
        }
        this.handle(m);
      };
      ws.onerror = () => fail(new Error(t('Could not open {address}', { address: this.wsURL() })));
      ws.onclose = () => {
        const wasOpen = settled && this.ws === ws;   // a live connection dropping, not an attempt that failed
        for (const p of this.pending.values()) p.reject(new Error(t('Connection closed')));
        this.pending.clear();
        fail(new Error(t('Connection closed')));
        // only a live connection dropping starts reconnecting: a failed attempt is already inside reconnect(), and
        // starting another loop from here doubled them on every try until the browser ran out of memory
        if (wasOpen && this.started) this.reconnect();
      };
    });
  }
  cmd(command, args = {}, wait = 30000) {
    return new Promise((resolve, reject) => {
      if (!this.ws || this.ws.readyState !== 1) { reject(new Error(t('Not connected'))); return; }
      const id = Date.now().toString(36) + (++this.seq);
      const timer = setTimeout(() => { this.pending.delete(id); reject(new Error('Timed out: ' + command)); }, wait);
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
    // a player that is switched off, or not back yet after a restart, doesn't stop the library loading:
    // the shelves show, the player is marked offline, and it comes back when Music Assistant says so
    const queues = await this.loadPlayers();
    const ok = this.allowed(), allowedIds = new Set(ok.map(x => x.id)), s = this.cfg.settings;
    const thisDevice = s && s.players && s.players.thisDevice;
    let id = this.queueId && (allowedIds.has(this.queueId) || !s) ? this.queueId : null;
    if (!id && thisDevice && allowedIds.has(thisDevice)) id = thisDevice;
    if (!id) {
      const qs = queues.filter(x => allowedIds.has(x.queue_id));
      const q = qs.find(x => x.state === 'playing' && x.available) || qs.find(x => x.active && x.available) || qs.find(x => x.available) || qs[0];
      id = q ? q.queue_id : (s ? null : this.queueId);
    }
    this.queueId = id;
    const q = queues.find(x => x.queue_id === id), p = this.players.find(x => x.id === id);
    this.playerName = p ? this.nameOf(p) : (id || t('No player'));
    this.initialQueue = q && q.available !== false ? q : null;
    this.setOnline(!!(q && q.available !== false && (!p || p.available)));
    if (p && typeof p.volume === 'number') player.volume = p.volume;
    if (p) player.muted = !!p.muted;
  }

  // the players Music Assistant has that can play (each has a queue)
  async loadPlayers() {
    const queues = await this.cmd('player_queues/all') || [];
    let players = [];
    try { players = await this.cmd('players/all') || []; } catch (e) { /* only needed for names and volume */ }
    const byId = new Map(players.map(x => [x.player_id, x]));
    this.players = queues.map(q => {
      const p = byId.get(q.queue_id) || {};
      return { id: q.queue_id, name: q.display_name || p.display_name || p.name || q.queue_id, available: q.available !== false && p.available !== false,
        provider: p.provider || '', volume: typeof p.volume_level === 'number' ? p.volume_level : null, muted: !!p.volume_muted };
    }).sort((a, b) => a.name.localeCompare(b.name));
    bus.emit('players');
    return queues;
  }
  // the ones this display may use (chosen in the phone setup; all of them until then)
  allowed() {
    const s = this.cfg.settings, list = s && s.players && s.players.allowed;
    const me = s && s.players && s.players.thisDevice;
    return this.players.filter(p => !Array.isArray(list) || list.includes(p.id)).sort((a, b) => (b.id === me) - (a.id === me));
  }
  nameOf(p) {
    const s = this.cfg.settings;
    return s && s.players && s.players.thisDevice === p.id ? t('This device') : p.name;
  }
  // control another player from now on
  async setPlayer(id) {
    const p = this.players.find(x => x.id === id);
    if (!p) throw new Error(t('That player is not in Music Assistant any more'));
    this.queueId = id; this.playerName = this.nameOf(p);
    this.orderSig = null; this.orderTok = (this.orderTok || 0) + 1;
    clear();
    let q = null;
    try { q = await this.cmd('player_queues/get', { queue_id: id }); } catch (e) { /* treated as offline */ }
    if (this.queueId !== id) return;
    this.online = null;
    this.setOnline(!!(q && q.available !== false && p.available));
    applyVolume(p.volume, p.muted);
    if (q && this.online) this.applyQueue(q);
    bus.emit('volume');   // this player's amp may be another kind
    bus.emit('status', { ok: true });
  }
  setOnline(on) {
    if (on === this.online) return;
    this.online = on;
    applyOnline(on, this.playerName || this.queueId || t('The player'));
  }

  async reconnect() {
    if (this.reconnecting) return;   // one loop at a time
    this.reconnecting = true;
    bus.emit('status', { ok: false, text: t('Reconnecting to Music Assistant…') });
    try { await this.retry(); } finally { this.reconnecting = false; }
  }
  async retry() {
    for (let wait = 2000; ; wait = Math.min(wait * 1.6, 15000)) {
      await sleep(wait);
      try {
        await this.open();
        const q = (await this.cmd('player_queues/all') || []).find(x => x.queue_id === this.queueId);
        bus.emit('status', { ok: true });
        this.setOnline(!!(q && q.available !== false));
        if (q) this.applyQueue(q);
        return;
      } catch (e) { /* keep trying */ }
    }
  }

  /* ---------- library ---------- */
  // an address Music Assistant gave: relative ones are on its own server
  fullURL(u) { return /^(https?:|data:)/.test(u) ? u : this.base + (u.startsWith('/') ? '' : '/') + u; }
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
    if (kind === 'playlist' && out.length && out.length <= 150 && out.every(a => !a._maps)) {
      await Promise.all(out.map(async a => {
        try { const full = await this.cmd('music/playlists/get', { item_id: a.itemId, provider_instance_id_or_domain: a.provider }); if (full) Object.assign(a, playlistOrigin(full)); }
        catch (e) { /* keep what the listing said */ }
      }));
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
    if (kind === 'album') return { ...base, artist: names(raw.artists)[0] || 'Various Artists', year: raw.year || null, ...albumOrigin(raw) };
    if (kind === 'playlist') { const o = playlistOrigin(raw); return { ...base, artist: raw.owner || '', dynamic: !!raw.is_dynamic, ...o, _maps: !!(raw.provider_mappings && raw.provider_mappings.length) }; }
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

  // an item's tracks / episodes / chapters. A streaming service that is rate-limiting Music Assistant
  // can take minutes to answer, so the wait is long and callers don't block on it (see player.js)
  children(item) {
    if (item.children) return Promise.resolve(item.children);
    if (!item._loading) item._loading = this.loadChildren(item).finally(() => { item._loading = null; });
    return item._loading;
  }
  async loadChildren(item) {
    const id = { item_id: item.itemId, provider_instance_id_or_domain: item.provider };
    if (item.kind === 'album') {
      // Music Assistant lists an album by asking each service it is on (kept for 15 minutes). For an album on a
      // streaming service, ask for the tracks already in the library first: that doesn't touch the service, so
      // an album whose tracks are imported opens at once even while the service is limiting Music Assistant
      let r = null;
      if ((item.sources || []).some(d => !isOwnSource(d))) {
        try { r = await this.cmd('music/albums/album_tracks', { ...id, in_library_only: true }, 15000); } catch (e) { r = null; }
      }
      if (!r || !r.length) r = await this.cmd('music/albums/album_tracks', { ...id, in_library_only: false }, 300000);
      item.children = (r || []).slice().sort((x, y) => (x.disc_number || 0) - (y.disc_number || 0) || (x.track_number || 0) - (y.track_number || 0))
        .map(t => ({ title: t.name || 'Track', dur: Math.round(t.duration || 0), uri: t.uri }));
      // the tracks say which copy Music Assistant will play (they carry the formats the album often doesn't)
      const pf = playFrom((r || []).flatMap(t => [...(t.provider_mappings || [])])); if (pf) item.playFrom = pf;
      // Music Assistant often knows the format only for the tracks, not the album: take it from them
      if (!item.quality) {
        const best = bestOf((r || []).flatMap(t => [...(t.provider_mappings || [])]));
        if (best) { item.quality = best.label; item.tier = best.tier; if (!item.sources || !item.sources.length) item.sources = [best.domain]; }
      }
    } else if (item.kind === 'playlist' && item.system) {
      item.children = [];
    } else if (item.kind === 'playlist') {
      // a page at a time (500 is the server's page size); older servers return the whole list at once
      const all = [];
      for (let off = 0; ; off += PAGE) {
        let r;
        try { r = await this.cmd('music/playlists/playlist_tracks', { ...id, limit: PAGE, offset: off }, 15000); }
        catch (e) { if (off) break; if (/Timed out/.test(e.message)) throw e; r = await this.cmd('music/playlists/playlist_tracks', id, 15000); all.push(...(r || [])); break; }
        all.push(...(r || [])); if (!r || r.length < PAGE) break;
      }
      const names = list => (list || []).map(a => typeof a === 'string' ? a : a && a.name).filter(Boolean);
      item.children = all.map(t => ({ title: t.name || 'Track', artist: names(t.artists)[0] || '', dur: Math.round(t.duration || 0), uri: t.uri }));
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
        return { n: c.position, title: c.name || t('Chapter {n}', { n: c.position }), start: c.start || 0, dur: Math.max(0, Math.round(end - (c.start || 0))) };
      }) : [{ n: 1, title: t('Full book'), start: 0, dur }];
      if (full) { item.resume = full.fully_played ? 0 : (full.resume_position_ms || 0) / 1000; item.duration = dur; }
    } else item.children = [];
    return item.children;
  }

  /* ---------- playback ---------- */
  start() { this.started = true; startClock(); if (this.initialQueue) this.applyQueue(this.initialQueue); }
  q(command, args = {}, wait) {
    if (!this.online) return Promise.reject(new Error(t('{name} is offline', { name: this.playerName || t('The player') })));
    return this.cmd('player_queues/' + command, { queue_id: this.queueId, ...args }, wait);
  }

  async play(item, k, children) {
    if (item.kind === 'podcast') {
      const ep = children[k ?? 0];
      return this.q('play_media', { media: ep ? ep.uri : item.uri, option: 'replace' });
    }
    // a track of an album or playlist: Music Assistant starts the list at that track (start_item), rather than
    // starting the first track and then jumping, which plays a few notes of track 1 first
    const start = (item.kind === 'album' || item.kind === 'playlist') && k > 0 ? children[k] : null;
    if (start && start.uri) {
      try { await this.q('play_media', { media: item.uri, option: 'replace', start_item: start.uri }, 300000); return; }
      catch (e) { if (!/start_item|unexpected|argument/i.test(e.message)) throw e; }   // an older server: the old way
    }
    await this.q('play_media', { media: item.uri, option: 'replace' }, 300000);
    if ((item.kind === 'album' || item.kind === 'playlist') && k > 0) await this.q('play_index', { index: k });
    // a chosen chapter: the server resumes the book itself, so move to the chapter once it is playing
    if (item.kind === 'audiobook' && k != null) { await sleep(1500); await this.seek(children[k].start || 0); }
  }
  // moving to another track: Music Assistant may report the queue idle for a moment while it changes over
  // (more so from a pause), which isn't the end of the album
  moving() { this.movingUntil = Date.now() + 8000; }
  playIndex(k) { this.moving(); return this.q('play_index', { index: k }); }
  // play track k of the album or playlist that is loaded. The queue doesn't always hold the whole list in order
  // (started at a track, Music Assistant leaves out the tracks before it), so find that track in the queue;
  // a track the queue doesn't have starts the list again from it
  async playTrack(item, k, children) {
    const t = children[k]; if (!t) return;
    this.moving();
    let items = [];
    try { for (let off = 0; off < 2000; off += PAGE) { const p = await this.cmd('player_queues/items', { queue_id: this.queueId, limit: PAGE, offset: off }) || []; items.push(...p); if (p.length < PAGE) break; } }
    catch (e) { items = []; }
    const nm = norm(t.title), mi = x => x.media_item || {};
    // by the track's uri; else by name, and when a name comes more than once, the one nearest its place in the list
    const off = items.length === children.length ? 0 : children.length - items.length;
    const named = items.map((x, i) => [x, i]).filter(([x]) => norm(mi(x).name || x.name) === nm).sort((p, q) => Math.abs(p[1] + off - k) - Math.abs(q[1] + off - k));
    const hit = (t.uri && items.find(x => mi(x).uri === t.uri)) || (named[0] && named[0][0]);
    if (hit && hit.queue_item_id) return this.q('play_index', { index: hit.queue_item_id });
    if (hit) return this.q('play_index', { index: items.indexOf(hit) });
    diag(`queue: track ${k + 1} "${t.title}" isn't in the queue: starting ${item.title} again from it`);
    return this.play(item, k, children);
  }
  // put an album / playlist, or one of its tracks, in the queue without stopping what plays: how = 'next' | 'add'
  enqueue(item, how, track) {
    const media = track ? track.uri : item.uri;
    if (!media) return Promise.reject(new Error("Music Assistant didn't say where that track is"));
    return this.q('play_media', { media, option: how === 'next' ? 'next' : 'add' });
  }
  next() { this.moving(); return this.q('next'); }
  prev() { this.moving(); return this.q('previous'); }
  seek(sec) { return this.q('seek', { position: Math.round(sec) }); }
  // (player.js has already flipped player.playing: false means this is a pause)
  toggle() {
    // a player that can't pause is stopped by Music Assistant instead (it remembers where, and Play resumes there),
    // so a stop straight after our pause is still that pause
    if (!player.playing && this.curId) this.pausedOn = this.curId;
    return this.q('play_pause');
  }
  stop() { this.pausedOn = null; this.movingUntil = 0; return this.q('stop'); }
  setShuffle(on) { return this.q('shuffle', { shuffle_enabled: !!on }); }
  setVolume(v) {
    if (!this.online) return;
    clearTimeout(this.volTimer);
    this.volTimer = setTimeout(() => this.cmd('players/cmd/volume_set', { player_id: this.queueId, volume_level: Math.round(v) })
      .catch(e => bus.emit('toast', e.message)), 120);
  }
  // Music Assistant mutes the player itself, or (if it can't) turns it down to nothing and back
  setMute(on) { return this.cmd('players/cmd/volume_mute', { player_id: this.queueId, muted: !!on }); }

  /* ---------- party mode (Music Assistant's Party plugin; see core/party.js) ---------- */
  // null without the plugin (its commands don't exist), { on: false } while guest access is off
  async partyState() {
    let url;
    try { url = await this.cmd('party/url', {}, 10000); }
    catch (e) { if (/invalid command|unknown command|not (found|supported)/i.test(e.message)) return null; throw e; }
    if (!url) return { on: false };
    const [playerId, cfg] = await Promise.all([this.cmd('party/player').catch(() => null), this.cmd('party/config').catch(() => null)]);
    const p = this.players.find(x => x.id === playerId);
    return { on: true, url, playerId, playerName: p ? this.nameOf(p) : '', config: cfg || {} };
  }
  // what is playing at the party and what comes next
  async partyQueue(id, n) {
    const q = await this.cmd('player_queues/get', { queue_id: id });
    if (!q) return null;
    const live = (q.state === 'playing' || q.state === 'paused') && q.current_item;
    const img = (x, size) => this.imageURL(x, size);
    let next = [];
    if (q.current_index != null) {
      try { next = await this.cmd('player_queues/items', { queue_id: id, limit: n, offset: (q.current_index || 0) + 1 }) || []; } catch (e) { next = []; }
    }
    let elapsed = q.elapsed_time || 0;
    const age = q.elapsed_time_last_updated ? Date.now() / 1000 - q.elapsed_time_last_updated : 0;
    if (q.state === 'playing' && age > 0 && age < 6 * 3600) elapsed += age * (q.playback_speed || 1);
    return { now: live ? partySong(q.current_item, img) : null, next: next.slice(0, n).map(it => partySong(it, img)), playing: q.state === 'playing', elapsed };
  }
  watchParty(id) { this.partyId = id; }

  /* ---------- events ---------- */
  onEvent(m) {
    // the party's player (which may not be this display's): its queue changing means reading it again
    if (this.partyId && m.object_id === this.partyId) {
      if (m.event === 'queue_time_updated') bus.emit('party-event', { time: m.data });
      else if (m.event === 'queue_updated' || m.event === 'queue_items_updated') bus.emit('party-event', {});
    }
    // any player coming, going or changing name: keep the list (for the settings) up to date
    if ((m.event === 'player_added' || m.event === 'player_updated') && m.data && m.data.player_id) {
      const d = m.data, p = this.players.find(x => x.id === d.player_id);
      if (p) {
        const avail = d.available !== false, name = d.display_name || d.name || p.name;
        if (p.available !== avail || p.name !== name) { p.available = avail; p.name = name; bus.emit('players'); }
        if (typeof d.volume_level === 'number') p.volume = d.volume_level;
        if (typeof d.volume_muted === 'boolean') p.muted = d.volume_muted;
      } else if (m.event === 'player_added') this.loadPlayers().catch(() => {});
    } else if (m.event === 'player_removed' && m.object_id) {
      const n = this.players.length; this.players = this.players.filter(x => x.id !== m.object_id); if (this.players.length !== n) bus.emit('players');
    }
    // the library changed: a sync finished, or something was added or removed (from Music Assistant, or a service's app)
    if (m.event === 'music_sync_completed') bus.emit('library-changed', { sync: true });
    else if ((m.event === 'media_item_added' || m.event === 'media_item_deleted') && LIBRARY_TYPES.has(String((m.data && m.data.media_type) || (m.object_id || '').split('://')[1]?.split('/')[0])))
      bus.emit('library-changed', {});
    if (m.object_id !== this.queueId) return;
    const d = m.data;
    if ((m.event === 'queue_updated' || m.event === 'queue_added') && d) {
      if (typeof d.available === 'boolean') this.setOnline(d.available);
      if (d.display_name) this.playerName = d.display_name;
      if (this.online) this.applyQueue(d);
    } else if (m.event === 'queue_items_updated' && d) this.refreshOrder(d, true);
    else if (m.event === 'queue_time_updated') applyTime(d);
    else if ((m.event === 'player_updated' || m.event === 'player_added') && d) {
      if (typeof d.available === 'boolean') this.setOnline(d.available);
      applyVolume(d.volume_level, d.volume_muted);
    } else if (m.event === 'player_removed' || m.event === 'queue_removed') this.setOnline(false);
  }

  // work out which of our items the queue is playing
  applyQueue(q) {
    const it = q.current_item;
    // Music Assistant stops a player that has been paused for 30 seconds, but keeps its queue: pressing play
    // resumes where it was. So a pause that turns into a stop is still a pause here, and the album stays out.
    // Only a stop that wasn't a pause (Stop & shelve, the end of the album, a stop from elsewhere) puts it away.
    const id = it && (it.queue_item_id || it.uri || it.name);
    if (q.state === 'playing') this.movingUntil = 0;
    else if (q.state === 'idle' && player.item && Date.now() < (this.movingUntil || 0)) { applyShuffle(q); return; }   // changing over to the next track
    // stopped after a pause, and Music Assistant no longer names the item: leave what is on screen as it is
    if (q.state === 'idle' && !it && this.pausedOn && player.item) { applyShuffle(q); return; }
    if (q.state === 'paused' && it) this.pausedOn = id;
    // (a 'playing' just after our pause is Music Assistant not having caught up: only a real resume ends the pause)
    else if ((q.state === 'playing' && player.playing) || !it || id !== this.pausedOn) this.pausedOn = null;
    if (it && q.state !== 'idle') this.curId = id;
    const held = q.state === 'idle' && it && this.pausedOn === id;
    const live = (q.state === 'playing' || q.state === 'paused' || held) && it;
    applyShuffle(q);
    this.refreshOrder(q);
    if (!live) { if (player.item) diag(`queue: ${q.state}${it ? '' : ', no current item'}: putting away ${player.item.title}${this.pausedOn ? ' (after a pause)' : ''}`); applyRemote(null); return; }
    const mi = it.media_item || {};
    const type = mi.media_type || it.media_type;
    const playing = q.state === 'playing';
    // the position was true when the server last measured it; while playing, add the time since then
    let elapsed = held ? (typeof q.resume_pos === 'number' && q.resume_pos > 0 ? q.resume_pos : player.elapsed) : q.elapsed_time || 0;
    const age = q.elapsed_time_last_updated ? Date.now() / 1000 - q.elapsed_time_last_updated : 0;
    if (playing && age > 0 && age < 6 * 3600) elapsed += age * (q.playback_speed || 1);
    const sd = it.streamdetails || {};
    const base = { elapsed, playing, quality: streamTier(sd), from: sd.provider ? String(sd.provider).replace(/--.*$/, '') : null };   // the LQ / SQ / HQ / HR Music Assistant reports
    if (type === 'podcast_episode') {
      applyRemote({ ...base, item: this.match('podcast', mi.podcast), childUri: mi.uri });
    } else if (type === 'audiobook') {
      applyRemote({ ...base, item: this.match('audiobook', mi) });
    } else if (type === 'radio') {
      applyRemote({ ...base, item: this.match('radio', mi), stream: streamOf(it, this) });
    } else {
      // a track: from one of our playlists (the queue says where it was started from), else from an album
      const mi2 = it.media_item || {}, ar = mi2.artists && mi2.artists[0];
      const queue = { index: q.current_index || 0, count: q.items || 0, dur: it.duration || mi2.duration || 0, title: mi2.name || it.name || '', artist: (ar && (ar.name || ar)) || '' };
      let item = this.playlistFor(it, q) || this.albumFor(it);
      // not found from what this update says (some updates name the track's album differently, or not at all),
      // but it is the queue item already matched, or a track of what is loaded: still that album or playlist
      const lo = player.item;
      if (!item && lo && (lo.kind === 'album' || lo.kind === 'playlist')) {
        const nm = norm(mi2.name || it.name);
        if ((id && id === this.matchedId) || (nm && player.children.some(t => norm(t.title) === nm))) item = lo;
      }
      if (item) this.matchedId = id;
      else {
        const c = it.origin && it.origin.container, alb = mi2.album || {};
        diag(`queue: no album or playlist for "${mi2.name || it.name}" (state ${q.state}; from ${c ? c.uri || c.media_type : 'nowhere'}; album ${alb.uri || alb.item_id || '?'} "${alb.name || ''}"; loaded ${lo ? lo.title : 'nothing'})`);
      }
      applyRemote({ ...base, item, trackName: mi2.name || it.name, trackUri: mi2.uri, queueIndex: q.current_index, queue });
    }
  }
  // when shuffled, the order the queue will play in (Music Assistant says when it changes)
  async refreshOrder(q, force = false) {
    const sig = q.shuffle_enabled ? 'on|' + (q.items || 0) : 'off';
    if (!force && sig === this.orderSig) return;
    this.orderSig = sig;
    const tok = this.orderTok = (this.orderTok || 0) + 1;
    if (!q.shuffle_enabled) { applyOrder(null); return; }
    const out = [];
    try {
      for (let off = 0; off < 2000; off += PAGE) {
        const page = await this.cmd('player_queues/items', { queue_id: this.queueId, limit: PAGE, offset: off });
        for (const it of page || []) {
          const mi = it.media_item || {}, ar = mi.artists && mi.artists[0];
          out.push({ title: mi.name || it.name || 'Track', artist: (ar && (ar.name || ar)) || '', dur: Math.round(it.duration || mi.duration || 0) });
        }
        if (!page || page.length < PAGE) break;
      }
    } catch (e) { console.warn('Queue order:', e); if (tok === this.orderTok) { this.orderSig = null; applyOrder(null); } return; }
    if (tok === this.orderTok) applyOrder(out);
  }
  // the playlist a queue item was played from. The queue names the playlist it was started from, but a
  // dynamic playlist names its tracks' source by the service's id, and some players report the next
  // track without any origin: then a playlist that is already playing keeps playing if the track is on it.
  playlistFor(it, q) {
    const lists = this.items('playlist');
    const same = ref => ref && lists.find(x => (ref.uri && (x.uri === ref.uri || (x.alt || []).includes(ref.uri)))
      || (ref.item_id != null && ref.provider && ((x.itemId === String(ref.item_id) && x.provider === ref.provider) || (x.alt || []).includes(`${ref.provider}://playlist/${ref.item_id}`))));
    const c = it.origin && it.origin.container;
    const typeOf = ref => ref.media_type || (ref.uri && String(ref.uri).split('://')[1] || '').split('/')[0] || null;
    const ct = c && typeOf(c);
    if (ct === 'playlist') { const pl = same(c); if (pl) return pl; }
    else if (ct) return null;   // played from an album, an artist...
    for (const src of q.sources || []) { if (typeOf(src) === 'playlist') { const pl = same(src); if (pl) return pl; } }
    if (ct === 'playlist') console.info('Queue: track from a playlist MASS has not matched:', c.uri || c.item_id);
    const cur = player.item;
    if ((!ct || ct === 'playlist') && cur && cur.kind === 'playlist') {
      const nm = norm((it.media_item && it.media_item.name) || it.name);   // the queue item is named "Artist - Title"
      if (cur.system || cur.dynamic || q.is_dynamic || player.children.some(t => norm(t.title) === nm)) return cur;
    }
    return null;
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
function streamOf(it, b) {
  const sd = it.streamdetails || {};
  const md = sd.stream_metadata;
  // a station that sends the cover of what is on now: shown in place of its logo while it lasts
  // (image_url is already an address to show: the art's own, or Music Assistant's image proxy for it; the proxy no
  // longer takes an address as ?path=, so it is used as it is)
  if (md && md.title) return { title: md.title, artist: md.artist || '', imageURL: md.image_url ? b.fullURL(md.image_url) : null };
  const t = sd.stream_title;
  if (t) { const [a, b] = t.includes(' - ') ? t.split(' - ', 2) : ['', t]; return { title: b, artist: a }; }
  return null;
}
