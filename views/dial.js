// Dial view: a tuning scale that scrolls under a fixed needle, a plate showing the station and
// what is on, a tuning knob, a volume knob, and preset keys. Rest on a station (or press its key,
// or tap its name) and it tunes in. Used by radio; the valve-radio skin gives it its look.

import { tierBadge } from '../core/sources.js';
import { esc, norm } from '../core/util.js';
import { t as tr, mark } from '../core/i18n.js';   // (tr: t and T are taken here)
import { config, diag } from '../core/config.js';
import { getSetting, setSetting } from '../core/settings.js';
import { player, isLoaded, play, stop, setVolume } from '../core/player.js';
import { irMode, hasIrMute, step, toggleMute } from '../core/amp.js';
import { bus } from '../core/bus.js';
import { styleItem, stageAccent, loadPalette } from './look.js';

const FMIN = 87.5, PPM = 140, DPAD = 880, LOCK = 0.25, SNAP = 0.6, PRESET_KEYS = 7, HOLD_MS = 800;

const markOf = name => { const w = String(name).replace(/^(the|radio)\s+/i, '').split(/\s+/); return (w[0] || '?').slice(0, 7); };

// two image addresses for the same picture (Music Assistant's image proxy by id, at any size)? Until a station's
// now-playing art arrives, Music Assistant gives the station's own logo as the "now playing" image.
const proxyId = u => { const m = /\/imageproxy\/([^?/]+)/.exec(u || ''); return m ? m[1] : u; };
const sameImage = (a, b) => !!a && !!b && proxyId(a) === proxyId(b);

export class DialView {
  constructor(section, ctx) {
    this.section = section; this.ctx = ctx;
    this.items = []; this.index = new Map();
    this.lock = -1; this.user = false; this.down = false; this.drag = null; this.sup = false; this.kd = null;
    this.dwell = 0; this.snapT = 0; this.fmax = 108;
    this.root = document.createElement('div');
    this.root.className = 'dial-view view'; this.root.setAttribute('aria-label', section.label);
    ctx.stage.insertBefore(this.root, ctx.stage.querySelector('#strip'));
    this.bindInput();
  }

  /* ---------- stations ---------- */
  setItems(items) {
    const n = items.length;
    const hasFreq = items.every(s => typeof s.freq === 'number');
    if (!hasFreq) {
      // stations from Music Assistant have no frequency: spread them along the scale in name order
      items.sort((a, b) => norm(a.title).localeCompare(norm(b.title)));
      const step = Math.max(1.3, 20.5 / (n + 1));
      items.forEach((s, i) => { s.freq = +(FMIN + (i + 1) * step).toFixed(1); });
    }
    items.sort((a, b) => a.freq - b.freq);
    this.fmax = Math.max(108, Math.ceil(((items[n - 1] && items[n - 1].freq) || 100) + 1));
    items.forEach(s => {
      if (!s.pal) styleItem(s);
      s.label = s.title;   // the scale and the keys wrap long names onto two lines
      s.mark = s.mark || markOf(s.title);
      if (!s.genre) s.genre = mark('Radio');
    });
    this.items = items;
    this.index = new Map(items.map((s, i) => [s.key, i]));
    this.build();
    // colours from station logos
    items.forEach((s, i) => { if (s.image && !s.palDone) { s.palDone = true; loadPalette(this.ctx.backend.imageURL(s, 64)).then(p => { if (p) { s.pal = p; if (i === this.lock || i === this.tunedIdx()) this.update(); } }); } });
  }
  get count() { return this.items.length; }
  find(key) { return this.index.has(key) ? this.items[this.index.get(key)] : null; }
  tunedIdx() { return player.item && this.index.has(player.item.key) ? this.index.get(player.item.key) : -1; }
  colors(s) { return { bg: s.pal[0], fg: s.pal[1], acc: stageAccent(s.pal) }; }
  /* ---------- preset keys: hold a key to save the station you're tuned to ---------- */
  // each key holds { key, title } or null. Saved choices win; otherwise radio_presets from config.js,
  // otherwise (demo only) the demo's presets; otherwise the keys start blank.
  loadSlots() {
    let slots = getSetting('radio.presets');
    if (!Array.isArray(slots)) {
      slots = Array(PRESET_KEYS).fill(null);
      const pick = s => s ? { key: s.key, title: s.title } : null;
      if (config.radioPresets.length)
        config.radioPresets.slice(0, PRESET_KEYS).forEach((n, i) => { slots[i] = pick(this.items.find(s => norm(s.title) === norm(n))); });
      else if (config.demo)
        this.items.forEach(s => { if (s.preset >= 1 && s.preset <= PRESET_KEYS) slots[s.preset - 1] = pick(s); });
    }
    this.slots = Array.from({ length: PRESET_KEYS }, (_, i) => slots[i] || null);
  }
  // the station on a key, or -1 (matched by id, then by name in case the library was rebuilt)
  slotIdx(n) {
    const sl = this.slots && this.slots[n]; if (!sl) return -1;
    if (this.index.has(sl.key)) return this.index.get(sl.key);
    return this.items.findIndex(s => norm(s.title) === norm(sl.title));
  }
  keysHTML() {
    return this.slots.map((_, n) => {
      const i = this.slotIdx(n);
      return i >= 0 ? `<button class="pk" data-k="${n}"><u></u><span>${esc(this.items[i].label)}</span></button>`
        : `<button class="pk empty" data-k="${n}" aria-label="${esc(tr('Empty key: hold to save the tuned station'))}"><u></u><span></span></button>`;
    }).join('') + `<button class="pk off down" data-k="off"><u></u><span>${esc(tr('Off'))}</span></button>`;
  }
  renderKeys() {
    const box = this.root.querySelector('.d-keys'); if (!box) return;
    box.innerHTML = this.keysHTML();
    this.r.keys = [...box.querySelectorAll('.pk')];
    this.update();
  }
  saveSlot(n) {
    const t = this.tunedIdx(), i = t >= 0 ? t : this.lock;
    if (i < 0) { this.ctx.toast(tr('Tune to a station first, then hold a key to save it')); return; }
    const s = this.items[i];
    this.slots[n] = { key: s.key, title: s.title };
    setSetting('radio.presets', this.slots);
    this.renderKeys();
    const el = this.r.keys[n]; if (el) { el.classList.add('saved'); setTimeout(() => el.classList.remove('saved'), 1600); }
    this.ctx.toast(tr('Saved {station} to key {n}', { station: s.title, n: n + 1 }));
  }

