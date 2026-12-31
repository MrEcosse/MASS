// The jukebox: what MASS shows while Music Assistant's Party plugin is running a party (core/party.js).
//
// It is not a section: there is no tab for it. It appears by itself when a party starts and goes when it ends.
// It only shows: guests choose songs on their phones, through the QR code on the coin plate.
//
//  - the record spins while a song plays and slows to a stop on pause; each song gets its own label, printed
//    with its title and artist in colours taken from its artwork (as the CD spines are)
//  - the tonearm sits on the outer groove at the start of a song and moves in towards the label as it plays
//  - a new song: the selector lamps flash, the arm lifts and swings out, the record slides away, the next one
//    drops onto the platter, and the arm swings back and lowers
//  - coming up: title strips that move up a place when a song starts; a guest's request slides in with its
//    badge stamped on, and a boosted song jumps up the list with an orange flash
//
// Everything that moves is its own layer and only moves or fades, so the graphics chip does the work.

import { bus } from '../core/bus.js';
import { party, partyElapsed } from '../core/party.js';
import { fmt, hash, lum, hexToRgb, toHex, esc } from '../core/util.js';
import { t } from '../core/i18n.js';
import { qrSVG } from './settings.js';
import { loadPalette, cachedPalette, rememberPalette, palKey, PALS } from './look.js';

// the mechanism's own coordinates (the centre panel, 988 x 580)
const CX = 494, CY = 236, R = 168;        // the record
// a long 50s arm: a heavy housing on the pivot, a tapering shaft, and a round flat head set at an angle at its end
const PX = 840, PY = 190;                 // the pivot
const ARM_L = 220, NECK = 80, BEND = 22;  // the straight shaft, the angled neck to the head's centre, its angle (degrees)
// the arm's outline in one piece: the shaft tapers, then curves smoothly into the angled neck (no joint)
const ARM_PATH = (() => {
  const b = BEND * Math.PI / 180, d = [-Math.sin(b), Math.cos(b)], n = [Math.cos(b), Math.sin(b)], k = 40;
  const P = (x, y) => `${x.toFixed(1)} ${y.toFixed(1)}`, at = (o, w) => [d[0] * (NECK - 26) + n[0] * w, ARM_L + d[1] * (NECK - 26) + n[1] * w];
  const LE = at(0, -13), RE = at(0, 13), y1 = ARM_L - 40;
  const edge = `M${P(-24, 44)} C${P(-22, 120)} ${P(-17, ARM_L - 80)} ${P(-15, y1)} C${P(-15, y1 + k)} ${P(LE[0] - d[0] * k, LE[1] - d[1] * k)} ${P(...LE)}`
    + ` L${P(...RE)} C${P(RE[0] - d[0] * k, RE[1] - d[1] * k)} ${P(15, y1 + k)} ${P(15, y1)} C${P(17, ARM_L - 80)} ${P(22, 120)} ${P(24, 44)} Z`;
  const HE = at(0, -2);
  const shine = `M${P(-2, 50)} L${P(-1.5, y1)} C${P(-1.5, y1 + k)} ${P(HE[0] - d[0] * k, HE[1] - d[1] * k)} ${P(...HE)}`;
  return { edge, shine };
})();
const SX = -NECK * Math.sin(BEND * Math.PI / 180), SY = ARM_L + NECK * Math.cos(BEND * Math.PI / 180);   // the stylus, in the arm's own coordinates
// a jukebox single: a big centre hole (to drop reliably onto the changer's hub), a wide label, the music grooves,
// and between them the run-out: smooth dead wax with the lead-out groove the arm drifts into at the end
const HOLE = 36, LABEL = 86, MUSIC_IN = 104, LOCKED = 91;
const OUTER = 158, INNER = MUSIC_IN;      // where the stylus is at the start and the end of the music
const REST = 38;                          // the arm's angle on its rest, off the record
const RPM = 45;

