// Screen sleep: after a while without a touch the screen goes black, and (on a Pi's desktop) switches off. A touch
// wakes it; that first touch only wakes it, so nothing is pressed by accident in the dark.
//
// Set on the phone (settings.sleep): minutes (0 = never), awakePlaying (stay on while music plays), and mode: black;
// dim (black, and serve.py turns the screen's backlight right down over HDMI with ddcutil, where the screen allows it);
// or off (serve.py switches the screen off with wlopm; not for screens that switch their touch off with it).
// ?sleep=<seconds> overrides the time, for trying it out.
// With the screen switched off the desktop gives a touch to no window, so this page can't hear it: serve.py listens
// to the touch screen itself, switches the screen back on, and answers the page's GET api/screen/wait.
// While asleep, music that starts (with awakePlaying) wakes it too, and a party never lets it sleep. On the black (or
// dimmed) screen it can show the time and the weather: core/sleepface.js.

import { bus } from './bus.js';
import { config, QP, screenPower, screenWait, diag } from './config.js';
import { player } from './player.js';
import { party } from './party.js';
import { sleepFace } from './sleepface.js';

let lastTouch = Date.now(), asleep = false, el = null;

const opts = () => {
  const s = (config.settings && config.settings.sleep) || {};
  const ms = QP.has('sleep') ? +QP.get('sleep') * 1000 : (s.minutes || 0) * 60000;
  const mode = config.hasServer ? (s.mode || 'dim') : 'black';
  return { ms, awakePlaying: s.awakePlaying !== false, mode, server: mode !== 'black' };
};

function sleep() {
  if (asleep) return;
  asleep = true; document.body.dataset.asleep = 'on'; el.classList.add('on');
  sleepFace(el, true);   // the clock (and weather), if the phone asks for them
  bus.emit('sleep', true);
  // switch it off once it has faded to black, then wait for serve.py to hear a touch
  const { mode } = opts();
  if (mode !== 'black') setTimeout(async () => {
    if (!asleep) return;
    try {
      const r = await screenPower(false, mode);
      if (!r.ok) { diag('screen stays on while asleep: ' + r.error); return; }   // black only; a touch on the page wakes it
      if (mode !== 'off') return;   // dimmed: the screen is still on, so a touch on the page wakes it
      while (asleep) {
        const w = await screenWait().catch(() => null);
        if (w && w.awake) { wake(true); break; }
        if (!w) await new Promise(res => setTimeout(res, 2000));
      }
    } catch (e) { diag('screen sleep: ' + e.message); }
  }, 1600);
}
export function wake(byServer = false) {
  lastTouch = Date.now();
  if (!asleep) return;
  asleep = false; delete document.body.dataset.asleep; el.classList.remove('on');
  sleepFace(el, false);
  if (opts().server && !byServer) screenPower(true).catch(() => {});   // (serve.py has switched it on already when it heard the touch)
  bus.emit('sleep', false);
}

export function startSleep(stage) {
  el = document.createElement('div'); el.id = 'sleep'; el.setAttribute('aria-hidden', 'true');
  (stage.parentNode || document.body).appendChild(el);
  // the touch that wakes it goes no further
  const swallow = e => { if (!asleep) return; e.preventDefault(); e.stopImmediatePropagation(); if (e.type === 'pointerdown' || e.type === 'keydown') wake(); };
  ['pointerdown', 'pointerup', 'click', 'touchstart', 'touchend', 'contextmenu', 'keydown'].forEach(ev => addEventListener(ev, swallow, { capture: true, passive: false }));
  ['pointerdown', 'wheel', 'keydown'].forEach(ev => addEventListener(ev, () => { if (!asleep) lastTouch = Date.now(); }, { capture: true, passive: true }));
  // the screen may have been left off (MASS restarted while asleep): on at the start
  if (config.hasServer) screenPower(true).catch(() => {});
  let wasPlaying = player.playing;
  bus.on('player', () => {
    const o = opts();
    if (asleep && o.awakePlaying && player.playing && !wasPlaying) wake();   // music started (say from a phone): wake up
    wasPlaying = player.playing;
  });
  setInterval(() => {
    const o = opts();
    if (asleep || !o.ms) return;
    if (party.on || (o.awakePlaying && player.playing)) { lastTouch = Date.now(); return; }
    if (Date.now() - lastTouch >= o.ms) sleep();
  }, 1000);
}
export const isAsleep = () => asleep;
