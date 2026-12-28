// Volume and mute, whichever way the player's amp is controlled.
//
// Most players: through Music Assistant (its volume and mute, with the level and mute state it reports).
// A player whose amp only answers to infrared (or that goes through a WHARP remote): MASS's server (serve.py) calls the volume up, volume down and mute
// scripts chosen on the phone setup page, in Home Assistant. Then there is no level and no mute state to show,
// only presses to send.
//
// Pressing and holding ramps: one step at once, then repeats that get quicker. Only one call to Home Assistant
// is ever on its way (a script call returns when the script has finished); presses made meanwhile are saved up
// (at most MAX_PENDING) and sent one by one, and letting go forgets them, so the volume stops within a step
// instead of running on.
//
// Events on the bus: 'amp-step' (dir: 1 up, -1 down, 0 mute) each time a press is sent, for the views to show it.

import { bus } from './bus.js';
import { t } from './i18n.js';
import { config } from './config.js';
import { player, setMute } from './player.js';

const MAX_PENDING = 3;
let currentId = () => null;
export function attachAmp(getId) { currentId = getId; }

// the IR amp set up for a player, or null (Music Assistant does its volume). A player whose volume goes through the
// room's WHARP remote counts as one too: the server presses WHARP's volume_up, volume_down and mute keys for it.
export function ampOf(id = currentId()) {
  const s = config.settings, a = s && s.volume && id ? s.volume[id] : null;
  if (!config.hasServer || !a || !s.ha || !s.ha.tokenSet) return null;
  if (a.mode === 'wharp') return s.wharp && s.wharp.selector && s.wharp.script ? { mode: 'wharp', mute: true, steps: false } : null;
  return a.mode === 'ir' ? a : null;
}
export const irMode = () => !!ampOf();
export const hasIrMute = () => { const a = ampOf(); return !!(a && a.mute); };

/* ---------- presses to the IR amp ---------- */
let pending = 0, busy = false, lastError = 0;
export function step(dir) {
  if (!ampOf()) return;
  if (pending && Math.sign(pending) !== dir) pending = 0;      // changed direction: forget the others
  pending = Math.max(-MAX_PENDING, Math.min(MAX_PENDING, pending + dir));
  bus.emit('amp-step', dir);
  pump();
}
async function pump() {
  if (busy || !pending) return;
  // one press a call, so letting go stops at once; a script that repeats itself takes them all in one go
  const a = ampOf(), n = a && a.steps ? pending : Math.sign(pending);
  pending -= n; busy = true;
  try { await send(n > 0 ? 'up' : 'down', Math.abs(n)); }
  catch (e) { pending = 0; complain(e); }
  finally { busy = false; pump(); }
}
async function send(action, steps = 1) {
  const r = await fetch('api/amp', { method: 'POST', headers: { 'Content-Type': 'application/json' }, cache: 'no-store',
    body: JSON.stringify({ player: currentId(), action, steps }) });
  if (!r.ok) { const j = await r.json().catch(() => ({})); throw new Error(j.error || t('The amp did not answer')); }
}
function complain(e) {
  if (Date.now() - lastError < 5000) return;    // once, not for every press of a held key
  lastError = Date.now(); bus.emit('toast', String(e && e.message || e));
}

// press and hold: returns a function to call on letting go
const FIRST = 450, START = 260, FASTEST = 90;
export function ramp(dir) {
  step(dir);
  let gap = START, t = setTimeout(function again() { step(dir); gap = Math.max(FASTEST, gap * 0.85); t = setTimeout(again, gap); }, FIRST);
  return () => { clearTimeout(t); letGo(); };
}
// let go of a held key or lever: forget presses not yet sent
export function letGo() { pending = 0; }

// mute: Music Assistant's (which says whether it is muted), or the IR amp's toggle (which doesn't)
export function toggleMute() {
  const a = ampOf();
  if (!a) return setMute(!player.muted);
  if (!a.mute) throw new Error(t('No mute is set up for this amp'));
  bus.emit('amp-step', 0);
  return send('mute').catch(e => { complain(e); });
}