const $ = (root, sel) => root.querySelector(sel);
const wait = ms => new Promise(r => setTimeout(r, ms));
// shrink a line of text until it fits (down to min px); past that it ends in an ellipsis
function fit(el, max, min) {
  let px = max; el.style.fontSize = px + 'px';
  while (px > min && el.scrollWidth > el.clientWidth + 1) el.style.fontSize = --px + 'px';
}
const mix = (a, b, t) => { const x = hexToRgb(a), y = hexToRgb(b); return toHex(...x.map((v, i) => v + (y[i] - v) * t)); };

// the arm angle that first puts the stylus r away from the record's centre, swinging in from the rest
function angleFor(r) {
  for (let a = REST; a <= 120; a += .1) {
    const t = a * Math.PI / 180, x = PX + SX * Math.cos(t) - SY * Math.sin(t), y = PY + SX * Math.sin(t) + SY * Math.cos(t);
    if (Math.hypot(x - CX, y - CY) <= r) return a;
  }
  return REST;
}
const A_OUT = angleFor(OUTER), A_IN = angleFor(INNER), A_RUN = angleFor(LOCKED);
const RUNOUT_MS = 1400, LOCKED_MS = 600;   // the drift into the lead-out groove, and a turn or two in it before the arm lifts

const GRAD = `
 <linearGradient id="jbChr" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#6d7276"/><stop offset=".28" stop-color="#f4f5f2"/><stop offset=".5" stop-color="#9da2a6"/><stop offset=".72" stop-color="#fff"/><stop offset="1" stop-color="#5f6367"/></linearGradient>
 <linearGradient id="jbChrV" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff"/><stop offset=".35" stop-color="#a9adb1"/><stop offset=".55" stop-color="#f7f7f5"/><stop offset="1" stop-color="#666a6e"/></linearGradient>
 <linearGradient id="jbNeon" x1="0" y1="1" x2="1" y2="1"><stop offset="0" stop-color="#ff5a1f"/><stop offset=".25" stop-color="#ffb02e"/><stop offset=".5" stop-color="#fff07a"/><stop offset=".75" stop-color="#ffb02e"/><stop offset="1" stop-color="#ff5a1f"/></linearGradient>`;
const ARCH = 'M34 424 L34 284 A460 254 0 0 1 954 284 L954 424';
const WINDOW = 'M70 414 L70 284 A424 228 0 0 1 918 284 L918 414 Z';

