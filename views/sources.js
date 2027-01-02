// The Sources page: MASS as a WHARP remote (github.com/MrEcosse/wharp) for the room's AV system, in the Room page's
// wall-plate look. Left to right, with a crease in the wall between them:
//   a brass clock (or the thermostat) · the source: a roller window over a push button per activity ·
//   the controls: one brass faceplate, volume and mute first · the Room page's scenes and scripts
//
// MASS never talks to the AV equipment. Choosing a source sets the room's Activity Selector (WHARP's single source of
// truth; its Start and Off Activity blueprints do the rest), and every control is a WHARP key name pressed through the
// room's WHARP - Send Key script, exactly as if it came from the room's physical remote. The phone setup page chooses
// the selector and the script, and for each activity its layout (Smart TV, Streaming box, Disc player, Volume only,
// Music) and its extra buttons (a label and the spare key that the activity's Device Mapper maps). MASS's server keeps
// the Home Assistant token and only lets the display press those keys (serve.py WHARP_KEYS).
//
// It opens from the remote icon beside the Room icon. The roller is a drum with every source on it: choosing one spins
// it once round, slowing, and it runs a little past and settles back.

import { bus } from '../core/bus.js';
import { config, wharpState, wharpKey, wharpSource, roomState, roomAct } from '../core/config.js';
import { esc } from '../core/util.js';
import { hooks as playHooks } from '../core/player.js';
import { t as tr, mark, locale } from '../core/i18n.js';   // (tr: t is taken in dial())

const POLL_MS = 2000;
const IDLE_CLOSE_MS = 5 * 60 * 1000;   // left alone this long, it goes back to the music
const $ = (root, sel) => root.querySelector(sel);
const polar = (cx, cy, r, a) => [cx + r * Math.cos(a), cy + r * Math.sin(a)];

// what each layout is called under its button, and what the controls hold
const KIND = { tv: mark('smart tv'), box: mark('streaming'), disc: mark('disc player'), volume: mark('volume only'), music: mark('music assistant') };
// a layout for an activity the phone hasn't set one for, from its name (the phone guesses the same way)
export function guessLayout(name) {
  const n = ' ' + String(name).toLowerCase() + ' ';
  if (/fire|apple|roku|shield|chromecast|kodi|plex|sky|freeview|youview|stream|stick|box/.test(n)) return 'box';
  if (/\btv\b|television|telly/.test(n)) return 'tv';
  if (/\bcd\b|disc|blu-?ray|dvd/.test(n)) return 'disc';
  if (/music|sonos|spotify|listen|wiim|mass\b|assistant/.test(n)) return 'music';
  return 'volume';
}

const ICON = '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="7" y="2.5" width="10" height="19" rx="3"/><circle cx="12" cy="8" r="2.2"/><circle cx="12" cy="14" r="1" fill="currentColor"/><circle cx="12" cy="17.5" r="1" fill="currentColor"/></svg>';
// the glyphs on the keys
const G = { previous: '⏮', rewind: '⏪', play_pause: '⏯', fast_forward: '⏩', next: '⏭', back: '↩', stop: '⏹', eject: '⏏',
  menu: '☰', home: '⌂', guide: '▦' };
const LABEL = { previous: mark('prev'), rewind: mark('back'), play_pause: mark('play'), fast_forward: mark('fwd'), next: mark('next'), back: mark('return'), stop: mark('stop'), eject: mark('eject') };
const NAV = { menu: mark('menu'), home: mark('home'), back: mark('back'), guide: mark('guide') };
const REPEAT = new Set(['volume_up', 'volume_down', 'up', 'down', 'left', 'right', 'channel_up', 'channel_down']);   // held: repeats

const WATCH_MS = 15000;   // closed, it still asks now and then which activity is on, so a TV switched on elsewhere brings it up
const SWIPE = 140;        // a sideways swipe this long (in stage pixels) goes between the Sources and Room pages

