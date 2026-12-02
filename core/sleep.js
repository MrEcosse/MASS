// Screen sleep: after a while without a touch the screen goes black, and (on a Pi's desktop) switches off. A touch
// wakes it; that first touch only wakes it, so nothing is pressed by accident in the dark.
//
// Set on the phone (settings.sleep): minutes (0 = never), awakePlaying (stay on while music plays), power (switch the
// screen off as well as black; serve.py does it with wlopm). ?sleep=<seconds> overrides the time, for trying it out.
// While asleep, music that starts (with awakePlaying) wakes it too, and a party never lets it sleep.

import { bus } from './bus.js';
import { config, QP, screenPower } from './config.js';
import { player } from './player.js';
import { party } from './party.js';

let lastTouch = Date.now(), asleep = false, el = null;

const opts = () => {
  const s = (config.settings && config.settings.sleep) || {};
  const ms = QP.has('sleep') ? +QP.get('sleep') * 1000 : (s.minutes || 0) * 60000;
  return { ms, awakePlaying: s.awakePlaying !== false, power: s.power !== false && config.hasServer };
};

function sleep() {
  if (asleep) return;
  asleep = true; document.body.dataset.asleep = 'on'; el.classList.add('on');
  bus.emit('sleep', true);
  // switch it off once it has faded to black
  if (opts().power) setTimeout(() => { if (asleep) screenPower(false).catch(() => {}); }, 1600);
}
export function wake() {
  lastTouch = Date.now();
  if (!asleep) return;
  asleep = false; delete document.body.dataset.asleep; el.classList.remove('on');
  if (opts().power) screenPower(true).catch(() => {});
  bus.emit('sleep', false);
}

export function startSleep(stage) {
  el = document.createElement('div'); el.id = 'sleep'; el.setAttribute('aria-hidden', 'true');
  (stage.parentNode || document.body).appendChild(el);
  // the touch that wakes it goes no further
  const swallow = e => { if (!asleep) return; e.preventDefault(); e.stopImmediatePropagation(); if (e.type === 'pointerdown') wake(); };
  ['pointerdown', 'pointerup', 'click', 'touchstart', 'touchend', 'contextmenu'].forEach(ev => addEventListener(ev, swallow, { capture: true, passive: false }));
  ['pointerdown', 'wheel', 'keydown'].forEach(ev => addEventListener(ev, () => { if (!asleep) lastTouch = Date.now(); }, { capture: true, passive: true }));
  // the screen may have been left off (MASS restarted while asleep): on at the start
  if (opts().power) screenPower(true).catch(() => {});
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