function mechanism() {
  const rays = Array.from({ length: 30 }, (_, i) => { const a = i * 12 * Math.PI / 180;
    return `<line x1="760" y1="760" x2="${(760 + 760 * Math.cos(a)).toFixed(0)}" y2="${(760 - 760 * Math.sin(a)).toFixed(0)}" stroke="#fff3b8" stroke-opacity=".16" stroke-width="12"/>`; }).join('');
  const grooves = Array.from({ length: 13 }, (_, i) => `<circle cx="168" cy="168" r="${MUSIC_IN + i * 5}" fill="none" stroke="#2b2b2b" stroke-width="1"/>`).join('');
  const ring = (ro, ri) => `M${168 - ro} 168a${ro} ${ro} 0 1 0 ${2 * ro} 0a${ro} ${ro} 0 1 0 ${-2 * ro} 0Z M${168 - ri} 168a${ri} ${ri} 0 1 1 ${2 * ri} 0a${ri} ${ri} 0 1 1 ${-2 * ri} 0Z`;
  const bands = [0, 1].map(k => `<rect x="20" y="${428 + k * 16}" width="948" height="10" rx="5" fill="url(#jbChrV)"/><rect x="20" y="${432 + k * 16}" width="948" height="3" fill="#c4231d"/>`).join('');
  return `
<svg class="jb-halo" width="988" height="580" viewBox="0 0 988 580" aria-hidden="true"><defs>${GRAD}<filter id="jbBlur" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="10"/></filter></defs>
 <path d="${ARCH}" fill="none" stroke="url(#jbNeon)" stroke-width="40" filter="url(#jbBlur)"/></svg>
<svg width="988" height="580" viewBox="0 0 988 580" aria-hidden="true"><defs>
 <radialGradient id="jbGold" cx=".5" cy=".95" r=".9"><stop offset="0" stop-color="#fff2b0"/><stop offset=".45" stop-color="#f4b54a"/><stop offset="1" stop-color="#7a3b12"/></radialGradient></defs>
 <path d="${ARCH}" fill="none" stroke="url(#jbNeon)" stroke-width="26"/>
 <path d="${ARCH}" fill="none" stroke="#fff8d0" stroke-opacity=".55" stroke-width="6"/>
 <path d="M58 424 L58 284 A436 238 0 0 1 930 284 L930 424" fill="none" stroke="url(#jbChrV)" stroke-width="10"/>
 <path d="${WINDOW}" fill="url(#jbGold)"/>${bands}</svg>
<div class="jb-rays" aria-hidden="true"><div><svg viewBox="0 0 1520 1520">${rays}</svg></div></div>
<svg width="988" height="580" viewBox="0 0 988 580" aria-hidden="true"><defs><clipPath id="jbWin"><path d="${WINDOW}"/></clipPath>
 <filter id="jbSoft" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="9"/></filter></defs>
 <path d="M70 414 Q 494 344 918 414 Z" fill="#3a1d0e" opacity=".45" clip-path="url(#jbWin)"/>
 <ellipse cx="${CX + 12}" cy="${CY + 20}" rx="${R + 14}" ry="${R + 10}" fill="#000" opacity=".5" filter="url(#jbSoft)"/>
 <circle cx="${CX}" cy="${CY}" r="${R + 14}" fill="url(#jbChrV)"/><circle cx="${CX}" cy="${CY}" r="${R + 2}" fill="#2a2a2a"/>
 <circle cx="${CX}" cy="${CY}" r="${HOLE - 1}" fill="url(#jbChrV)" stroke="#4b4f53" stroke-width="2"/><circle cx="${CX}" cy="${CY}" r="${HOLE - 10}" fill="none" stroke="#7d8287" stroke-width="2"/>
 <circle cx="${CX}" cy="${CY}" r="7" fill="url(#jbChrV)" stroke="#4b4f53" stroke-width="1.5"/></svg>
<div class="jb-disc">
 <div class="jb-rec"><svg viewBox="0 0 336 336" aria-hidden="true"><defs>
  <radialGradient id="jbLbl" cx=".35" cy=".3" r=".85"><stop offset="0" stop-color="var(--l1)"/><stop offset=".6" stop-color="var(--l2)"/><stop offset="1" stop-color="var(--l3)"/></radialGradient>
  <path id="jbArcT" d="M104 168 a64 64 0 1 1 128 0"/><path id="jbArcB" d="M96 168 a72 72 0 1 0 144 0"/></defs>
  <path d="${ring(168, HOLE)}" fill="#0f0f0f" fill-rule="evenodd"/>${grooves}
  <path d="${ring(MUSIC_IN - 2, LABEL)}" fill="#161616" fill-rule="evenodd"/>
  <circle cx="168" cy="168" r="${MUSIC_IN - 3}" fill="none" stroke="#3a3a3a" stroke-width="1"/>
  <path d="M${168 + MUSIC_IN - 4} 168 A${MUSIC_IN - 4} ${MUSIC_IN - 4} 0 0 1 168 ${168 + MUSIC_IN - 6} A${MUSIC_IN - 8} ${MUSIC_IN - 8} 0 0 1 ${168 - LOCKED - 2} 168" fill="none" stroke="#454545" stroke-width="1"/>
  <circle cx="168" cy="168" r="${LOCKED}" fill="none" stroke="#4a4a4a" stroke-width="1.2"/>
  <path d="${ring(LABEL, HOLE)}" fill="url(#jbLbl)" fill-rule="evenodd"/>
  <circle cx="168" cy="168" r="${LABEL - 5}" fill="none" stroke="var(--l4)" stroke-opacity=".6" stroke-width="1.5"/>
  <circle cx="168" cy="168" r="${HOLE + 1}" fill="none" stroke="#000" stroke-opacity=".35" stroke-width="3"/>
  <text font-family="Oswald" font-weight="600" font-size="15" letter-spacing="1.2" fill="var(--l4)" text-anchor="middle"><textPath href="#jbArcT" startOffset="50%" class="jb-lt"></textPath></text>
  <text font-family="Barlow Condensed" font-weight="500" font-size="14" letter-spacing="1" fill="var(--l4)" text-anchor="middle"><textPath href="#jbArcB" startOffset="50%" class="jb-la"></textPath></text>
  <text x="${168 - 61}" y="172" text-anchor="middle" font-family="DM Mono" font-size="9" fill="var(--l4)">${RPM} RPM</text>
  <text x="${168 + 61}" y="172" text-anchor="middle" font-family="DM Mono" font-size="9" fill="var(--l4)">STEREO</text></svg></div>
 <svg viewBox="0 0 336 336" aria-hidden="true"><defs>${GRAD}</defs>
  <path d="M168 168 m-162 0 a162 162 0 0 1 324 0" fill="none" stroke="#fff" stroke-opacity=".07" stroke-width="44"/></svg>
</div>
<div class="jb-arm"><div class="jb-lift"><svg viewBox="0 0 120 420" aria-hidden="true"><defs>${GRAD}</defs>
 <circle cx="60" cy="60" r="44" fill="url(#jbChrV)" stroke="#4b4f53" stroke-width="2"/><circle cx="60" cy="60" r="26" fill="url(#jbChr)"/>
 <g transform="translate(60 60)">
  <path d="${ARM_PATH.edge}" fill="url(#jbChr)" stroke="#4b4f53" stroke-width="2"/>
  <path d="${ARM_PATH.shine}" fill="none" stroke="#fff" stroke-opacity=".75" stroke-width="3"/>
  <rect x="-27" y="-34" width="54" height="92" rx="14" fill="url(#jbChr)" stroke="#4b4f53" stroke-width="2"/>
  <path d="M-15 -22 L -15 46 M 15 -22 L 15 46" stroke="#5f6367" stroke-opacity=".6" stroke-width="2"/>
  <circle cx="0" cy="-6" r="13" fill="url(#jbChrV)" stroke="#4b4f53" stroke-width="2"/>
  <g transform="translate(0 ${ARM_L}) rotate(${BEND})">
   <ellipse cx="0" cy="${NECK}" rx="33" ry="38" fill="url(#jbChr)" stroke="#4b4f53" stroke-width="2"/>
   <path d="M-5 ${NECK - 36} L -5 ${NECK + 36} M 5 ${NECK - 36} L 5 ${NECK + 36}" stroke="#5f6367" stroke-width="2.5"/>
   <path d="M0 ${NECK - 36} L 0 ${NECK + 36}" stroke="#fff" stroke-opacity=".8" stroke-width="2"/>
   <circle cx="-24" cy="${NECK + 6}" r="2.5" fill="#5f6367"/></g></g></svg></div></div>`;
}