export class Sources {
  // roomPage: the Room page. With both set up, one button in the strip opens them, and a swipe goes between them
  constructor(stage, strip, roomPage) {
    this.roomPage = roomPage;
    playHooks.beforePlay = () => this.beforePlay();
    this.shown = false; this.st = null; this.held = null; this.scenes = {}; this.sig = ''; this.ang = 0;
    const el = this.el = document.createElement('div');
    el.id = 'sources'; el.setAttribute('role', 'region'); el.setAttribute('aria-label', tr('Sources'));
    stage.appendChild(el);
    const b = this.btn = document.createElement('button');
    b.id = 'sourcesBtn'; b.setAttribute('aria-label', tr('Sources: the TV and the rest of the AV system')); b.innerHTML = ICON; b.hidden = true;
    strip.querySelector('#status').prepend(b);
    b.addEventListener('click', () => this.button());
    el.addEventListener('pointerdown', e => { this.lastT = Date.now(); this.down(e); });
    el.addEventListener('click', e => this.click(e));
    bus.on('room', on => {
      if (on) this.hide(true);
      else if (this.av && !this.shown) this.show();   // the Room page closed while the TV is on: back to its controls
      this.dots();
    });
    for (const page of [el, roomPage && roomPage.el].filter(Boolean)) {
      page.addEventListener('pointerdown', e => this.swipe(e, page), true);
      page.addEventListener('click', e => {
        if (Date.now() - (this.swiped || 0) < 400) { e.stopPropagation(); e.preventDefault(); return; }
        const i = e.target.closest('.pg-dots [data-pg]'); if (i) { e.stopPropagation(); this.go(i.dataset.pg); }
      }, true);
    }
    this.update();
  }

  get w() { return (config.settings && config.settings.wharp) || {}; }
  get room() { return (config.settings && config.settings.room) || {}; }
  get usable() { const s = config.settings; return !!(config.hasServer && s && s.ha && s.ha.tokenSet && this.w.selector && this.w.script); }
  // both pages set up: one button for the two
  get both() { return !!(this.usable && this.roomPage && this.roomPage.usable); }
  // a source of its own is on (not Off, not Music): the display stays on its controls, without the shelves' tabs
  get av() { const o = this.current(); return !!(this.usable && this.st && !this.isOff(o) && this.act(o).layout !== 'music'); }
  setAv() {
    const on = this.av;
    if (on === (document.body.dataset.av === 'on')) return;
    if (on) document.body.dataset.av = 'on'; else delete document.body.dataset.av;
    bus.emit('av', on);
  }
  update() {
    this.btn.hidden = !this.usable;
    if (this.roomPage) this.roomPage.btn.hidden = this.both || !this.roomPage.usable;
    this.btn.setAttribute('aria-label', this.both ? tr('Sources and the room') : tr('Sources: the TV and the rest of the AV system'));
    this.dots();
    if (!this.usable && this.shown) this.hide();
    if (!this.usable) { this.st = null; this.setAv(); }
    this.watch();
    const sig = JSON.stringify([this.w, this.room.title, this.room.scenes, this.room.climate, this.room.names]);
    if (sig !== this.sig) { this.sig = sig; this.opts = null; if (this.st) this.build(); }
  }

