// The Room page: the room the display is in, through Home Assistant. Heating, lights and switches, scenes and scripts,
// and curtains and blinds, on a painted wall, in brass: a wall plate.
//
// What goes on it is chosen on the phone setup page (settings.room). MASS's server keeps the Home Assistant token and only
// lets the display touch those entities, with only the services that suit them (serve.py ROOM_SERVICES). The display asks
// the server for their states every couple of seconds while the page is open, so a light switched at the wall shows here.
//
// It opens from the switch icon beside the gear, over whatever section was showing; a section tab closes it.
// Each part only appears when something is chosen for it, and the parts share the width:
//   heating (left) · lights and switches, then scenes and scripts (middle) · curtains and blinds (right)

import { bus } from '../core/bus.js';
import { config, roomState, roomAct } from '../core/config.js';
import { esc } from '../core/util.js';

const POLL_MS = 2000;
const IDLE_CLOSE_MS = 5 * 60 * 1000;   // left alone this long, it goes back to the music (and stops asking Home Assistant)
const $ = (root, sel) => root.querySelector(sel);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

// the thermostat's scale: LO..HI degrees around 270 degrees of the dial, from bottom left, clockwise
const LO = 10, HI = 30;
const angOf = t => 135 + (clamp(t, LO, HI) - LO) / (HI - LO) * 270;
const polar = (cx, cy, r, a) => [cx + r * Math.cos(a * Math.PI / 180), cy + r * Math.sin(a * Math.PI / 180)];
function arc(cx, cy, r, a0, a1) {
  const [x0, y0] = polar(cx, cy, r, a0), [x1, y1] = polar(cx, cy, r, a1);
  return `M${x0.toFixed(1)} ${y0.toFixed(1)} A${r} ${r} 0 ${(a1 - a0) % 360 > 180 ? 1 : 0} 1 ${x1.toFixed(1)} ${y1.toFixed(1)}`;
}

const ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 2.5h10A2.5 2.5 0 0 1 19.5 5v14a2.5 2.5 0 0 1-2.5 2.5H7A2.5 2.5 0 0 1 4.5 19V5A2.5 2.5 0 0 1 7 2.5zm3.6 4.3v10.4c0 .6.5 1 1 1h.8c.6 0 1-.4 1-1V6.8c0-.6-.4-1-1-1h-.8c-.5 0-1 .4-1 1zM12 3.9a.8.8 0 1 0 0 1.6.8.8 0 0 0 0-1.6zm0 14.6a.8.8 0 1 0 0 1.6.8.8 0 0 0 0-1.6z"/></svg>';

export class Room {
  constructor(stage, strip) {
    this.shown = false; this.states = {}; this.held = {}; this.sig = '';
    const el = this.el = document.createElement('div');
    el.id = 'room'; el.setAttribute('role', 'region'); el.setAttribute('aria-label', 'The room');
    stage.appendChild(el);
    // the switch icon, beside the gear
    const b = this.btn = document.createElement('button');
    b.id = 'roomBtn'; b.setAttribute('aria-label', 'The room: heating, lights and windows'); b.innerHTML = ICON; b.hidden = true;
    strip.querySelector('#status').prepend(b);
    b.addEventListener('click', () => this.shown ? this.hide() : this.show());
    el.addEventListener('pointerdown', e => { this.lastT = Date.now(); this.down(e); });
    el.addEventListener('click', e => this.click(e));
    this.update();
  }

  get room() { return (config.settings && config.settings.room) || {}; }
  // the page is there when Home Assistant is set up and something is chosen for it
  get usable() {
    const s = config.settings, r = this.room;
    return !!(config.hasServer && s && s.ha && s.ha.tokenSet && ['climate', 'switches', 'scenes', 'covers'].some(k => (r[k] || []).length));
  }
  // after the settings change
  update() {
    this.btn.hidden = !this.usable;
    if (!this.usable && this.shown) this.hide();
    const sig = JSON.stringify(this.room);
    if (sig !== this.sig) { this.sig = sig; this.build(); }
  }