function bubbles(seed) {
  let out = '';
  for (let i = 0; i < 22; i++) {
    const k = (i * 7919 + seed) % 1000, size = 5 + k % 9;
    out += `<i style="left:${14 + (k * 13) % 52}px;width:${size}px;height:${size}px;animation-duration:${(5 + (k % 70) / 10).toFixed(1)}s;animation-delay:-${((k * 37) % 100) / 10}s"></i>`;
  }
  return out;
}

export class Jukebox {
  constructor(stage, ctx) {
    this.ctx = ctx; this.shown = false;
    const el = this.el = document.createElement('div');
    el.id = 'jukebox'; el.setAttribute('role', 'region'); el.setAttribute('aria-label', t('Party jukebox'));
    el.innerHTML = `<div class="jb-cab">
  <div class="jb-tube l"><div class="jb-flow"></div>${bubbles(3)}</div><div class="jb-tube r"><div class="jb-flow"></div>${bubbles(911)}</div>
  <div class="jb-cap" style="left:32px;top:22px"><i></i></div><div class="jb-cap" style="left:32px;top:598px"><i></i></div>
  <div class="jb-cap" style="left:2370px;top:22px"><i></i></div><div class="jb-cap" style="left:2370px;top:598px"><i></i></div>
  <div class="jb-band" style="left:122px;width:48px"><b></b><b></b></div><div class="jb-band" style="left:624px;width:66px"><b></b><b></b></div>
  <div class="jb-band" style="left:1648px;width:56px"><b></b><b></b></div><div class="jb-band" style="left:2340px;width:54px"><b></b><b></b></div>
  <div class="jb-panel jb-coin jb-chrome"><div class="in"><h3>${esc(t('Scan to pick a song'))}</h3><div class="jb-slot"></div>
   <div class="jb-qr"><div class="jb-code"></div><div class="jb-glint"></div></div><div class="jb-name"></div><div class="jb-note"></div></div></div>
  <div class="jb-mech">${mechanism()}</div>
  <div class="jb-prog">
   <div class="jb-card"><div class="sw jb-nl"><small>${esc(t('Now playing'))}</small><h1 class="jb-t"></h1><h2 class="jb-a"></h2></div></div>
   <div class="jb-lamps"><i></i><i></i><i></i></div>
   <div class="jb-card r"><div class="sw jb-nr"><div class="jb-alb"></div><span class="jb-by none"></span></div>
    <div class="jb-bar"><i></i></div><div class="jb-times"><span class="jb-el">0:00</span><span class="jb-len"></span></div></div>
  </div>
  <div class="jb-panel jb-sel jb-chrome"><div class="in"><h3>${esc(t('Coming up'))}</h3><div class="jb-list"><p class="jb-empty" hidden>${esc(t('Nothing waiting yet.'))}<br>${esc(t('Scan the code and pick the next song.'))}</p></div></div></div>
 </div>`;
    stage.appendChild(el);
    this.rec = $(el, '.jb-rec'); this.disc = $(el, '.jb-disc'); this.arm = $(el, '.jb-arm'); this.lift = $(el, '.jb-lift');
    this.bar = $(el, '.jb-bar i'); this.lamps = $(el, '.jb-lamps'); this.list = $(el, '.jb-list');
    this.strips = new Map(); this.cur = null; this.changing = false; this.spin = 0; this.speed = 0; this.last = 0; this.armA = REST; this.url = null;
    this.frame = this.frame.bind(this);
    this.setArm(REST);
    bus.on('party', () => this.renderParty());
    bus.on('party-queue', () => this.renderQueue());
  }