  show() {
    if (!this.usable || this.shown) return;
    if (this.roomPage && this.roomPage.shown) this.roomPage.hide();
    this.shown = true; this.lastT = Date.now(); document.body.dataset.sources = 'on'; this.btn.classList.add('on');
    clearTimeout(this.watchT);
    this.tick(); this.poll(); this.dots();
    bus.emit('sources', true);
  }
  // toRoom: the Room page is opening in its place (with both set up, the button stays lit)
  hide(toRoom = false) {
    if (!this.shown) return;
    this.shown = false; delete document.body.dataset.sources;
    this.btn.classList.toggle('on', toRoom && this.both);
    clearTimeout(this.pollT); clearTimeout(this.tickT); clearTimeout(this.backT); cancelAnimationFrame(this.raf);
    bus.emit('sources', false);
    this.watch();
  }
  // the strip's button: opens Sources (from the Room page too, with both set up); pressed on Sources, back to the
  // shelves, except while a source of its own is on, when there are no shelves to go back to
  button() {
    if (!this.shown) { this.show(); return; }
    if (!this.av) this.hide();
  }
  // with both set up: Sources and Room side by side, a swipe (or a dot) goes from one to the other
  go(page) {
    if (!this.both) return;
    const R = this.roomPage;
    if (page === 'room' && !R.shown) { R.show(); this.slide(R.el, 1); }
    else if (page === 'sources' && !this.shown) { this.show(); this.slide(this.el, -1); }
  }
  slide(el, dir) { el.classList.remove('pg-in-l', 'pg-in-r'); void el.offsetWidth; el.classList.add(dir > 0 ? 'pg-in-r' : 'pg-in-l'); }
  dots() {
    const on = this.both, R = this.roomPage;
    // (each page rebuilds itself now and then, so the dots are put back when missing)
    for (const page of [this.el, R && R.el].filter(Boolean)) if (!page.querySelector(':scope > .pg-dots')) {
      const d = document.createElement('div'); d.className = 'pg-dots'; d.setAttribute('aria-hidden', 'true');
      d.innerHTML = '<i data-pg="sources"></i><i data-pg="room"></i>'; page.appendChild(d);
    }
    for (const d of document.querySelectorAll('.pg-dots')) {
      d.hidden = !on;
      for (const i of d.children) i.classList.toggle('on', i.dataset.pg === 'room' ? !!(R && R.shown) : this.shown);
    }
    if (R) R.btn.classList.toggle('on', R.shown && !on);
    if (on) this.btn.classList.toggle('on', this.shown || !!(R && R.shown));
  }
  // a sideways swipe across either page, starting anywhere but on something that drags itself
  swipe(e, page) {
    if (!this.both || e.target.closest('.rm-dial,.rm-dim,.rm-frame,input,[data-k]')) return;
    const x0 = e.clientX, y0 = e.clientY, scale = page.getBoundingClientRect().width / page.offsetWidth || 1;
    const up = ev => {
      removeEventListener('pointerup', up, true); removeEventListener('pointercancel', up, true);
      const dx = (ev.clientX - x0) / scale, dy = (ev.clientY - y0) / scale;
      if (Math.abs(dx) < SWIPE || Math.abs(dy) > Math.abs(dx) * .6) return;
      // swipe left: on to the Room page; swipe right: back to Sources
      if (dx < 0 && page === this.el) this.go('room');
      else if (dx > 0 && page !== this.el) this.go('sources');
      else return;
      this.swiped = Date.now();   // the click that ends the swipe presses nothing
    };
    addEventListener('pointerup', up, true); addEventListener('pointercancel', up, true);
  }
  // closed: ask now and then which activity is on, so the display follows a source chosen elsewhere
  watch() {
    clearTimeout(this.watchT);
    if (!this.usable || this.shown) return;
    this.watchT = setTimeout(async () => {
      try { const j = await wharpState(); if (j.ok) this.got(j); } catch { /* asked again next time */ }
      this.watch();
    }, this.st ? WATCH_MS : 1500);
  }
  async poll() {
    clearTimeout(this.pollT);
    if (!this.shown) return;
    if (Date.now() - this.lastT > IDLE_CLOSE_MS && !this.av) { this.hide(); return; }
    try {
      const want = (this.room.scenes || []).length || (this.w.left === 'stat' && (this.room.climate || []).length);
      const [j, r] = await Promise.all([wharpState(), want ? roomState().catch(() => null) : null]);
      if (r && r.ok) this.scenes = r.states || {};
      if (j.ok) { this.got(j); this.el.classList.remove('stale'); }
      else { this.el.classList.add('stale'); this.complain(j.error); }
    } catch (e) { this.el.classList.add('stale'); this.complain(e.message); }
    if (this.shown) this.pollT = setTimeout(() => this.poll(), POLL_MS);
  }
  complain(msg) { if (Date.now() - (this.said || 0) > 30000) { this.said = Date.now(); bus.emit('toast', msg || tr('Home Assistant did not answer')); } }

