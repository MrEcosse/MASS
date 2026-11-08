// Skins change how a view looks, never how it behaves. Each skin has a stylesheet and, for shelf
// skins, a class added to every spine, a generated cover for items without artwork, and the small
// print at the foot of the spine. Adding a skin: make a folder here and register it below.

import * as cd from './cd/cover.js';
import * as magazine from './magazine/cover.js';
import * as paperback from './paperback/cover.js';
import * as newsstand from './newsstand/cover.js';

export const SKINS = {
  'cd':          { name: 'CD case',     view: 'shelf', css: 'skins/cd/style.css',          spineClass: 'cd',  cover: cd.cover,        catalogue: cd.catalogue },
  'magazine':    { name: 'Magazine',    view: 'shelf', css: 'skins/magazine/style.css',    spineClass: 'mag', cover: magazine.cover,  catalogue: magazine.catalogue },
  'paperback':   { name: 'Paperback',   view: 'shelf', css: 'skins/paperback/style.css',   spineClass: 'pb',  cover: paperback.cover, catalogue: paperback.catalogue, spineWidth: paperback.spineWidth, spineHeight: paperback.spineHeight, restyle: paperback.restyle },
  'newsstand':   { name: 'Newsstand',   view: 'shelf', css: 'skins/newsstand/style.css',   spineClass: 'tile', cover: newsstand.cover, catalogue: newsstand.catalogue, spineWidth: newsstand.spineWidth, tile: newsstand.tile, tag: newsstand.tag, art: newsstand.abstractArt },
  'cassette':    { name: 'Cassette deck', view: 'deck', css: 'skins/cassette/style.css' },
  'valve-radio': { name: 'Valve radio', view: 'dial',  css: 'skins/valve-radio/style.css' },
  'jukebox':     { name: 'Jukebox',     view: 'party', css: 'skins/jukebox/style.css' },
  'wallplate':   { name: 'Wall plate',  view: 'room',  css: 'skins/wallplate/style.css' },
};

const loaded = new Set();
const STARTED = Date.now().toString(36);
export function loadSkinCSS(name) {
  const skin = SKINS[name];
  if (!skin || loaded.has(name)) return;
  loaded.add(name);
  const link = document.createElement('link');
  // a skin's stylesheet is added after the page has loaded, when a refresh may still take it from the browser's
  // cache: ask for it afresh each time MASS starts, so new code never meets an old stylesheet
  link.rel = 'stylesheet'; link.href = skin.css + '?v=' + STARTED;
  document.head.appendChild(link);
}