  show() {
    if (this.shown) return;
    this.shown = true; this.renderParty(); this.renderQueue();
    this.last = performance.now(); requestAnimationFrame(this.frame);
  }
  hide() { this.shown = false; }

  // the party's name, its join link and its colours
  renderParty() {
    const c = party.config || {}, el = this.el;
    if (party.url && party.url !== this.url) { this.url = party.url; $(el, '.jb-code').innerHTML = qrSVG(party.url, 282); }
    $(el, '.jb-name').textContent = c.party_name || t('Party');
    const local = party.url && !/^https:/.test(party.url);
    $(el, '.jb-note').textContent = (c.qr_text || t('Add a song from your phone')) + (local ? ' · ' + t('on the Wi-Fi') : '');
    const hex = v => /^#[0-9a-f]{6}$/i.test(v || '') ? v : null;
    el.style.setProperty('--req', hex(c.request_badge_color) || '#2f8f5b');
    el.style.setProperty('--boost', hex(c.boost_badge_color) || '#e8812a');
  }

  /* ---------- what is playing and what comes next ---------- */
  renderQueue() {
    if (!this.shown) return;
    const now = party.now;
    if (!this.changing) {
      if (!this.cur && now) this.load(now, true);
      else if (this.cur && (!now || now.id !== this.cur.id)) this.change();
      else if (now) this.cards(now);
    }
    this.renderList();
  }
  // put a record on the platter
  load(song, first = false) {
    this.cur = song;
    this.label(song); this.cards(song);
    this.disc.classList.toggle('gone', !song);
    if (first && song) this.lower();
  }
  async lower() {
    this.lift.classList.add('up'); this.swing(this.armFor(partyElapsed())); await wait(850);
    this.lift.classList.remove('up'); await wait(350); this.arm.classList.remove('swing');
  }
  // the record changer: lift, swing out, record out, next record in, swing back, lower
  async change() {
    this.changing = true; this.flash();
    if (!this.runout) { this.runOut(); await wait(RUNOUT_MS); }
    await wait(LOCKED_MS);
    this.arm.classList.remove('runout'); this.runout = false;
    this.lift.classList.add('up'); await wait(380);
    this.swing(REST); await wait(850);
    this.disc.classList.add('out'); for (const s of this.el.querySelectorAll('.jb-card .sw')) s.classList.add('hide');
    await wait(650);
    const song = party.now;
    this.cur = song;
    this.disc.classList.remove('out');
    if (song) {
      this.label(song);
      this.disc.classList.remove('gone'); this.disc.classList.add('above'); void this.disc.offsetWidth; this.disc.classList.remove('above');
    } else this.disc.classList.add('gone');
    await wait(500);
    this.cards(song); for (const s of this.el.querySelectorAll('.jb-card .sw')) s.classList.remove('hide');
    if (song) { this.swing(this.armFor(partyElapsed())); await wait(850); }
    this.lift.classList.remove('up'); await wait(350);
    this.arm.classList.remove('swing');
    this.changing = false;
    // something else may have changed meanwhile
    if ((party.now && party.now.id) !== (this.cur && this.cur.id)) this.renderQueue();
  }
  cards(song) {
    const el = this.el;
    $(el, '.jb-t').textContent = song ? song.title : t('Nothing playing yet');
    $(el, '.jb-a').textContent = song ? song.artist : t('Scan the code to pick the first song');
    $(el, '.jb-alb').textContent = song ? song.album || '' : '';
    const by = $(el, '.jb-by');
    by.className = 'jb-by ' + (!song ? 'none' : song.boosted ? 'boost' : song.guest ? 'req' : 'none');
    by.textContent = song && song.boosted ? t('▲ Boosted') : t('Requested');
    by.parentNode.closest('.jb-card').classList.toggle('badged', !!(song && (song.boosted || song.guest)));
    fit($(el, '.jb-t'), 28, 19); fit($(el, '.jb-a'), 25, 17); fit($(el, '.jb-alb'), 24, 17);
    $(el, '.jb-len').textContent = song && song.dur ? fmt(song.dur) : '';
    if (!song) { this.bar.style.transform = 'scaleX(0)'; $(el, '.jb-el').textContent = ''; }
  }
  // the label: the song's title and artist, in colours from its artwork
  label(song) {
    $(this.el, '.jb-lt').textContent = (song.title || '').toUpperCase().slice(0, 30);
    $(this.el, '.jb-la').textContent = (song.artist || '').slice(0, 34);
    const key = palKey(song), id = song.id;
    const put = pal => {
      if (!pal || this.cur !== song) return;
      let [bg, fg, ac] = pal;
      if (lum(bg) < .12 && lum(ac) > .2) [bg, fg] = [ac, lum(ac) > .55 ? '#16130f' : '#f4efe6'];   // a black label vanishes on black vinyl
      const s = this.el.style;
      s.setProperty('--l1', mix(bg, '#ffffff', .3)); s.setProperty('--l2', bg); s.setProperty('--l3', mix(bg, '#000000', .5)); s.setProperty('--l4', fg);
    };
    const pal = cachedPalette(key) || PALS[hash(id) % PALS.length];
    put(pal);
    if (song.url && !cachedPalette(key)) loadPalette(song.url).then(p => { if (p) { rememberPalette(key, p); put(p); } });
  }

