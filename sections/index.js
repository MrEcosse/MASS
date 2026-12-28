// The sections shown in the bottom strip. Each one says what it shows (the Music Assistant media
// type), which view shows it, which skin it wears, and how it is sorted. Adding a section, such as
// playlists, is mostly a new entry here (plus a view, if it needs a new way of interacting).

import { sortKey } from '../core/util.js';
import { mark } from '../core/i18n.js';

export const SECTIONS = [
  { id: 'albums',     label: mark('Albums'), empty: mark('No albums in your Music Assistant library yet'),     kind: 'album',     view: 'shelf', skin: 'cd',          noun: mark('albums'),   unit: 'tracks',
    sort: a => sortKey(a.artist) + ' ' + String(a.year || 0).padStart(4, '0') + ' ' + sortKey(a.title), letter: a => sortKey(a.artist) },
  { id: 'playlists',  label: mark('Playlists'), empty: mark('No playlists in your Music Assistant library yet'),  kind: 'playlist',  view: 'deck',  skin: 'cassette',    noun: mark('playlists'), unit: 'tracks',
    sort: a => sortKey(a.title), letter: a => sortKey(a.title) },
  { id: 'podcasts',   label: mark('Podcasts'), empty: mark('No podcasts in your Music Assistant library yet'),   kind: 'podcast',   view: 'shelf', skin: 'newsstand',    noun: mark('shows'),    unit: 'episodes', long: true,
    sort: a => sortKey(a.title), letter: a => sortKey(a.title) },
  { id: 'audiobooks', label: mark('Audiobooks'), empty: mark('No audiobooks in your Music Assistant library yet'), kind: 'audiobook', view: 'shelf', skin: 'paperback',   noun: mark('books'),    unit: 'chapters', long: true,
    sort: a => sortKey(a.artist) + ' ' + sortKey(a.title), letter: a => sortKey(a.artist) },
  { id: 'radio',      label: mark('Radio'), empty: mark('No radio stations in your Music Assistant library yet'),      kind: 'radio',     view: 'dial',  skin: 'valve-radio', noun: mark('stations') },
];

export const sectionForKind = kind => SECTIONS.find(s => s.kind === kind);