  xOf(f) { return DPAD + (f - FMIN) * PPM; }
  leftOf(f) { return (f - FMIN) * PPM; }

  build() {
    const W = DPAD * 2 + (this.fmax - FMIN) * PPM;
    let nums = ''; for (let f = Math.ceil(FMIN); f <= this.fmax; f++) nums += `<span class="d-n" style="left:${this.xOf(f)}px">${f}</span>`;
    const sts = this.items.map((s, i) => `<div class="d-st" data-i="${i}" style="left:${this.xOf(s.freq)}px;--dc:${s.pal[0]}"><b>${esc(s.label)}</b><i></i></div>`).join('');
    this.loadSlots();
    const keys = this.keysHTML();
    this.root.innerHTML = `<div class="d-cab"><div class="d-body">
      <div class="d-grille"><div class="d-plate">
        <div class="d-logo idle" data-act="logo"></div>
        <div class="d-info"><div class="d-eye"></div><h1></h1><div class="d-now"></div></div>
        <div class="d-tube off" title="Tuning indicator"></div>
      </div></div>
      <div class="d-rail"><span>MASS</span></div>
      <div class="d-panel">
        <div class="d-knob kv"><div class="kn"><i></i></div><em>${esc(tr('Volume'))}</em></div>
        <div class="d-glass"><div class="d-scroll"><div class="d-inner" style="width:${W}px">
          <div class="d-t t1" style="background-position-x:${DPAD}px"></div>
          <div class="d-t t2" style="background-position-x:${DPAD}px"></div>
          <div class="d-t t3" style="background-position-x:${DPAD + PPM / 2}px"></div>${nums}${sts}</div></div>
          <div class="d-needle"></div><div class="d-empty"></div></div>
        <div class="d-keys">${keys}</div>
        <div class="d-knob kt"><div class="kn"><i></i></div><em>${esc(tr('Tuning'))}</em></div>
      </div></div></div>`;
    const q = s => this.root.querySelector(s);
    this.scroll = q('.d-scroll');
    this.r = { logo: q('.d-logo'), eye: q('.d-eye'), h1: q('h1'), now: q('.d-now'), tube: q('.d-tube'), empty: q('.d-empty'),
      sts: [...this.root.querySelectorAll('.d-st')], keys: [...this.root.querySelectorAll('.pk')],
      kv: q('.kv .kn'), kvl: q('.kv em'), tk: q('.kt .kn') };
    if (!this.items.length) this.r.empty.textContent = this.ctx.emptyText(this.section);
    this.scroll.addEventListener('scroll', () => this.onScroll(), { passive: true });
    this.renderVolume();
    this.centre(false);
  }
  // put the needle on the playing station, or just before the first one
  centre(smooth) {
    const t = this.tunedIdx(), f = t >= 0 ? this.items[t].freq : (this.items[0] ? this.items[0].freq - 0.4 : 98);
    if (smooth) this.scroll.scrollTo({ left: this.leftOf(f), behavior: 'smooth' }); else this.scroll.scrollLeft = this.leftOf(f);
    this.onScroll(); this.update();
  }

