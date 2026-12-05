// Demo backend: a generated library and a pretend player, so MASS can be tried without a server.
// It has the same methods as the Music Assistant backend.

import { hash, rng, pick } from './util.js';
import { config, QP } from './config.js';
import { bus } from './bus.js';
import { player, childDuration, chapterAt, clear } from './player.js';
import { familyOf } from './genres.js';
import { DEMO_ARTISTS, W_ADJ, W_NOUN, DEMO_PODS, DEMO_BOOKS, DEMO_RADIO, DEMO_SHOWS } from './demo-data.js';

const cap = s => s[0].toUpperCase() + s.slice(1);
const DEMO_GENRES = ['Indie Rock', 'Jazz', 'Classical', 'Electronic', 'Folk', 'Hip Hop', 'Soul', 'Pop', 'Ambient', 'Soundtrack', 'Reggae', 'Heavy Metal'];
const DEMO_BOOK_GENRES = ['Crime', 'Science Fiction', 'Historical Fiction', 'Biography', 'Literary Fiction', 'Horror', 'Romance', 'Popular Science', 'Comedy', "Children's"];

function albums() {
  const out = [];
  DEMO_ARTISTS.forEach(([artist, titles]) => titles.forEach(title => {
    const seed = hash(artist + '|' + title), r = rng(seed), n = 8 + Math.floor(r() * 5), names = new Set();
    while (names.size < n) names.add(r() < .25 ? pick(r, W_NOUN) : pick(r, W_ADJ) + ' ' + pick(r, W_NOUN));
    out.push({ key: 'demo:album:' + seed, uri: 'demo://album/' + seed, kind: 'album', artist, title, year: /\(Disc \d\)/.test(title) ? 2014 : 1996 + Math.floor(r() * 29), seed, image: null,
      genres: [DEMO_GENRES[hash(artist) % DEMO_GENRES.length]],
      children: [...names].map(t => ({ title: t, dur: 150 + Math.floor(r() * 190) })) });
  }));
  return out;
}

// mixtapes made from the demo albums' tracks
const MIXES = ['Sunday Drive', 'Night Shift', 'Kitchen Disco', 'Rainy Day', 'Gym Mix 87', 'Road Trip', 'Chill Out', 'Party Starters',
  'Summer 89', 'Focus', 'Dinner Party', 'Throwbacks', 'Long Walks', 'Sunday Morning'];
function playlists(all) {
  const pool = all.flatMap(a => a.children.map(t => ({ title: t.title, artist: a.artist, dur: t.dur })));
  // a mix of home-made tapes and ones from services, so the rack shows every kind
  const SRC = ['builtin', 'spotify', 'builtin', 'tidal', 'spotify', 'builtin', 'qobuz', 'spotify', 'builtin', 'apple_music', 'deezer', 'builtin', 'spotify', 'builtin'];
  const out = MIXES.map((title, i) => {
    const seed = hash('mix|' + title), r = rng(seed), n = 9 + Math.floor(r() * 8), source = SRC[i % SRC.length];
    const made = source === 'builtin' || i % 3 === 1;
    // covers, as a real library has: most shop-bought tapes a picture, some home-made ones a mosaic, one a picture of its own
    const demoArt = !made ? (i % 4 === 3 ? 'none' : 'image') : i === 1 ? 'image' : i % 3 === 1 ? 'mosaic' : 'none';
    return { key: 'demo:playlist:' + seed, uri: 'demo://playlist/' + seed, kind: 'playlist', title, artist: made ? 'Mixtape' : 'Editorial', seed, image: null,
      demoArt, source, made, system: false, children: Array.from({ length: n }, () => pick(r, pool)) };
  });
  const seed = hash('mix|random');
  out.push({ key: 'demo:playlist:' + seed, uri: 'demo://playlist/' + seed, kind: 'playlist', title: 'Random tracks', artist: 'Music Assistant', seed, image: null,
    source: 'builtin', made: false, system: true, dynamic: true, children: [] });
  return out;
}

function podcasts() {
  return DEMO_PODS.map(([title, artist, topics]) => {
    const seed = hash('pod|' + title), r = rng(seed), n = 14 + Math.floor(r() * 32), children = [];
    for (let k = n; k >= 1; k--) {
      children.push({ n: k, uri: `demo://episode/${seed}/${k}`, title: cap(pick(r, topics)) + ': ' + pick(r, W_ADJ) + ' ' + pick(r, W_NOUN),
        dur: (18 + Math.floor(r() * 56)) * 60 + Math.floor(r() * 60) });
    }
    return { key: 'demo:podcast:' + seed, uri: 'demo://podcast/' + seed, kind: 'podcast', artist, title, year: 2023 + Math.floor(r() * 3), seed, image: null, children };
  });
}

function audiobooks() {
  return DEMO_BOOKS.map(([title, artist]) => {
    const seed = hash('book|' + title), r = rng(seed), n = 12 + Math.floor(r() * 30), children = [];
    let start = 0;
    for (let k = 1; k <= n; k++) {
      const dur = (9 + Math.floor(r() * 30)) * 60 + Math.floor(r() * 60);
      children.push({ n: k, title: k === 1 ? 'Prologue' : k === n ? 'Epilogue' : 'Chapter ' + (k - 1), start, dur });
      start += dur;
    }
    return { key: 'demo:audiobook:' + seed, uri: 'demo://audiobook/' + seed, kind: 'audiobook', artist, title, genres: [DEMO_BOOK_GENRES[seed % DEMO_BOOK_GENRES.length]], year: 1998 + Math.floor(r() * 27), seed, image: null, children };
  });
}

