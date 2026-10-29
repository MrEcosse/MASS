// The sections shown in the bottom strip. Each one says what it shows (the Music Assistant media
// type), which view shows it, which skin it wears, and how it is sorted. Adding a section, such as
// playlists, is mostly a new entry here (plus a view, if it needs a new way of interacting).

import { sortKey } from '../core/util.js';

export const SECTIONS = [
  { id: 'albums',     label: 'Albums',     kind: 'album',     view: 'shelf', skin: 'cd',          noun: 'albums',   unit: 'tracks',
    sort: a => sortKey(a.artist) + ' ' + String(a.year || 0).padStart(4, '0') + ' ' + sortKey(a.title), letter: a => sortKey(a.artist) },
  { id: 'playlists',  label: 'Playlists',  kind: 'playlist',  view: 'deck',  skin: 'cassette',    noun: 'playlists', unit: 'tracks',
    sort: a => sortKey(a.title), letter: a => sortKey(a.title) },
  { id: 'podcasts',   label: 'Podcasts',   kind: 'podcast',   view: 'shelf', skin: 'newsstand',    noun: 'shows',    unit: 'episodes', long: true,
    sort: a => sortKey(a.title), letter: a => sortKey(a.title) },
  { id: 'audiobooks', label: 'Audiobooks', kind: 'audiobook', view: 'shelf', skin: 'paperback',   noun: 'books',    unit: 'chapters', long: true,
    sort: a => sortKey(a.artist) + ' ' + sortKey(a.title), letter: a => sortKey(a.artist) },
  { id: 'radio',      label: 'Radio',      kind: 'radio',     view: 'dial',  skin: 'valve-radio', noun: 'stations' },
];

export const sectionForKind = kind => SECTIONS.find(s => s.kind === kind);
