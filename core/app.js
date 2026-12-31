// MASS (Music Assistant Shelf Selector): start-up and the frame around the views.
//
// The app owns: the backend, one view per section, the section switch and the bottom strip,
// the "now playing" button, the browse timeout, and fitting the 2560x720 stage to the screen.
// It does not own playback state (core/player.js) or how a section looks (views/, skins/).
//
// URL options: ?demo  force the demo library   ?speed=10  faster demo playback
//   ?browse=5  seconds before a browsed item goes back (default 30)
//   ?section=podcasts  start on a section (albums, podcasts, audiobooks, radio)   ?open=12  open item 12 of it
//   older forms still work: ?podcasts&pod=3  ?audiobooks&book=3  ?radio&tune=3

import { config, QP, loadSettings, reportToServer, serverRev, saveSettings, diag } from './config.js';
import { VERSION } from './version.js';
// the commit of the code this page was loaded with (MASS's server says, with the settings it gives the display at the start)
let loadedBuild;
const BUILD = () => { if (loadedBuild === undefined && config.settings) loadedBuild = config.settings.build || null; return loadedBuild || null; };
import { bus } from './bus.js';
import { norm, esc } from './util.js';
import { player, attachBackend, stop, isLoaded } from './player.js';
import { attachAmp } from './amp.js';
import { DemoBackend } from './backend-demo.js';
import { MABackend } from './backend-ma.js';
import { SECTIONS, sectionForKind } from '../sections/index.js';
import { loadSkinCSS } from '../skins/index.js';
import { ShelfView } from '../views/shelf.js';
import { DialView } from '../views/dial.js';
import { DeckView } from '../views/deck.js';
import { stageAccent } from '../views/look.js';
import { tierBadge } from './sources.js';
import { SettingsPanel, showFirstRun } from '../views/settings.js';
import { party, startParty, checkParty } from './party.js';
import { Room } from '../views/room.js';
import { Sources } from '../views/sources.js';
import { t, mark, loadLanguage } from './i18n.js';
import { startSleep } from './sleep.js';
import { whatsNew } from './whatsnew.js';
import { Jukebox } from '../views/jukebox.js';

const VIEWS = { shelf: ShelfView, dial: DialView, deck: DeckView };
const $ = id => document.getElementById(id);
const stage = $('stage'), glow = $('glow'), msgEl = $('msg'), toastEl = $('toast'), pill = $('nowpill');

let backend = null;   // made once the settings are loaded (see boot)

/* ---------- screen helpers ---------- */
let scale = 1;
function fit() {
  scale = Math.min(innerWidth / 2560, innerHeight / 720);
  stage.style.transform = `translate(${(innerWidth - 2560 * scale) / 2}px,${(innerHeight - 720 * scale) / 2}px) scale(${scale})`;
}
addEventListener('resize', fit); fit();

/* ---------- the start-up animation ---------- */
// It plays to the end (about 4.8 s), then gives way to the MASS logo while MASS loads, which fades into the shelf.
// Tap to skip. Automated tests (navigator.webdriver) don't wait for it unless the URL has ?splash.
const splashEl = $('splash'), splashUntil = performance.now() + (QP.has('splash') || !navigator.webdriver ? 4800 : 0);
let splashDone = false;
function splashSay(text) {
  const p = $('splashMsg'); if (!p) return;
  p.textContent = text || ''; p.classList.toggle('on', !!text && performance.now() >= splashUntil);
}
// Nothing else runs while it plays (start-up work on the browser's main thread makes it stutter): MASS starts
// loading once it has played, with the finished logo and a line saying what it is doing, then fades it out.
let skipSplash = null;
const splashPlayed = () => splashDone || !splashEl ? Promise.resolve()
  : new Promise(res => { skipSplash = res; setTimeout(res, Math.max(0, splashUntil - performance.now())); });
