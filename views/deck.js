// Deck view (playlists): a cassette deck, a handwritten inlay card with the track list, and a rack of
// cassette cases. Tapping a case loads it into the deck (and the inlay shows its tracks); it only
// plays when you press Play or tap a track. The counter shows minutes and seconds of the current
// track; the hubs turn and the tape moves from one reel to the other through the playlist; the VU
// meters are simulated (MASS doesn't receive the audio), moving together while it plays.
// A playlist you made is a home-made tape (a blank tape's card in the service's colour, handwritten); one a music service
// put together is shop-bought (printed in its cover's colours, with the cover itself when it has a real one). Each
// playlist's design is decided once (core/tapes.js) and is the same on its spine, its cassette and its inlay card.
// Music Assistant's own system playlists pick tracks as they play: no track list.

import { esc } from '../core/util.js';
import { t as T } from '../core/i18n.js';   // (T: t is the tape here)

const letterOf = key => { const c = (key || '#')[0].toUpperCase(); return /[A-Z]/.test(c) ? c : '#'; };
import { player, childElapsed, play, jump, jumpQueue, next, prev, toggle, stop, setVolume, setShuffle, rowsFor, enqueue } from '../core/player.js';
import { onHold, wasHeld } from './hold.js';
import { dragScroll, flick } from '../core/dragscroll.js';
import { irMode, hasIrMute, step, letGo, toggleMute } from '../core/amp.js';
import { styleItem, loadPalette, cachedPalette, rememberPalette, palKey, PALS } from './look.js';
import { tapeOf } from '../core/tapes.js';
import { lum } from '../core/util.js';
import { serviceOf, tierBadge } from '../core/sources.js';
import { cover as abstractArt } from '../skins/cd/cover.js';

// a compact cassette is 100.4 x 63.8 mm, drawn at 6 px per mm; the spindle holes are 42.5 mm apart
const MM = 6, CW = 100.4 * MM, CH = 63.8 * MM, CX1 = (50.2 - 21.25) * MM, CX2 = (50.2 + 21.25) * MM, CY = 30 * MM;
const PACK_MIN = 46, PACK_MAX = 86;   // radius of an empty and a full reel of tape