  show() {
    if (!this.usable || this.shown) return;
    this.shown = true; this.lastT = Date.now(); document.body.dataset.room = 'on'; this.btn.classList.add('on');
    this.poll();
    bus.emit('room', true);
  }
  hide() {
    if (!this.shown) return;
    this.shown = false; delete document.body.dataset.room; this.btn.classList.remove('on');
    clearTimeout(this.pollT);
    bus.emit('room', false);
  }
  async poll() {
    clearTimeout(this.pollT);
    if (!this.shown) return;
    if (Date.now() - this.lastT > IDLE_CLOSE_MS) { this.hide(); return; }
    try {
      const j = await roomState();
      if (j.ok) { this.states = j.states || {}; for (const k in this.held) if (this.held[k].settled) delete this.held[k]; this.render(); this.el.classList.remove('stale'); }
      else { this.el.classList.add('stale'); this.complain(j.error); }
    } catch (e) { this.el.classList.add('stale'); this.complain(e.message); }
    if (this.shown) this.pollT = setTimeout(() => this.poll(), POLL_MS);
  }
  complain(msg) { if (Date.now() - (this.said || 0) > 30000) { this.said = Date.now(); bus.emit('toast', msg || 'Home Assistant did not answer'); } }

  // a service on an entity; the page shows the change at once and Home Assistant's state follows
  async act(entity, service, data = {}, guess) {
    if (this.rev(entity)) {
      service = ({ open_cover: 'close_cover', close_cover: 'open_cover' })[service] || service;
      if (data.position != null) data = { ...data, position: 100 - data.position };
    }
    if (guess) { this.held[entity] = { until: Date.now() + 4000, ...guess }; this.render(); }
    try { await roomAct({ entity, service, data }); }
    catch (e) { delete this.held[entity]; bus.emit('toast', e.message); this.render(); return; }
    // Home Assistant has done it: the next answer says how it is now (a blind is closed, not closing)
    setTimeout(() => { if (this.held[entity]) this.held[entity].settled = true; this.poll(); }, 500);
  }
  // an entity's state as shown: Home Assistant's, unless a change was just made here and it hasn't caught up
  st(id) {
    const s = this.flip(id, this.states[id] || { state: 'unavailable', attributes: {} }), h = this.held[id];
    if (!h) return s;
    if (Date.now() > h.until) { delete this.held[id]; return s; }
    return { state: h.state != null ? h.state : s.state, attributes: { ...s.attributes, ...(h.attributes || {}) } };
  }
  // a cover whose motor runs the other way (ticked "Reversed" on the phone): Home Assistant says open when it is
  // closed, so the page turns its state and position round, and the buttons and drags send the opposite
  rev(id) { return (this.room.inverted || []).includes(id); }
  flip(id, s) {
    if (!this.rev(id)) return s;
    const a = { ...s.attributes };
    if (a.current_position != null) a.current_position = 100 - a.current_position;
    return { state: ({ open: 'closed', closed: 'open', opening: 'closing', closing: 'opening' })[s.state] || s.state, attributes: a };
  }
  name(id) {
    const own = (this.room.names || {})[id];   // a shorter name, given on the phone
    if (own) return own;
    const s = this.states[id], full = (s && s.attributes.friendly_name) || id.split('.')[1].replace(/_/g, ' ');
    const t = (this.room.title || '').trim();
    return t && full.toLowerCase().startsWith(t.toLowerCase() + ' ') ? full.slice(t.length + 1) : full;
  }

  /* ---------- building the wall ---------- */
  build() {
    const r = this.room, sw = r.switches || [], sc = r.scenes || [], cv = r.covers || [], cl = (r.climate || [])[0];
    this.el.innerHTML = `<div class="rm-wall"></div><div class="rm-skirt"></div>
      ${r.title ? `<div class="rm-title">${esc(r.title)}</div>` : ''}
      ${cl ? `<div class="rm-sec rm-heat" data-id="${esc(cl)}"><div class="rm-cap">Heating</div>${thermostat()}${heatSwitch()}</div>` : ''}
      ${sw.length || sc.length ? `<div class="rm-mid">
        ${sw.length ? `<div class="rm-sec rm-lights"><div class="rm-cap">Lights &amp; switches</div><div class="rm-gang">${sw.map(id => `<div class="rm-slot" data-id="${esc(id)}"></div>`).join('')}</div></div>` : ''}
        ${sc.length ? `<div class="rm-sec rm-scenes"><div class="rm-cap">Scenes &amp; scripts</div><div class="rm-pbs">${sc.map(id => pushButton(id)).join('')}</div></div>` : ''}
      </div>` : ''}
      ${cv.length ? `<div class="rm-sec rm-wins"><div class="rm-cap">Curtains &amp; blinds</div><div class="rm-row">${cv.map(id => `<div class="rm-win" data-id="${esc(id)}"></div>`).join('')}</div></div>` : ''}`;
    this.el.classList.toggle('has-heat', !!cl); this.el.classList.toggle('has-wins', cv.length > 0);
    this.fit(!!cl, sw, sc.length, cv.length);
    this.render();
  }