function hideSplash() {
  if (splashDone || !splashEl) return;
  splashDone = true;
  // two frames: the shelf is painted underneath before the fade starts
  requestAnimationFrame(() => requestAnimationFrame(() => splashEl.classList.add('gone')));
}
const endSplash = () => splashPlayed().then(hideSplash);
if (splashEl) splashEl.addEventListener('click', () => { splashDone = true; splashEl.classList.add('gone'); if (skipSplash) skipSplash(); });
// the loading line appears only if loading outlasts the animation, so a quick start shows just the animation
setTimeout(() => { if (!splashDone) $('splashMsg').classList.toggle('on', !!$('splashMsg').textContent); }, Math.max(0, splashUntil - performance.now()));

function showMsg(title, body) { msgEl.innerHTML = `<div><b></b><span></span></div>`; msgEl.querySelector('b').textContent = title; msgEl.querySelector('span').textContent = body || ''; msgEl.classList.add('on'); }
function hideMsg() { msgEl.classList.remove('on'); }
let toastTimer = 0;
function toast(msg) { toastEl.textContent = msg; toastEl.classList.add('on'); clearTimeout(toastTimer); toastTimer = setTimeout(() => toastEl.classList.remove('on'), 3500); }
// the strip says nothing beside the player's name unless something is wrong (a connection problem)
function setStatus(ok, text) { $('status').classList.toggle('bad', !ok); $('statusText').textContent = text || ''; }
function setGlow(colour) { if (colour) { stage.style.setProperty('--glow', colour); glow.classList.add('on'); } else glow.classList.remove('on'); }
function act(fn) { return Promise.resolve().then(fn).catch(e => toast(String(e && e.message || e))).finally(renderAll); }

let lastActive = Date.now();
const touch = () => { lastActive = Date.now(); };
['pointerdown', 'touchstart', 'wheel', 'keydown'].forEach(ev => addEventListener(ev, touch, { passive: true, capture: true }));
// which kind of pointer the screen sends (a touch screen can arrive as a mouse): once each, in diag.log
const seenPointers = new Set();
addEventListener('pointerdown', e => { if (!seenPointers.has(e.pointerType)) { seenPointers.add(e.pointerType); diag('pointer: ' + e.pointerType); } }, { passive: true, capture: true });

// a small menu by something held down: menu(anchorElement, title, [{ label, sub, run }])
const menuEl = document.createElement('div');
menuEl.id = 'holdMenu'; menuEl.setAttribute('role', 'menu'); stage.appendChild(menuEl);
let menuItems = [];
function menu(anchor, title, items) {
  menuItems = items;
  menuEl.innerHTML = '<p></p>' + items.map((_, i) => `<button role="menuitem" data-i="${i}"><b></b><span></span></button>`).join('');
  menuEl.querySelector('p').textContent = title || '';
  items.forEach((it, i) => { const b = menuEl.querySelector(`[data-i="${i}"]`); b.querySelector('b').textContent = it.label; b.querySelector('span').textContent = it.sub || ''; });
  menuEl.classList.add('on');
  const sr = stage.getBoundingClientRect(), r = anchor.getBoundingClientRect();
  const x = (r.left - sr.left) / scale, y = (r.top - sr.top) / scale, w = r.width / scale, h = r.height / scale;
  const mw = menuEl.offsetWidth, mh = menuEl.offsetHeight;
  let top = y - mh - 12; if (top < 16) top = Math.min(720 - mh - 16, y + h + 12);
  menuEl.style.left = Math.max(16, Math.min(2560 - mw - 16, x + w / 2 - mw / 2)) + 'px';
  menuEl.style.top = Math.max(16, top) + 'px';
}
menuEl.addEventListener('click', e => {
  const b = e.target.closest('[data-i]'); if (!b) return;
  menuEl.classList.remove('on'); touch();
  const it = menuItems[+b.dataset.i]; if (it) act(it.run);
});
addEventListener('pointerdown', e => { if (menuEl.classList.contains('on') && !e.target.closest('#holdMenu')) menuEl.classList.remove('on'); }, true);