  // the selector's state: build the page when its activities change, and turn the drum when the activity does
  got(j) {
    const first = !this.st;
    this.st = j;
    const opts = JSON.stringify(j.options);
    if (opts !== this.opts) { this.opts = opts; this.build(); }
    if (this.held && (Date.now() > this.held.until || j.state === this.held.option)) this.held = null;
    const now = this.current();
    if (now !== this.shownAct) {
      const was = this.shownAct; this.shownAct = now; this.renderAct();
      if (!first && was !== undefined) this.spin(); else this.setDrum(this.target());
      // chosen elsewhere (a remote, Home Assistant): a source of its own brings its controls up; Music goes to the shelves
      if (!first && was !== undefined && !this.held) {
        const R = this.roomPage;
        if (this.av && !this.shown && !(R && R.shown)) this.show();
        else if (!this.isOff(now) && this.act(now).layout === 'music') {
          this.follow(now);
          if (this.shown) { clearTimeout(this.backT); this.backT = setTimeout(() => this.hide(), 2200); }
        }
      }
    }
    this.renderScenes();
    this.setAv();
  }
  current() { return this.held ? this.held.option : this.st && this.st.state; }
  isOff(o) { return !o || (this.st && o === this.st.off) || !(this.st && this.st.options.includes(o)); }
  // the activities, Off last
  list() { const o = (this.st && this.st.options) || [], off = this.st && this.st.off; return o.filter(x => x !== off).concat(off ? [off] : []); }
  act(o) { const a = (this.w.acts || {})[o]; return { layout: a ? a.layout : guessLayout(o), extras: a ? a.extras || [] : [], player: (a && a.player) || null }; }
  // the Music activity a player is linked to (the first, if more than one). With no Music activity linked to any
  // player (set up before the phone asked, say), the first one goes with the display's own player, as the phone
  // suggests: so playing from the shelves with everything off still starts it
  musicFor(id) {
    if (!id) return null;
    const music = this.list().filter(o => !this.isOff(o) && this.act(o).layout === 'music');
    const linked = music.find(o => this.act(o).player === id);
    if (linked) return linked;
    const own = (config.settings || {}).player;
    return music.length && !music.some(o => this.act(o).player) && id === own ? music[0] : null;
  }
  // a Music activity chosen (here or elsewhere): the display goes to its player
  follow(o) { const id = this.act(o).player; if (id) bus.emit('usePlayer', id); }
  // music is about to start on the display's player: if that player is linked to a Music activity that isn't on, start
  // it (WHARP switches the amp on and to its input). Never over a source of its own, such as the TV: say so instead
  async beforePlay() {
    if (!this.usable) return;
    const be = window.MASS && window.MASS.backend, o = this.musicFor(be && be.queueId);
    if (!o) return;
    const j = await wharpState(); if (!j.ok) return;
    const now = j.state;   // what is on now (not what was last chosen here, which may still be on its way)
    if (now !== (this.held && this.held.option)) this.held = null;
    this.got(j);
    if (now === o) return;
    if (!this.isOff(now) && this.act(now).layout !== 'music') { bus.emit('toast', tr('{source} is on: choose {music} to hear it here', { source: now, music: o })); return; }
    this.held = { option: o, until: Date.now() + 8000 };
    this.shownAct = o; this.renderAct(); this.setAv();
    try { await wharpSource(o); } catch (e) { this.held = null; bus.emit('toast', e.message); }
  }
  name(id) { const own = (this.room.names || {})[id]; if (own) return own; const s = this.scenes[id]; return (s && s.attributes.friendly_name) || id.split('.')[1].replace(/_/g, ' '); }

  /* ---------- building the wall ---------- */
  build() {
    const list = this.list(), sc = this.room.scenes || [], stat = this.w.left === 'stat' && (this.room.climate || [])[0];
    // the drum: a face per source round a cylinder (at least six, so it stays a cylinder with few sources)
    const n = this.faces = Math.max(6, list.length), step = this.stepA = 360 / n;
    this.rad = 32 / Math.tan(Math.PI / n);
    const faces = Array.from({ length: n }, (_, i) => { const o = list[i]; return `<div class="sr-df ${o && this.isOff(o) ? 'off' : ''}" style="transform:rotateX(${-i * step}deg) translateZ(${this.rad.toFixed(2)}px)">${o ? esc(o) : ''}</div>`; }).join('');
    const title = (this.room.title || '').trim();
    this.el.innerHTML = `<div class="rm-wall"></div><div class="rm-skirt"></div>
      <div class="rm-title">${esc(title ? tr('{room} · sources', { room: title }) : tr('Sources'))}</div>
      <div class="sr-sec sr-left">${stat ? `<div class="rm-cap">${esc(tr('Heating'))}</div>${dial(true)}` : `<div class="rm-cap">${esc(tr('Time'))}</div>${dial(false, title)}`}</div>
      <div class="sr-crease" style="left:545px"></div>
      <div class="sr-sec sr-src"><div class="rm-cap">${esc(tr('Source'))}</div>
        <div class="sr-winwrap"><div class="sr-win"><b class="sr-scr" style="left:8px"></b><b class="sr-scr" style="left:398px"></b>
          <div class="sr-glass"><div class="sr-cyl"><div class="sr-drum">${faces}</div></div><div class="sr-shade"></div><div class="sr-gloss"></div></div>
          <i class="sr-ptr l"></i><i class="sr-ptr r"></i></div></div>
        <div class="sr-pbs ${list.length > 6 ? 'many' : ''}">${list.map(o => `<div class="rm-pb sr-pb ${this.isOff(o) ? 'ivory' : ''}" data-o="${esc(o)}" role="button"><div class="rm-pbb"></div><div><b>${esc(o)}</b><small>${esc(this.isOff(o) ? tr('all off') : tr(KIND[this.act(o).layout]))}</small></div></div>`).join('')}</div>
      </div>
      <div class="sr-crease" style="left:1150px"></div>
      <div class="sr-sec sr-ctl"></div>
      ${sc.length ? `<div class="sr-crease" style="left:2030px"></div>
      <div class="sr-sec sr-scenes"><div class="rm-cap">${esc(tr('Scenes & scripts'))}</div><div class="sr-scl">${sc.slice(0, 5).map(id => `<div class="rm-pb" data-id="${esc(id)}" role="button"><div class="rm-pbb"></div><div><b></b><small></small></div></div>`).join('')}</div></div>` : ''}`;
    this.el.classList.toggle('no-scenes', !sc.length);
    this.dots();
    this.drum = $(this.el, '.sr-drum');
    this.shownAct = undefined;
    if (this.st) { this.shownAct = this.current(); this.renderAct(); this.setDrum(this.ang = this.target()); this.renderScenes(); }
    this.tick();
  }

