// Deck view (playlists): a cassette deck, a handwritten inlay card with the track list, and a rack of
// cassette cases. Tapping a case loads it into the deck (and the inlay shows its tracks); it only
// plays when you press Play or tap a track. The counter shows minutes and seconds of the current
// track; the hubs turn and the tape moves from one reel to the other through the playlist; the VU
// meters are simulated (MASS doesn't receive the audio), moving together while it plays.

import { esc } from '../core/util.js';
import { player, childElapsed, play, jump, next, prev, toggle, stop, setVolume } from '../core/player.js';
import { styleItem, loadPalette } from './look.js';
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
function cassetteSVG(a) {
  const band = a.pal[2], wx = CX1 - 58, ww = CX2 - CX1 + 116, wy = CY - 46;
  const screws = [[3.2, 3.2], [CW / MM - 3.2, 3.2], [3.2, CH / MM - 3.2], [CW / MM - 3.2, CH / MM - 3.2], [CW / MM / 2, CH / MM - 14.5]];
  return `<svg viewBox="0 0 ${CW} ${CH}" xmlns="http://www.w3.org/2000/svg">
  <defs><linearGradient id="dk-sh" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5b6066" stop-opacity=".92"/><stop offset="1" stop-color="#2e3236" stop-opacity=".95"/></linearGradient>
    <clipPath id="dk-w"><rect x="${wx}" y="${wy}" width="${ww}" height="92" rx="12"/></clipPath>
    <linearGradient id="dk-gl" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".18"/><stop offset=".4" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>
  <rect x="2" y="2" width="${CW - 4}" height="${CH - 4}" rx="${3 * MM}" fill="url(#dk-sh)" stroke="#111" stroke-width="3"/>
  <rect x="${5 * MM}" y="${4 * MM}" width="${CW - 10 * MM}" height="${CH - 17 * MM}" rx="${1.5 * MM}" fill="#f4efe1"/>
  <rect x="${5 * MM}" y="${4 * MM}" width="${CW - 10 * MM}" height="${4.2 * MM}" fill="${band}"/>
  <text x="${7 * MM}" y="${7.3 * MM}" font-family="Barlow Condensed" font-weight="700" font-size="17" letter-spacing="2" fill="#fff">MASS CHROMIUM · C90</text>
  <rect x="${CW - 12.5 * MM}" y="${4.4 * MM}" width="${5.5 * MM}" height="${3.4 * MM}" rx="3" fill="#fff"/>
  <text x="${CW - 9.75 * MM}" y="${7.3 * MM}" text-anchor="middle" font-family="Barlow Condensed" font-weight="700" font-size="18" fill="${band}">A</text>
  <line x1="${7 * MM}" y1="${14.6 * MM}" x2="${CW - 7 * MM}" y2="${14.6 * MM}" stroke="#a9b8d3" stroke-width="1.4"/>
  <text x="${8 * MM}" y="${13.9 * MM}" font-family="Permanent Marker" font-size="${a.title.length > 22 ? 24 : 32}" fill="#1b1b1b" transform="rotate(-1.2 ${8 * MM} ${13.6 * MM})">${esc(a.title.length > 34 ? a.title.slice(0, 33) + '…' : a.title)}</text>
  <g clip-path="url(#dk-w)">
    <rect x="0" y="0" width="${CW}" height="${CH}" fill="#1c1e21"/>
    <circle class="packL" cx="${CX1}" cy="${CY}" r="${PACK_MAX}" fill="#4a3324" stroke="#6b4a33" stroke-width="2"/>
    <circle class="packR" cx="${CX2}" cy="${CY}" r="${PACK_MIN}" fill="#4a3324" stroke="#6b4a33" stroke-width="2"/>
    ${hubSVG(CX1, 'hubL')}${hubSVG(CX2, 'hubR')}
    <rect x="0" y="0" width="${CW}" height="${CH}" fill="url(#dk-gl)"/>
  </g>
  <rect x="${wx}" y="${wy}" width="${ww}" height="92" rx="12" fill="none" stroke="#111" stroke-width="2.5"/>
  <path d="M${15 * MM} ${CH - 2} L${19 * MM} ${CH - 12 * MM} H${CW - 19 * MM} L${CW - 15 * MM} ${CH - 2} Z" fill="#26292d" stroke="#111" stroke-width="2"/>
  <rect x="${CW / 2 - 4 * MM}" y="${CH - 9 * MM}" width="${8 * MM}" height="${5 * MM}" rx="3" fill="#0b0b0b"/>
  <circle cx="${CW / 2 - 13 * MM}" cy="${CH - 6 * MM}" r="${1.6 * MM}" fill="#0b0b0b"/><circle cx="${CW / 2 + 13 * MM}" cy="${CH - 6 * MM}" r="${1.6 * MM}" fill="#0b0b0b"/>
  ${screws.map(([x, y]) => `<circle cx="${x * MM}" cy="${y * MM}" r="7" fill="#9aa0a6" stroke="#333" stroke-width="1.5"/><path d="M${x * MM - 4} ${y * MM} h8" stroke="#333" stroke-width="1.5"/>`).join('')}
  </svg>`;
}
const VU_FACE = `<svg viewBox="0 0 120 96"><path d="M14 40 A60 60 0 0 1 106 40" fill="none" stroke="#3a3a3a" stroke-width="1.5"/>
  <path d="M84 30 A60 60 0 0 1 106 40" fill="none" stroke="#c0261d" stroke-width="4"/>
  <text x="60" y="64" text-anchor="middle" font-family="Barlow Condensed" font-weight="700" font-size="14" fill="#5a4a1a">VU</text></svg>`;

