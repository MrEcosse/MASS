// What the sleeping screen shows, if the phone asks for it (settings.sleep.show): nothing (black), the clock, or the
// clock and the weather. The clock is MASS's brass one (as on the Sources page), a plain analog one, or a plain digital
// one (settings.sleep.clock). The weather is a Home Assistant weather entity (settings.sleep.weather), read through MASS's
// server every 10 minutes while asleep.
//
// It is kept dim, and it moves a little every minute, so nothing is burnt into the screen. With the screen switched off
// (sleep mode "off") there is nothing to see, so it isn't drawn.

import { config, weatherNow } from './config.js';
import { esc } from './util.js';
import { t, mark, locale } from './i18n.js';
import { brassClock, setBrassClock } from '../views/sources.js';

const WEATHER_MS = 10 * 60 * 1000, MOVE_MS = 60 * 1000;
// Home Assistant's weather conditions, in words
const SKY = {
  'clear-night': mark('Clear sky'), cloudy: mark('Cloudy'), exceptional: mark('Unusual weather'), fog: mark('Fog'), hail: mark('Hail'),
  lightning: mark('Thunder'), 'lightning-rainy': mark('Thunder and rain'), partlycloudy: mark('Partly cloudy'), pouring: mark('Heavy rain'),
  rainy: mark('Rain'), snowy: mark('Snow'), 'snowy-rainy': mark('Sleet'), sunny: mark('Sunny'), windy: mark('Windy'), 'windy-variant': mark('Windy'),
};

let el = null, tickT = 0, moveT = 0, wxT = 0, wx = null;

const opts = () => {
  const s = (config.settings && config.settings.sleep) || {};
  const show = config.hasServer && s.mode !== 'off' ? s.show || 'nothing' : 'nothing';
  return { show, clock: s.clock || 'mass', weather: show === 'weather' && s.weather };
};

// the plain analog clock: white hands on black
function analog() {
  let ticks = '';
  for (let i = 0; i < 60; i++) {
    const a = i / 60 * 2 * Math.PI, big = i % 5 === 0, r0 = big ? 150 : 160;
    ticks += `<line x1="${(200 + r0 * Math.sin(a)).toFixed(1)}" y1="${(200 - r0 * Math.cos(a)).toFixed(1)}" x2="${(200 + 170 * Math.sin(a)).toFixed(1)}" y2="${(200 - 170 * Math.cos(a)).toFixed(1)}" stroke="#d8d4cc" stroke-width="${big ? 5 : 1.5}" stroke-linecap="round"/>`;
  }
  return `<svg class="sf-dial sf-analog" viewBox="0 0 400 400" aria-hidden="true">${ticks}
<g class="sf-h"><line x1="200" y1="214" x2="200" y2="104" stroke="#f2efe8" stroke-width="11" stroke-linecap="round"/></g>
<g class="sf-m"><line x1="200" y1="220" x2="200" y2="58" stroke="#f2efe8" stroke-width="7" stroke-linecap="round"/></g>
<g class="sf-s"><line x1="200" y1="232" x2="200" y2="52" stroke="#d65b4a" stroke-width="2.5"/></g><circle cx="200" cy="200" r="8" fill="#d65b4a"/></svg>`;
}

function build() {
  const o = opts();
  el.innerHTML = '';
  el.className = 'sf';
  if (o.show === 'nothing') return;
  const title = ((config.settings && config.settings.room) || {}).title || '';
  el.classList.add('sf-' + o.clock);
  const face = o.clock === 'mass' ? brassClock(title) : o.clock === 'analog' ? analog()
    : '<div class="sf-time"></div><div class="sf-date"></div>';
  // the MASS clock hangs on the Room page's green wall, without its skirting board; the plain ones are on black
  const wall = o.clock === 'mass' ? '<div class="rm-wall"></div>' : '';   // (the wall alone, no skirting board)
  el.innerHTML = `${wall}<div class="sf-box"><div class="sf-clock">${face}</div>${o.weather ? '<div class="sf-wx"></div>' : ''}</div>`;
  if (o.clock !== 'digital') el.querySelector('.sf-clock').insertAdjacentHTML('beforeend', '<div class="sf-date"></div>');
}

function tick() {
  clearTimeout(tickT);
  const o = opts(), d = new Date(), box = el && el.querySelector('.sf-box');
  if (!box) return;
  const date = d.toLocaleDateString(locale(), { weekday: 'long', day: 'numeric', month: 'long' });
  if (o.clock === 'mass') setBrassClock(box, d);
  else if (o.clock === 'analog') {
    const h = d.getHours(), m = d.getMinutes(), s = d.getSeconds();
    box.querySelector('.sf-h').setAttribute('transform', `rotate(${((h % 12) + m / 60) * 30} 200 200)`);
    box.querySelector('.sf-m').setAttribute('transform', `rotate(${(m + s / 60) * 6} 200 200)`);
    box.querySelector('.sf-s').setAttribute('transform', `rotate(${s * 6} 200 200)`);
  } else box.querySelector('.sf-time').textContent = d.toLocaleTimeString(locale(), { hour: '2-digit', minute: '2-digit' });
  const dt = o.clock === 'mass' ? null : box.querySelector('.sf-date');
  if (dt) dt.textContent = date;
  tickT = setTimeout(tick, 1000 - Date.now() % 1000 + 5);
}

// somewhere else on the screen each minute, within a margin, so no pixel shows the same thing for long
function move() {
  clearTimeout(moveT);
  const box = el && el.querySelector('.sf-box'); if (!box) return;
  const W = el.clientWidth, H = el.clientHeight, w = box.offsetWidth, h = box.offsetHeight;
  const x = Math.random() * Math.max(0, W - w - 80) + Math.min(40, Math.max(0, (W - w) / 2));
  const y = Math.random() * Math.max(0, H - h - 40) + Math.min(20, Math.max(0, (H - h) / 2));
  box.style.transform = `translate(${x.toFixed(0)}px, ${y.toFixed(0)}px)`;
  moveT = setTimeout(move, MOVE_MS);
}

const temp = v => v == null || v === '' ? '' : Math.round(+v) + '°';
function showWeather() {
  const w = el && el.querySelector('.sf-wx'); if (!w) return;
  if (!wx) { w.textContent = ''; return; }
  const sky = SKY[wx.condition] ? t(SKY[wx.condition]) : '';
  const range = wx.high != null ? t('High {high} · low {low}', { high: temp(wx.high), low: temp(wx.low) }) : '';
  w.innerHTML = `<div class="sf-now">${esc(temp(wx.temperature))}</div><div class="sf-sky"><b>${esc(sky)}</b>${range ? `<small>${esc(range)}</small>` : ''}</div>`;
  move();   // (it is wider now: keep it on the screen)
}
async function weather() {
  clearTimeout(wxT);
  if (!opts().weather) return;
  try { const j = await weatherNow(); wx = j.ok ? j : null; } catch { wx = null; }
  showWeather();
  wxT = setTimeout(weather, WEATHER_MS);
}

// the screen goes to sleep: draw what was asked for; it wakes: stop
export function sleepFace(host, on) {
  if (!el) { el = document.createElement('div'); el.setAttribute('aria-hidden', 'true'); host.appendChild(el); }
  clearTimeout(tickT); clearTimeout(moveT); clearTimeout(wxT);
  if (!on) { el.innerHTML = ''; return; }
  build(); tick(); showWeather();
  document.fonts.ready.then(() => requestAnimationFrame(move));
  weather();
}