const ctx = {
  stage, letters: $('letters'), backend: null, toast, touch, act, setGlow, menu, scale: () => scale,
  emptyText: sec => config.demo ? t('Nothing here') : t(sec.empty),
};

/* ---------- sections and views ---------- */
const views = new Map();      // section id -> view
let active = null;            // the section on screen
const viewOf = sec => views.get(sec.id);
const itemsOf = kind => { const s = sectionForKind(kind); const v = s && views.get(s.id); return v ? v.items : []; };
function makeBackend() {
  backend = config.demo ? DemoBackend : new MABackend(config);
  attachBackend(backend);
  attachAmp(() => backend && backend.queueId);
  backend.items = itemsOf;
  ctx.backend = backend;
}

function setSection(id) {
  const sec = visible().find(s => s.id === id); if (!sec || sec === active) return;
  if (active) viewOf(active).deactivate();
  active = sec;
  document.body.dataset.view = sec.view;
  document.querySelectorAll('#modes button').forEach(b => b.classList.toggle('on', b.dataset.m === id));
  viewOf(sec).activate();
  showStatus();
  updatePill();
}

// bottom right: which player, and how many things are in this section. Red while the player is offline.
// The player's name is a button: tap it to switch to another of the players this display may use.
function showStatus() {
  if (!active) return;
  const btn = $('playerBtn');
  btn.textContent = party.on ? (party.playerName || backend.label) : backend.label;
  btn.classList.toggle('one', party.on || !(backend.allowed && backend.allowed().length > 1));
  setStatus(player.online);
}
const pick = $('playerPick');
function showPicker() {
  const list = backend && backend.allowed ? backend.allowed() : [];
  pick.innerHTML = list.map(p => `<button role="menuitemradio" aria-checked="${p.id === backend.queueId}" data-player="${p.id.replace(/"/g, '&quot;')}" class="${p.id === backend.queueId ? 'on' : ''}${p.available ? '' : ' off'}">`
    + `<b></b><span></span></button>`).join('') || `<p>${esc(t('No players to choose from.'))}</p>`;
  [...pick.querySelectorAll('button')].forEach((el, i) => {
    el.querySelector('b').textContent = backend.nameOf(list[i]);
    el.querySelector('span').textContent = list[i].available ? (list[i].id === backend.queueId ? t('In use') : '') : t('Offline');
  });
  pick.classList.add('on');
}
$('playerBtn').addEventListener('click', () => { touch(); if (party.on) return; if (pick.classList.contains('on')) pick.classList.remove('on'); else showPicker(); });
pick.addEventListener('click', e => {
  const b = e.target.closest('[data-player]'); if (!b) return;
  pick.classList.remove('on');
  const id = b.dataset.player; if (id === backend.queueId) return;
  act(async () => { await backend.setPlayer(id); if (config.hasServer) await saveSettings({ player: id }); });
});
addEventListener('pointerdown', e => { if (pick.classList.contains('on') && !e.target.closest('#playerPick,#playerBtn')) pick.classList.remove('on'); }, true);
// the Sources page chose a Music activity linked to a player: the display goes to that player (if it may use it)
bus.on('usePlayer', id => {
  if (!backend || id === backend.queueId || party.on) return;
  const ok = backend.allowed ? backend.allowed() : [];
  if (!ok.some(p => p.id === id)) return;
  act(async () => { await backend.setPlayer(id); if (config.hasServer) await saveSettings({ player: id }); });
});