  nearest(f) { let bi = -1, bd = 1e9; this.items.forEach((s, i) => { const d = Math.abs(s.freq - f); if (d < bd) { bd = d; bi = i; } }); return { i: bi, d: bd }; }
  onScroll() {
    const f = FMIN + this.scroll.scrollLeft / PPM;
    this.r.tk.style.transform = `rotate(${this.scroll.scrollLeft * 0.4}deg)`;
    const n = this.nearest(f), lock = n.d < LOCK ? n.i : -1;
    // the magic eye closes as the needle comes onto a station
    this.r.tube.style.setProperty('--w', (4 + Math.min(1, n.d / SNAP) * 66).toFixed(1) + 'deg');
    if (lock !== this.lock) {
      this.lock = lock; clearTimeout(this.dwell);
      if (lock >= 0 && lock !== this.tunedIdx() && this.user) this.armDwell(lock);
      this.update();
    }
    clearTimeout(this.snapT); this.snapT = setTimeout(() => this.snap(), 160);
  }
  armDwell(l) { clearTimeout(this.dwell); this.dwell = setTimeout(() => { if (this.lock === l && !this.down) this.tune(l); }, 1200); }
  snap() {
    if (this.down || !this.items.length) return;
    const f = FMIN + this.scroll.scrollLeft / PPM, n = this.nearest(f);
    if (n.d < SNAP) { const x = this.leftOf(this.items[n.i].freq); if (Math.abs(x - this.scroll.scrollLeft) > 1.5) this.scroll.scrollTo({ left: x, behavior: 'smooth' }); }
  }

  tune(i) {
    const s = this.items[i]; if (!s) return;
    clearTimeout(this.dwell);
    const x = this.leftOf(s.freq);
    if (Math.abs(x - this.scroll.scrollLeft) > 1.5) this.scroll.scrollTo({ left: x, behavior: 'smooth' });
    this.lock = i;
    this.ctx.act(() => play(s));
  }

