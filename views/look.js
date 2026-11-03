// Generated looks for shelf items: a stable palette, typeface and layout from each item's seed,
// and colours taken from real artwork when there is some.

import { rng, lum, toHex } from '../core/util.js';

export const PALS = [
  ["#1d2a3a", "#f2e9d8", "#e8a33d"], ["#e9e1cf", "#1b1b1b", "#c2452d"], ["#2f4a3a", "#efe8d0", "#d9b44a"],
  ["#7a1f2b", "#f6e7d8", "#f0b27a"], ["#101010", "#f5f5f0", "#ff5a36"], ["#f0c93b", "#14110d", "#14110d"],
  ["#2b2f6b", "#e8ecff", "#ff8fa3"], ["#d9d4c7", "#222222", "#3a6ea5"], ["#0f5b5b", "#e6f4ef", "#f3c969"],
  ["#c8553d", "#fff3e0", "#2d2a26"], ["#3d2c5c", "#f1e4ff", "#7ee0c3"], ["#e5e5e5", "#0b0b0b", "#0b0b0b"],
  ["#5c6b3a", "#f2f0d9", "#e86a33"], ["#1b3b5a", "#ffd9a0", "#ffd9a0"]
];
export const FONTS = [ // family, average glyph width as a fraction of font size
  ["'Bebas Neue',Impact,sans-serif", .40], ["'Barlow Condensed','Arial Narrow',sans-serif", .43],
  ["'Oswald','Arial Narrow',sans-serif", .47], ["'Fraunces',Georgia,serif", .56],
  ["'DM Mono',monospace", .62], ["'Syne',system-ui,sans-serif", .60], ["'Playfair Display',Georgia,serif", .55]
];
export const GLYPHS = [
  '<circle cx="14" cy="14" r="12"/>',
  '<circle cx="14" cy="14" r="10" fill="none" stroke="currentColor" stroke-width="4"/>',
  '<path d="M14 2L26 25H2Z"/>',
  '<path d="M14 1L27 14L14 27L1 14Z"/>',
  '<rect x="2" y="2" width="5" height="24"/><rect x="11.5" y="8" width="5" height="18"/><rect x="21" y="14" width="5" height="12"/>',
  '<path d="M10 1h8v9h9v8h-9v9h-8v-9H1v-8h9z"/>',
  '<path d="M2 21a12 12 0 0 1 24 0z"/>',
  '<rect x="3" y="3" width="22" height="22"/>'
];

// every item gets a stable look from its seed (the palette can later be replaced by one from the real artwork)
export function styleItem(a) {
  const seed = a.styleSeed ?? a.seed;   // the discs of a set share one look
  const r = rng(seed ^ 0x51ed270b);
  let pal = PALS[seed % PALS.length]; if (r() < .25) pal = [pal[1], pal[0], pal[2]];
  if (!a.pal) a.pal = pal;
  a.v = Math.floor(r() * 3); a.font = FONTS[Math.floor(r() * FONTS.length)]; a.glyph = Math.floor(r() * 8); a.bar = r() < .5;
}

// the accent colour used for the glow and the play button
export function stageAccent(pal) { const [bg, fg, ac] = pal; return lum(ac) > .3 ? ac : lum(bg) > .3 ? bg : fg; }

// palette from real artwork: dominant colour as the background, a contrasting colour as the accent
export function paletteFromPixels(d) {
  const bins = new Map();
  for (let i = 0; i < d.length; i += 4) {
    if (d[i + 3] < 200) continue;
    const k = (d[i] >> 5) << 6 | (d[i + 1] >> 5) << 3 | (d[i + 2] >> 5);
    const b = bins.get(k) || { n: 0, r: 0, g: 0, b: 0 }; b.n++; b.r += d[i]; b.g += d[i + 1]; b.b += d[i + 2]; bins.set(k, b);
  }
  const list = [...bins.values()].map(b => {
    const r = b.r / b.n, g = b.g / b.n, bl = b.b / b.n, mx = Math.max(r, g, bl), mn = Math.min(r, g, bl);
    return { n: b.n, r, g, b: bl, sat: mx ? (mx - mn) / mx : 0 };
  });
  if (!list.length) return null;
  list.sort((x, y) => y.n - x.n);
  const base = list[0], bg = toHex(base.r, base.g, base.b);
  const dist = (a, b) => Math.hypot(a.r - b.r, a.g - b.g, a.b - b.b);
  const cand = list.filter(c => dist(c, base) > 90).sort((x, y) => y.n * (.4 + y.sat) - x.n * (.4 + x.sat))[0];
  const fg = lum(bg) > .55 ? '#16130f' : '#f4efe6';
  let ac = cand ? toHex(cand.r, cand.g, cand.b) : fg;
  if (Math.abs(lum(ac) - lum(bg)) < .22) ac = fg;
  return [bg, fg, ac];
}