  renderList() {
    const shown = party.next || [], keep = new Set(shown.map(x => x.id)), first = !this.strips.size && !this.listDone;
    this.listDone = true;
    $(this.list, '.jb-empty').hidden = shown.length > 0;
    let moved = false;
    for (const [id, el] of this.strips) if (!keep.has(id)) {
      el.classList.add('gone'); el.style.transform = 'translateY(-80px)'; setTimeout(() => el.remove(), 700); this.strips.delete(id); moved = true;
    }
    shown.forEach((s, i) => {
      let el = this.strips.get(s.id); const fresh = !el;
      if (fresh) {
        el = document.createElement('div'); el.className = 'jb-ts';
        el.innerHTML = '<div class="jb-num"><b></b></div><div class="jb-strip"><div class="t"></div><div class="ru"></div><div class="a"></div><span class="jb-badge"></span></div>';
        el.style.transform = `translateY(${(first ? i : i + 1) * 80}px)`;
        if (!first && !s.guest) el.style.opacity = 0;
        this.list.appendChild(el); this.strips.set(s.id, el); moved = true;
      }
      if (el._t !== s.title + '|' + s.artist) {
        el._t = s.title + '|' + s.artist;
        $(el, '.t').textContent = s.title; $(el, '.a').textContent = s.artist;
        fit($(el, '.t'), 25, 18); fit($(el, '.a'), 23, 17);
      }
      const b = $(el, '.jb-badge'); b.className = 'jb-badge ' + (s.boosted ? 'boost' : s.guest ? 'req' : '');
      b.textContent = s.boosted ? t('▲ Boosted') : s.guest ? t('Requested') : '';
      $(el, '.jb-num b').textContent = i + 1;
      const was = el._i; el._i = i;
      el.classList.toggle('new', fresh && !first && s.guest);
      // a boosted song that jumped up the list
      if (!fresh && s.boosted && was != null && i < was - 1) { el.classList.remove('boosted'); void el.offsetWidth; el.classList.add('boosted'); }
      if (!fresh && was !== i) moved = true;
      requestAnimationFrame(() => requestAnimationFrame(() => { el.style.opacity = ''; el.style.transform = `translateY(${i * 80}px)`; }));
    });
    if (moved && !first) this.flash();
  }