/* ---------- the now playing button ---------- */
function updatePill() {
  const it = player.item;
  // on the radio dial the dial itself shows the station
  if (!it || (active && active.kind === 'radio' && it.kind === 'radio')) { pill.hidden = true; pill.dataset.k = ''; return; }
  pill.hidden = false;
  // a radio station: what is on now, with its cover when the station sends one
  const st = it.kind === 'radio' && player.stream, art = st && st.imageURL;
  const pk = it.key + (st ? '|' + st.title + '|' + (st.imageURL || '') : '');
  if (pill.dataset.k !== pk) {
    const img = pill.querySelector('img'), sec = sectionForKind(it.kind), v = sec && views.get(sec.id);
    pill.dataset.k = pk;
    const gen = v && v.generatedCover ? v.generatedCover(it) : '', logo = backend.imageURL(it, 80) || gen;
    img.onerror = () => { img.onerror = null; img.src = art && img.src !== logo ? logo : gen; };
    img.src = art || logo;
    pill.querySelector('.np-t').textContent = st && st.title ? st.title : it.title;
    pill.querySelector('.np-a').textContent = st && st.title ? [st.artist, it.title].filter(Boolean).join(' · ') : it.artist || '';
    if (it.pal) pill.style.setProperty('--ia', stageAccent(it.pal));
  }
  pill.classList.toggle('playing', player.playing);
  // the quality Music Assistant reports for the stream (LQ / SQ / HQ / HR), as in its own player bar
  const qb = player.quality ? tierBadge(player.quality.min, player.quality.max) : '', qs = pill.querySelector('.np-q');
  if (qs.innerHTML !== qb) qs.innerHTML = qb;
  const sec = sectionForKind(it.kind);
  pill.classList.toggle('here', !!(sec && active === sec && viewOf(sec).open === viewOf(sec).playIdx?.()));
}
pill.addEventListener('click', () => {
  touch();
  const sec = player.item && sectionForKind(player.item.kind); if (!sec) return;
  setSection(sec.id); viewOf(sec).showPlaying();
});

/* ---------- keeping up with the player ---------- */
function renderAll() { if (active) viewOf(active).render(); updatePill(); }
bus.on('player', renderAll);
bus.on('time', () => { if (active) viewOf(active).renderTime(); });
bus.on('volume', () => { for (const v of views.values()) v.renderVolume(); });
bus.on('toast', toast);
bus.on('status', s => { if (s.ok) showStatus(); else setStatus(false, s.text); });
let wasOffline = false;
bus.on('online', ({ online, name }) => {
  showStatus();
  if (!views.size) return;   // still starting up: the status line says it
  if (!online) toast(t('{name} is offline. The shelves still work; playback comes back with the player.', { name }));
  else if (wasOffline) toast(t('{name} is back', { name }));
  wasOffline = !online;
});
bus.on('player-changed', ({ prev }) => {
  for (const v of views.values()) v.onPlayerChanged(prev);
  // something else started playing (from a phone, say): show it, unless you are in the middle of something
  const sec = player.item && sectionForKind(player.item.kind);
  if (!party.on && sec && active && sec !== active && Date.now() - lastActive > config.browseMs && !viewOf(active).isBrowsing()) {
    setSection(sec.id); viewOf(sec).showPlaying();
  }
  renderAll();
});

// a browsed item that is not played goes back after a while without a touch
setInterval(() => {
  if (!active || party.on) return;
  const v = viewOf(active);
  if (!v.isBrowsing()) return;
  const idle = Date.now() - lastActive;
  if (idle >= config.browseMs) {
    touch();
    const sec = player.item && sectionForKind(player.item.kind);
    if (sec) { if (sec !== active) { v.closeOpen?.(false); setSection(sec.id); } viewOf(sec).showPlaying(); }
    else { v.closeOpen?.(false); v.render(); }
  } else v.hint(Math.max(0, Math.ceil((config.browseMs - idle) / 1000)));
}, 1000);

$('modes').addEventListener('click', e => { const b = e.target.closest('button'); if (b) { touch(); if (room) room.hide(); if (sources) sources.hide(); setSection(b.dataset.m); } });
addEventListener('keydown', e => { if (active && !party.on) viewOf(active).key(e); });