function hubSVG(cx, cls) {
  let teeth = '';
  for (let i = 0; i < 6; i++) teeth += `<rect x="${cx - 4}" y="${CY - 31}" width="8" height="9" rx="1.5" fill="#f4f2ec" transform="rotate(${i * 60} ${cx} ${CY})"/>`;
  return `<g class="${cls}"><circle cx="${cx}" cy="${CY}" r="40" fill="#f4f2ec"/><circle cx="${cx}" cy="${CY}" r="31" fill="#15130f"/>${teeth}
    <circle cx="${cx}" cy="${CY}" r="40" fill="none" stroke="#b9b4a8" stroke-width="2"/></g>`;
}
// the cassette in the deck: its shell and label in the tape's design (core/tapes.js); art: its cover's address, or null
function cassetteSVG(a, t, art) {
  const wx = CX1 - 58, ww = CX2 - CX1 + 116, wy = CY - 46;
  const LX = 5 * MM, LY = 4 * MM, LW = CW - 10 * MM, LH = CH - 17 * MM, BH = 4.2 * MM;
  const pic = art && (t.kind === 'shop' || t.picture), max = pic ? 22 : 32;
  const title = a.title.length > max ? a.title.slice(0, max - 1) + '…' : a.title;
  const onBand = c => lum(c) > .55 ? '#16130f' : '#f4efe6';
  let label = '', head = '';
  const sideBox = (bg, fg) => `<rect x="${CW - 12.5 * MM}" y="${LY + 2}" width="${5.5 * MM}" height="${3.4 * MM}" rx="3" fill="${bg}"/>
    <text x="${CW - 9.75 * MM}" y="${LY + 19}" text-anchor="middle" font-family="Barlow Condensed" font-weight="700" font-size="18" fill="${fg}">A</text>`;
  const small = (x, y, txt, fill, anchor = 'start') => `<text x="${x}" y="${y}" text-anchor="${anchor}" font-family="DM Mono" font-size="13" letter-spacing="1.5" fill="${fill}">${esc(txt)}</text>`;
  if (t.kind === 'shop') {
    const ink = onBand(t.band);
    if (t.design === 'band' || t.design === 'slice') head = `<rect x="${LX}" y="${LY}" width="${LW}" height="${BH}" fill="${t.band}"/>`;
    if (t.design === 'stripes') head = `<rect x="${LX}" y="${LY}" width="${LW}" height="${BH * .55}" fill="${t.band}"/><rect x="${LX}" y="${LY + BH * .75}" width="${LW}" height="${BH * .2}" fill="${t.band}"/>`;
    if (t.design === 'twotone') head = `<rect x="${LX}" y="${LY + LH * .52}" width="${LW}" height="${LH * .48}" fill="${t.band}"/><rect x="${LX}" y="${LY}" width="${LW}" height="${BH}" fill="${t.band}" opacity=".35"/>`;
    head += t.design !== 'stripes' ? small(LX + 12, LY + 18, t.spec, t.design === 'twotone' ? t.ink : ink) : '';
    const tx = pic ? LX + 130 : CW / 2;
    label = `<text x="${tx}" y="${13.6 * MM}" text-anchor="${pic ? 'start' : 'middle'}" font-family="Oswald" font-weight="600" font-size="${title.length > 20 ? 22 : 28}" letter-spacing="1.5" fill="${t.ink}">${esc(title.toUpperCase())}</text>
      <circle cx="${CW - 11 * MM}" cy="${20 * MM}" r="15" fill="${t.label[0]}"/><text x="${CW - 11 * MM}" y="${20 * MM + 6}" text-anchor="middle" font-family="Oswald" font-weight="700" font-size="16" fill="${t.label[1]}">${esc((t.svc.name || 'M')[0])}</text>
      ${small(CW - 11 * MM, 26 * MM, t.cat, t.ink, 'middle')}
      ${pic ? `<image href="${esc(art)}" x="${LX + 12}" y="${LY + BH + 8}" width="104" height="104" preserveAspectRatio="xMidYMid slice" clip-path="url(#dk-art)"/>` : ''}`;
    head += sideBox(t.ink, t.card);
  } else if (t.kind === 'home') {
    const pen = t.pen, marker = pen[0] === 'Permanent Marker';
    const hand = (x, y) => `<text x="${x}" y="${y}" font-family="${pen[0]}" font-weight="${marker ? 400 : 700}" font-size="${marker ? (title.length > 20 ? 24 : 30) : (title.length > 20 ? 32 : 40)}" fill="${pen[1]}" transform="rotate(-1.2 ${x} ${y})">${esc(title)}</text>`;
    if (t.design === 'white') {
      head = `<rect x="${LX}" y="${LY}" width="${LW}" height="${BH}" fill="${t.band}"/><rect x="${LX}" y="${LY + BH + 3}" width="${LW}" height="4" fill="#111"/>
        ${small(CW - 15 * MM, LY + 18, t.spec, t.bandInk, 'end')}${sideBox(t.bandInk, t.band)}`;
      label = `<line x1="${LX + 14}" y1="${16.8 * MM}" x2="${CW - LX - 14}" y2="${16.8 * MM}" stroke="#b8c4dc" stroke-width="1.4"/>${hand(LX + 18, 15.6 * MM)}`;
    } else if (t.design === 'chrome') {
      head = `<rect x="${LX}" y="${LY}" width="${LW}" height="${BH + 8}" fill="url(#dk-stripe)"/>${sideBox(t.print, '#141414')}`;
      label = `<rect x="${LX + 12}" y="${9 * MM}" width="${LW - 24}" height="${8.4 * MM}" rx="3" fill="#f1eee6"/>${hand(LX + 22, 15.1 * MM)}
        ${small(CW - LX - 14, CH - 14 * MM, t.spec, t.print, 'end')}`;
    } else if (t.design === 'colour') {
      head = small(LX + 14, LY + 18, t.spec + ' · SIDE A', t.bandInk);
      label = `<rect x="${LX + 12}" y="${8 * MM}" width="${LW - 24}" height="${9 * MM}" rx="2" fill="#fbf6ec"/>${hand(LX + 22, 14.6 * MM)}`;
    } else {   // silver
      head = `<rect x="${LX}" y="${LY}" width="${LW}" height="8" fill="${t.print}"/><rect x="${LX}" y="${LY + 13}" width="${LW}" height="3" fill="${t.print}"/>
        <text x="${pic ? CW - LX - 104 : CW - 15 * MM}" y="${LY + 52}" text-anchor="end" font-family="Barlow Condensed" font-weight="700" font-size="34" fill="${t.print}">${t.len}</text>`;
      label = hand(LX + 18, 15 * MM);
    }
    if (pic) {   // the cover, cut out and stuck on, a little askew
      const z = 74, px = CW - LX - z - 12, py = LY + BH + 30;   // beside the tape window, under the band
      label += `<g transform="rotate(5 ${px + z / 2} ${py + z / 2})"><rect x="${px - 4}" y="${py - 4}" width="${z + 8}" height="${z + 8}" fill="#fbfaf6"/>
        <image href="${esc(art)}" x="${px}" y="${py}" width="${z}" height="${z}" preserveAspectRatio="xMidYMid slice"/>
        <rect x="${px + 18}" y="${py - 11}" width="38" height="15" fill="#f3ecd2" opacity=".75" transform="rotate(-6 ${px + 37} ${py - 4})"/></g>`;
    }
  } else {   // Music Assistant's own
    head = `<rect x="${LX}" y="${LY}" width="${LW}" height="${BH}" fill="${t.band}"/>${small(LX + 14, LY + 18, 'MUSIC ASSISTANT · SIDE A', t.card)}`;
    label = `<text x="${CW / 2}" y="${13.8 * MM}" text-anchor="middle" font-family="DM Sans" font-weight="600" font-size="${title.length > 22 ? 26 : 32}" fill="${t.ink}">${esc(title)}</text>`;
  }
  const screws = [[3.2, 3.2], [CW / MM - 3.2, 3.2], [3.2, CH / MM - 3.2], [CW / MM - 3.2, CH / MM - 3.2], [CW / MM / 2, CH / MM - 14.5]];
  return `<svg viewBox="0 0 ${CW} ${CH}" xmlns="http://www.w3.org/2000/svg">
  <defs><linearGradient id="dk-sh" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".16"/><stop offset="1" stop-color="#000" stop-opacity=".22"/></linearGradient>
    <clipPath id="dk-w"><rect x="${wx}" y="${wy}" width="${ww}" height="92" rx="12"/></clipPath>
    <clipPath id="dk-art"><rect x="${LX + 12}" y="${LY + BH + 8}" width="104" height="104" rx="3"/></clipPath>
    <pattern id="dk-stripe" width="22" height="22" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="11" height="22" fill="${t.print || t.band}"/><rect x="11" width="11" height="22" fill="#141414"/></pattern>
    <linearGradient id="dk-gl" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".18"/><stop offset=".4" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>
  <rect x="2" y="2" width="${CW - 4}" height="${CH - 4}" rx="${3 * MM}" fill="${t.shell}" stroke="#111" stroke-width="3"/>
  <rect x="2" y="2" width="${CW - 4}" height="${CH - 4}" rx="${3 * MM}" fill="url(#dk-sh)"/>
  <rect x="${LX}" y="${LY}" width="${LW}" height="${LH}" rx="${1.5 * MM}" fill="${t.card}"/>
  ${t.design === 'silver' ? `<rect x="${LX}" y="${LY}" width="${LW}" height="${LH}" rx="${1.5 * MM}" fill="url(#dk-gl)"/>` : ''}
  ${head}${label}
  <g clip-path="url(#dk-w)">
    <rect x="0" y="0" width="${CW}" height="${CH}" fill="#1c1e21"/>
    <circle class="packL" cx="${CX1}" cy="${CY}" r="${PACK_MAX}" fill="#4a3324" stroke="#6b4a33" stroke-width="2"/>
    <circle class="packR" cx="${CX2}" cy="${CY}" r="${PACK_MIN}" fill="#4a3324" stroke="#6b4a33" stroke-width="2"/>
    ${hubSVG(CX1, 'hubL')}${hubSVG(CX2, 'hubR')}
    <rect x="0" y="0" width="${CW}" height="${CH}" fill="url(#dk-gl)"/>
  </g>
  <rect x="${wx}" y="${wy}" width="${ww}" height="92" rx="12" fill="none" stroke="#111" stroke-width="2.5"/>
  <path d="M${15 * MM} ${CH - 2} L${19 * MM} ${CH - 12 * MM} H${CW - 19 * MM} L${CW - 15 * MM} ${CH - 2} Z" fill="rgba(0,0,0,.35)" stroke="#111" stroke-width="2"/>
  <rect x="${CW / 2 - 4 * MM}" y="${CH - 9 * MM}" width="${8 * MM}" height="${5 * MM}" rx="3" fill="#0b0b0b"/>
  <circle cx="${CW / 2 - 13 * MM}" cy="${CH - 6 * MM}" r="${1.6 * MM}" fill="#0b0b0b"/><circle cx="${CW / 2 + 13 * MM}" cy="${CH - 6 * MM}" r="${1.6 * MM}" fill="#0b0b0b"/>
  ${screws.map(([x, y]) => `<circle cx="${x * MM}" cy="${y * MM}" r="7" fill="#9aa0a6" stroke="#333" stroke-width="1.5"/><path d="M${x * MM - 4} ${y * MM} h8" stroke="#333" stroke-width="1.5"/>`).join('')}
  </svg>`;
}