  // the controls for the activity that is on
  renderAct() {
    const o = this.shownAct, off = this.isOff(o);
    for (const b of this.el.querySelectorAll('.sr-pb')) b.classList.toggle('lit', !off && b.dataset.o === o);
    const C = $(this.el, '.sr-ctl'); if (!C) return;
    if (off) {
      C.innerHTML = `<div class="rm-cap">${esc(tr('Controls'))}</div><div class="sr-plate">${screws()}<div class="sr-face sr-idle">
        <div class="sr-big">${esc(tr('Choose a source'))}</div><div class="sr-eng">${esc(tr('Volume and controls appear here'))}</div></div></div>`;
      return;
    }
    const { layout, extras } = this.act(o);
    const tk = (k, big) => `<div class="sr-bk sr-tk ${big ? 'big' : ''}" data-k="${k}" role="button" aria-label="${esc(tr(LABEL[k] || NAV[k] || k))}"><i>${G[k]}</i></div>`;
    const row = keys => `<div class="sr-row">${keys.map(k => tk(k, k === 'play_pause')).join('')}</div>
      <div class="sr-row sr-lbl">${keys.map(k => `<span class="sr-eng">${esc(tr(LABEL[k]))}</span>`).join('')}</div>`;
    const placard = (big, small) => `<div class="sr-placard"><div class="sr-big">${esc(big)}</div><div class="sr-eng">${esc(small)}</div></div>`;
    let lower = '';
    if (layout === 'tv') lower = `<div class="sr-tvrow">
        <div class="sr-rock"><i data-k="channel_up" role="button" aria-label="${esc(tr('Channel up'))}">▲</i><span>${esc(tr('CH'))}</span><i data-k="channel_down" role="button" aria-label="${esc(tr('Channel down'))}">▼</i></div>
        <div class="sr-pad"><div class="sr-ring"></div>${['up', 'down', 'left', 'right'].map(k => `<i class="sr-a ${k}" data-k="${k}" role="button" aria-label="${k}"></i>`).join('')}<div class="sr-ok" data-k="ok" role="button">OK</div></div>
        <div class="sr-nav">${['menu', 'home', 'back', 'guide'].map(k => `<div>${tk(k)}<div class="sr-eng">${esc(tr(NAV[k]))}</div></div>`).join('')}</div></div>`;
    else if (layout === 'box') lower = row(['previous', 'rewind', 'play_pause', 'fast_forward', 'next', 'back']);
    else if (layout === 'disc') lower = row(['previous', 'rewind', 'play_pause', 'fast_forward', 'next', 'stop', 'eject']);
    else if (layout === 'music') lower = placard(tr('Playing from the shelves'), tr('Volume and mute are above'));
    else lower = placard(/vinyl|record|turntable/i.test(o) ? tr('On the turntable') : o, tr('Volume and mute are above'));
    const more = extras.length ? `<div class="sr-rule"></div><div class="sr-eng sr-mcap">${esc(layout === 'tv' ? tr('Inputs and apps on the TV') : layout === 'box' ? tr('Apps on {source}', { source: o }) : tr('More'))}</div>
      <div class="sr-apps">${extras.map(x => `<div class="sr-app" data-k="${esc(x.key)}" role="button">${esc(x.label)}</div>`).join('')}</div>` : '';
    // the plate is the same height with or without extra buttons; without them, the controls get the room (a bigger D-pad)
    C.innerHTML = `<div class="rm-cap">${esc(tr('Controls · {source}', { source: o }))}</div><div class="sr-plate">${screws()}<div class="sr-face sr-on ${extras.length ? '' : 'roomy'}">
      <div class="sr-vol"><div class="sr-bk" data-k="volume_down" role="button" aria-label="${esc(tr('Quieter'))}"><i>−</i></div>
        <div class="sr-mute" data-k="mute" role="button" aria-label="${esc(tr('Mute'))}"><i class="sr-lamp"></i><b>${esc(tr('MUTE'))}</b></div>
        <div class="sr-bk" data-k="volume_up" role="button" aria-label="${esc(tr('Louder'))}"><i>+</i></div></div>
      <div class="sr-row sr-vl"><span class="sr-eng">${esc(tr('Quieter'))}</span><span class="sr-eng">${esc(tr('Volume'))}</span><span class="sr-eng">${esc(tr('Louder'))}</span></div>
      <div class="sr-rule"></div><div class="sr-lower">${lower}</div>${more}</div></div>`;
  }

