// "What's new": once, after MASS has updated itself to a new version, a card says what changed in a few lines, with a
// QR code to the MASS community. A tap puts it away, and the display remembers which version it has shown (the server's
// settings.seen). It comes only after an update (the updater's record says this version came by an update, from an
// older one), never on a new install. It waits while a party is on. Nothing is fetched or tracked: the words come with
// the update, and are translated like the rest.

import { config, saveSettings, updateStatus } from './config.js';
import { VERSION } from './version.js';
import { esc } from './util.js';
import { t, mark } from './i18n.js';
import { party } from './party.js';
import { qrSVG } from '../views/settings.js';

// a few short lines a version, newest first; a version with none gets no card
export const WHATS_NEW = {
  '1.2.0': [
    mark('The Sources page: with WHARP, the room\'s TV and AV from this display'),
    mark('A clock, and the weather, on the sleeping screen'),
    mark('Six languages: choose one on the phone setup page'),
    mark('A Help tab: hold the gear for the community and for reporting a problem'),
  ],
};
const COMMUNITY = 'https://github.com/MrEcosse/MASS/discussions';

let el = null;

const num = v => String(v || '').split('.').map(n => parseInt(n, 10) || 0);
const newer = (a, b) => { const x = num(a), y = num(b); for (let i = 0; i < 3; i++) if (x[i] !== y[i]) return (x[i] || 0) > (y[i] || 0); return false; };
// the lines for every version after the one it updated from, up to this one, newest first (so an update from 1.1 to
// 1.2.1 still says what 1.2.0 brought, though 1.2.1 itself has none); at most six (exported for the tests)
export function linesFor(from) {
  return Object.keys(WHATS_NEW).filter(v => newer(v, from) && !newer(v, VERSION))
    .sort((a, b) => newer(a, b) ? -1 : 1).flatMap(v => WHATS_NEW[v]).slice(0, 6);
}

// should the card show now? (exported for the tests)
export function due(status, settings) {
  const last = status && status.last, lines = linesFor(last && last.from_version);
  if (!lines.length || (settings || {}).seen === VERSION) return false;
  return !!(last && (last.status === 'ok' || last.status === 'pending') && last.to_version === VERSION && last.from_version && last.from_version !== VERSION);
}

export async function whatsNew(stage) {
  if (!config.hasServer || el) return;
  let st; try { st = await updateStatus(); } catch { return; }
  if (!due(st, config.settings)) return;
  const show = () => {
    if (party.on) { setTimeout(show, 60000); return; }   // (not over a party: later)
    el = document.createElement('div'); el.id = 'whatsnew'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-label', t('What\'s new in MASS {version}', { version: VERSION }));
    el.innerHTML = `<div class="wn-card">
      <div class="wn-text"><h2>${esc(t('What\'s new in MASS {version}', { version: VERSION }))}</h2>
        <ul>${linesFor(st.last.from_version).map(l => `<li>${esc(t(l))}</li>`).join('')}</ul>
        <button class="wn-ok">${esc(t('Got it'))}</button></div>
      <div class="wn-qr"><div class="wn-code">${qrSVG(COMMUNITY, 200)}</div><p>${esc(t('Ideas and help: the MASS community'))}</p></div>
    </div>`;
    stage.appendChild(el);
    requestAnimationFrame(() => el.classList.add('on'));
    const done = () => {
      el.classList.remove('on'); setTimeout(() => { el.remove(); el = null; }, 400);
      saveSettings({ seen: VERSION }).catch(() => { /* shown again next time: harmless */ });
    };
    el.addEventListener('click', e => { if (e.target.closest('.wn-ok') || e.target === el) done(); });
  };
  setTimeout(show, 2500);   // (once the shelf has settled)
}
