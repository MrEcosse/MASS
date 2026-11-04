// Party mode: Music Assistant's Party plugin, shown as a jukebox.
//
// MASS doesn't run the party, it only shows it. The plugin hands out the guests' join link (shown as a
// QR code), says which player the party is on, and marks the songs guests asked for in that player's
// queue (party_guest) and pushed up the list (party_boosted). Guests do everything on their phones.
//
// The party is "on" while the plugin is installed and its guest access is switched on in Music
// Assistant (party/url returns a link). Switching guest access off ends it, and MASS goes back to the
// shelf. Without the plugin the commands don't exist and MASS never shows the jukebox.
// The display can also be told to ignore parties (the phone setup page): then MASS stays on the shelf.
//
// Events on the bus:
//   'party'        the party started or ended, or its link, player or settings changed
//   'party-queue'  what is playing or coming up at the party changed

import { bus } from './bus.js';
import { config, QP } from './config.js';

const CHECK_MS = (+QP.get('partyCheck') || 30) * 1000;   // how often to ask whether there is a party
const UP_NEXT = 6;

export const party = {
  on: false,
  url: null,          // the guests' join link
  playerId: null,     // the party's player (queue)
  config: {},         // the plugin's settings: party_name, qr_text, request_badge_color, boost_badge_color, mode...
  now: null,          // { id, title, artist, album, year, image, dur, guest, boosted }
  next: [],           // the songs coming up, the same shape, in order
  playing: false,
  elapsed: 0, at: 0,  // seconds into the song, as of performance.now() = at
  rate: 1,            // song seconds per real second (1; the demo's shortened songs run faster)
  playerName: '',
};
// seconds into the song now (counts on between updates, as Music Assistant expects clients to)
export const partyElapsed = () => party.playing ? party.elapsed + (performance.now() - party.at) / 1000 * party.rate : party.elapsed;

let backend = null, timer = 0, queueT = 0, busy = false;
const allowed = () => !(config.settings && config.settings.party === false);

export function startParty(b) {
  backend = b;
  if (!backend.partyState) return;
  check();
  clearInterval(timer); timer = setInterval(check, CHECK_MS);
  // the party's queue changing (a song starting, a guest's request): read it again, at most a few times a second
  bus.on('party-event', ev => {
    if (!party.on) return;
    if (ev && ev.time != null) { party.elapsed = ev.time; party.at = performance.now(); bus.emit('party-time'); return; }
    clearTimeout(queueT); queueT = setTimeout(readQueue, 250);
  });
}
// ask again now (after the settings changed, say)
export const checkParty = () => check();

async function check() {
  if (busy || !backend) return;
  busy = true;
  try {
    const s = allowed() ? await backend.partyState().catch(e => { console.warn('Party:', e); return null; }) : null;
    const was = party.on, on = !!(s && s.on && s.url);
    const changed = on !== was || (on && (s.url !== party.url || s.playerId !== party.playerId || JSON.stringify(s.config || {}) !== JSON.stringify(party.config)));
    party.on = on;
    if (on) { party.url = s.url; party.playerId = s.playerId || null; party.playerName = s.playerName || ''; party.config = s.config || {}; }
    else { party.url = null; party.playerId = null; party.now = null; party.next = []; }
    if (backend.watchParty) backend.watchParty(on ? party.playerId : null);
    if (changed) bus.emit('party');
    if (on) await readQueue();
  } finally { busy = false; }
}

async function readQueue() {
  if (!party.on || !party.playerId) { if (party.on) { party.now = null; party.next = []; bus.emit('party-queue'); } return; }
  let q;
  try { q = await backend.partyQueue(party.playerId, UP_NEXT); } catch (e) { console.warn('Party queue:', e); return; }
  if (!party.on || !q) return;
  party.now = q.now; party.next = q.next; party.playing = q.playing;
  party.elapsed = q.elapsed; party.rate = q.rate || 1; party.at = performance.now();
  bus.emit('party-queue');
}

// a queue item from Music Assistant, as the jukebox shows it (the item's own name is "Artist - Title": the title is the track's)
export function partySong(it, imageOf) {
  if (!it) return null;
  const mi = it.media_item || {}, ar = (mi.artists || []).map(a => typeof a === 'string' ? a : a && a.name).filter(Boolean);
  const alb = mi.album || {}, ex = it.extra_attributes || {};
  const image = it.image || mi.image || (mi.metadata && (mi.metadata.images || [])[0]) || alb.image || null;
  return { id: it.queue_item_id || it.uri || it.name, title: (mi.name ? mi.name + (mi.version ? ` (${mi.version})` : '') : it.name) || 'Untitled', artist: ar[0] || '', album: alb.name || '', year: alb.year || mi.year || null,
    image, dur: Math.round(it.duration || mi.duration || 0), guest: !!ex.party_guest, boosted: !!ex.party_boosted,
    url: imageOf ? imageOf({ image }, 256) : null };
}