  renderScenes() {
    for (const b of this.el.querySelectorAll('.sr-scenes .rm-pb')) {
      const id = b.dataset.id, s = this.scenes[id] || { state: 'unavailable', attributes: {} };
      $(b, 'b').textContent = this.name(id);
      $(b, 'small').textContent = id.startsWith('script.') ? (s.state === 'on' ? 'script · running' : 'script') : 'scene';
      b.classList.toggle('lit', s.state === 'on' || b.classList.contains('pressed'));
    }
    const cl = this.w.left === 'stat' && (this.room.climate || [])[0], D = cl && $(this.el, '.sr-left');
    if (D) {
      const a = (this.scenes[cl] || {}).attributes || {};
      $(D, '.sr-now').textContent = a.current_temperature != null ? (+a.current_temperature).toFixed(1) + '°' : '–';
      $(D, '.sr-set').textContent = a.temperature != null ? 'SET ' + (+a.temperature).toFixed(1) + '°' : '';
      const p = $(D, '.sr-sptr');
      if (a.temperature != null) { p.style.display = ''; p.setAttribute('transform', `rotate(${statAng(+a.temperature).toFixed(1)} 200 200)`); } else p.style.display = 'none';
    }
  }

  // the clock's hands, each second while the page is open
  tick() {
    clearTimeout(this.tickT);
    const D = $(this.el, '.sr-clock');
    if (D) setBrassClock(D, new Date());
    if (this.shown) this.tickT = setTimeout(() => this.tick(), 1000 - Date.now() % 1000 + 5);
  }