/* ---------- keeping up with the library ---------- */
// MASS reads Music Assistant's library at start, then again whenever Music Assistant says it has finished a sync or
// something was added or removed, and once an hour in case it missed that. This only reads Music Assistant's own
// database: it never makes Music Assistant ask the services. Settings > Sections and the phone page can ask for it too.
// A section someone is using isn't changed under their fingers: it waits until the display has been left alone.
const RESCAN_MS = (+QP.get('rescan') || 3600) * 1000, IDLE_MS = (+QP.get('idle') || 15) * 1000;
let scanT = 0, scanning = null, lastScan = 0;
function scanSoon(ms = 10000) { clearTimeout(scanT); scanT = setTimeout(() => rescan(), ms); }
bus.on('library-changed', e => scanSoon(e && e.sync ? 5000 : 20000));
setInterval(() => { if (backend && views.size && Date.now() - lastScan >= RESCAN_MS) rescan(); }, 60000);
const libSig = list => list.map(a => [a.key, a.title, a.artist, a.total || '', a.image && (a.image.path || a.image.proxy_id) || ''].join('|')).sort().join('\n');
// returns { added, removed } for each section changed, or null for one that has to wait
// manual: asked for (the settings button), so it doesn't wait for the display to be left alone, only for browsing to end
async function rescan(manual = false) {
  if (scanning || !backend || !views.size) return scanning;
  scanning = (async () => {
    const results = await Promise.allSettled(SECTIONS.map(s => backend.loadLibrary(s.kind)));
    const out = { added: [], removed: 0, waiting: false, failed: results.some(r => r.status === 'rejected') };
    results.forEach((r, i) => {
      if (r.status !== 'fulfilled') return;
      const sec = SECTIONS[i], res = applyLibrary(sec, r.value, manual);
      if (!res) { out.waiting = true; return; }
      if (res.added) out.added.push([sec, res.added]);
      out.removed += res.removed;
    });
    lastScan = Date.now();
    if (out.added.length || out.removed) { const was = active && active.id; buildModes(); if (was) document.querySelectorAll('#modes button').forEach(b => b.classList.toggle('on', b.dataset.m === was)); if (active && !visible().includes(active)) applySettings(); }
    if (out.waiting) scanSoon(60000);
    if (panel) panel.refresh();
    return out;
  })().finally(() => { scanning = null; });
  return scanning;
}
function applyLibrary(sec, fresh, manual) {
  const v = viewOf(sec); if (!v) return { added: 0, removed: 0 };
  if (libSig(fresh) === libSig(v.items)) return { added: 0, removed: 0 };
  if (sec === active && !party.on && (v.isBrowsing() || (!manual && Date.now() - lastActive < IDLE_MS))) return null;
  // keep what MASS already knows about an item (its colours, its track list, its genre) unless it changed
  const old = new Map(v.items.map(a => [a.key, a]));
  const same = (o, n) => o.title === n.title && o.artist === n.artist && JSON.stringify(o.image) === JSON.stringify(n.image);
  const list = fresh.map(n => {
    const o = old.get(n.key); if (!o || !same(o, n)) return n;
    if (n.total != null && n.total !== o.total) { o.total = n.total; if (!isLoaded(o)) o.children = null; }   // a podcast with new episodes
    return o;
  });
  const keep = new Set(list.map(a => a.key)), added = list.filter(a => !old.has(a.key)).length, removed = v.items.filter(a => !keep.has(a.key)).length;
  // where the shelf was, so it stays there
  const playingOpen = v.open >= 0 && v.open === v.playIdx?.();
  let anchor = null, offset = 0;
  if (v.root && v.x && !playingOpen && v.items.length) {
    const left = v.root.scrollLeft; let i = 0; while (i + 1 < v.x.length && v.x[i + 1] <= left) i++;
    anchor = v.items[i] && v.items[i].key; offset = left - (v.x[i] || 0);
  }
  if (v.open >= 0) v.closeOpen?.(false);
  v.setItems(list);
  if (backend.loadGenres && v.refreshGlyphs && added) backend.loadGenres(sec.kind, v.items).then(c => { if (c) v.refreshGlyphs(); }).catch(() => {});
  if (sec === active) {
    if (playingOpen) v.showPlaying();
    else if (anchor && v.index && v.index.has(anchor) && v.x) v.root.scrollLeft = v.x[v.index.get(anchor)] + offset;
    if (v.activate && sec.view === 'dial') v.activate();
  }
  console.info(`Library: ${sec.label}: ${added} new, ${removed} gone`);
  return { added, removed };
}