  // share the width: the heating and the windows keep their size (windows shrink when there are many), the middle
  // gets the rest; a long gang of switches goes onto two rows
  fit(heat, sw, scenes, wins) {
    const st = this.el.style, GAP = 90;
    const wz = wins ? Math.min(1, 1100 / (wins * 270 - 30)) : 1;
    let W = 2440 - (heat ? 412 + GAP : 0) - (wins ? (wins * 270 - 30) * wz + GAP : 0);
    // scenes and scripts: one column of up to 5 (a second for more), sized to stand clear of the skirting board
    const rows = Math.min(scenes, 5), pz = Math.min(1.15, 470 / Math.max(1, rows * 96 - 20)), cols = Math.ceil(scenes / Math.max(1, rows));
    if (scenes) W -= (cols * 340 - 40) * pz + (sw.length ? 70 : 0);
    st.setProperty('--ph', (rows * 96 - 20) + 'px');
    const nat = sw.reduce((t, id) => t + (id.startsWith('light.') ? 160 : 118) + 6, 46);
    let gz = Math.min(1.22, W / nat);
    if (gz < .85) gz = Math.min(1, W / (nat / 2 + 160));
    st.setProperty('--wz', wz.toFixed(3)); st.setProperty('--pz', pz);
    st.setProperty('--gz', Math.max(.6, gz).toFixed(3)); st.setProperty('--gw', Math.max(300, W) + 'px');
  }

  render() {
    if (!this.sig) return;
    const r = this.room;
    // heating
    const cl = (r.climate || [])[0], H = cl && $(this.el, '.rm-heat');
    if (H) {
      const s = this.st(cl), a = s.attributes, on = s.state && s.state !== 'off' && s.state !== 'unavailable';
      const cur = a.current_temperature, set = this.dragT != null ? this.dragT : a.temperature;
      $(H, '.rm-now').textContent = cur != null ? (+cur).toFixed(1) + '°' : '–';
      $(H, '.rm-set').textContent = set != null ? 'SET ' + (+set).toFixed(1) + '°' : '';
      const sa = angOf(set != null ? +set : LO);
      $(H, '.rm-ptr').setAttribute('transform', `rotate(${sa.toFixed(1)} 200 200)`);
      $(H, '.rm-ptr').style.display = set != null ? '' : 'none';
      $(H, '.rm-warm').setAttribute('d', arc(200, 200, 156, angOf(LO), Math.max(angOf(LO) + .1, angOf(cur != null ? +cur : LO))));
      H.classList.toggle('firing', a.hvac_action === 'heating');
      H.classList.toggle('on', on); H.classList.toggle('na', s.state === 'unavailable');
      $(H, '.rm-lever').setAttribute('transform', on ? 'translate(276 64) rotate(-14)' : 'translate(124 64) rotate(14)');
    }
    // lights and switches
    for (const slot of this.el.querySelectorAll('.rm-slot')) {
      const id = slot.dataset.id, s = this.st(id), a = s.attributes, dom = id.split('.')[0];
      const dim = dom === 'light' && (a.supported_color_modes || []).some(m => m !== 'onoff');
      const kind = dim ? 'dim' : 'tog';
      if (slot.dataset.kind !== kind) { slot.dataset.kind = kind; slot.innerHTML = dim ? dimmer() : toggle(); }
      const on = s.state === 'on';
      slot.classList.toggle('on', on); slot.classList.toggle('na', s.state === 'unavailable');
      let label = this.name(id);
      if (dim) {
        const pct = this.dragB != null && this.dragId === id ? this.dragB : on && a.brightness != null ? Math.round(a.brightness / 2.55) : 0;
        $(slot, '.rm-lvl').setAttribute('d', pct > 0 ? arc(75, 75, 62, 135, 135 + 270 * pct / 100) : 'M0 0');
        $(slot, '.rm-knob').style.transform = `rotate(${(-135 + 270 * pct / 100).toFixed(0)}deg)`;
        if (on || this.dragId === id) label += ' · ' + pct + '%';
      }
      const l = $(slot, '.rm-eng'); if (l.textContent !== label) l.textContent = label;
    }
    // scenes and scripts: a script that is running is lit
    for (const b of this.el.querySelectorAll('.rm-pb')) {
      const id = b.dataset.id, s = this.st(id);
      $(b, 'b').textContent = this.name(id);
      $(b, 'small').textContent = id.startsWith('script.') ? (s.state === 'on' ? 'script · running' : 'script') : 'scene';
      b.classList.toggle('lit', s.state === 'on' || b.classList.contains('pressed'));
      b.classList.toggle('na', s.state === 'unavailable');
    }
    // curtains and blinds
    for (const w of this.el.querySelectorAll('.rm-win')) {
      const id = w.dataset.id, s = this.st(id), a = s.attributes;
      const curtain = a.device_class === 'curtain', canPos = a.current_position != null && ((a.supported_features || 0) & 4);
      const kind = (curtain ? 'c' : 'b') + (canPos ? 'p' : '');
      if (w.dataset.kind !== kind) { w.dataset.kind = kind; w.innerHTML = windowHTML(curtain, canPos); }
      const pos = this.dragP != null && this.dragId === id ? this.dragP : canPos ? +a.current_position : s.state === 'closed' ? 0 : 100;
      if (curtain) for (const c of w.querySelectorAll('.rm-cur')) c.style.width = (8 + 100 * (1 - pos / 100)) + 'px';
      else $(w, '.rm-blind').style.height = (10 + (100 - pos) * 3.66) + 'px';
      const st = canPos ? pos + '% open' : ({ open: 'open', closed: 'closed', opening: 'opening…', closing: 'closing…' })[s.state] || s.state;
      $(w, '.rm-wn b').textContent = this.name(id); $(w, '.rm-wn span').textContent = st;
      w.classList.toggle('na', s.state === 'unavailable');
    }
  }