  /* ---------- the drum ---------- */
  target() { const i = this.list().indexOf(this.shownAct); return (i < 0 ? this.list().length - 1 : i) * this.stepA; }
  setDrum(a, blur = 0) {
    if (!this.drum) return;
    this.drum.style.transform = `translateZ(${-this.rad}px) rotateX(${a}deg)`;
    this.drum.parentNode.style.filter = blur > .3 ? `blur(${blur.toFixed(1)}px)` : '';   // (a blur on the drum itself would flatten it)
  }
  // forwards to the new source, once round on the way: it slows (1.1 s), runs 7° past and settles back with a bounce
  spin() {
    cancelAnimationFrame(this.raf);
    const a0 = this.ang % 360; let a1 = this.target(); while (a1 <= a0 + 1) a1 += 360; a1 += 360;
    const T = 1.1, OV = 7, w = 16, z = .32, wd = w * Math.sqrt(1 - z * z), t0 = performance.now();
    const at = t => {
      if (t < T) { const u = t / T; return a0 + (a1 + OV - a0) * (1 - Math.pow(1 - u, 3)); }
      const s = t - T; return a1 + OV * Math.exp(-z * w * s) * (Math.cos(wd * s) + z * w / wd * Math.sin(wd * s));
    };
    let last = a0;
    const frame = now => {
      const t = (now - t0) / 1000, a = at(t);
      this.setDrum(a, Math.min(4, Math.abs(a - last) / 6)); last = a; this.ang = a;
      if (t < T + .7) this.raf = requestAnimationFrame(frame); else { this.ang = a1 % 360; this.setDrum(this.ang); }
    };
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) { this.ang = a1 % 360; this.setDrum(this.ang); return; }
    this.raf = requestAnimationFrame(frame);
  }

  /* ---------- touch ---------- */
  async choose(o) {
    if (o === this.current()) {   // Music again: back to the shelves, on its player
      if (!this.isOff(o) && this.act(o).layout === 'music') { this.follow(o); this.hide(); }
      return;
    }
    this.held = { option: o, until: Date.now() + 8000 };
    this.shownAct = o; this.renderAct(); this.spin(); this.setAv();
    try { await wharpSource(o); }
    catch (e) { this.held = null; bus.emit('toast', e.message); this.poll(); return; }
    // Music: the shelves are where it's chosen, so go back to them once the drum has settled
    if (!this.isOff(o) && this.act(o).layout === 'music') { this.follow(o); this.backT = setTimeout(() => this.hide(), 2200); }
  }
  async press(k, el) {
    if (el) { el.classList.add('prs'); setTimeout(() => el.classList.remove('prs'), 180); }
    // mute: the lamp flashes to say it was sent. It doesn't stay lit: WHARP can't say whether the amp is muted, and many
    // amps unmute on volume up or from their own remote, so a lamp that stayed on would often be wrong
    if (k === 'mute') { const m = $(this.el, '.sr-mute'); if (m) { m.classList.remove('on'); void m.offsetWidth; m.classList.add('on'); clearTimeout(this.muteT); this.muteT = setTimeout(() => m.classList.remove('on'), 900); } }
    try { await wharpKey(k); }
    catch (e) { this.complain(e.message); throw e; }
  }
  click(e) {
    const t = e.target, pb = t.closest('.sr-pb'), sc = t.closest('.sr-scenes .rm-pb'), key = t.closest('[data-k]');
    if (pb) return this.choose(pb.dataset.o);
    if (sc) {
      sc.classList.add('pressed'); this.renderScenes(); setTimeout(() => { sc.classList.remove('pressed'); this.renderScenes(); }, 1400);
      return roomAct({ entity: sc.dataset.id, service: 'turn_on' }).catch(err => bus.emit('toast', err.message));
    }
    if (t.closest('.sr-left .sr-stat') && window.MASS && window.MASS.room) return window.MASS.room.show();   // the thermostat: set it on the Room page
    if (key && !REPEAT.has(key.dataset.k)) this.press(key.dataset.k, key).catch(() => {});
  }
  // volume, channel and the D-pad's arrows repeat while held: one press at once, then quicker ones, never more than
  // one on its way (the script answers when it has run), so letting go stops it
  down(e) {
    const key = e.target.closest('[data-k]'); if (!key || !REPEAT.has(key.dataset.k)) return;
    e.preventDefault();
    const k = key.dataset.k; let held = true, gap = 260, busy = false;
    key.classList.add('prs');
    const go = async () => { if (busy) return; busy = true; try { await this.press(k); } catch { held = false; } busy = false; };
    go();
    let t = setTimeout(function again() { if (!held) return; go(); gap = Math.max(90, gap * .85); t = setTimeout(again, gap); }, 450);
    const up = () => { held = false; clearTimeout(t); key.classList.remove('prs'); removeEventListener('pointerup', up); removeEventListener('pointercancel', up); };
    addEventListener('pointerup', up); addEventListener('pointercancel', up);
  }
}