// a spine in the rack, in the tape's design
function spineHTML(a, i, t) {
  const svc = t.svc, title = `<span>${esc(a.title)}</span>`, mono = (txt, cls = '') => `<small class="${cls}">${esc(txt)}</small>`;
  let inner;
  if (t.kind === 'shop') {
    const lbl = `<b class="t-lbl">${esc((svc.name || 'M')[0])}</b>`;
    inner = {
      band: `<i class="t-band"></i>${title}${lbl}${mono(t.cat, 't-cat')}`,
      stripes: `<i class="t-st"></i><i class="t-st t-st2"></i>${title}${lbl}`,
      twotone: `${title}<em class="t-fill"></em>${mono(t.cat, 't-cat')}${lbl}`,
      slice: `<i class="t-art"></i><i class="t-line"></i>${title}${lbl}`,
    }[t.design];
  } else if (t.kind === 'home') {
    const pic = t.picture ? '<i class="t-pic"></i>' : '';
    inner = {
      white: `<i class="t-band"></i><i class="t-rule"></i>${title}${pic}${mono(t.spec, 't-spec')}`,
      chrome: `<i class="t-stripes"></i>${mono(t.spec, 't-spec')}<div class="t-strip">${title}</div>${pic}`,
      colour: `<i class="t-gap"></i><div class="t-strip">${title}</div>${pic}${mono(t.len, 't-spec')}`,
      silver: `<b class="t-len">${t.len}</b><i class="t-bar"></i><i class="t-bar t-bar2"></i>${title}${pic}`,
    }[t.design];
  } else inner = `<i class="t-band"></i>${mono('MUSIC ASSISTANT', 't-spec')}${title}<i class="t-foot"></i>`;
  const v = t.kind === 'shop' ? `--card:${t.card};--ink:${t.ink};--band:${t.band};--lc:${t.label[0]};--li:${t.label[1]}`
    : t.kind === 'home' ? `--card:${t.card};--band:${t.band};--bink:${t.bandInk};--print:${t.print};--pen:${t.pen[1]};--penf:'${t.pen[0]}'`
    : `--card:${t.card};--band:${t.band};--ink:${t.ink}`;
  const marker = t.kind === 'home' && t.pen[0] === 'Permanent Marker' ? ' marker' : '';
  return `<div class="tsp ${t.kind} d-${t.design}${marker}" data-i="${i}" role="button" aria-label="${esc(a.title)}${svc.name ? ' · ' + esc(svc.name) : ''}" style="${v}">
    <div class="j">${inner}</div></div>`;
}

const VU_FACE = `<svg viewBox="0 0 120 96"><path d="M14 40 A60 60 0 0 1 106 40" fill="none" stroke="#3a3a3a" stroke-width="1.5"/>
  <path d="M84 30 A60 60 0 0 1 106 40" fill="none" stroke="#c0261d" stroke-width="4"/>
  <text x="60" y="64" text-anchor="middle" font-family="Barlow Condensed" font-weight="700" font-size="14" fill="#5a4a1a">VU</text></svg>`;

export class DeckView {
  constructor(section, ctx) {
    this.section = section; this.ctx = ctx;
    this.items = []; this.index = new Map();
    this.open = -1; this.children = [];
    this.angle = 0; this.level = 0; this.target = 0; this.nextTarget = 0; this.lastFrame = 0; this.raf = 0; this.drag = null; this.sup = false; this.stopCoast = () => false;
    this.root = document.createElement('div');
    this.root.className = 'deck-view view'; this.root.setAttribute('aria-label', section.label);
    ctx.stage.insertBefore(this.root, ctx.stage.querySelector('#board'));
    this.lettersEl = document.createElement('div');   // A-Z for the rack, by the tapes' names
    ctx.letters.appendChild(this.lettersEl);
    this.build();
    this.bindInput();
  }