export class DeckView {
  constructor(section, ctx) {
    this.section = section; this.ctx = ctx;
    this.items = []; this.index = new Map();
    this.open = -1; this.children = [];
    this.angle = 0; this.level = 0; this.target = 0; this.nextTarget = 0; this.lastFrame = 0; this.raf = 0; this.drag = null; this.sup = false;
    this.root = document.createElement('div');
    this.root.className = 'deck-view view'; this.root.setAttribute('aria-label', section.label);
    ctx.stage.insertBefore(this.root, ctx.stage.querySelector('#board'));
    this.lettersEl = document.createElement('div');   // no A-Z for the rack
    ctx.letters.appendChild(this.lettersEl);
    this.build();
    this.bindInput();
  }

  build() {
    this.root.innerHTML = `<div class="dk">
      <div class="dk-brand"><span class="dk-logo">MASS</span>
      <span class="dk-stripes"><i style="background:#ff5a36"></i><i style="background:#ffb347"></i><i style="background:#ffe36b"></i><i style="background:#3fb6c9"></i></span></div>
      <span class="dk-model">STEREO CASSETTE DECK · MS-2560</span>
      <div class="dk-col"><span class="dk-lbl">Eject</span><button class="dk-eject" data-act="eject" aria-label="Eject">⏏</button>
        <span class="dk-lbl" style="margin-top:16px">Rec · Off · Play</span><div class="dk-sw"></div><span class="dk-lbl" style="margin-top:12px">Power</span><div class="dk-pw"></div></div>
      <div class="dk-door"><div class="dk-window empty"><div class="dk-cass"></div><div class="dk-tint"></div></div><div class="dk-motto dk-lbl">Chromium Logic Control</div></div>
      <div class="dk-keys">
        <button data-act="pause" aria-label="Pause"><b></b><span>PAUSE</span></button>
        <button data-act="prev" aria-label="Previous track"><b></b><span>◀◀</span></button>
        <button data-act="stop" aria-label="Stop"><b></b><span>■</span></button>
        <button data-act="play" aria-label="Play"><b></b><span>▶</span></button>
        <button data-act="next" aria-label="Next track"><b></b><span>▶▶</span></button>
      </div>
      <div class="dk-right">
        <div><div class="dk-lbl">Tape counter</div><div class="dk-counter" style="margin-top:6px"></div></div>
        <div><div class="dk-lbl">Tape</div><div class="dk-tapes" style="margin-top:6px"><span><u></u>NORMAL</span><span class="on"><u></u>CHROMIUM</span><span><u></u>METAL</span></div>
          <div class="dk-fine" style="margin-top:6px">Optimised for Chromium.<br>Other browsers may hiss.</div></div>
        <div class="dk-vu"><div>${VU_FACE}<i class="nl"></i><span>L</span></div><div>${VU_FACE}<i class="nr"></i><span>R</span></div></div>
        <div class="dk-vol"><span class="dk-lbl">Level</span><input type="range" min="0" max="100" value="${player.volume}" aria-label="Volume"></div>
      </div>
    </div>
    <div class="dk-inlay blank"><span class="side">A</span><h1></h1><div class="who"></div><ol></ol><div class="hint"></div></div>
    <div class="dk-rack"></div>`;
    const q = s => this.root.querySelector(s);
    this.r = { win: q('.dk-window'), cass: q('.dk-cass'), counter: q('.dk-counter'), nl: q('.nl'), nr: q('.nr'), vol: q('.dk-vol input'),
      inlay: q('.dk-inlay'), h1: q('.dk-inlay h1'), who: q('.dk-inlay .who'), ol: q('.dk-inlay ol'), hint: q('.dk-inlay .hint'), rack: q('.dk-rack'),
      keys: Object.fromEntries([...this.root.querySelectorAll('.dk-keys button')].map(b => [b.dataset.act, b])) };
    this.r.counter.innerHTML = '<b><span></span><span></span></b><b><span></span><span></span></b><i></i><b><span></span><span></span></b><b><span></span><span></span></b>';
    this.drums = [...this.r.counter.querySelectorAll('b')];
    this.setCounter(0);
    this.blankInlay();
  }