/* ---------- party mode ---------- */
// while Music Assistant's Party plugin runs a party, MASS shows only the jukebox: no tabs, no settings, no
// timing out back to a shelf. It ends when guest access is switched off in Music Assistant (core/party.js).
bus.on('party', () => {
  const on = party.on && !!jukebox;
  $('partyTag').querySelector('span').textContent = t('Party') + (party.config && party.config.party_name ? ' · ' + party.config.party_name : '');
  if (on === (document.body.dataset.party === 'on')) { showStatus(); return; }
  document.body.dataset.party = on ? 'on' : '';
  menuEl.classList.remove('on'); pick.classList.remove('on');
  if (panel && panel.close) panel.close();
  if (on && room) room.hide();
  if (on && sources) sources.hide();
  if (on) { if (active) viewOf(active).deactivate(); jukebox.show(); setGlow(null); }
  else { jukebox.hide(); if (active) { viewOf(active).activate(); renderAll(); } }
  showStatus();
});

/* ---------- start-up ---------- */
// only sections that have something in them get a button (albums always, so there is a shelf to show)
// (and that aren't turned off in the settings; if everything would be hidden, albums stay)
const shown = s => !(config.settings && config.settings.sections && config.settings.sections[s.id] === false);
const visible = () => {
  const v = SECTIONS.filter(s => shown(s) && (s.id === 'albums' || viewOf(s).count > 0));
  return v.length ? v : SECTIONS.filter(s => s.id === 'albums');
};
function buildModes() {
  $('modes').innerHTML = visible().map(s => `<button data-m="${s.id}">${esc(t(s.label))}</button>`).join('');
}