  /* ---------- drawing ---------- */
  // the now-playing cover over the logo: loaded first, then faded in, so a slow image never leaves a blank square
  showArt(url) {
    const box = this.r.logo;
    if ((box.dataset.art || '') === (url || '')) return;
    box.dataset.art = url || '';
    if (!url) { box.classList.remove('art'); return; }
    const im = this.artIm = new Image();   // kept, or it may be collected (and its load dropped) before it arrives
    im.onload = () => {
      if (box.dataset.art !== url) return;
      let el = box.querySelector('.d-art'); if (!el) { el = document.createElement('img'); el.className = 'd-art'; el.alt = ''; }
      el.src = url; box.appendChild(el); box.classList.add('art');
    };
    im.onerror = () => { if (box.dataset.art === url) box.classList.remove('art'); diag('radio: the now-playing art did not load: ' + url); };
    im.src = url;
  }
  update() {
    if (!this.r) return;
    const t = this.tunedIdx(), on = t >= 0 && player.playing;
    const L = this.lock >= 0 ? this.items[this.lock] : null, T = t >= 0 ? this.items[t] : null, here = L && this.lock === t;
    const col = L || T;
    if (col) { const c = this.colors(col); this.root.style.setProperty('--dc', c.bg); this.root.style.setProperty('--da', c.acc); this.root.style.setProperty('--dfg', c.fg); }
    this.r.logo.classList.toggle('idle', !L);
    if (L) {
      const url = this.ctx.backend.imageURL(L, 160);
      const markHTML = `<div style="font-size:${L.mark.length <= 2 ? 60 : L.mark.length <= 5 ? 34 : 24}px">${esc(L.mark)}</div>`;
      if (this.r.logo.dataset.k !== L.key) {
        this.r.logo.dataset.k = L.key;
        this.r.logo.classList.toggle('has-img', !!url);
        this.r.logo.innerHTML = url ? `<img src="${esc(url)}" alt="">` : markHTML; this.r.logo.dataset.art = ''; this.r.logo.classList.remove('art');
        const img = this.r.logo.querySelector('img');
        if (img) img.onerror = () => { this.r.logo.classList.remove('has-img'); this.r.logo.innerHTML = markHTML; };
      }
      // what is on now: the station's cover for it, when it sends one, in place of the logo (the logo comes back after)
      const st0 = player.stream, artURL = here && on && st0 && st0.imageURL && !sameImage(st0.imageURL, this.ctx.backend.imageURL(L)) ? st0.imageURL : null;
      this.showArt(artURL);
      this.r.h1.textContent = L.title;
      // the line above the name, with the quality Music Assistant reports while it plays
      const q = here && on && player.quality ? tierBadge(player.quality.min, player.quality.max) : '';
      this.r.eye.innerHTML = esc((here ? (on ? tr('On air') : tr('Switched off')) : tr('Tuning in…')) + ' · ' + tr(L.genre)) + q;
      const st = player.stream;
      if (here && on && st && st.title) this.r.now.innerHTML = `<b>${esc(st.title)}</b>${st.live ? `<em>${esc(tr('Live'))}</em>` : esc(st.artist || '')}`;
      else if (here && on) this.r.now.textContent = tr('On air');
      else if (here) this.r.now.textContent = tr('Press a station key to switch on');
      else this.r.now.textContent = tr('Hold here to tune in, or tap the logo');
    } else {
      this.showArt(null);
      this.r.logo.dataset.k = ''; this.r.logo.classList.remove('has-img');
      this.r.logo.innerHTML = '<div style="font-size:34px;letter-spacing:.1em">· · ·</div>';
      this.r.h1.textContent = on || T ? tr('Tuning…') : tr('Radio');
      this.r.eye.textContent = T && on ? tr('Still on {station}', { station: T.title }) : tr('Switched off');
      this.r.now.textContent = T && on ? tr('Turn the dial back, or find another station') : tr('Press a station key, or turn the dial');
    }
    this.r.tube.classList.toggle('off', !on);
    this.r.sts.forEach((el, i) => { el.classList.toggle('lock', i === this.lock); el.classList.toggle('tuned', i === t && on); });
    this.r.keys.forEach(k => { const v = k.dataset.k; k.classList.toggle('down', v === 'off' ? !on : (on && t >= 0 && this.slotIdx(+v) === t)); });
  }
  render() { this.update(); }
  renderTime() {}
  // Music Assistant: the knob shows the level; a tap (without turning) mutes, and the dial dims.
  // An IR amp: the knob turns endlessly, a step for every 15 degrees, and shows no level
  renderVolume() {
    if (!this.r) return;
    const ir = irMode();
    this.root.classList.toggle('muted', !ir && player.muted);
    this.r.kv.style.transform = `rotate(${ir ? this.irAngle || 0 : -135 + player.volume * 2.7}deg)`;
    this.r.kvl.textContent = ir ? tr('Volume') : player.muted ? tr('Muted') : tr('Volume {n}', { n: Math.round(player.volume) });
  }
  flicker() {
    if (!this.r) return;
    this.root.classList.remove('flick'); void this.root.offsetWidth; this.root.classList.add('flick');
    clearTimeout(this.flickT); this.flickT = setTimeout(() => this.root.classList.remove('flick'), 160);
  }

  /* ---------- the view in the app ---------- */
  activate() { this.root.classList.add('active'); this.user = false; if (this.r) this.centre(false); }
  deactivate() { this.root.classList.remove('active'); }
  isBrowsing() { return false; }
  onPlayerChanged() { if (this.r && this.tunedIdx() >= 0 && this.root.classList.contains('active')) this.centre(true); this.update(); }
  showPlaying() { if (this.r) this.centre(true); }
  hint() {}