  /* ---------- items ---------- */
  setItems(items) {
    items.forEach(a => { styleItem(a); a._sort = this.section.sort(a); });
    items.sort((x, y) => x._sort.localeCompare(y._sort));
    this.items = items;
    this.index = new Map(items.map((a, i) => [a.key, i]));
    this.r.rack.innerHTML = items.map((a, i) => `<div class="tsp" data-i="${i}" role="button" aria-label="${esc(a.title)}" style="--j:${a.pal[0]};--t:${a.pal[1]};--b:${a.pal[2]}">
      <div class="j"><i></i><i></i><span>${esc(a.title)}</span><small>C90 · ${String(i + 1).padStart(2, '0')}</small></div></div>`).join('');
    this.spines = [...this.r.rack.querySelectorAll('.tsp')];
    if (!items.length) this.r.rack.insertAdjacentHTML('afterend', `<div class="dk-empty">${esc(this.ctx.emptyText(this.section))}</div>`);
    // colours from playlist artwork, three at a time
    const todo = items.map((a, i) => i).filter(i => items[i].image);
    const run = async () => { while (todo.length) { const i = todo.shift(), a = items[i]; const p = await loadPalette(this.ctx.backend.imageURL(a, 64)); if (p) { a.pal = p; this.colour(i); } } };
    run(); run(); run();
  }
  colour(i) {
    const a = this.items[i], s = this.spines[i]; if (!s) return;
    s.style.setProperty('--j', a.pal[0]); s.style.setProperty('--t', a.pal[1]); s.style.setProperty('--b', a.pal[2]);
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
    let children;
    try { children = await this.ctx.backend.children(a); } catch (e) { this.ctx.toast('Could not load the tracks: ' + e.message); return; }
    if (tok !== this.tok) return;
    this.open = i; this.children = children;
    this.r.cass.innerHTML = cassetteSVG(a);
    this.hubs = [this.r.cass.querySelector('.hubL'), this.r.cass.querySelector('.hubR')];
    this.packs = [this.r.cass.querySelector('.packL'), this.r.cass.querySelector('.packR')];
    this.r.win.classList.remove('empty');
    this.fillInlay(a);
    this.spines.forEach((s, k) => s.classList.toggle('out', k === i));
    this.ctx.touch();
    this.render(); this.loop();
  }
  closeOpen() {
    this.open = -1; this.children = [];
    this.r.win.classList.add('empty');
    this.spines && this.spines.forEach(s => s.classList.remove('out'));
    this.blankInlay(); this.render();
  }
  eject() {
    if (this.open < 0) return;
    if (this.open === this.playIdx()) this.ctx.act(() => stop());
    this.closeOpen();
  }