  flash() { this.lamps.classList.remove('flash'); void this.lamps.offsetWidth; this.lamps.classList.add('flash'); }
  armFor(el) { const d = this.cur && this.cur.dur; const p = d ? Math.max(0, Math.min(1, el / d)) : 0; return A_OUT + (A_IN - A_OUT) * p; }
  setArm(a) { this.armA = a; this.arm.style.transform = `rotate(${a.toFixed(2)}deg)`; }
  swing(a) { this.arm.classList.add('swing'); this.setArm(a); }
  // the music has ended: the arm drifts across the dead wax into the lead-out groove, where it stays until it lifts
  runOut() { this.runout = true; this.arm.classList.add('swing', 'runout'); this.setArm(A_RUN); }

  frame(t) {
    if (!this.shown) return;
    const dt = Math.min(.1, (t - this.last) / 1000); this.last = t;
    const turning = !!(this.cur && party.playing && !this.changing);
    this.speed += ((turning ? 1 : 0) - this.speed) * Math.min(1, dt * 2.5);   // spins up and slows down, never jumps
    if (this.speed > .002) { this.spin = (this.spin + this.speed * RPM * 6 * dt) % 360; this.rec.style.transform = `rotate(${this.spin.toFixed(2)}deg)`; }
    if (this.cur && !this.changing && !this.arm.classList.contains('swing')) {
      const el = partyElapsed(), d = this.cur.dur;
      if (d && el >= d - .25 && this.cur.id === (party.now && party.now.id)) this.runOut();
      else this.setArm(this.armFor(el));
      this.bar.style.transform = `scaleX(${d ? Math.min(1, el / d).toFixed(4) : 0})`;
      const txt = fmt(Math.min(el, d || el));
      if (this._el !== txt) { this._el = txt; $(this.el, '.jb-el').textContent = txt; }
    }
    requestAnimationFrame(this.frame);
  }
}