async function boot() {
  await splashPlayed();
  if (!splashDone && splashEl) splashEl.classList.add('loading');   // the animation has played: the MASS logo while MASS loads
  if (!backend) {
    await loadSettings(); BUILD();   // (note the code this page has, before anything newer can arrive)
    await loadLanguage((config.settings && config.settings.lang) || config.lang);   // its language (lang/<code>.json), before any words
    for (const [sel, attr, text] of [['#nowpill', 'aria-label', mark('Show what is playing')], ['#playerBtn', 'aria-label', mark('Choose the player')],
      ['#playerPick', 'aria-label', mark('Players')], ['#partyTag span', '', mark('Party')]]) {   // the words in index.html
      const el = document.querySelector(sel); if (el) { if (attr) el.setAttribute(attr, t(text)); else el.textContent = t(text); }
    }
    // nothing set up yet: the QR code for the phone setup, until it is done
    if (config.firstRun) { await endSplash(); showFirstRun(stage); return; }
    makeBackend();
  }
  const how = config.demo ? t('Loading the demo library') : t('Connecting to Music Assistant…');
  if (splashDone) showMsg(t('Opening the shelf'), how);
  else splashSay(how);
  try { await backend.connect(); }
  catch (err) {
    const why = String(err && err.message || err);
    reportToServer({ players: [], status: { connected: false, error: why }, version: VERSION, build: BUILD() });
    await endSplash();
    showMsg(t("Can't reach Music Assistant"), why + '\n\n' + t('Trying again in a few seconds.') + (config.hasServer ? ' ' + t('(Hold the gear to change the setup.)') : ''));
    if (!panel && config.hasServer) panel = new SettingsPanel(stage, $('strip'), app);
    setTimeout(boot, 5000); return;
  }
  for (const sec of SECTIONS) loadSkinCSS(sec.skin);
  // load every section (in parallel); one failing section doesn't stop the others
  if (!splashDone) splashSay(t('Loading your library'));
  const results = await Promise.allSettled(SECTIONS.map(s => backend.loadLibrary(s.kind)));
  for (const sec of SECTIONS) if (!views.has(sec.id)) views.set(sec.id, new VIEWS[sec.view](sec, ctx));
  results.forEach((r, i) => {
    const sec = SECTIONS[i];
    if (r.status === 'rejected') console.warn('Could not load ' + sec.label + ':', r.reason);
    viewOf(sec).setItems(r.status === 'fulfilled' ? r.value : []);
  });
  // genre symbols on the spines follow once Music Assistant has said which items are in which genres
  for (const sec of SECTIONS) {
    const v = viewOf(sec);
    if (backend.loadGenres && v.refreshGlyphs && v.count)
      backend.loadGenres(sec.kind, v.items).then(changed => { if (changed) v.refreshGlyphs(); }).catch(e => console.warn('Genres:', e));
  }
  buildModes();
  hideMsg();
  hideSplash();
  const want = startSection();
  setSection(visible().some(s => s.id === want) ? want : 'albums');
  backend.start();
  lastScan = Date.now();
  if (!panel) panel = new SettingsPanel(stage, $('strip'), app);
  if (!jukebox) { loadSkinCSS('jukebox'); jukebox = new Jukebox(stage, ctx); startParty(backend); }
  if (!room && config.hasServer) { loadSkinCSS('wallplate'); room = new Room(stage, $('strip')); sources = new Sources(stage, $('strip'), room); }
  if (!sleeping) { sleeping = true; startSleep(stage); }
  report();
  whatsNew(stage);   // after an update to a new version: what changed, once
  if (config.hasServer && !followT) followT = setInterval(follow, 3000);
  wasOffline = !player.online;
  if (!player.online) toast(t('{name} is offline. The shelves still work; playback comes back with the player.', { name: backend.playerName }));
  openFromURL();
}