  fillInlay(a) {
    const kids = this.children;
    this.r.inlay.classList.remove('blank');
    this.r.h1.textContent = a.title;
    const mins = Math.round(kids.reduce((s, t) => s + (t.dur || 0), 0) / 60);
    this.r.who.textContent = [a.artist, kids.length ? kids.length + ' tracks' : '', mins ? mins + ' min' : ''].filter(Boolean).join(' · ');
    this.r.ol.innerHTML = kids.length ? kids.slice(0, 300).map((t, k) => `<li data-track="${k}"><em>${k + 1}.</em>${esc(t.title)}${t.artist ? ` <span class="ar">– ${esc(t.artist)}</span>` : ''}</li>`).join('')
      : `<li style="cursor:default">${a.dynamic ? 'This one changes every time it plays.' : 'No tracks on this tape.'}</li>`;
    this.r.ol.scrollTop = 0; this.lastNow = null;
  }
  blankInlay() {
    this.r.inlay.classList.add('blank');
    this.r.h1.textContent = 'Pick a tape from the rack';
    this.r.who.textContent = ''; this.r.ol.innerHTML = ''; this.r.hint.textContent = '';
  }

  /* ---------- drawing ---------- */
  render() {
    const isPlay = this.open >= 0 && this.open === this.playIdx();
    this.r.keys.play.classList.toggle('down', isPlay && player.playing);
    this.r.keys.pause.classList.toggle('down', isPlay && !player.playing);
    const rows = this.r.ol.children;
    for (let k = 0; k < rows.length; k++) {
      rows[k].classList.toggle('now', isPlay && k === player.index);
      rows[k].classList.toggle('done', isPlay && k < player.index);
    }
    const now = isPlay && rows[player.index];
    if (now && now !== this.lastNow) {
      this.lastNow = now;
      const ol = this.r.ol, top = now.offsetTop - ol.offsetTop;
      if (top < ol.scrollTop || top > ol.scrollTop + ol.clientHeight - 40) ol.scrollTop = Math.max(0, top - 38);
    }
    if (isPlay) this.r.hint.textContent = '';
    const a = this.open >= 0 && this.items[this.open];
    if (a && (a.dynamic || !this.children.length)) {
      const q = isPlay && player.queue;
      const first = this.r.ol.firstElementChild;
      if (first) first.innerHTML = q && q.title ? `<em>▶</em>${esc(q.title)}${q.artist ? ` <span class="ar">– ${esc(q.artist)}</span>` : ''}`
        : (a.dynamic ? 'This one changes every time it plays.' : 'No tracks on this tape.');
      if (first) first.classList.toggle('now', !!(q && q.title));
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
        if (total && !this.items[this.open].dynamic && (!q || !q.count || q.count === kids.length)) {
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
      const dt = this.lastFrame ? Math.min(.1, (now - this.lastFrame) / 1000) : 0; this.lastFrame = now;
      if (playing && this.hubs) {
        // tape runs past the head at a steady speed, so the smaller reel turns faster
        const v = 120;   // px of tape per second, for the look of it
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
      if (active && (playing || this.level > .005)) this.raf = requestAnimationFrame(step); else this.lastFrame = 0;
    };
    this.raf = requestAnimationFrame(step);
  }
  renderVolume() { if (this.r) this.r.vol.value = player.volume; }
  hint(left) {
    if (this.open < 0 || this.open === this.playIdx()) return;
    this.r.hint.textContent = (player.item ? 'Back to what is playing' : 'Back on the rack') + ' in ' + left + 's';
  }

  /* ---------- the view in the app ---------- */
  activate() { this.root.classList.add('active'); this.ctx.setGlow(null); this.render(); }
  deactivate() { this.root.classList.remove('active'); }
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
    root.addEventListener('click', e => {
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
        return;
      }
      const row = e.target.closest('[data-track]');
      if (row && this.open >= 0) {
        const k = +row.dataset.track, isPlay = this.open === this.playIdx();
        ctx.act(() => isPlay ? jump(k) : play(this.items[this.open], k));
      }
    });
    root.addEventListener('input', e => { if (e.target.matches('.dk-vol input')) setVolume(+e.target.value); });
    // the rack scrolls sideways; a mouse can drag it
    const rack = this.r.rack;
    rack.addEventListener('pointerdown', e => { if (e.pointerType === 'mouse') this.drag = { x: e.clientX, left: rack.scrollLeft, moved: false }; });
    addEventListener('pointermove', e => {
      if (!this.drag) return;
      const dx = (e.clientX - this.drag.x) / ctx.scale();
      if (Math.abs(dx) > 6) this.drag.moved = true;
      if (this.drag.moved) rack.scrollLeft = this.drag.left - dx;
    });
    addEventListener('pointerup', () => { if (this.drag) { if (this.drag.moved) { this.sup = true; setTimeout(() => this.sup = false, 0); } this.drag = null; } });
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