let warned = false;
export function loadPalette(url) {
  return new Promise(res => {
    if (!url) { res(null); return; }
    const img = new Image(); img.crossOrigin = 'anonymous';
    img.onload = () => {
      try {
        const c = document.createElement('canvas'); c.width = c.height = 24;
        const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(img, 0, 0, 24, 24);
        res(paletteFromPixels(x.getImageData(0, 0, 24, 24).data));
      } catch (e) { res(null); }
    };
    img.onerror = () => { if (!warned) { warned = true; console.warn('Artwork for colours failed to load (or was blocked by CORS):', url); } res(null); };
    img.src = url;
  });
}

// colours taken from artwork are kept in the browser, so spines come up in their final colours at the next start
// (and need no artwork requests). Keyed by the artwork's own path, which doesn't change when the library is rescanned.
const PAL_KEY = 'mass.pal.1', PAL_MAX = 6000;
let palCache = null, palDirty = false, palSaveT = 0;
const palStore = () => {
  if (!palCache) { try { palCache = JSON.parse(localStorage.getItem(PAL_KEY)) || {}; } catch (e) { palCache = {}; } }
  return palCache;
};
export const palKey = a => { const i = a && a.image; return i ? (i.path ? (i.provider || '') + '|' + i.path : i.proxy_id || null) : null; };
export function cachedPalette(key) { const v = key && palStore()[key]; return v ? v.split(',') : null; }
export function rememberPalette(key, pal) {
  if (!key || !pal) return;
  palStore()[key] = pal.join(','); palDirty = true;
  clearTimeout(palSaveT);
  palSaveT = setTimeout(() => {
    palDirty = false;
    try {
      const keys = Object.keys(palCache);
      if (keys.length > PAL_MAX) for (const k of keys.slice(0, keys.length - PAL_MAX + 500)) delete palCache[k];   // oldest first
      localStorage.setItem(PAL_KEY, JSON.stringify(palCache));
    } catch (e) { /* storage full or off: the colours are found again next time */ }
  }, 3000);
}

// the typefaces the spines use, loaded before any text is measured against them
const SPINE_FONTS = new Set([...FONTS.map(f => f[0].split(',')[0]), "'Barlow Condensed'"].map(n => n.replace(/['"]/g, '')));
let fontsP = null;
export function spineFontsReady() {
  if (!fontsP) {
    const fs = document.fonts;
    fontsP = fs ? Promise.all([...fs].filter(f => SPINE_FONTS.has(String(f.family).replace(/['"]/g, ''))).map(f => f.load().catch(() => {})))
      .then(() => fs.ready).catch(() => {}) : Promise.resolve();
  }
  return fontsP;
}

// the symbol at the top of a spine: the genre family's, or nothing when the genre isn't known
// (an abstract shape would look like a genre it isn't)
export const glyphOf = a => a.family ? a.family.glyph : '';

// "Title (Disc 2)", "Title [CD 2]", "Title - Disc 2 of 3"... -> { base: 'Title', disc: 2 }
export function discOf(title) {
  const m = String(title || '').match(/^(.*?)[\s\-–:,]*[(\[]?\s*(?:disc|disk|cd)\s*(\d+)(?:\s*(?:of|\/)\s*\d+)?\s*[)\]]?\s*$/i);
  return m && m[1].trim() ? { base: m[1].trim(), disc: +m[2] } : { base: String(title || '').trim(), disc: 0 };
}