  build() {
    this.root.innerHTML = `<div class="dk">
      <div class="dk-brand"><span class="dk-logo">MASS</span>
      <span class="dk-stripes"><i style="background:#ff5a36"></i><i style="background:#ffb347"></i><i style="background:#ffe36b"></i><i style="background:#3fb6c9"></i></span></div>
      <span class="dk-model">STEREO CASSETTE DECK · MS-2560</span>
      <div class="dk-led"><i></i><span class="dk-lbl">${esc(T('Play'))}</span></div>
      <div class="dk-col"><span class="dk-lbl">${esc(T('Eject'))}</span><button class="dk-eject" data-act="eject" aria-label="${esc(T('Eject'))}">⏏</button>
        <span class="dk-lbl dk-one" style="margin-top:16px">${esc(T('Rec · Off · Play'))}</span><div class="dk-sw"></div><span class="dk-lbl" style="margin-top:12px">${esc(T('Power'))}</span><div class="dk-pw"></div></div>
      <div class="dk-door"><div class="dk-window empty"><div class="dk-cass"></div><div class="dk-tint"></div></div><div class="dk-motto dk-lbl">Chromium Logic Control</div></div>
      <div class="dk-keys">
        <button data-act="pause" aria-label="${esc(T('Pause'))}"><b></b><span>${esc(T('PAUSE'))}</span></button>
        <button data-act="prev" aria-label="${esc(T('Previous track'))}"><b></b><span>◀◀</span></button>
        <button data-act="stop" aria-label="${esc(T('Stop'))}"><b></b><span>■</span></button>
        <button data-act="play" aria-label="${esc(T('Play'))}"><b></b><span>▶</span></button>
        <button data-act="next" aria-label="${esc(T('Next track'))}"><b></b><span>▶▶</span></button>
        <button data-act="shuffle" class="dk-shuf" aria-label="${esc(T('Shuffle'))}" aria-pressed="false"><b><u></u></b><span>${esc(T('SHUFFLE'))}</span></button>
      </div>
      <div class="dk-right">
        <div><div class="dk-lbl">${esc(T('Tape counter'))}</div><div class="dk-cq"><div class="dk-counter" style="margin-top:6px"></div><div class="dk-q"></div></div></div>
        <div><div class="dk-lbl">${esc(T('Tape'))}</div><div class="dk-tapes" style="margin-top:6px"><span><u></u>NORMAL</span><span class="on"><u></u>CHROMIUM</span><span><u></u>METAL</span></div>
          <div class="dk-fine" style="margin-top:6px">${esc(T('Optimised for Chromium.'))}<br>${esc(T('Other browsers may hiss.'))}</div></div>
        <div class="dk-vu"><div>${VU_FACE}<i class="nl"></i><span>L</span></div><div>${VU_FACE}<i class="nr"></i><span>R</span></div></div>
        <div class="dk-vol"><button class="dk-lbl dk-mute" data-act="mute" aria-label="${esc(T('Mute'))}">${esc(T('Level'))}</button><input type="range" min="0" max="100" value="${player.volume}" aria-label="${esc(T('Volume'))}"></div>
      </div>
    </div>
    <div class="dk-inlay blank"><div class="ih"><span class="spec"></span></div><i class="art"></i><span class="side">A</span><span class="shuf">${esc(T('shuffled!'))}</span><h1></h1><div class="who"></div><ol></ol><div class="hint"></div></div>
    <div class="dk-rack"></div>`;
    const q = s => this.root.querySelector(s);
    this.r = { volBox: q('.dk-vol'), mute: q('.dk-mute'), win: q('.dk-window'), cass: q('.dk-cass'), counter: q('.dk-counter'), nl: q('.nl'), nr: q('.nr'), vol: q('.dk-vol input'),
      inlay: q('.dk-inlay'), spec: q('.dk-inlay .spec'), h1: q('.dk-inlay h1'), who: q('.dk-inlay .who'), ol: q('.dk-inlay ol'), hint: q('.dk-inlay .hint'), rack: q('.dk-rack'),
      keys: Object.fromEntries([...this.root.querySelectorAll('.dk-keys button')].map(b => [b.dataset.act, b])),
      led: q('.dk-led'), q: q('.dk-q') };
    this.r.counter.innerHTML = '<b><span></span><span></span></b><b><span></span><span></span></b><i></i><b><span></span><span></span></b><b><span></span><span></span></b>';
    this.drums = [...this.r.counter.querySelectorAll('b')];
    this.setCounter(0);
    this.blankInlay();
    this.renderVolume();
  }

  /* ---------- items ---------- */
  setItems(items) {
    items.forEach(a => {
      styleItem(a); a._sort = this.section.sort(a); a._letter = letterOf(this.section.letter(a));
      const c = serviceOf(a.source).colour; a.pal = [c[0], c[1], c[0]];   // the deck's glow and play button: the service's colour
      a.tape = tapeOf(a, this.coverPal(a));
    });
    items.sort((x, y) => x._sort.localeCompare(y._sort));
    this.items = items;
    this.index = new Map(items.map((a, i) => [a.key, i]));
    this.r.rack.innerHTML = items.map((a, i) => spineHTML(a, i, a.tape)).join('');
    this.spines = [...this.r.rack.querySelectorAll('.tsp')];
    this.watchSpines();
    this.fitSpines(); this.buildLetters();
    this.root.querySelectorAll('.dk-empty').forEach(e => e.remove());   // set again after a library scan
    if (!items.length) this.r.rack.insertAdjacentHTML('afterend', `<div class="dk-empty">${esc(this.ctx.emptyText(this.section))}</div>`);
  }
  // the cover's address (the demo library's tapes have generated covers), and its colours when known
  artURL(a, size = 256) {
    const u = this.ctx.backend.imageURL && this.ctx.backend.imageURL(a, size);
    if (u) return u;
    if (a.demoArt === 'image') { if (!a._demoArt) a._demoArt = abstractArt({ ...a, pal: PALS[a.seed % PALS.length] }); return a._demoArt; }
    return null;
  }
  coverPal(a) {
    if (a.demoArt && a.demoArt !== 'none') return PALS[a.seed % PALS.length];
    return a.image ? cachedPalette(palKey(a)) : null;
  }
  // spines coming into view: their cover goes on (a slice, or the stuck-on picture), and a cover's colours are worked
  // out the first time (then kept, as for the CD spines), redrawing that spine in them
  watchSpines() {
    if (this.io) this.io.disconnect();
    if (!('IntersectionObserver' in window)) return;
    this.io = new IntersectionObserver(es => {
      for (const e of es) {
        if (!e.isIntersecting) continue;
        this.io.unobserve(e.target);
        const i = +e.target.dataset.i, a = this.items[i]; if (!a) continue;
        this.dressSpine(i);
        if (a.image && !a._palAsked && !cachedPalette(palKey(a))) {
          a._palAsked = true;
          loadPalette(this.ctx.backend.imageURL(a, 80)).then(p => {
            if (!p || this.items[i] !== a) return;
            rememberPalette(palKey(a), p);
            const t = tapeOf(a, p); if (JSON.stringify(t) === JSON.stringify(a.tape)) return;
            a.tape = t;
            const old = this.spines[i]; old.insertAdjacentHTML('afterend', spineHTML(a, i, t));
            const nu = old.nextElementSibling; nu.classList.toggle('out', old.classList.contains('out')); old.remove();
            this.spines[i] = nu; this.dressSpine(i); this.fitSpines([nu]);
          });
        }
      }
    }, { root: this.r.rack, rootMargin: '0px 800px' });
    this.spines.forEach(sp => this.io.observe(sp));
  }
  dressSpine(i) {
    const a = this.items[i], sp = this.spines[i], t = a && a.tape;
    if (!t || !(t.design === 'slice' || t.picture)) return;
    const u = this.artURL(a, 256); if (u) sp.style.setProperty('--art', `url("${u.replace(/"/g, '%22')}")`);
  }
  // a name too long for its case would end in '...': once the fonts are in, set it smaller (down to a size
  // that is still readable), and if that isn't enough let it run onto a second line
  fitSpines(list) {
    const f = document.fonts;
    const ready = f ? Promise.all(["600 24px 'Oswald'", "22px 'Permanent Marker'", "700 27px 'Caveat'", "600 23px 'DM Sans'"].map(x => f.load(x))).then(() => f.ready).catch(() => {}) : Promise.resolve();
    ready.then(() => {
      for (const sp of list || this.spines) {
        const t = sp.querySelector('.j span');
        const over = () => t.scrollHeight > t.clientHeight + 1 || t.scrollWidth > t.clientWidth + 1;
        if (!over()) continue;
        let fs = parseFloat(getComputedStyle(t).fontSize);
        while (fs > 14 && over()) { fs -= 0.5; t.style.fontSize = fs + 'px'; }
        if (over()) { t.style.whiteSpace = 'normal'; t.style.lineHeight = '1.02'; t.style.width = '100%'; t.style.textAlign = 'center'; }
        while (fs > 12 && over()) { fs -= 0.5; t.style.fontSize = fs + 'px'; }
      }
    });
  }
  get count() { return this.items.length; }
  find(key) { return this.index.has(key) ? this.items[this.index.get(key)] : null; }
  playIdx() { return player.item && this.index.has(player.item.key) ? this.index.get(player.item.key) : -1; }
  generatedCover(a) { if (!a._cover) a._cover = abstractArt(a); return a._cover; }

