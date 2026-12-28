// Rough genre families, worked out from Music Assistant's genre names, and the symbol each one
// shows at the top of a spine. Items whose genre isn't known keep an abstract symbol.
// The first family whose words appear in a genre name wins, so the more specific ones come first.
import { mark } from './i18n.js';

const S = 'fill="none" stroke="currentColor"';
export const FAMILIES = {
  album: [
    { id: 'soundtrack', label: mark('Soundtrack'), words: ['soundtrack', 'score', 'film', 'stage', 'musical', 'video game', 'ost'],
      glyph: '<rect x="2" y="11" width="24" height="15" rx="1.5"/><path d="M2 4.5l22-3.5.8 5L2.8 9.5z"/>' },
    { id: 'classical', label: mark('Classical'), words: ['classical', 'baroque', 'opera', 'orchestral', 'symphon', 'chamber', 'choral', 'concerto', 'renaissance', 'composer'],
      glyph: '<path d="M2 6L14 1l12 5v2H2z"/><rect x="4" y="10" width="3.5" height="12"/><rect x="12.25" y="10" width="3.5" height="12"/><rect x="20.5" y="10" width="3.5" height="12"/><rect x="2" y="23.5" width="24" height="3.5"/>' },
    { id: 'metal', label: mark('Metal'), words: ['metal', 'hardcore', 'thrash', 'doom', 'grindcore'],
      glyph: '<path d="M14 1c2 6 9 8 9 16a9 9 0 0 1-18 0c0-4 2-6 4-8 0 3 1 5 3 6-1-6 0-10 2-14z"/>' },
    { id: 'jazz', label: mark('Jazz'), words: ['jazz', 'swing', 'bebop', 'big band', 'bossa'],
      glyph: '<path d="M18 2a12 12 0 1 0 8 19A10 10 0 0 1 18 2z"/>' },
    { id: 'soul', label: mark('Blues & soul'), words: ['blues', 'soul', 'funk', 'motown', 'gospel', 'disco'],
      glyph: '<path d="M14 26S2 18 2 9.5A6 6 0 0 1 14 7a6 6 0 0 1 12 2.5C26 18 14 26 14 26z"/>' },
    { id: 'hiphop', label: mark('Hip hop & R&B'), words: ['hip hop', 'hip-hop', 'hiphop', 'rap', 'trap', 'grime', 'r&b', 'rnb', 'rhythm and blues'],
      glyph: '<rect x="9" y="1" width="10" height="16" rx="5"/><path d="M5 12a9 9 0 0 0 18 0" ' + S + ' stroke-width="2.6"/><rect x="12.7" y="21" width="2.6" height="4"/><rect x="8" y="24.5" width="12" height="2.6" rx="1"/>' },
    { id: 'ambient', label: mark('Ambient & experimental'), words: ['ambient', 'new age', 'chill', 'lounge', 'downtempo', 'easy listening', 'meditation', 'avant', 'experimental', 'drone', 'minimal'],
      glyph: '<path d="M1 10c4-5 9-5 13 0s9 5 13 0M1 19c4-5 9-5 13 0s9 5 13 0" ' + S + ' stroke-width="3" stroke-linecap="round"/>' },
    { id: 'electronic', label: mark('Electronic'), words: ['electronic', 'electronica', 'techno', 'house', 'trance', 'edm', 'dance', 'drum and bass', 'drum & bass', 'dubstep', 'electro', 'idm', 'synth', 'breaks', 'breakbeat', 'jungle', 'garage'],
      glyph: '<path d="M1.5 21V7h7v14h5.5V7h6v14h6.5" ' + S + ' stroke-width="3.2" stroke-linejoin="round"/>' },
    { id: 'folk', label: mark('Folk & country'), words: ['folk', 'country', 'americana', 'bluegrass', 'singer-songwriter', 'singer/songwriter', 'acoustic', 'celtic'],
      glyph: '<path d="M24 3C10 3 3 10 4 24c0 0 2-9 12-14C9 15 6 20 5 26c14 1 21-8 19-23z"/>' },
    { id: 'world', label: mark('World & Latin'), words: ['world', 'latin', 'reggae', 'ska', 'afro', 'salsa', 'flamenco', 'samba', 'cumbia', 'dancehall'],
      glyph: '<circle cx="14" cy="14" r="12" ' + S + ' stroke-width="2.6"/><ellipse cx="14" cy="14" rx="5" ry="12" ' + S + ' stroke-width="2.4"/><path d="M2 14h24" ' + S + ' stroke-width="2.4"/>' },
    { id: 'rock', label: mark('Rock'), words: ['rock', 'punk', 'grunge', 'indie', 'alternative', 'britpop', 'shoegaze', 'emo'],
      glyph: '<path d="M16 1L5 16h7l-3 11 13-16h-7l3-10z"/>' },
    { id: 'pop', label: mark('Pop'), words: ['pop', 'chart', 'eurovision'],
      glyph: '<path d="M14 1.5l3.7 8 8.8.9-6.6 5.9 1.9 8.6L14 20.5l-7.8 4.4 1.9-8.6L1.5 10.4l8.8-.9z"/>' },
  ],
  audiobook: [
    { id: 'children', label: mark('Children'), words: ['children', 'kids', 'young adult', 'juvenile', 'teen'],
      glyph: '<path d="M14 1l9 10-9 12-9-12z"/><path d="M14 23c-2 2 1 3 0 5" ' + S + ' stroke-width="2"/>' },
    { id: 'crime', label: mark('Crime & thriller'), words: ['crime', 'mystery', 'thriller', 'detective', 'suspense', 'noir', 'espionage', 'spy'],
      glyph: '<circle cx="11" cy="11" r="8" ' + S + ' stroke-width="3.2"/><path d="M17 17l9 9" ' + S + ' stroke-width="4" stroke-linecap="round"/>' },
    { id: 'scifi', label: mark('Sci-fi & fantasy'), words: ['science fiction', 'sci-fi', 'scifi', 'fantasy', 'dystopia', 'space opera'],
      glyph: '<circle cx="14" cy="14" r="7"/><ellipse cx="14" cy="14" rx="13" ry="4.5" ' + S + ' stroke-width="2.2" transform="rotate(-25 14 14)"/>' },
    { id: 'horror', label: mark('Horror'), words: ['horror', 'ghost', 'supernatural', 'paranormal'],
      glyph: '<path d="M4 26V13a10 10 0 0 1 20 0v13l-3.3-3-3.3 3-3.4-3-3.3 3-3.4-3z"/>' },
    { id: 'romance', label: mark('Romance'), words: ['romance', 'love stor'],
      glyph: '<path d="M14 26S2 18 2 9.5A6 6 0 0 1 14 7a6 6 0 0 1 12 2.5C26 18 14 26 14 26z"/>' },
    { id: 'comedy', label: mark('Comedy'), words: ['comedy', 'humour', 'humor', 'satire'],
      glyph: '<circle cx="14" cy="14" r="12" ' + S + ' stroke-width="2.6"/><circle cx="10" cy="11" r="2"/><circle cx="18" cy="11" r="2"/><path d="M8.5 16.5a6.5 6.5 0 0 0 11 0" ' + S + ' stroke-width="2.6" stroke-linecap="round"/>' },
    { id: 'history', label: mark('History & lives'), words: ['history', 'historical', 'biography', 'memoir', 'autobiography', 'war'],
      glyph: '<path d="M5 2h18v3c0 5-6 7-6 9s6 4 6 9v3H5v-3c0-5 6-7 6-9S5 10 5 5z"/>' },
    { id: 'learning', label: mark('Non-fiction'), words: ['non-fiction', 'nonfiction', 'science', 'self-help', 'self help', 'business', 'psychology', 'philosophy', 'health', 'economics', 'politics', 'technology', 'education', 'travel'],
      glyph: '<path d="M14 2a9 9 0 0 1 5 16.5V21H9v-2.5A9 9 0 0 1 14 2z"/><rect x="9.5" y="22.5" width="9" height="2.5" rx="1"/><rect x="11" y="26" width="6" height="2" rx="1"/>' },
    { id: 'fiction', label: mark('Fiction'), words: ['fiction', 'literary', 'novel', 'classics', 'short stor', 'drama', 'poetry'],
      glyph: '<path d="M1 6c5-2 9-1 12 1v19c-3-2-7-3-12-1zM27 6c-5-2-9-1-12 1v19c3-2 7-3 12-1z"/>' },
  ],
};

// the family for a list of genre names (or null)
export function familyOf(kind, names) {
  const fams = FAMILIES[kind]; if (!fams || !names) return null;
  const list = [...names].map(n => ' ' + String(n || '').toLowerCase().replace(/_/g, ' ') + ' ');
  for (const f of fams) if (list.some(n => f.words.some(w => n.includes(w)))) return f;
  return null;
}
