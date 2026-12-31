// Settings on the display, and the first-run setup screen.
//
// The display only offers what is done by touch: which player to use, which sections to show, how long a
// browsed item stays out, clearing radio keys, and the QR code that opens the phone setup page (for anything
// that needs typing: the Music Assistant address and token, which players this display may use, the PIN).
// Opened by holding the gear in the bottom strip; locked by an optional PIN (set on the phone).

import { esc } from '../core/util.js';
import { config, saveSettings, newSetupCode, checkPin, settingsRev, updateStatus, updateAct, displayDetails, problemCode } from '../core/config.js';
import { setSetting } from '../core/settings.js';
import { player } from '../core/player.js';
import { SECTIONS } from '../sections/index.js';
import { VERSION } from '../core/version.js';
import qrcode from '../vendor/qrcode.js';
import { t as tr, mark, tn, locale } from '../core/i18n.js';   // (tr: t is a button in click())

const HOLD_MS = 700, IDLE_CLOSE_MS = 120000;
const E_ = k => esc(tr(k));
mark('Pi'); mark('PC');   // what the display calls the computer it runs on
const TABS = [['player', mark('Player')], ['sections', mark('Sections')], ['radio', mark('Radio keys')], ['phone', mark('Phone setup')], ['help', mark('Help')], ['about', mark('About')]];
const REPO = 'https://github.com/MrEcosse/MASS';