  /* ---------- touch ---------- */
  click(e) {
    const t = e.target;
    if (this.dragged) { this.dragged = false; return; }
    const heat = t.closest('.rm-hsw'), slot = t.closest('.rm-slot'), pb = t.closest('.rm-pb'), btn = t.closest('[data-cv]');
    if (heat) {
      const id = (this.room.climate || [])[0], s = this.st(id), modes = s.attributes.hvac_modes || ['off', 'heat'];
      const on = s.state && s.state !== 'off';
      const mode = on ? 'off' : (modes.includes('heat') ? 'heat' : modes.find(m => m !== 'off') || 'heat');
      return this.act(id, 'set_hvac_mode', { hvac_mode: mode }, { state: mode });
    }
    if (slot && slot.dataset.kind === 'tog') {
      const id = slot.dataset.id, s = this.st(id);
      return this.act(id, 'toggle', {}, { state: s.state === 'on' ? 'off' : 'on' });
    }
    if (pb) {
      const id = pb.dataset.id;
      pb.classList.add('pressed'); this.render(); setTimeout(() => { pb.classList.remove('pressed'); this.render(); }, 1400);
      return this.act(id, 'turn_on');
    }
    if (btn) {
      const id = btn.closest('.rm-win').dataset.id, k = btn.dataset.cv;
      return this.act(id, k + '_cover', {}, k === 'stop' ? null : { state: k === 'open' ? 'opening' : 'closing' });
    }
  }
  // drags: the thermostat's ring (the set point), a dimmer's knob (brightness), a curtain or blind (its position)
  down(e) {
    const ring = e.target.closest('.rm-dial'), knob = e.target.closest('.rm-dim'), win = e.target.closest('.rm-win[data-kind$="p"] .rm-frame');
    if (!ring && !knob && !win) return;
    e.preventDefault();
    const box = (ring || knob || win).getBoundingClientRect(), x0 = e.clientX, y0 = e.clientY;
    const id = ring ? (this.room.climate || [])[0] : (knob || win).closest('[data-id]').dataset.id;
    const s = this.st(id), a = s.attributes;
    let moved = false;
    const scale = box.width / (ring ? 400 : knob ? 150 : 240);   // the stage is scaled to fit the screen
    const startB = s.state === 'on' && a.brightness != null ? Math.round(a.brightness / 2.55) : 0;
    const startP = a.current_position != null ? +a.current_position : 0;
    const move = ev => {
      const dx = ev.clientX - x0, dy = ev.clientY - y0;
      if (!moved && Math.hypot(dx, dy) < 8) return;
      moved = true; this.dragId = id;
      if (ring) {
        // the angle from the dial's centre, as a temperature on its scale, in steps
        const cx = box.left + box.width / 2, cy = box.top + box.height / 2;
        let ang = Math.atan2(ev.clientY - cy, ev.clientX - cx) * 180 / Math.PI; if (ang < 90) ang += 360;
        const step = a.target_temp_step || .5, t = LO + (clamp(ang, 135, 405) - 135) / 270 * (HI - LO);
        this.dragT = clamp(Math.round(t / step) * step, a.min_temp != null ? +a.min_temp : LO, a.max_temp != null ? +a.max_temp : HI);
      } else if (knob) this.dragB = clamp(Math.round(startB + (dx - dy) / scale / 2.4), 0, 100);
      else if (win.closest('[data-kind="cp"]')) this.dragP = clamp(Math.round(startP + dx / scale / 1.2 * (x0 < box.left + box.width / 2 ? -1 : 1)), 0, 100);
      else this.dragP = clamp(Math.round(startP - dy / scale / 3.66), 0, 100);
      this.render();
    };
    const up = () => {
      removeEventListener('pointermove', move); removeEventListener('pointerup', up); removeEventListener('pointercancel', up);
      if (!moved) { if (knob) this.act(id, 'toggle', {}, { state: s.state === 'on' ? 'off' : 'on' }); this.dragged = !!knob; return; }
      this.dragged = true;
      if (ring && this.dragT != null) { const t = this.dragT; this.act(id, 'set_temperature', { temperature: t }, { attributes: { temperature: t } }); }
      if (knob && this.dragB != null) {
        const b = this.dragB;
        if (b === 0) this.act(id, 'turn_off', {}, { state: 'off' });
        else this.act(id, 'turn_on', { brightness_pct: b }, { state: 'on', attributes: { brightness: Math.round(b * 2.55) } });
      }
      if (win && this.dragP != null) { const p = this.dragP; this.act(id, 'set_cover_position', { position: p }, { attributes: { current_position: p } }); }
      this.dragT = this.dragB = this.dragP = this.dragId = null;
    };
    addEventListener('pointermove', move); addEventListener('pointerup', up); addEventListener('pointercancel', up);
  }
}