/* ---------- the fittings ---------- */
// the brass clock (also the sleeping screen's MASS clock): its face, and its hands set to a time
// (its gradients get names of their own: SVG finds a url(#id) by its first match in the page, and the Sources page's
// own clock may be there, hidden, where its gradients draw nothing)
export const brassClock = title => dial(false, title).replace(/\bsr(Brass|Face|Knurl)\b/g, 'sf$1');
export function setBrassClock(D, d) {
  const h = d.getHours(), m = d.getMinutes(), s = d.getSeconds();
  $(D, '.sr-h').setAttribute('transform', `rotate(${((h % 12) + m / 60) * 30} 200 200)`);
  $(D, '.sr-m').setAttribute('transform', `rotate(${(m + s / 60) * 6} 200 200)`);
  $(D, '.sr-s').setAttribute('transform', `rotate(${s * 6} 200 200)`);
  $(D, '.sr-date').textContent = d.toLocaleDateString(locale(), { weekday: 'short', day: 'numeric', month: 'short' }).replace(',', '').toUpperCase();
}
const screws = () => '<b class="sr-scr tl"></b><b class="sr-scr tr"></b><b class="sr-scr bl"></b><b class="sr-scr br"></b>';
const LO = 10, HI = 30, statAng = t => 135 + (Math.max(LO, Math.min(HI, t)) - LO) / (HI - LO) * 270;
// the clock, on the thermostat's brass bezel; or the thermostat itself, to read (it is set on the Room page)
function dial(stat, title) {
  let t = '';
  const D = `<defs><radialGradient id="srBrass" cx=".35" cy=".3" r=".9"><stop offset="0" stop-color="#f6dc95"/><stop offset=".45" stop-color="#c79a45"/><stop offset=".8" stop-color="#8a6326"/><stop offset="1" stop-color="#5a3d14"/></radialGradient>
<radialGradient id="srFace" cx=".45" cy=".35" r=".8"><stop offset="0" stop-color="#fbf4e2"/><stop offset="1" stop-color="#e3d3ae"/></radialGradient>
<linearGradient id="srKnurl" x1="0" x2="1"><stop offset="0" stop-color="#7a5a24"/><stop offset=".5" stop-color="#e9c97a"/><stop offset="1" stop-color="#6b4c1c"/></linearGradient></defs>
<circle cx="200" cy="200" r="196" fill="url(#srBrass)"/><circle cx="200" cy="200" r="184" fill="none" stroke="url(#srKnurl)" stroke-width="14" stroke-dasharray="3 3"/><circle cx="200" cy="200" r="170" fill="url(#srFace)"/>`;
  if (stat) {
    for (let v = LO; v <= HI; v++) {
      const a = statAng(v) * Math.PI / 180, big = v % 5 === 0, [x0, y0] = polar(200, 200, big ? 142 : 150, a), [x1, y1] = polar(200, 200, 162, a);
      t += `<line x1="${x0.toFixed(1)}" y1="${y0.toFixed(1)}" x2="${x1.toFixed(1)}" y2="${y1.toFixed(1)}" stroke="#5b4422" stroke-width="${big ? 3 : 1.6}"/>`;
      if (big) { const [tx, ty] = polar(200, 200, 126, a); t += `<text x="${tx.toFixed(1)}" y="${(ty + 6).toFixed(1)}" text-anchor="middle" font-family="Fraunces" font-size="17" fill="#5b4422">${v}</text>`; }
    }
    return `<svg class="sr-dial sr-stat" viewBox="0 0 400 400" role="button" aria-label="${esc(tr('Thermostat: open the Room page to set it'))}">${D}${t}
<path class="sr-sptr" d="M368 200 L340 191 L340 209 Z" fill="#b5321f"/>
<text x="200" y="154" text-anchor="middle" font-family="DM Mono" font-size="13" letter-spacing="3" fill="#7b6440">${esc(tr('ROOM'))}</text>
<text class="sr-now" x="200" y="226" text-anchor="middle" font-family="Fraunces" font-weight="600" font-size="76" fill="#2a1d0e">–</text>
<text class="sr-set" x="200" y="262" text-anchor="middle" font-family="DM Mono" font-size="15" letter-spacing="2" fill="#b5321f"></text></svg>`;
  }
  for (let i = 0; i < 60; i++) {
    const a = i / 60 * 2 * Math.PI - Math.PI / 2, big = i % 5 === 0, [x0, y0] = polar(200, 200, big ? 144 : 152, a), [x1, y1] = polar(200, 200, 162, a);
    t += `<line x1="${x0.toFixed(1)}" y1="${y0.toFixed(1)}" x2="${x1.toFixed(1)}" y2="${y1.toFixed(1)}" stroke="#5b4422" stroke-width="${big ? 3.2 : 1.4}"/>`;
    if (big) { const [tx, ty] = polar(200, 200, 124, a); t += `<text x="${tx.toFixed(1)}" y="${(ty + 8).toFixed(1)}" text-anchor="middle" font-family="Fraunces" font-size="${i % 15 === 0 ? 28 : 21}" fill="#5b4422">${(i / 5) || 12}</text>`; }
  }
  return `<svg class="sr-dial sr-clock" viewBox="0 0 400 400" aria-label="${esc(tr('Clock'))}">${D}${t}
<text x="200" y="146" text-anchor="middle" font-family="DM Mono" font-size="13" letter-spacing="3" fill="#7b6440">${esc((title || '').toUpperCase().slice(0, 22))}</text>
<text class="sr-date" x="200" y="272" text-anchor="middle" font-family="DM Mono" font-size="13" letter-spacing="2" fill="#b5321f"></text>
<g class="sr-h"><path d="M193 214 L196 96 Q200 86 204 96 L207 214 Z" fill="#2a1d0e"/></g>
<g class="sr-m"><path d="M195 218 L197 62 Q200 54 203 62 L205 218 Z" fill="#2a1d0e"/></g>
<g class="sr-s"><line x1="200" y1="226" x2="200" y2="56" stroke="#b5321f" stroke-width="2.4"/><circle cx="200" cy="226" r="6" fill="#b5321f"/></g>
<circle cx="200" cy="200" r="11" fill="url(#srBrass)" stroke="#5a3d14" stroke-width="1.5"/></svg>`;
}