  /* ---------- loading and ejecting ---------- */
  async openItem(i) {
    this.ctx.touch();
    if (this.open === i || !this.items[i]) return;
    const a = this.items[i], tok = this.tok = (this.tok || 0) + 1;
    let children, failed = null;
    try { children = await this.ctx.backend.children(a); }
    catch (e) { children = []; failed = e; console.warn('Could not load the tracks of ' + a.title + ':', e); }
    if (tok !== this.tok) return;
    a._failed = failed ? (/Timed out/.test(failed.message) ? 'took too long' : failed.message) : null;
    this.open = i; this.children = children;
    this.r.cass.innerHTML = cassetteSVG(a, a.tape, (a.tape.design === 'slice' || a.tape.picture) ? this.artURL(a, 256) : null);
    this.hubs = [this.r.cass.querySelector('.hubL'), this.r.cass.querySelector('.hubR')];
    this.packs = [this.r.cass.querySelector('.packL'), this.r.cass.querySelector('.packR')];
    this.r.win.classList.remove('empty');
    this.fillInlay(a);
    this.spines.forEach((s, k) => s.classList.toggle('out', k === i));
    // the inlay card comes out, and the rack moves over to make room for it
    this.root.classList.add('loaded');
    this.keepInView(i);
    this.ctx.touch();
    this.render(); this.loop();
  }
  closeOpen() {
    this.open = -1; this.children = [];
    this.r.win.classList.add('empty');
    this.root.classList.remove('loaded');
    this.spines && this.spines.forEach(s => s.classList.remove('out'));
    this.blankInlay(); this.render();
  }
  // the case's empty slot stays in sight while the rack moves over
  keepInView(i) {
    clearTimeout(this.viewT);
    this.viewT = setTimeout(() => {
      const s = this.spines[i], rack = this.r.rack; if (!s || this.open !== i) return;
      const x = s.offsetLeft - rack.scrollLeft;
      if (x < 0 || x + s.offsetWidth > rack.clientWidth) rack.scrollTo({ left: Math.max(0, s.offsetLeft - 60), behavior: 'smooth' });
    }, 560);
  }
  eject() {
    if (this.open < 0) return;
    if (this.open === this.playIdx()) this.ctx.act(() => stop());
    this.closeOpen();
  }

  fillInlay(a) {
    const kids = this.children, t = a.tape, svc = t.svc, el = this.r.inlay;
    el.classList.remove('blank');
    el.className = `dk-inlay ${t.kind === 'home' ? 'home' : 'printed'} k-${t.kind} d-${t.design}${t.kind === 'home' && t.pen[0] === 'Permanent Marker' ? ' marker' : ''}`;
    const vars = t.kind === 'home' ? { '--card': t.card, '--band': t.band, '--bink': t.bandInk, '--print': t.print, '--pen': t.pen[1], '--penf': `'${t.pen[0]}'` }
      : { '--card': t.card, '--ink': t.ink, '--band': t.band, '--j': t.band };
    for (const k of ['--card', '--ink', '--band', '--bink', '--print', '--pen', '--penf', '--j', '--art']) el.style.removeProperty(k);
    for (const [k, v] of Object.entries(vars)) el.style.setProperty(k, v);
    const art = (t.kind === 'shop' && t.design === 'slice') || t.picture ? this.artURL(a, 256) : null;
    el.classList.toggle('has-art', !!art);
    if (art) el.style.setProperty('--art', `url("${art.replace(/"/g, '%22')}")`);
    this.r.spec.textContent = t.kind === 'shop' ? `${t.spec} · ${t.cat}` : t.spec;
    this.r.h1.textContent = a.title;
    this.fitTitle();
    const mins = Math.round(kids.reduce((s, x) => s + (x.dur || 0), 0) / 60);
    this.r.who.textContent = [a.made ? a.artist : svc.name || a.artist, kids.length ? kids.length + ' tracks' : '', mins ? mins + ' min' : ''].filter(Boolean).join(' · ');
    this.rowsSig = null; this.fillRows(a);
  }
  // the track list: the playlist's own order, or the shuffled order it will play in
  fillRows(a) {
    const view = rowsFor(a, this.children);
    const sig = view.shuffled ? 'q|' + view.rows.length + '|' + view.rows.map(r => r.title).join('|') : 'list|' + this.children.length;
    if (sig === this.rowsSig) return view;
    this.rowsSig = sig; this.lastNow = null;
    this.r.inlay.classList.toggle('shuffled', view.shuffled);
    this.r.ol.innerHTML = view.rows.length ? view.rows.slice(0, 300).map((t, k) => `<li ${view.shuffled ? `data-q="${t.q}"` : `data-track="${k}"`}><em>${k + 1}.</em>${esc(t.title)}${t.artist ? ` <span class="ar">– ${esc(t.artist)}</span>` : ''}</li>`).join('')
      : `<li class="np" style="cursor:default"></li><li class="note" style="cursor:default">${this.noList(a)}</li>`;
    this.r.ol.scrollTop = 0;
    return view;
  }
  // the inlay's title: one line if it fits, else two (three beside a cover), set smaller as needed (from the card's own size down to 26px)
  fitTitle() {
    const h = this.r.h1, fit = () => {
      h.style.fontSize = '';
      let fs = parseFloat(getComputedStyle(h).fontSize);
      const lines = () => Math.round((h.scrollHeight - 4) / (fs * 1.15));
      if (lines() <= 1) return;
      const most = this.r.inlay.classList.contains('has-art') ? 3 : 2;   // beside a cover there's less room across
      while (fs > 26 && (lines() > most || h.scrollHeight > h.clientHeight + 1)) { fs -= 1; h.style.fontSize = fs + 'px'; }
    };
    fit();
    if (document.fonts) document.fonts.ready.then(fit);   // again once the card's fonts are in
  }
  noList(a) {
    if (a.system || a.dynamic) return esc(T('Music Assistant picks each track as it plays, so there is no track list. Skip to hear another.'));
    if (a._failed) return esc(T("Music Assistant couldn't get the tracks for this tape ({why}). Play may still work.", { why: a._failed }));
    return esc(T('No tracks on this tape.'));
  }
  blankInlay() {
    this.r.inlay.className = 'dk-inlay blank'; this.r.inlay.removeAttribute('style'); this.r.spec.textContent = '';
    this.r.h1.textContent = T('Pick a tape from the rack');
    this.r.who.textContent = ''; this.r.ol.innerHTML = ''; this.r.hint.textContent = '';
  }