// which MASS this is: the version, and on a branch (dev) which build of it, by its date and commit
export function buildLabel() {
  const s = config.settings || {}, bi = s.buildInfo || {};
  if (!bi.branch) return VERSION;
  const d = bi.date ? new Date(bi.date) : null;
  const when = d && !isNaN(d) ? d.toLocaleString(locale(), { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) : '';
  return `${VERSION} · ${bi.branch}${when ? ' ' + when : ''}${s.build ? ' (' + String(s.build).slice(0, 7) + ')' : ''}`;
}

// the details a problem report starts with: what MASS, computer, browser and screen this is, and which parts are used.
// Nothing that identifies the home: no names, addresses, players, entities, tokens or accounts.
export function reportText(d, b) {
  // (kept short, as it travels in a QR code: a shorter address makes a coarser code, easier to scan off the screen)
  const ua = navigator.userAgent, br = (ua.match(/(Chrome|Firefox|Safari)\/(\d+)/) || []).slice(1).join(' ') || '?';
  const u = d.uses || {}, used = ['ha', 'room', 'wharp', 'pin'].filter(k => u[k]).map(k => ({ ha: 'HA', room: 'Room', wharp: 'WHARP', pin: 'PIN' })[k]);
  const cpu = (d.cpu || '').replace(/\((R|TM)\)|CPU|Processor|@/gi, '').replace(/\s+/g, ' ').trim();
  const lines = [
    `MASS ${d.version}${d.branch ? ` ${d.branch} ${(d.build || '').slice(0, 7)} ${d.date ? d.date.slice(5, 16).replace('T', ' ') : ''}` : ''}`,
    `${d.device}: ${[d.model, cpu].filter(Boolean).join(', ')} x${d.cores}`,
    `RAM ${d.memMB}MB, ${d.memFreeMB} free${d.diskFreeGB != null ? `; disk ${d.diskFreeGB}GB free` : ''}${d.tempC != null ? `; ${d.tempC}C` : ''}${d.uptimeH != null ? `; up ${d.uptimeH}h` : ''}`,
    `${d.os || '?'}; ${(d.kernel || '').split('-')[0]}`,
    `${br}; ${screen.width}x${screen.height}${innerWidth !== screen.width || innerHeight !== screen.height ? ` (window ${innerWidth}x${innerHeight})` : ''}`,
    `MA ${(b && b.info && b.info.server_version) || (config.demo ? 'demo' : '?')}`,
    `${used.join(', ') || 'Music only'}; ${u.players || 'all'} players; ${u.lang}; sleep ${u.sleep}`,
  ];
  return lines.join('\n');
}

// a QR code as an SVG (dark on light, with a quiet zone, as phone cameras like it)
export function qrSVG(text, px = 360, ecc = 'M') {
  const q = qrcode(0, ecc); q.addData(text); q.make();
  const n = q.getModuleCount(), m = 4, size = n + m * 2;
  let d = '';
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (q.isDark(y, x)) d += `M${x + m} ${y + m}h1v1h-1z`;
  return `<svg class="qr" viewBox="0 0 ${size} ${size}" width="${px}" height="${px}" shape-rendering="crispEdges" role="img" aria-label="${esc(tr('QR code'))}">
    <rect width="${size}" height="${size}" fill="#fff"/><path d="${d}" fill="#111"/></svg>`;
}

export class SettingsPanel {
  // app: { backend, views, toast, act, touch, applySettings }
  constructor(stage, strip, app) {
    this.app = app; this.tab = 'player'; this.openNow = false;
    this.root = document.createElement('div');
    this.root.id = 'settings'; this.root.className = 'st'; this.root.setAttribute('role', 'dialog'); this.root.setAttribute('aria-label', tr('Settings'));
    stage.appendChild(this.root);
    // the gear: held down for a moment, so a passing elbow doesn't open it
    const gear = this.gear = document.createElement('button');
    gear.id = 'gear'; gear.setAttribute('aria-label', tr('Settings (hold)'));
    gear.innerHTML = '<svg viewBox="0 0 24 24"><path d="M12 8.5a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7zm8.2 4.7.1-1.2-.1-1.2 2-1.6-2-3.4-2.4 1a8 8 0 0 0-2-1.2L15.4 3h-4l-.4 2.6a8 8 0 0 0-2 1.2l-2.4-1-2 3.4 2 1.6-.1 1.2.1 1.2-2 1.6 2 3.4 2.4-1a8 8 0 0 0 2 1.2l.4 2.6h4l.4-2.6a8 8 0 0 0 2-1.2l2.4 1 2-3.4z"/></svg><i></i>';
    strip.querySelector('#status').prepend(gear);
    let t = 0, held = false;
    const down = e => { e.preventDefault(); held = false; gear.classList.add('holding'); t = setTimeout(() => { held = true; gear.classList.remove('holding'); this.open(); }, HOLD_MS); };
    const up = () => { clearTimeout(t); if (gear.classList.contains('holding') && !held) app.toast(tr('Hold the gear to open the settings')); gear.classList.remove('holding'); };
    gear.addEventListener('pointerdown', down);
    gear.addEventListener('pointerup', up); gear.addEventListener('pointerleave', () => { clearTimeout(t); gear.classList.remove('holding'); });
    gear.addEventListener('contextmenu', e => e.preventDefault());
    this.root.addEventListener('click', e => this.click(e));
    this.root.addEventListener('pointerdown', () => { this.lastTouch = Date.now(); });
    setInterval(() => { if (this.openNow && Date.now() - this.lastTouch > IDLE_CLOSE_MS) this.close(); }, 5000);
  }

  /* ---------- opening (with the PIN, when one is set) ---------- */
  open() {
    this.lastTouch = Date.now();
    if (config.hasServer && config.settings && config.settings.pinSet) this.showPin();
    else this.show();
  }
  showPin() {
    this.pin = '';
    this.root.innerHTML = `<div class="st-pin"><h2>${esc(tr('Enter the PIN'))}</h2><div class="st-dots"></div>
      <div class="st-pad">${[1, 2, 3, 4, 5, 6, 7, 8, 9].map(n => `<button data-d="${n}">${n}</button>`).join('')}<button data-d="back" aria-label="${esc(tr('Delete'))}">⌫</button><button data-d="0">0</button><button data-d="ok">${esc(tr('OK'))}</button></div>
      <button class="st-x" data-act="close">${esc(tr('Cancel'))}</button>
      <p class="st-note">${tr('Forgotten it? Run {command} on the {device}.', { command: '<code>python3 serve.py --reset-pin</code>', device: esc(tr((config.settings && config.settings.device) || 'Pi')) })}</p></div>`;
    this.root.classList.add('on'); this.openNow = true; this.dots();
  }
  dots() { const d = this.root.querySelector('.st-dots'); if (d) d.innerHTML = Array.from({ length: Math.max(4, this.pin.length) }, (_, i) => `<i class="${i < this.pin.length ? 'on' : ''}"></i>`).join(''); }
  async tryPin() {
    const ok = await checkPin(this.pin).catch(() => false);
    if (ok) this.show();
    else { this.pin = ''; this.dots(); const p = this.root.querySelector('.st-pin'); p.classList.remove('shake'); void p.offsetWidth; p.classList.add('shake'); }
  }
  show() {
    this.root.innerHTML = `<nav class="st-nav"><img class="st-logo" src="assets/mass-logo-wide.svg" alt="MASS"><h2>${esc(tr('Settings'))}</h2>
      ${TABS.map(([id, label]) => `<button data-tab="${id}">${esc(tr(label))}</button>`).join('')}
      <button class="st-x" data-act="close">${esc(tr('Close'))}</button></nav><section class="st-body"></section>`;
    this.root.classList.add('on'); this.openNow = true;
    this.render();
  }
  close() {
    this.root.classList.remove('on'); this.openNow = false;
    clearTimeout(this.codeT);
    setTimeout(() => { if (!this.openNow) this.root.innerHTML = ''; }, 400);
  }

  /* ---------- the tabs ---------- */
  render() {
    if (!this.openNow || !this.root.querySelector('.st-body')) return;
    this.root.querySelectorAll('[data-tab]').forEach(b => b.classList.toggle('on', b.dataset.tab === this.tab));
    const body = this.root.querySelector('.st-body');
    body.innerHTML = this['tab_' + this.tab]();
    if (this.tab === 'phone') this.loadCode();
    if (this.tab === 'about') this.loadUpdate();
    if (this.tab === 'help') this.loadHelp();
  }
  // MASS's own updates, on the About tab (updates.py): what's new, update on a tap, go back
  async loadUpdate(u) {
    const box = this.root.querySelector('.st-upd'); if (!box || !config.hasServer) { if (box) box.remove(); return; }
    try { u = u || await updateStatus(); } catch (e) { box.innerHTML = `<h3>${esc(tr('Updates'))}</h3><p class="st-upd-state warn">${esc(e.message)}</p>`; return; }
    this.upd = u;
    const when = t => { const d = new Date(t * 1000), now = new Date();
      const hm = d.toLocaleTimeString(locale(), { hour: '2-digit', minute: '2-digit' });
      return d.toDateString() === now.toDateString() ? tr('today at {time}', { time: hm }) : tr('{date} at {time}', { date: d.toLocaleDateString(locale(), { day: 'numeric', month: 'short' }), time: hm }); };
    let state, sub = '', btns = '', notes = '';
    if (u.busy) { state = tr('Updating MASS…'); sub = tr('The display starts again by itself.'); }
    else if (u.branch) {   // a test copy following dev: Update brings it up to date with that branch
      const p = u.pull || {}, b = esc(u.branch);
      if (p.behind) {
        state = tn(p.behind, '{n} new change on {branch}', '{n} new changes on {branch}', { branch: b });
        notes = p.changes && p.changes.length ? `<pre class="st-notes">${p.changes.map(c => '- ' + esc(c)).join('\n')}</pre>` : '';
        if (p.dirty || p.ahead) sub = tr('This copy has changes of its own, so update it with git pull.');
        else { btns += `<button class="st-btn" data-up="pull">${tr('Update from {branch}', { branch: b })}</button>`; sub = tr('A test copy: it tries the new code first, and you can go back.'); }
      } else { state = tr('Following {branch}', { branch: b }); sub = u.checked ? tr('Up to date with {branch} (checked {when}).', { branch: b, when: when(u.checked) }) : tr('A test copy, following the latest work, not the releases.'); }
      if (!u.busy) btns += `<button class="st-btn quiet" data-up="follow" data-branch="main" data-confirm="${esc(tr('Tap again to go back'))}">${esc(tr('Back to the releases'))}</button>`;
    }
    else if (u.available) {
      const L = u.latest;
      state = tr('MASS {version} is available', { version: esc(L.version) });
      notes = L.notes ? `<pre class="st-notes">${esc(L.notes)}</pre>` : '';
      if (u.canUpdate) { btns += `<button class="st-btn" data-up="update">${tr('Update to {version}', { version: esc(L.version) })}</button>`;
        sub = tr("It tries the new version first. If it doesn't work, MASS stays as it is or goes back by itself."); }
      else sub = tr("This copy of MASS wasn't installed with git, so update it by hand (see the README).");
    } else if (!u.check) { state = tr('Checking is off'); sub = tr('Turn on Check for updates in the phone setup, or check now.'); }
    else if (u.error) state = tr("Couldn't check");
    else if (u.checked) { state = tr('Up to date'); sub = tr('Checked {when}.', { when: when(u.checked) }); }
    else { state = tr('Not checked yet'); }
    if (!u.busy) btns += `<button class="st-btn quiet" data-up="check">${esc(tr('Check now'))}</button>`;
    if (u.back && !u.busy) btns += `<button class="st-btn quiet" data-up="back">${u.back === 'before the update' ? E_('Go back') : tr('Go back to {version}', { version: esc(u.back) })}</button>`;
    let warn = '';
    if (u.last && u.last.reason && ['failed', 'rolled-back'].includes(u.last.status)) warn += `<p class="st-note warn">${esc(u.last.reason)}</p>`;
    if (u.error && !u.busy) warn += `<p class="st-note warn">${esc(u.error)}</p>`;
    box.innerHTML = `<h3>${esc(tr('Updates'))}</h3><p class="st-upd-state">${state}</p>${sub ? `<p class="st-note">${sub}</p>` : ''}
      ${notes}${btns ? `<div class="st-upd-btns">${btns}</div>` : ''}${warn}${this.systemPart(u.system, u.auto || {})}`;
    clearTimeout(this.sysTimer);
    if (u.system && u.system.running) this.sysTimer = setTimeout(() => { if (this.root.querySelector('.st-upd')) this.loadUpdate(); }, 4000);
  }
  // Raspberry Pi OS and the music player (pi/mass-system, started by MASS's server): a line each, and a restart if needed
  systemPart(sy, auto) {
    if (!sy || !sy.installed) return '';
    const run = sy.running, os = sy.os || {}, sp = sy.sendspin, DEV = esc(tr(sy.device || 'Pi'));
    const line = (name, text, btn = '') => `<div class="st-sys"><b>${name}</b><span>${text}</span>${btn}</div>`;
    let osText, osBtn = '';
    if (run === 'reboot') return `<div class="st-syss">${line(tr('Restarting the {device}…', { device: DEV }), tr('MASS is back in about a minute'))}</div>`;
    if (run === 'upgrade') osText = `<em class="warn">${tr("Installing updates… don't switch the {device} off", { device: DEV })}</em>`;
    else if (run === 'check') osText = tr('Looking for updates…');
    else if (os.error) osText = `<em class="warn">${esc(tr("Couldn't look for updates"))}</em>`;
    else if (os.count) { osText = tn(os.count, '{n} update available', '{n} updates available'); osBtn = `<button class="st-btn quiet" data-up="os-upgrade" data-confirm="${E_('Tap again to install')}">${esc(tr('Install'))}</button>`; }
    else osText = sy.checked ? tr('Up to date') : tr('Not checked yet');
    let h = line(esc(sy.osName || 'Raspberry Pi OS'), osText + (auto.os ? ' · ' + tr('automatic') : ''), osBtn);
    if (sp) {
      const newer = sp.latest && sp.installed && sp.latest !== sp.installed;
      const spText = run === 'sendspin' ? tr('Updating…') : newer ? tr('Sendspin {version} available', { version: esc(sp.latest) }) : sp.latest ? tr('Sendspin {version}, up to date', { version: esc(sp.installed || '?') }) : 'Sendspin ' + esc(sp.installed || '?');
      h += line(esc(tr('Music player')), spText + (auto.sendspin ? ' · ' + tr('automatic') : ''), newer && !run ? `<button class="st-btn quiet" data-up="player-update">${esc(tr('Update'))}</button>` : '');
    }
    if (sy.reboot && !run) h += line(esc(tr('Restart needed')), esc(tr('for some updates to take effect')), `<button class="st-btn" data-up="reboot" data-confirm="${esc(tr('Tap again to restart'))}">${tr('Restart the {device}', { device: DEV })}</button>`);
    else if (sy.last && sy.last.message && !sy.last.ok && !run) h += `<p class="st-note warn">${esc(sy.last.message)}</p>`;
    return `<div class="st-syss">${h}</div>`;
  }
  needsServer() {
    return `<p class="st-note big">${tr("These settings are kept by MASS's server. Start MASS with {command} (instead of {other}) to change them here and from a phone.", { command: '<code>python3 serve.py</code>', other: '<code>python3 -m http.server</code>' })}</p>`;
  }

  tab_player() {
    const b = this.app.backend, list = b.allowed ? b.allowed() : [];
    const cards = list.map(p => {
      const cur = p.id === b.queueId, me = config.settings && config.settings.players && config.settings.players.thisDevice === p.id;
      return `<button class="st-pl${cur ? ' on' : ''}${p.available ? '' : ' off'}" data-player="${esc(p.id)}">
        <b>${esc(b.nameOf(p))}</b><span>${me ? esc(p.name) + ' · ' : ''}${esc(p.provider || '')}${p.available ? '' : ' · ' + esc(tr('offline'))}</span>${cur ? `<em>${esc(tr('In use'))}</em>` : ''}</button>`;
    }).join('');
    return `<h3>${esc(tr('Which player this display controls'))}</h3>
      <div class="st-grid">${cards || `<p class="st-note">${esc(tr('No players to choose from.'))}</p>`}</div>
      <p class="st-note">${esc((config.hasServer ? tr('Which players appear here is set in the phone setup.') + ' ' : '') + tr('Playing music carries on on the old player; this display then shows and controls the new one.'))}</p>`;
  }

  tab_sections() {
    if (!config.hasServer) return this.needsServer();
    const on = id => !(config.settings.sections && config.settings.sections[id] === false);
    const rows = SECTIONS.map(s => {
      const v = this.app.views.get(s.id), n = v ? v.count : 0;
      return `<button class="st-row" data-section="${s.id}"><span><b>${esc(tr(s.label))}</b><small>${esc(tr('{n} {items}', { n, items: tr(s.noun) }) + (n ? '' : ' · ' + tr('hidden while empty')))}</small></span><i class="st-sw${on(s.id) ? ' on' : ''}"></i></button>`;
    }).join('');
    const b = config.settings.browseSeconds || 30;
    return `<div class="st-cols"><div><h3>${esc(tr('Sections in the bottom strip'))}</h3>${rows}</div>
      <div><h3>${esc(tr('A browsed item goes back after'))}</h3><div class="st-chips">${[15, 30, 60, 120, 300].map(x => `<button data-browse="${x}" class="${x === b ? 'on' : ''}">${esc(x < 60 ? tr('{n} s', { n: x }) : tr('{n} min', { n: x / 60 }))}</button>`).join('')}</div>
      <p class="st-note">${esc(tr('How long something you opened but didn\'t play stays out before the display goes back to what is playing.'))}</p>
      <h3 style="margin-top:34px">${esc(tr('Your library'))}</h3><button class="st-btn" data-scan="1">${esc(tr('Scan for new items'))}</button>
      <p class="st-note">${esc(tr('MASS looks for new albums, playlists, shows, books and stations by itself whenever Music Assistant finishes a sync, and every hour.') + (this.app.lastScan ? ' ' + tr('Last looked at {time}.', { time: new Date(this.app.lastScan).toTimeString().slice(0, 5) }) : ''))}</p></div></div>`;
  }

  tab_radio() {
    const v = this.app.views.get('radio');
    if (!v || !v.slots) return `<p class="st-note">${esc(tr('No radio stations.'))}</p>`;
    const rows = v.slots.map((sl, n) => {
      const i = v.slotIdx(n), name = i >= 0 ? v.items[i].title : '';
      return `<div class="st-row"><span><b>${esc(tr('Key {n}', { n: n + 1 }))}</b><small>${esc(name || tr('Empty'))}</small></span>${name ? `<button class="st-btn" data-clear="${n}">${esc(tr('Clear'))}</button>` : ''}</div>`;
    }).join('');
    return `<div class="st-cols"><div><h3>${esc(tr('Radio preset keys'))}</h3>${rows}</div>
      <div><h3>${esc(tr('Saving a station'))}</h3><p class="st-note">${esc(tr('Tune to a station on the radio, then hold a key down for a moment.'))}</p>
      <button class="st-btn" data-clear="all">${esc(tr('Clear all keys'))}</button></div></div>`;
  }

  tab_phone() {
    if (!config.hasServer) return this.needsServer();
    return `<div class="st-phone"><div class="st-qr"></div><div><h3>${esc(tr('Set up on your phone'))}</h3>
      <ol><li>${esc(tr('Join the same Wi-Fi as this display.'))}</li><li>${esc(tr('Scan the code with the camera.'))}</li>
      <li>${esc(tr('Paste your Music Assistant address and token, choose the players this display may use, and set a PIN if you like.'))}</li></ol>
      <p class="st-url"></p><p class="st-note">${esc(tr('The code works for 30 minutes, and only from your network.'))}</p></div></div>`;
  }
  async loadCode() {
    clearTimeout(this.codeT);
    try {
      const c = await newSetupCode();
      const box = this.root.querySelector('.st-qr'); if (!box) return;
      box.innerHTML = qrSVG(c.url, 380);
      this.root.querySelector('.st-url').textContent = c.url;
      this.codeT = setTimeout(() => { if (this.openNow && this.tab === 'phone') this.loadCode(); }, 25 * 60000);
    } catch (e) { const box = this.root.querySelector('.st-qr'); if (box) box.textContent = tr('Could not make a code: {why}', { why: e.message }); }
  }

  tab_about() {
    const b = this.app.backend, s = config.settings;
    const rows = [
      ['MASS', buildLabel()],
      ['Music Assistant', config.demo ? tr('Demo library') : config.server || tr('Not set')],
      [tr('Player'), (b.playerName || '—') + (player.online ? '' : ' (' + tr('offline') + ')')],
      [tr('Settings kept'), config.hasServer ? tr('On this {device} (settings.json)', { device: tr((config.settings && config.settings.device) || 'Pi') }) : tr('In config.js (start MASS with serve.py to change them here)')],
      [tr('PIN'), config.hasServer ? (s && s.pinSet ? tr('On (change it in the phone setup)') : tr('Off (set one in the phone setup)')) : '—'],
    ];
    return `<div class="st-aboutbox"><img class="st-biglogo" src="assets/mass-logo.svg" alt="MASS: Music Assistant Shelf Selector">
      <div class="st-aboutcols"><div><h3>${esc(tr('About this display'))}</h3><dl class="st-about">${rows.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join('')}</dl>
      <p class="st-note">${esc(tr('MASS is digital produce from Beyond the Veg.'))}<br>${esc(tr('Free software under the GNU AGPL 3.0: the source is at {url}.', { url: 'github.com/MrEcosse/MASS' }))}</p></div><div class="st-upd"></div></div></div>`;
  }

  // Help: where to ask and report, as QR codes for the phone, and the details a report starts with (shown here too, so
  // it's plain what the code shares)
  tab_help() {
    const card = (id, title, sub) => `<div class="st-helpcard"><div class="st-hqr" data-qr="${id}"></div><h3>${esc(title)}</h3><p class="st-note">${esc(sub)}</p></div>`;
    return `<div class="st-help">
      ${card('community', tr('Community'), tr('Questions, ideas and setups: the MASS discussions on GitHub'))}
      ${card('issues', tr('Problems'), tr('Known problems, and what is being fixed'))}
      ${config.hasServer ? card('report', tr('Report a problem'), tr('Opens a page on your phone with this display\'s details to copy into a new report')) : ''}
      ${config.hasServer ? `<div class="st-details"><h3>${esc(tr('What the report includes'))}</h3><pre class="st-pre">…</pre>
        <p class="st-note">${esc(tr('No names, addresses, players, accounts or tokens. You can change it before sending.'))}</p></div>` : ''}
    </div>`;
  }
  async loadHelp() {
    const put = (id, url) => { const el = this.root.querySelector(`[data-qr="${id}"]`); if (el) el.innerHTML = qrSVG(url, el.offsetWidth || 300); };
    put('community', REPO + '/discussions'); put('issues', REPO + '/issues');
    if (!config.hasServer) return;
    try {
      const text = reportText(await displayDetails(), this.app.backend), enc = encodeURIComponent;
      if (this.tab !== 'help') return;
      this.root.querySelector('.st-pre').textContent = text;
      // the bug report form, with its fields filled in from the address (GitHub does that by the fields' ids, in a
      // browser; the GitHub app tends to drop them, so the phone's page also has the details to copy)
      const ma = (this.app.backend && this.app.backend.info && this.app.backend.info.server_version) || '';
      const form = `${REPO}/issues/new?template=bug_report.yml&mass=${enc(buildLabel())}${ma ? '&ma=' + enc(ma) : ''}&display=${enc(text)}`;
      // the QR code opens a page on this display's server, on the phone (over the home network, like the phone setup):
      // the details to copy, and the form. (A short address, so a coarse code, easy to scan)
      const c = await problemCode(text, form);
      if (this.tab === 'help') put('report', c.url);
    } catch (e) { const p = this.root.querySelector('.st-pre'); if (p) p.textContent = tr('Could not make a code: {why}', { why: e.message }); }
  }

  /* ---------- touches ---------- */
  // The developer option, as on an Android phone: tap the big logo on About seven times to be asked about following dev
  logoTap() {
    if (this.tab !== 'about' || !config.hasServer) return;
    const now = Date.now(), NEED = 7;
    this.devTaps = now - (this.devAt || 0) < 1500 ? (this.devTaps || 0) + 1 : 1; this.devAt = now;
    const u = this.upd || {}, left = NEED - this.devTaps;
    if (left > 0) { if (this.devTaps >= 3) this.app.toast(tn(left, '{n} more tap for the developer option', '{n} more taps for the developer option')); return; }
    this.devTaps = 0;
    if (u.branch) return this.app.toast(tr('This display already follows {branch}', { branch: u.branch }));
    if (u.busy) return this.app.toast(tr('MASS is updating'));
    if (!u.canUpdate) return this.app.toast(tr("This copy of MASS wasn't installed with git, so it can't follow dev"));
    const box = this.root.querySelector('.st-upd'); if (!box) return;
    box.innerHTML = `<h3>${E_('Follow the dev branch?')}</h3>
      <p class="st-note warn"><b>${E_('Experimental.')}</b> ${E_('dev is where new work is tried out before it is released. Things may break or not work, and it can change several times a day.')}</p>
      <p class="st-note">${E_("This display then follows dev instead of the releases, and doesn't update overnight: you update it here, with Update from dev. MASS tries it first, and goes back by itself if it doesn't start. Come back with Back to the releases, here, at any time.")}</p>
      <div class="st-upd-btns"><button class="st-btn" data-up="follow" data-branch="dev" data-confirm="${E_('Tap again to follow dev')}">${E_('Follow dev')}</button>
        <button class="st-btn quiet" data-up="cancel">${E_('Cancel')}</button></div>`;
  }

  async click(e) {
    if (e.target.closest('.st-aboutbox .st-biglogo')) return this.logoTap();
    const t = e.target.closest('button'); if (!t) return;
    const app = this.app; this.lastTouch = Date.now();
    if (t.dataset.d) {
      const d = t.dataset.d;
      if (d === 'back') this.pin = this.pin.slice(0, -1);
      else if (d === 'ok') return this.tryPin();
      else if (this.pin.length < 8) this.pin += d;
      this.dots();
      return;
    }
    if (t.dataset.act === 'close') return this.close();
    if (t.dataset.up) {   // update, go back, check now; the Pi's own: install, update the player, restart
      if (t.dataset.confirm && !t.classList.contains('armed')) {   // a second tap, for what can't be undone
        t.classList.add('armed'); t.dataset.was = t.textContent; t.textContent = t.dataset.confirm;
        setTimeout(() => { if (t.isConnected) { t.classList.remove('armed'); t.textContent = t.dataset.was; } }, 4000);
        return;
      }
      const box = this.root.querySelector('.st-upd');
      if (t.dataset.up === 'cancel') return this.loadUpdate(this.upd);
      if (box && ['update', 'back', 'pull', 'follow'].includes(t.dataset.up)) box.innerHTML = `<p class="st-note big">${E_('Updating MASS… the display starts again by itself.')}</p>`;
      let u; try { u = await updateAct(t.dataset.up, t.dataset.branch ? { branch: t.dataset.branch } : undefined); } catch (err) { app.toast(err.message); return this.loadUpdate(); }
      if (u.error) app.toast(u.error);
      return this.loadUpdate(u);
    }
    if (t.dataset.tab) { this.tab = t.dataset.tab; return this.render(); }
    if (t.dataset.player) {
      const id = t.dataset.player;
      await app.act(async () => {
        await app.backend.setPlayer(id);
        if (config.hasServer) await saveSettings({ player: id });
      });
      return this.render();
    }
    if (t.dataset.section) {
      const id = t.dataset.section, cur = Object.assign({}, config.settings.sections);
      cur[id] = cur[id] === false;
      if (SECTIONS.every(s => cur[s.id] === false)) { app.toast(tr('At least one section stays on')); return; }
      await app.act(() => saveSettings({ sections: cur }));
      app.applySettings(); return this.render();
    }
    if (t.dataset.browse) {
      await app.act(() => saveSettings({ browseSeconds: +t.dataset.browse }));
      app.applySettings(); return this.render();
    }
    if (t.dataset.scan) {
      t.disabled = true; t.textContent = tr('Scanning…');
      const r = await app.rescan(true).catch(e => { app.toast(String(e.message || e)); return null; });
      if (r) app.toast(r.added.length ? tr('New: {list}', { list: r.added.map(([s, n]) => tr('{n} {items}', { n, items: tr(s.noun) })).join(', ') })
        : r.waiting ? tr('Found changes: they appear when you finish browsing') : r.removed ? tr('Some items were removed') : r.failed ? tr("Couldn't read the whole library: try again") : tr('Nothing new'));
      return this.render();
    }
    if (t.dataset.clear) {
      const v = app.views.get('radio');
      if (t.dataset.clear === 'all') v.slots = v.slots.map(() => null); else v.slots[+t.dataset.clear] = null;
      setSetting('radio.presets', v.slots); v.renderKeys();
      return this.render();
    }
  }

  // something changed elsewhere (a player came or went, the phone saved settings): redraw if open
  refresh() { if (this.openNow && this.root.querySelector('.st-body') && this.tab !== 'phone') this.render(); }
}

// First start with nothing set up: a full-screen QR code for the phone setup. Reloads once it's done.
export async function showFirstRun(stage) {
  const el = document.createElement('div');
  el.className = 'st on first';
  el.innerHTML = `<div class="st-phone"><img class="st-biglogo" src="assets/mass-logo.svg" alt="MASS: Music Assistant Shelf Selector"><div class="st-qr"></div><div>
    <h1>${E_('Set up MASS')}</h1>
    <ol><li>${E_('On your phone, join the same Wi-Fi as this display.')}</li><li>${E_('Scan the code with the camera.')}</li>
    <li>${E_("Paste your Music Assistant address and token. This display carries on by itself when it's done.")}</li></ol>
    <p class="st-url"></p><p class="st-note">${E_('The code works for 30 minutes and is replaced before then. Only devices on your network can use it.')}</p></div></div>`;
  stage.appendChild(el);
  const code = async () => {
    try { const c = await newSetupCode(); el.querySelector('.st-qr').innerHTML = qrSVG(c.url, 440); el.querySelector('.st-url').textContent = c.url; }
    catch (e) { el.querySelector('.st-url').textContent = tr('Could not make a setup code: {why}', { why: e.message }); }
  };
  await code();
  setInterval(code, 25 * 60000);
  const rev0 = config.settings.rev;
  setInterval(async () => {
    try {
      const r = await settingsRev();
      if (r !== rev0) { const s = await fetch('api/settings', { cache: 'no-store' }).then(x => x.json()); if (s.configured) location.reload(); }
    } catch (e) { /* the server is restarting */ }
  }, 2000);
}
