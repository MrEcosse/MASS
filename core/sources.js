// Where a playlist comes from, and what kind of tape that makes.
//
// A playlist you made (in Music Assistant, or your own on a music service) is a home-made tape with a
// handwritten label. A playlist a music service put together is a shop-bought tape with a printed one.
// Music Assistant's own system playlists (random tracks, infinite mix, recently played...) pick their
// tracks as they play, so they are printed too and have no track list.
// The colour of the case says which service it comes from.

// colours: [case, label text]
export const SERVICES = {
  builtin:       { name: 'Music Assistant', colour: ['#2db7ef', '#062a3a'] },
  library:       { name: 'Music Assistant', colour: ['#2db7ef', '#062a3a'] },
  spotify:       { name: 'Spotify',         colour: ['#1db954', '#06210f'] },
  tidal:         { name: 'Tidal',           colour: ['#111214', '#f2f2f2'] },
  qobuz:         { name: 'Qobuz',           colour: ['#0b2a4a', '#e9f0f8'] },
  apple_music:   { name: 'Apple Music',     colour: ['#fa2d48', '#fff3f5'] },
  ytmusic:       { name: 'YouTube Music',   colour: ['#e62117', '#fff4f3'] },
  deezer:        { name: 'Deezer',          colour: ['#a238ff', '#fbf5ff'] },
  soundcloud:    { name: 'SoundCloud',      colour: ['#ff5500', '#fff6f0'] },
  plex:          { name: 'Plex',            colour: ['#e5a00d', '#1f1500'] },
  jellyfin:      { name: 'Jellyfin',        colour: ['#7b4fc4', '#f6f0ff'] },
  opensubsonic:  { name: 'Subsonic',        colour: ['#f2c200', '#231b00'] },
  subsonic:      { name: 'Subsonic',        colour: ['#f2c200', '#231b00'] },
  tunein:        { name: 'TuneIn',          colour: ['#14d8cc', '#04302d'] },
  audible:       { name: 'Audible',         colour: ['#f7991c', '#2a1600'] },
  filesystem_local: { name: 'Local files',  colour: ['#8a929b', '#15181b'] },
  filesystem_smb:   { name: 'Network files', colour: ['#8a929b', '#15181b'] },
  filesystem_nfs:   { name: 'Network files', colour: ['#8a929b', '#15181b'] },
};
const OTHER = { name: '', colour: ['#a7a196', '#1c1a17'] };
export const serviceOf = domain => SERVICES[domain] || { ...OTHER, name: domain ? domain.replace(/_/g, ' ') : '' };

// Music Assistant's system playlists (from the server's builtin provider)
export const SYSTEM_PLAYLISTS = new Set(['all_favorite_tracks', 'random_artist', 'random_album', 'random_tracks',
  'recently_played', 'recently_added_tracks', 'infinite_mix', 'infinite_mix_favorites']);

// raw: a Music Assistant playlist (summary or full). Returns { source, made, system, alt }
//   source: the service domain; made: you made it (handwritten); system: Music Assistant picks the tracks;
//   alt: the uris the playlist has on its providers (a queue can name those instead of the library's)
export function playlistOrigin(raw) {
  const maps = [...(raw.provider_mappings || [])];
  // a library playlist has a copy on one or more providers; the service it came from is what matters
  const m = maps.find(x => x.provider_domain && x.provider_domain !== 'builtin') || maps[0] || null;
  const domain = m ? m.provider_domain : (raw.provider && raw.provider !== 'library' ? String(raw.provider).replace(/--.*$/, '') : null);
  const builtin = maps.find(x => x.provider_domain === 'builtin') || (raw.provider === 'builtin' ? { item_id: raw.item_id } : null);
  const system = !!raw.is_dynamic || !!(builtin && SYSTEM_PLAYLISTS.has(String(builtin.item_id)));
  const alt = [];
  for (const x of maps) for (const p of [x.provider_instance, x.provider_domain]) if (p && x.item_id != null) alt.push(`${p}://playlist/${x.item_id}`);
  return { source: domain || (builtin ? 'builtin' : null), made: !system && !!raw.is_editable, system, alt };
}