  /* ---------- drawing ---------- */
  render() {
    const isPlay = this.open >= 0 && this.open === this.playIdx();
    this.r.keys.play.classList.toggle('down', isPlay && player.playing);
    this.r.keys.pause.classList.toggle('down', isPlay && !player.playing);
    this.r.led.classList.toggle('on', isPlay && player.playing);
    const qb = isPlay && player.quality ? tierBadge(player.quality.min, player.quality.max) : '';
    if (this.r.q.innerHTML !== qb) this.r.q.innerHTML = qb;
    this.r.led.classList.toggle('paused', isPlay && !player.playing);
    const sh = this.r.keys.shuffle;
    sh.classList.toggle('down', player.shuffle || player.shuffleLocked);
    sh.classList.toggle('locked', player.shuffleLocked);
    sh.setAttribute('aria-pressed', String(player.shuffle || player.shuffleLocked));
    const a = this.open >= 0 && this.items[this.open];
    const view = a ? this.fillRows(a) : null;
    const listed = view && view.rows.length;
    const rows = listed ? this.r.ol.children : [];
    // shuffled with the order known: the list is in playing order, so earlier rows have played
    const done = view && (view.shuffled || !player.shuffle);
    for (let k = 0; k < rows.length; k++) {
      rows[k].classList.toggle('now', isPlay && k === view.now);
      rows[k].classList.toggle('done', isPlay && done && k < view.now);
    }
    const now = isPlay && rows[view.now];
    if (now && now !== this.lastNow) {
      this.lastNow = now;
      const ol = this.r.ol, top = now.offsetTop - ol.offsetTop;
      if (top < ol.scrollTop || top > ol.scrollTop + ol.clientHeight - 40) ol.scrollTop = Math.max(0, top - 38);
    }
    if (isPlay) this.r.hint.textContent = '';
    if (a && !listed) {
      // no list (a system playlist): what is playing now
      const q = isPlay && player.queue, np = this.r.ol.querySelector('.np');
      if (np) {
        np.innerHTML = q && q.title ? `<em>▶</em>${esc(q.title)}${q.artist ? ` <span class="ar">– ${esc(q.artist)}</span>` : ''}` : '';
        np.classList.toggle('now', !!(q && q.title)); np.hidden = !(q && q.title);
      }
    }
    this.renderTime(); this.loop();
  }
  renderTime() {
    const isPlay = this.open >= 0 && this.open === this.playIdx();
    this.setCounter(isPlay ? childElapsed() : 0);
    if (this.packs) {
      // how far through the playlist: the tape moves from the left reel to the right one
      let p = 0;
      if (isPlay) {
        const kids = this.children, total = kids.reduce((s, t) => s + (t.dur || 0), 0), q = player.queue;
        if (total && !player.shuffle && !this.items[this.open].dynamic && (!q || !q.count || q.count === kids.length)) {
          // by running time through the playlist's own list
          const before = kids.slice(0, player.index).reduce((s, t) => s + (t.dur || 0), 0);
          p = Math.min(1, (before + childElapsed()) / total);
        } else if (q && q.count) {
          // the server's queue differs from the list (a dynamic playlist, shuffle): go by place in the queue
          p = Math.min(1, (q.index + (q.dur ? Math.min(1, childElapsed() / q.dur) : 0)) / q.count);
        }
      }
      const rl = Math.sqrt(PACK_MIN ** 2 + (PACK_MAX ** 2 - PACK_MIN ** 2) * (1 - p)), rr = Math.sqrt(PACK_MIN ** 2 + (PACK_MAX ** 2 - PACK_MIN ** 2) * p);
      this.packs[0].setAttribute('r', rl.toFixed(1)); this.packs[1].setAttribute('r', rr.toFixed(1));
      this.radii = [rl, rr];
    }
  }
  // the mechanical counter: MM SS of the current track; a drum rolls on in the last quarter of each step
  setCounter(sec) {
    sec = Math.max(0, sec);
    const s = Math.floor(sec), f = sec - s, roll = f < .75 ? 0 : (f - .75) / .25;
    const m = Math.floor(s / 60) % 100, ss = s % 60;
    const digits = [Math.floor(m / 10), m % 10, Math.floor(ss / 10), ss % 10];
    const mods = [10, 10, 6, 10];
    const rolls = [ss === 59 && m % 10 === 9 ? roll : 0, ss === 59 ? roll : 0, ss % 10 === 9 ? roll : 0, roll];
    this.drums.forEach((b, k) => {
      const [cur, nxt] = b.children, d = digits[k];
      if (cur.textContent !== String(d)) { cur.textContent = d; nxt.textContent = (d + 1) % mods[k]; }
      const y = rolls[k] * 56;
      cur.style.transform = `translateY(${-y}px)`; nxt.style.transform = `translateY(${56 - y}px)`;
    });
  }

