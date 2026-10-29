// CD skin: abstract generated cover art, used when an album has no artwork.
import { rng, esc, svgURI } from '../../core/util.js';

export function cover(a) {
  const r = rng(a.seed ^ 0x9e3779b9), [bg, fg, ac] = a.pal; let g = '';
  switch ((a.seed >>> 3) % 6) {
    case 0: { const cx = 170 + r() * 260, cy = 170 + r() * 260;
      for (let i = 12; i > 0; i--) g += `<circle cx="${cx | 0}" cy="${cy | 0}" r="${i * 28}" fill="${i % 2 ? ac : fg}" opacity="${(.15 + i * .06).toFixed(2)}"/>`; break; }
    case 1: { const cy = 240 + r() * 50; g += `<circle cx="300" cy="${cy | 0}" r="170" fill="${ac}"/>`;
      for (let i = 0; i < 9; i++) g += `<rect x="0" y="${(cy + 10 + i * 34) | 0}" width="600" height="${6 + i * 3.2}" fill="${bg}"/>`;
      g += `<rect x="0" y="480" width="600" height="120" fill="${fg}" opacity=".9"/>`; break; }
    case 2: { for (let y = 0; y < 6; y++) for (let x = 0; x < 6; x++) { const q = r(), X = x * 100, Y = y * 100;
      if (q < .3) g += `<rect x="${X}" y="${Y}" width="100" height="100" fill="${ac}"/>`;
      else if (q < .55) g += `<circle cx="${X + 50}" cy="${Y + 50}" r="50" fill="${fg}"/>`;
      else if (q < .78) g += `<path d="M${X} ${Y}L${X + 100} ${Y}A100 100 0 0 1 ${X} ${Y + 100}Z" fill="${fg}" opacity=".85"/>`; } break; }
    case 3: { for (let i = 0; i < 5; i++) { const col = [ac, fg, ac, fg, bg][i];
      g += `<circle cx="${(100 + r() * 400) | 0}" cy="${(100 + r() * 400) | 0}" r="${(110 + r() * 110) | 0}" fill="${col}" opacity=".62"/>`; } break; }
    case 4: { for (let i = 0; i < 14; i++) { const y = 60 + i * 42, amp = 20 + r() * 30, col = [ac, fg, bg][i % 3];
      g += `<path d="M0 ${y} Q150 ${(y - amp) | 0} 300 ${y} T600 ${y} V600 H0Z" fill="${col}" opacity="${(.5 + i * .035).toFixed(2)}"/>`; } break; }
    default: g += `<circle cx="300" cy="300" r="230" fill="none" stroke="${fg}" stroke-width="2" opacity=".5"/>` +
      `<text x="300" y="450" text-anchor="middle" font-family="Georgia,serif" font-weight="700" font-size="400" fill="${ac}">${esc((a.title || '?')[0])}</text>`;
  }
  return svgURI(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 600"><rect width="600" height="600" fill="${bg}"/>${g}` +
    `<filter id="n"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2"/><feColorMatrix values="0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 0 0 0 .1 0"/></filter><rect width="600" height="600" filter="url(#n)"/></svg>`);
}

// what the small print at the foot of each spine says
export const catalogue = (a, i) => 'NR ' + String(100 + i * 7).slice(-3);