function radios() {
  return DEMO_RADIO.map(([title, mark, bg, fg, acc, genre, kind, freq, preset]) => ({
    key: 'demo:radio:' + hash(title), uri: 'demo://radio/' + hash(title), kind: 'radio', title, artist: genre, genre, mark,
    pal: [bg, fg, acc], freq, preset, speech: kind === 'speech', seed: hash(title), image: null, shows: DEMO_SHOWS[title] }));
}

function radioNow(st, n) {
  const r = rng(st.seed + n * 7919);
  if (st.speech && st.shows) return { title: pick(r, st.shows), artist: '', live: true };
  return { title: pick(r, W_ADJ) + ' ' + pick(r, W_NOUN), artist: pick(r, DEMO_ARTISTS)[0] };
}

export const DemoBackend = {
  label: 'Living room (demo)',
  playerName: 'Living room (demo)',
  players: [{ id: 'demo', name: 'Living room (demo)', available: true, provider: 'demo' }],
  queueId: 'demo', online: true,
  allowed() { return this.players; },
  nameOf(p) { return p.name; },
  async setPlayer() {},
  async connect() { startTicker(); },
  async loadLibrary(kind) {
    if (kind === 'playlist') return playlists(albums());
    return { album: albums, podcast: podcasts, audiobook: audiobooks, radio: radios }[kind]?.() || [];
  },
  async children(item) { return item.children || []; },
  async loadGenres(kind, items) { items.forEach(a => { a.family = familyOf(kind, a.genres); }); return true; },
  imageURL() { return null; },
  async play(item) {
    radioTick = 0;
    if (item.kind === 'radio') player.stream = radioNow(item, 0);
    // the demo "starts" at once, after a moment (with Music Assistant, its first queue update ends Starting…)
    setTimeout(() => { if (player.item === item) { player.starting = false; bus.emit('player'); } }, 600);
  },
  async playIndex(k) { player.index = k; player.elapsed = 0; player.playing = true; bus.emit('player'); },
  async next() { go(1); },
  async prev() { if (player.elapsed > 3) { player.elapsed = 0; bus.emit('player'); } else go(-1); },
  async seek(sec) { player.elapsed = sec; bus.emit('time'); },
  async toggle() {},
  async stop() {},
  async setShuffle() {},
  async enqueue() { throw new Error('The demo has no queue to add to'); },
  async setVolume() {},
  async setMute() {},
  start() {},
  // party mode in the demo (?demo&party): a made-up party whose songs come from the demo albums, with some
  // asked for by guests. Every song lasts 40 seconds (divided by ?speed) so the jukebox changes records often.
  async partyState() {
    if (!QP.has('party')) return null;
    return { on: true, url: location.origin + '/?join=DEMO-PARTY', playerId: 'demo', playerName: 'Living room (demo)',
      config: { party_name: 'Saturday Night Social', qr_text: 'Add a song from your phone', request_badge_color: '#2f8f5b', boost_badge_color: '#e8812a', mode: 'venue' } };
  },
  async partyQueue(id, n) {
    const songs = demoParty(), per = 40 / config.speed, t = (Date.now() - PARTY_T0) / 1000, k = Math.floor(t / per);
    const at = i => { const x = songs[i % songs.length]; return { ...x, id: x.id + ':' + i, dur: x.dur }; };
    if (!partyTimer) { partyTimer = setTimeout(function again() { bus.emit('party-event', {}); partyTimer = setTimeout(again, per * 1000); }, (per - (t % per)) * 1000 + 50); }
    const now = at(k);
    // the song plays at its real pace on screen: elapsed is scaled to its length
    return { now, next: Array.from({ length: n }, (_, j) => at(k + 1 + j)), playing: true, elapsed: (t % per) / per * now.dur, rate: now.dur / per };
  },
};
const PARTY_T0 = Date.now();
let partyList = null, partyTimer = 0;
function demoParty() {
  if (partyList) return partyList;
  const r = rng(hash('party')), all = albums();
  partyList = Array.from({ length: 30 }, (_, i) => {
    const a = pick(r, all), t = pick(r, a.children), g = r();
    return { id: 'demo-party-' + i, title: t.title, artist: a.artist, album: a.title, year: a.year, image: null, url: null, dur: t.dur,
      guest: g < .45, boosted: g < .12 };
  });
  return partyList;
}

function go(dir) {
  const n = player.index + dir;
  if (n < 0) player.elapsed = 0;
  else if (n >= player.children.length) { player.index = 0; player.elapsed = 0; player.playing = false; }
  else { player.index = n; player.elapsed = 0; }
  bus.emit('player');
}

// the pretend player moves time on. It runs only when the demo backend is the one in use: with
// Music Assistant, time and now-playing come from the server alone.
let radioTick = 0, ticking = false;
function startTicker() {
  if (ticking) return;
  ticking = true;
  setInterval(tick, 250);
}
function tick() {
  const it = player.item;
  if (!it || !player.playing || player.seeking) return;
  const dt = .25 * config.speed;
  if (it.kind === 'radio') {
    radioTick += dt;
    if (radioTick >= 20) { radioTick = 0; player.stream = radioNow(it, Math.floor(Math.random() * 1e6)); bus.emit('player'); }
    return;
  }
  player.elapsed += dt;
  if (it.kind === 'audiobook') {
    const last = player.children[player.children.length - 1];
    if (last && player.elapsed >= last.start + last.dur) { clear(); return; }
    const k = chapterAt(player.children, player.elapsed);
    if (k !== player.index) { player.index = k; bus.emit('player'); }
  } else {
    const d = childDuration();
    if (d && player.elapsed >= d) {
      if (it.kind === 'album' || it.kind === 'playlist') go(1);
      else { player.elapsed = d; player.playing = false; bus.emit('player'); }
    }
  }
  bus.emit('time');
}