  // hubs and VU needles move while a tape plays; the loop stops when everything is still
  loop() {
    if (this.raf) return;
    const step = now => {
      this.raf = 0;
      const active = this.root.classList.contains('active');
      const playing = active && this.open >= 0 && this.open === this.playIdx() && player.playing;
      const winding = active && this.hubs && now < (this.windUntil || 0);
      const dt = this.lastFrame ? Math.min(.1, (now - this.lastFrame) / 1000) : 0; this.lastFrame = now;
      if ((playing || winding) && this.hubs) {
        // tape runs past the head at a steady speed, so the smaller reel turns faster
        const v = winding ? 900 : 120;   // px of tape per second, for the look of it
        this.angle = (this.angle || 0) + dt * v;
        const [rl, rr] = this.radii || [PACK_MAX, PACK_MIN];
        this.hubAngles = this.hubAngles || [0, 0];
        this.hubAngles[0] -= dt * v / rl * 57.3; this.hubAngles[1] -= dt * v / rr * 57.3;
        this.hubs[0].setAttribute('transform', `rotate(${this.hubAngles[0].toFixed(1)} ${CX1} ${CY})`);
        this.hubs[1].setAttribute('transform', `rotate(${this.hubAngles[1].toFixed(1)} ${CX2} ${CY})`);
        this.setCounter(childElapsed());
      }
      // VU: one simulated programme level for both channels, with a touch of difference between them
      if (playing) {
        if (now > this.nextTarget) { this.target = .45 + Math.random() * .4 + (Math.random() < .15 ? .15 : 0); this.nextTarget = now + 90 + Math.random() * 160; }
      } else this.target = 0;
      const k = this.target > this.level ? .35 : .08;   // quick to rise, slow to fall, like a real meter
      this.level += (this.target - this.level) * k;
      const j = () => (Math.random() - .5) * .04;
      const ang = l => (-40 + 72 * Math.max(0, Math.min(1.05, l))).toFixed(1);
      this.r.nl.style.transform = `rotate(${ang(this.level + j())}deg)`;
      this.r.nr.style.transform = `rotate(${ang(this.level + j())}deg)`;
      if (active && (playing || winding || this.level > .005)) this.raf = requestAnimationFrame(step); else this.lastFrame = 0;
    };
    this.raf = requestAnimationFrame(step);
  }
  // Music Assistant: the Level slider, and tapping "Level" mutes (it then says MUTED). An IR amp: the slider is a
  // spring-loaded lever that rests in the middle; push it left or right and the steps come quicker the further it goes
  renderVolume() {
    if (!this.r) return;
    const ir = irMode(), box = this.r.volBox;
    box.classList.toggle('jog', ir); box.classList.toggle('muted', !ir && player.muted);
    this.r.mute.textContent = T(ir ? (hasIrMute() ? 'Mute' : 'Level') : player.muted ? 'Muted' : 'Level');
    this.r.mute.setAttribute('aria-label', ir ? T('Mute or unmute the amp') : player.muted ? T('Unmute') : T('Mute'));
    this.r.vol.setAttribute('aria-label', ir ? T('Volume: push left to turn down, right to turn up') : T('Volume'));
    if (!ir) this.r.vol.value = player.volume; else if (!this.jogT) this.r.vol.value = 50;
  }
  hint(left) {
    if (this.open < 0 || this.open === this.playIdx()) return;
    this.r.hint.textContent = (player.item ? T('Back to what is playing') : T('Back on the rack')) + ' ' + T('in {n}s', { n: left });
  }

  /* ---------- the view in the app ---------- */
  activate() { this.root.classList.add('active'); this.lettersEl.classList.add('active'); this.ctx.setGlow(null); this.render(); this.updateLetter(); }
  deactivate() { this.root.classList.remove('active'); this.lettersEl.classList.remove('active'); }

  /* ---------- A-Z along the rack ---------- */
  buildLetters() {
    this.lettersEl.innerHTML = ''; this.firstOf = {}; this.activeL = null;
    this.items.forEach((a, i) => { if (!(a._letter in this.firstOf)) this.firstOf[a._letter] = i; });
    ['#', ...'ABCDEFGHIJKLMNOPQRSTUVWXYZ'].forEach(L => {
      const btn = document.createElement('button'); btn.textContent = L; btn.dataset.l = L;
      if (!(L in this.firstOf)) btn.disabled = true;
      btn.addEventListener('click', () => this.rackTo(this.firstOf[L]));
      this.lettersEl.appendChild(btn);
    });
    this.updateLetter();
  }
  // slide the rack so that tape i is at its left end
  rackTo(i) {
    const rack = this.r.rack, s = this.spines[i]; if (!s) return;
    this.stopCoast(); cancelAnimationFrame(this.rackAnim);
    const k = this.ctx.scale(), at = rack.scrollLeft + (s.getBoundingClientRect().left - rack.getBoundingClientRect().left) / k;
    const x = Math.max(0, Math.min(at - 24, rack.scrollWidth - rack.clientWidth)), sx = rack.scrollLeft, t0 = performance.now();
    const step = now => { const p = Math.min(1, (now - t0) / 700), e = 1 - Math.pow(1 - p, 3);
      rack.scrollLeft = sx + (x - sx) * e; if (p < 1) this.rackAnim = requestAnimationFrame(step); };
    this.rackAnim = requestAnimationFrame(step);
  }
  // the letter of the first tape showing at the rack's left end is lit
  updateLetter() {
    const rack = this.r.rack, sp = this.spines; if (!sp || !sp.length) return;
    const edge = rack.getBoundingClientRect().left + 30 * this.ctx.scale(); let i = sp.findIndex(s => s.getBoundingClientRect().right > edge); if (i < 0) i = sp.length - 1;
    const L = this.items[i]._letter;
    if (L !== this.activeL) { this.activeL = L; [...this.lettersEl.children].forEach(b => b.classList.toggle('on', b.dataset.l === L)); }
  }
  isBrowsing() { return this.open >= 0 && this.open !== this.playIdx(); }
  onPlayerChanged(prevItem) {
    const prevIdx = prevItem && this.index.has(prevItem.key) ? this.index.get(prevItem.key) : -1;
    const i = this.playIdx();
    // a playlist started elsewhere goes into the deck, unless you have another tape in it to look at
    if (i >= 0 && (this.open < 0 || this.open === prevIdx)) this.openItem(i);
    this.render();
  }
  showPlaying() { const i = this.playIdx(); if (i >= 0 && this.open !== i) this.openItem(i); }

