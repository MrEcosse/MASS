// Paperback skin (audiobooks): a framed portrait cover with author, title and an ornament.
import { esc, svgURI, wrapWords } from '../../core/util.js';
import { t as tr } from '../../core/i18n.js';

export function cover(a) {
  const [bg, fg, ac] = a.pal, lines = wrapWords(a.title, 14).slice(0, 4), fs = lines.length > 3 ? 46 : lines.length > 2 ? 54 : 64;
  return svgURI(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 600"><rect width="600" height="600" fill="#0d0c0b"/>
  <rect x="104" y="12" width="392" height="576" fill="${bg}"/><rect x="104" y="12" width="14" height="576" fill="#000" opacity=".22"/>
  <rect x="128" y="36" width="344" height="528" fill="none" stroke="${ac}" stroke-width="3"/>
  <rect x="136" y="44" width="328" height="512" fill="none" stroke="${ac}" stroke-width="1" opacity=".6"/>
  <text x="300" y="100" text-anchor="middle" font-family="Georgia,serif" font-size="22" letter-spacing="5" fill="${fg}">${esc(String(a.artist || '').toUpperCase())}</text>
  <line x1="240" y1="122" x2="360" y2="122" stroke="${ac}" stroke-width="2"/>
  ${lines.map((l, i) => `<text x="300" y="${(300 - (lines.length - 1) * fs * .55 + i * fs * 1.1) | 0}" text-anchor="middle" font-family="Georgia,serif" font-weight="700" font-size="${fs}" fill="${fg}">${esc(l)}</text>`).join('')}
  <circle cx="300" cy="470" r="30" fill="none" stroke="${ac}" stroke-width="3"/><circle cx="300" cy="470" r="9" fill="${ac}"/>
  <text x="300" y="540" text-anchor="middle" font-family="Georgia,serif" font-size="15" letter-spacing="6" fill="${fg}" opacity=".8">${esc(tr('UNABRIDGED'))}</text></svg>`);
}

export function catalogue(a) {
  const secs = a.duration || (a.children || []).reduce((q, c) => q + (c.dur || 0), 0);
  return secs ? Math.max(1, Math.round(secs / 3600)) + ' HRS' : 'AUDIOBOOK';
}

// paperbacks are thicker than CDs and magazines, and longer books are thicker still: 60 to 96 px
export function spineWidth(a) {
  const secs = a.duration || (a.children || []).reduce((q, c) => q + (c.dur || 0), 0);
  if (!secs) return 72;
  return 60 + Math.min(secs / 3600, 20) / 20 * 36;
}

// books on a shelf are not all the same height: each book keeps its own, from a few paperback sizes
const HEIGHTS = [600, 584, 566, 548, 530];
export function spineHeight(a) {
  const h = (a.seed >>> 0) || 0;
  return HEIGHTS[h % HEIGHTS.length] - ((h >>> 8) % 3) * 4;
}

// paperback spines set author and title apart (never run together on one line)
export function restyle(a) { if (a.v === 0) a.v = 2; }
