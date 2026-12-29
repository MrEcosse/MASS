// Newsstand skin (podcasts): shows stand face-out on a slanted wire rack, each one overlapping the
// next like magazines on a newsagent's stand. The front shows a masthead, the show's artwork, the
// host, and a price-sticker with the number of episodes.
import { esc } from '../../core/util.js';
import { t as tr } from '../../core/i18n.js';
import { cover as abstractArt } from '../cd/cover.js';
import { cover as magazineCover } from '../magazine/cover.js';

export const cover = magazineCover;   // the opened cover, when a show has no artwork
export { abstractArt };

export const catalogue = a => '';

// each magazine takes this much shelf; the magazine itself is wider and tucks under the next one
export const spineWidth = () => 290;

export function tile(a, imgURL) {
  const t = String(a.title || '').toUpperCase();
  // the masthead: one big line if it fits, otherwise two balanced lines
  const W = 262, cw = .56;   // average width of a capital in the masthead face, as a fraction of its size
  let lines = [t], fs = Math.min(64, W / (t.length * cw));
  if (fs < 42 && t.includes(' ')) {
    const words = t.split(/\s+/); let best = null;
    for (let i = 1; i < words.length; i++) {
      const l = [words.slice(0, i).join(' '), words.slice(i).join(' ')], m = Math.max(l[0].length, l[1].length);
      if (!best || m < best.m) best = { l, m };
    }
    lines = best.l; fs = Math.min(44, W / (best.m * cw));
  }
  fs = Math.max(22, fs);
  return `<div class="spine tile">
    <div class="t-mag">
      <div class="t-mast${lines.length > 1 ? ' two' : ''}">${lines.map(l => `<span style="font-size:${fs.toFixed(0)}px">${esc(l)}</span>`).join('')}</div>
      <div class="t-art"><img alt="" draggable="false" loading="lazy" src="${esc(imgURL || abstractArt(a))}"></div>
      <div class="t-foot">${a.artist ? 'with ' + esc(a.artist) : 'Podcast'}</div>
    </div>
    ${tag(a)}
    <div class="t-rod"></div>
  </div>`;
}

// the price sticker: how many episodes are new (once Music Assistant says what has been played), else how many there are
export function tag(a) {
  const eps = (a.children && a.children.length) || a.total || 0;
  const unplayed = a.children && a.children.some(c => c.played) ? a.children.filter(c => !c.played).length : 0;
  const t = unplayed ? `${unplayed}<small>${esc(tr('NEW'))}</small>` : eps ? `${eps}<small>${esc(tr('EPS'))}</small>` : '';
  return t ? `<div class="t-tag">${t}</div>` : '';
}