  /* ---------- input ---------- */
  bindInput() {
    const root = this.root, ctx = this.ctx;
    // hold Play, or a track on the inlay: play it now, next, or at the end of the queue
    onHold(root, '[data-act=play], .dk-inlay li[data-track]', t => {
      if (this.open < 0) return;
      const a = this.items[this.open], isPlay = this.open === this.playIdx(), li = t.closest('li[data-track]');
      const k = li ? +li.dataset.track : null, name = li ? this.children[k].title : a.title;
      ctx.menu(li || t, name, [
        { label: T('Play now'), sub: li ? T('From this track') : '', run: () => li && isPlay ? jump(k) : play(a, k) },
        { label: T('Play next'), sub: T('After the track that is playing'), run: () => enqueue(a, 'next', k).then(() => ctx.toast(T('Plays next: {name}', { name }))) },
        { label: T('Add to end of queue'), run: () => enqueue(a, 'add', k).then(() => ctx.toast(T('Added to the queue: {name}', { name }))) },
      ]);
    });
    root.addEventListener('click', e => {
      if (wasHeld(root)) return;   // the release after a hold
      if (this.sup) return;
      const sp = e.target.closest('.tsp');
      if (sp) { this.openItem(+sp.dataset.i); return; }
      const key = e.target.closest('[data-act]');
      if (key) {
        ctx.touch();
        const a = key.dataset.act, isPlay = this.open >= 0 && this.open === this.playIdx();
        if (a === 'eject') this.eject();
        else if (a === 'play') { if (this.open >= 0) ctx.act(() => isPlay ? (player.playing ? null : toggle()) : play(this.items[this.open])); }
        else if (a === 'pause') { if (isPlay) ctx.act(toggle); }
        else if (a === 'stop') { if (isPlay) ctx.act(() => stop()); }
        else if (a === 'next') { if (isPlay) ctx.act(next); }
        else if (a === 'prev') { if (isPlay) ctx.act(prev); }
        else if (a === 'mute') ctx.act(toggleMute);
        else if (a === 'shuffle') {
          if (player.shuffleLocked) ctx.toast(T('Music Assistant is choosing the tracks for this one'));
          else { const on = !player.shuffle; ctx.act(() => setShuffle(on)); }
        }
        return;
      }
      const qr = e.target.closest('[data-q]');
      if (qr && this.open >= 0 && this.open === this.playIdx()) { const q = +qr.dataset.q; ctx.act(() => jumpQueue(q)); return; }
      const row = e.target.closest('[data-track]');
      if (row && this.open >= 0) {
        const k = +row.dataset.track, isPlay = this.open === this.playIdx();
        ctx.act(() => isPlay ? jump(k) : play(this.items[this.open], k));
      }
    });
    root.addEventListener('input', e => { if (e.target.matches('.dk-vol input') && !irMode()) setVolume(+e.target.value); });
    // the IR lever
    const jog = () => {
      const off = (+this.r.vol.value - 50) / 50, a = Math.abs(off);
      if (a > 0.12) step(Math.sign(off));
      this.jogT = setTimeout(jog, a > 0.12 ? 430 - 330 * a : 60);
    };
    root.addEventListener('pointerdown', e => {
      if (!e.target.matches('.dk-vol input') || !irMode()) return;
      ctx.touch(); clearTimeout(this.jogT); this.jogT = setTimeout(jog, 30);
    });
    const unjog = () => { if (!this.jogT) return; clearTimeout(this.jogT); this.jogT = 0; letGo(); this.r.vol.value = 50; };
    addEventListener('pointerup', unjog); addEventListener('pointercancel', unjog); addEventListener('blur', unjog);
    // the rack scrolls sideways; a mouse can drag it
    const rack = this.r.rack;
    const fl = flick(); let stopCoast = () => false;
    this.stopCoast = () => stopCoast();   // (a letter stops a glide)
    rack.addEventListener('scroll', () => this.updateLetter(), { passive: true });
    rack.addEventListener('pointerdown', e => { cancelAnimationFrame(this.rackAnim);
      if (stopCoast()) { this.sup = true; addEventListener('pointerup', () => setTimeout(() => this.sup = false, 0), { once: true }); }   // stopping a glide isn't a tap
      if (e.pointerType === 'mouse') this.drag = { x: e.clientX, left: rack.scrollLeft, moved: false };
    });
    addEventListener('pointermove', e => {
      if (!this.drag) return;
      const dx = (e.clientX - this.drag.x) / ctx.scale();
      if (Math.abs(dx) > 6) this.drag.moved = true;
      if (this.drag.moved) { rack.scrollLeft = this.drag.left - dx; fl.track(dx); }
    });
    addEventListener('pointerup', () => { if (this.drag) { if (this.drag.moved) { this.sup = true; setTimeout(() => this.sup = false, 0); stopCoast = fl.coast(rack, 'scrollLeft', -1, .955, 8); } this.drag = null; } });
    dragScroll(root, '.dk-inlay ol', ctx.scale);   // the inlay card's track list, dragged up and down
    rack.addEventListener('wheel', e => { if (Math.abs(e.deltaY) > Math.abs(e.deltaX)) { e.preventDefault(); rack.scrollLeft += e.deltaY; } }, { passive: false });
  }
  key(e) {
    const isPlay = this.open >= 0 && this.open === this.playIdx();
    if (e.key === ' ') { e.preventDefault(); if (this.open >= 0) this.ctx.act(() => isPlay ? toggle() : play(this.items[this.open])); }
    else if (e.key === 'ArrowRight' && isPlay) this.ctx.act(next);
    else if (e.key === 'ArrowLeft' && isPlay) this.ctx.act(prev);
    else if (e.key === 'Escape') this.eject();
  }
}