/* ---------- settings ---------- */
let panel = null, followT = 0, jukebox = null, room = null, sources = null, sleeping = false;
const app = {
  get backend() { return backend; }, views, toast, act, touch,
  applySettings,   // after the display's own settings change
  rescan, get lastScan() { return lastScan; },
};
// tell MASS's server which players there are and how the connection is, for the phone setup page
function report() {
  if (!backend || !config.hasServer) return;
  reportToServer({ players: (backend.players || []).map(p => ({ id: p.id, name: p.name, available: p.available, provider: p.provider })),
    status: { connected: true, player: backend.queueId, online: player.online, user: backend.user || null,
      server: (backend.info && backend.info.server_version) || null }, version: VERSION, build: BUILD() });
}
bus.on('players', () => { report(); if (panel) panel.refresh(); showStatus(); if (pick.classList.contains('on')) showPicker(); });
bus.on('online', () => report());
// sections and browse time take effect at once
function applySettings() {
  buildModes();
  if (room) room.update();
  if (sources) sources.update();
  checkParty();
  bus.emit('volume');   // a player's amp may have changed between Music Assistant and IR
  if (active && !visible().includes(active)) { const first = visible()[0]; if (active) viewOf(active).deactivate(); active = null; setSection(first.id); }
  else if (active) document.querySelectorAll('#modes button').forEach(b => b.classList.toggle('on', b.dataset.m === active.id));
}
// settings changed from the phone: follow them (a new Music Assistant connection means starting again)
async function follow() {
  let r; try { r = await serverRev(); } catch (e) { return; }
  // MASS itself was updated (or went back): start again on the new version's files
  if (r.version && r.version !== VERSION) { diag(`MASS changed from ${VERSION} to ${r.version}: reloading`); location.reload(); return; }
  // updated from a branch (dev): the version is the same, the code isn't
  if (r.build && BUILD() && r.build !== BUILD()) {
    let tried = null; try { tried = sessionStorage.getItem('mass-reloaded-for'); } catch { /* no storage: reload anyway */ }
    if (tried !== r.build) {   // (once for the same new code, so it can never go round and round)
      try { sessionStorage.setItem('mass-reloaded-for', r.build); } catch { /* fine */ }
      diag(`MASS changed from ${BUILD()} to ${r.build}: reloading`); location.reload(); return;
    }
  }
  const g = document.getElementById('gear'); if (g) g.classList.toggle('update', !!(r.update || r.restart));   // a newer MASS is out, or the Pi needs a restart
  const rev = r.rev;
  if (rev === config.settings.rev) return;
  const old = config.settings, oldScan = old.scanAt;
  let s; try { s = await fetch('api/settings', { cache: 'no-store' }).then(r => r.json()); } catch (e) { return; }
  if (s.ma.server !== old.ma.server || s.ma.token !== old.ma.token || (s.lang || 'en') !== (old.lang || 'en')) { location.reload(); return; }
  Object.assign(config.settings, s);
  if (s.scanAt && s.scanAt !== oldScan) rescan(true);   // "Scan for new items" on the phone
  if (!QP.has('browse')) config.browseMs = (s.browseSeconds || 30) * 1000;
  applySettings();
  // the player in use may no longer be allowed, or the phone chose another, or "This device" changed
  const ok = backend.allowed ? backend.allowed() : [];
  const want = s.player && ok.some(p => p.id === s.player) ? s.player : (ok.some(p => p.id === backend.queueId) ? backend.queueId : (ok[0] && ok[0].id));
  if (want && want !== backend.queueId) await act(() => backend.setPlayer(want));
  else if (backend.players) { const p = backend.players.find(x => x.id === backend.queueId); if (p) { backend.playerName = backend.nameOf(p); showStatus(); } }
  if (panel) panel.refresh();
  report();
}

function startSection() {
  if (QP.has('section')) return QP.get('section');
  for (const id of ['podcasts', 'audiobooks', 'radio']) if (QP.has(id)) return id;
  return 'albums';
}
function openFromURL() {
  const v = viewOf(active);
  const n = ['open', 'pod', 'book'].map(k => QP.get(k)).find(x => x != null);
  if (n != null && v.openItem) setTimeout(() => v.openItem(Math.min(v.count - 1, +n || 0)), 300);
  if (QP.has('tune') && v.tune) setTimeout(() => v.tune(Math.min(v.count - 1, +QP.get('tune') || 0)), 300);
}

// console helper: massDebug('all about eve') tests that item's artwork
window.massDebug = window.spineDebug = async q => {
  const all = [...views.values()].flatMap(v => v.items);
  const a = q ? all.find(x => norm(x.title + ' ' + x.artist).includes(norm(q))) : (player.item || all[0]);
  if (!a) return 'no matching item';
  const url = backend.imageURL(a, 600);
  const test = (u, cors) => new Promise(res => { const im = new Image(); if (cors) im.crossOrigin = 'anonymous'; const t0 = performance.now();
    im.onload = () => res('ok ' + im.naturalWidth + 'x' + im.naturalHeight + ' in ' + Math.round(performance.now() - t0) + 'ms'); im.onerror = () => res('failed'); im.src = u; });
  return { item: a.title, kind: a.kind, artist: a.artist, image: a.image, url, plainLoad: url ? await test(url, false) : 'no url', corsLoad: url ? await test(url, true) : 'no url' };
};
// for the automated tests
window.MASS = { player, views, config, party, rescan, get jukebox() { return jukebox; }, get room() { return room; }, get sources() { return sources; }, get active() { return active && active.id; }, get backend() { return backend; }, setSection, stop };

boot();