  /* ---------- input ---------- */
  bindInput() {
    const root = this.root, ctx = this.ctx;
    root.addEventListener('click', e => {
      if (this.sup) return;
      const st = e.target.closest('.d-st');
      if (st) { ctx.touch(); this.tune(+st.dataset.i); return; }
      const k = e.target.closest('.pk');
      if (k) {
        ctx.touch();
        if (this.held) { this.held = false; return; }   // that press was a hold, which saved the station
        if (k.dataset.k === 'off') { if (player.playing && this.tunedIdx() >= 0) ctx.act(() => stop()); return; }
        const i = this.slotIdx(+k.dataset.k);
        if (i >= 0) this.tune(i); else ctx.toast(tr('Hold this key to save the station you are tuned to'));
        return;
      }
      if (e.target.closest('[data-act=logo]')) {
        const t = this.tunedIdx();
        if (this.lock >= 0 && (this.lock !== t || !player.playing)) this.tune(this.lock);
        else if (t >= 0 && this.lock === t) ctx.act(() => stop());
      }
    });
    // hold a preset key to save the tuned station on it
    const endHold = () => { clearTimeout(this.holdT); this.holdT = 0; };
    root.addEventListener('pointerdown', e => {
      const k = e.target.closest('.pk'); if (!k || k.dataset.k === 'off') return;
      this.held = false; endHold();
      this.holdT = setTimeout(() => { this.holdT = 0; this.held = true; this.saveSlot(+k.dataset.k); }, HOLD_MS);
    });
    ['pointerup', 'pointercancel', 'pointerleave'].forEach(ev => root.addEventListener(ev, e => { if (ev !== 'pointerleave' || e.target.closest?.('.pk')) endHold(); }, true));
    root.addEventListener('contextmenu', e => { if (e.target.closest('.d-keys')) e.preventDefault(); });
    bus.on('amp-step', () => { if (root.classList.contains('active')) this.flicker(); });
    // knobs: drag sideways (or up/down) to turn them
    root.addEventListener('pointerdown', e => {
      const k = e.target.closest('.d-knob');
      if (k) {
        k.setPointerCapture(e.pointerId);
        this.kd = { tune: k.classList.contains('kt'), x: e.clientX, y: e.clientY, left: this.scroll.scrollLeft, vol: player.volume,
          ir: irMode(), angle: this.irAngle || 0, sent: 0, moved: false };
        if (this.kd.tune) { this.down = true; this.user = true; }
        return;
      }
      if (!e.target.closest('.d-scroll')) return;
      this.down = true; this.user = true;
      if (e.pointerType === 'mouse') this.drag = { x: e.clientX, left: this.scroll.scrollLeft, moved: false };
    });
    root.addEventListener('pointermove', e => {
      if (!this.kd) return;
      const dx = (e.clientX - this.kd.x) / ctx.scale(), dy = (e.clientY - this.kd.y) / ctx.scale();
      if (Math.hypot(dx, dy) > 8) this.kd.moved = true;
      if (this.kd.tune) this.scroll.scrollLeft = this.kd.left + dx * 2.2;
      else if (this.kd.ir) {
        // turning as the volume knob turns (0.81 degrees a pixel); a step for every 15 degrees
        const turned = (dx - dy) * 0.81, n = Math.trunc(turned / 15);
        this.irAngle = this.kd.angle + turned; this.r.kv.style.transform = `rotate(${this.irAngle}deg)`;
        while (this.kd.sent < n) { this.kd.sent++; step(1); }
        while (this.kd.sent > n) { this.kd.sent--; step(-1); }
      }
      else if (this.kd.moved) setVolume(Math.max(0, Math.min(100, this.kd.vol + (dx - dy) * 0.3)));
    });
    const knobUp = e => {
      const kd = this.kd; this.kd = null;
      if (!kd || kd.tune || kd.moved || e.type !== 'pointerup') return;
      if (kd.ir && !hasIrMute()) return;
      ctx.touch(); ctx.act(toggleMute);   // a tap on the volume knob
    };
    root.addEventListener('pointerup', knobUp); root.addEventListener('pointercancel', knobUp);
    addEventListener('pointermove', e => {
      if (!this.drag) return;
      const dx = (e.clientX - this.drag.x) / ctx.scale();
      if (Math.abs(dx) > 6) this.drag.moved = true;
      if (this.drag.moved) this.scroll.scrollLeft = this.drag.left - dx;
    });
    addEventListener('pointerup', () => {
      if (this.drag) { if (this.drag.moved) { this.sup = true; setTimeout(() => this.sup = false, 0); } this.drag = null; }
      if (this.down) {
        this.down = false; clearTimeout(this.snapT); this.snapT = setTimeout(() => this.snap(), 200);
        if (this.lock >= 0 && this.lock !== this.tunedIdx()) this.armDwell(this.lock);
      }
    });
    root.addEventListener('wheel', e => {
      if (e.target.closest('.d-scroll') && Math.abs(e.deltaY) > Math.abs(e.deltaX)) { this.user = true; e.preventDefault(); this.scroll.scrollLeft += e.deltaY; }
    }, { passive: false });
  }
  key(e) {
    if (!this.items.length) return;
    if (e.key === ' ') { e.preventDefault(); const t = this.tunedIdx(); if (t >= 0 && player.playing) this.ctx.act(() => stop()); else if (this.lock >= 0) this.tune(this.lock); }
    else if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
      this.user = true; const f = FMIN + this.scroll.scrollLeft / PPM, d = e.key === 'ArrowRight' ? 1 : -1;
      const nx = this.items.filter(s => d > 0 ? s.freq > f + 0.05 : s.freq < f - 0.05).sort((a, b) => d * (a.freq - b.freq))[0];
      if (nx) this.scroll.scrollTo({ left: this.leftOf(nx.freq), behavior: 'smooth' });
    }
  }
}
