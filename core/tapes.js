// How each playlist's cassette looks: the same design on its spine in the rack, on the cassette in the deck and on the
// inlay card. Decided once per playlist, from its seed, so a tape always looks the same.
//   shop-bought (a playlist a service put together): printed in its cover's colours, with the service as a small round
//     label and a catalogue number; with a real single-image cover, the cover itself is on the cassette and the inlay,
//     and a slice of it on the spine
//   home-made (a playlist you made; a mosaic cover counts as one): a blank tape, in one of four card designs printed in
//     the service's colour, the title handwritten in a pen that varies; with a real single-image cover, the picture is
//     cut out and stuck on
//   Music Assistant's own (Random tracks, Infinite mix...): one house style, in Music Assistant's blue
import { rng, lum } from './util.js';
import { serviceOf } from './sources.js';
import { PALS } from '../views/look.js';

export const SHOP_LAYOUTS = ['band', 'stripes', 'twotone'];        // (and 'slice', when there's a single-image cover)
export const HOME_DESIGNS = ['white', 'chrome', 'colour', 'silver'];
// pens: [font, colour, what it is]
export const PENS = [
  ['Caveat', '#1d3a8a', 'blue biro'], ['Permanent Marker', '#b3261e', 'red marker'], ['Permanent Marker', '#1b1b1b', 'black marker'],
  ['Caveat', '#2d6a4f', 'green felt-tip'], ['Caveat', '#5a5a5a', 'pencil'],
];
// the plastic: clear, black, cream, smoked (and white for Music Assistant's)
const SHELLS = { clear: 'rgba(205,210,214,.78)', black: '#1b1b1c', cream: '#efebe2', smoked: 'rgba(58,60,64,.9)', white: '#eef7fb' };
const HOME_SHELL = { white: 'clear', chrome: 'black', colour: 'cream', silver: 'smoked' };

// a cover made of four album covers (Spotify's for your own playlists, Music Assistant's collages): not a real picture
export function coverKind(a) {
  const i = a && a.image;
  if (!i) return (a && a.demoArt) || 'none';   // (the demo library says which it has)
  const p = String(i.path || '') + ' ' + String(i.proxy_id || '');
  return /mosaic\.scdn\.co|\/mosaic\/|collage/i.test(p) ? 'mosaic' : 'image';
}

// pal: the cover's colours [background, text, accent] when known (from look.js), else null
export function tapeOf(a, pal = null) {
  const r = rng((a.seed >>> 0) ^ 0x7a9e5c3b), pick = list => list[Math.floor(r() * list.length)];
  const svc = serviceOf(a.source), cover = coverKind(a);
  const len = pick(['C60', 'C90', 'C90', 'C120']);
  const t = { cover, len, svc, side: 'A' };
  if (a.system || a.source === 'builtin' && !a.made) {
    return { ...t, kind: 'ma', design: 'house', shell: SHELLS.white, card: '#062a3a', band: '#2db7ef', ink: '#e8f6fd', spec: 'MUSIC ASSISTANT' };
  }
  if (!a.made && cover !== 'mosaic') {   // shop-bought, printed
    const p = pal || PALS[a.seed % PALS.length];
    const [bg, fg, ac] = p, layout = cover === 'image' ? 'slice' : pick(SHOP_LAYOUTS);
    const code = (svc.name || 'MA').replace(/[^A-Za-z]/g, '').slice(0, 2).toUpperCase() || 'MA';
    return { ...t, kind: 'shop', design: layout, shell: pick([SHELLS.cream, SHELLS.black, SHELLS.clear]), card: bg, ink: fg, band: ac,
      label: svc.colour, cat: `${code}·${1000 + (a.seed >>> 4) % 9000}`, spec: (svc.name ? svc.name.toUpperCase() + ' · ' : '') + 'STEREO' };
  }
  // home-made: a blank tape's card in the service's colour, handwritten
  const design = pick(HOME_DESIGNS), [c0, c1] = svc.colour;
  // stripes and big print in the service's colour, unless that colour would vanish on the card (Tidal's black on chrome)
  const print = design === 'chrome' && lum(c0) < .18 ? c1 : design === 'silver' && lum(c0) > .75 ? c1 : c0;
  let pen = pick(PENS);
  // a mosaic or picture cover: a felt-tip in its strongest colour, if it shows on the cream card
  if (cover !== 'none' && pal && r() < .6) { const ink = [pal[2], pal[0]].find(c => lum(c) < .5); if (ink) pen = ['Caveat', ink, 'felt-tip']; }
  const type = design === 'chrome' ? 'CrO2 · TYPE II' : 'TYPE I';
  return { ...t, kind: 'home', design, shell: SHELLS[HOME_SHELL[design]], band: c0, bandInk: c1, print, pen,
    card: { white: '#f4f1ea', chrome: '#141414', colour: c0, silver: '#cfd2d6' }[design], spec: `${len} · ${type}`, picture: cover === 'image' };
}