/* ---------- the fittings ---------- */
function thermostat() {
  let ticks = '';
  for (let t = LO; t <= HI; t++) {
    const a = angOf(t), big = t % 5 === 0, [x0, y0] = polar(200, 200, big ? 142 : 150, a), [x1, y1] = polar(200, 200, 162, a);
    ticks += `<line x1="${x0.toFixed(1)}" y1="${y0.toFixed(1)}" x2="${x1.toFixed(1)}" y2="${y1.toFixed(1)}" stroke="#5b4422" stroke-width="${big ? 3 : 1.6}"/>`;
    if (big) { const [tx, ty] = polar(200, 200, 126, a); ticks += `<text x="${tx.toFixed(1)}" y="${(ty + 6).toFixed(1)}" text-anchor="middle" font-family="Fraunces" font-size="17" fill="#5b4422">${t}</text>`; }
  }
  return `<svg class="rm-dial" viewBox="0 0 400 400" aria-label="Thermostat: turn the ring to set the temperature">
<defs><radialGradient id="rmBrass" cx=".35" cy=".3" r=".9"><stop offset="0" stop-color="#f6dc95"/><stop offset=".45" stop-color="#c79a45"/><stop offset=".8" stop-color="#8a6326"/><stop offset="1" stop-color="#5a3d14"/></radialGradient>
<radialGradient id="rmFace" cx=".45" cy=".35" r=".8"><stop offset="0" stop-color="#fbf4e2"/><stop offset="1" stop-color="#e3d3ae"/></radialGradient>
<linearGradient id="rmKnurl" x1="0" x2="1"><stop offset="0" stop-color="#7a5a24"/><stop offset=".5" stop-color="#e9c97a"/><stop offset="1" stop-color="#6b4c1c"/></linearGradient></defs>
<circle cx="200" cy="200" r="196" fill="url(#rmBrass)"/>
<circle cx="200" cy="200" r="184" fill="none" stroke="url(#rmKnurl)" stroke-width="14" stroke-dasharray="3 3"/>
<circle cx="200" cy="200" r="170" fill="url(#rmFace)"/>
<path class="rm-warm" d="" fill="none" stroke="#e0761f" stroke-opacity=".35" stroke-width="10"/>
${ticks}
<path class="rm-ptr" d="M368 200 L340 191 L340 209 Z" fill="#b5321f"/>
<text x="200" y="154" text-anchor="middle" font-family="DM Mono" font-size="13" letter-spacing="3" fill="#7b6440">ROOM</text>
<text class="rm-now" x="200" y="226" text-anchor="middle" font-family="Fraunces" font-weight="600" font-size="76" fill="#2a1d0e">–</text>
<text class="rm-set" x="200" y="262" text-anchor="middle" font-family="DM Mono" font-size="15" letter-spacing="2" fill="#b5321f"></text>
<g class="rm-flame"><circle cx="200" cy="304" r="22" fill="#ff8a2a" opacity=".25"/><circle cx="200" cy="304" r="11" fill="#ff8a2a"/><path d="M200 296 q6 6 0 14 q-6 -6 0 -14z" fill="#fff3c4"/></g>
</svg>`;
}
// on / off: a curved brass plate under the dial with a slide lever, OFF ... HEAT
function heatSwitch() {
  return `<svg class="rm-hsw" viewBox="0 0 400 128" role="button" aria-label="Heating on or off">
<defs><linearGradient id="rmHb" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f3dc9c"/><stop offset=".4" stop-color="#c49546"/><stop offset=".6" stop-color="#e9cc84"/><stop offset="1" stop-color="#9a7130"/></linearGradient></defs>
<path d="M40 8 A214 214 0 0 0 360 8 L372 30 Q384 50 368 66 Q300 124 200 124 Q100 124 32 66 Q20 46 28 30 Z" fill="url(#rmHb)"/>
<path d="M92 52 Q200 92 308 52" fill="none" stroke="#1a120a" stroke-width="16" stroke-linecap="round"/>
<g class="rm-lever" transform="translate(124 64) rotate(14)"><rect x="-17" y="-15" width="34" height="30" rx="7" fill="url(#rmHb)" stroke="#6b4c1c" stroke-width="2"/><path d="M-6 -8 V8 M0 -8 V8 M6 -8 V8" stroke="#6b4c1c" stroke-width="2"/></g>
<text x="116" y="94" font-family="DM Mono" font-size="14" letter-spacing="2" fill="#5a3d14" text-anchor="middle" transform="rotate(14 116 94)">OFF</text>
<text x="284" y="94" font-family="DM Mono" font-size="14" letter-spacing="2" fill="#5a3d14" text-anchor="middle" transform="rotate(-14 284 94)">HEAT</text></svg>`;
}
const toggle = () => `<div class="rm-pl" role="button"><b class="rm-scr t"></b><div class="rm-lev"></div><b class="rm-scr b"></b></div><div class="rm-eng"></div><i class="rm-lamp"></i>`;
const dimmer = () => `<div class="rm-pl rm-dim" role="button"><b class="rm-scr t"></b><svg viewBox="0 0 150 150"><path d="${arc(75, 75, 62, 135, 405)}" fill="none" stroke="#5a3d14" stroke-opacity=".35" stroke-width="6"/><path class="rm-lvl" d="M0 0" fill="none" stroke="#ffcf6a" stroke-width="6"/></svg><div class="rm-knob"></div><b class="rm-scr b"></b></div><div class="rm-eng"></div><i class="rm-lamp"></i>`;
const pushButton = id => `<div class="rm-pb" data-id="${esc(id)}" role="button"><div class="rm-pbb"></div><div><b></b><small></small></div></div>`;
function windowHTML(curtain, canPos) {
  const inner = curtain ? '<div class="rm-cur l"></div><div class="rm-cur r"></div><div class="rm-rail"></div>' : '<div class="rm-blind"><i></i></div>';
  const ctrls = canPos ? `<div class="rm-hint">${curtain ? 'drag the curtains' : 'drag the blind'}</div>`
    : '<div class="rm-btns3"><i data-cv="open" role="button" aria-label="Open">▲</i><i data-cv="stop" role="button" aria-label="Stop">■</i><i data-cv="close" role="button" aria-label="Close">▼</i></div>';
  return `<div class="rm-frame"><div class="rm-sky"></div><div class="rm-bars"></div>${inner}</div><div class="rm-wn"><b></b><span></span></div>${ctrls}`;
}
