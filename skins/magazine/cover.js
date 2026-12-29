// Magazine skin (podcasts): a portrait issue on a dark ground, the latest episode titles as cover lines.
import { rng, esc, svgURI, wrapWords } from '../../core/util.js';
import { t as tr } from '../../core/i18n.js';

export function cover(a) {
  const [bg, fg, ac] = a.pal, r = rng(a.seed ^ 0x1234567), t = a.title.toUpperCase(), fs = Math.min(104, 372 / (t.length * .44));
  const eps = a.children || [];
  const lines = eps.slice(0, 3).map(e => wrapWords(String(e.title).replace(/^[^:]+:\s*/, ''), 22)[0] || '');
  let g = ''; const cx = 330 + r() * 60, cy = 290 + r() * 30;
  for (let i = 7; i > 0; i--) g += `<circle cx="${cx | 0}" cy="${cy | 0}" r="${i * 24}" fill="${i % 2 ? ac : fg}" opacity="${(.2 + i * .07).toFixed(2)}"/>`;
  const issue = eps.length ? `ISSUE ${eps.length}` : 'PODCAST';
  return svgURI(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 600"><rect width="600" height="600" fill="#0d0c0b"/>
  <defs><clipPath id="m"><rect x="76" y="14" width="448" height="572"/></clipPath></defs>
  <rect x="76" y="14" width="448" height="572" fill="${bg}"/><g clip-path="url(#m)">${g}</g>
  <rect x="76" y="14" width="448" height="104" fill="${bg}" opacity=".92"/>
  <text x="300" y="${(14 + 22 + fs * .74) | 0}" text-anchor="middle" font-family="Impact,'Arial Narrow',sans-serif" font-size="${fs.toFixed(0)}" fill="${ac}" textLength="${Math.min(392, t.length * fs * .46) | 0}" lengthAdjust="spacingAndGlyphs">${esc(t)}</text>
  <text x="96" y="108" font-family="Arial,sans-serif" font-size="12" letter-spacing="3" fill="${fg}">${issue}${a.year ? ' · ' + esc(String(a.year)) : ''}</text>
  <text x="504" y="108" text-anchor="end" font-family="Arial,sans-serif" font-size="12" letter-spacing="3" fill="${fg}">${esc(tr('AUDIO EDITION'))}</text>
  ${lines.map((l, i) => `<text x="98" y="${360 + i * 34}" font-family="Arial,sans-serif" font-weight="700" font-size="22" fill="${fg}">${esc(l)}</text><rect x="98" y="${368 + i * 34}" width="40" height="3" fill="${ac}"/>`).join('')}
  <rect x="76" y="520" width="448" height="66" fill="${ac}"/>
  ${a.artist ? `<text x="100" y="562" font-family="Georgia,serif" font-style="italic" font-size="26" fill="${bg}">with ${esc(a.artist)}</text>` : ''}</svg>`);
}

export const catalogue = a => a.children ? 'NO. ' + a.children.length : (a.total ? 'NO. ' + a.total : 'PODCAST');
