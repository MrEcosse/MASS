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

// the audio quality of an album's best copy, for the spine: 'FLAC 24/96', 'FLAC 16/44.1', 'OGG 320', 'MP3 256'
const LOSSLESS = new Set(['flac', 'alac', 'wav', 'aiff', 'aif', 'wv', 'ape', 'pcm', 'pcm_s16le', 'pcm_s24le', 'pcm_s32le', 'pcm_f32le']);
const DSD = new Set(['dsf', 'dff', 'dsd']);
function scoreOf(f) {
  if (!f || !f.content_type || f.content_type === 'unknown' || f.content_type === '?') return -1;   // Music Assistant writes an unknown type as '?'
  const ct = String(f.content_type).toLowerCase();
  if (DSD.has(ct)) return 9e6;
  if (LOSSLESS.has(ct) || ct.startsWith('pcm')) return 1e6 + (f.bit_depth || 16) * 1e4 + (f.sample_rate || 44100) / 10;
  return f.bit_rate || 1;
}
export function qualityLabel(f) {
  if (scoreOf(f) < 0) return '';
  const ct = String(f.content_type).toLowerCase();
  if (DSD.has(ct)) return 'DSD';
  if (LOSSLESS.has(ct) || ct.startsWith('pcm')) {
    const sr = (f.sample_rate || 44100) / 1000, name = ct.startsWith('pcm') ? 'PCM' : ct.toUpperCase();
    return `${name} ${f.bit_depth || 16}/${Number.isInteger(sr) ? sr : sr.toFixed(1)}`;
  }
  const name = { m4a: 'AAC', mp4: 'AAC', vorbis: 'OGG' }[ct] || ct.toUpperCase();
  return f.bit_rate ? `${name} ${Math.round(f.bit_rate)}` : name;
}
// the best quality among some provider mappings (an album's tracks, say): { domain, label } or null
export function bestOf(maps) {
  const ok = (maps || []).filter(m => m && m.provider_domain && scoreOf(m.audio_format) >= 0);
  if (!ok.length) return null;
  ok.sort((x, y) => scoreOf(y.audio_format) - scoreOf(x.audio_format));
  return { domain: ok[0].provider_domain, label: qualityLabel(ok[0].audio_format) };
}
// raw: a Music Assistant album. Returns { sources: [service domains, the best copy's first], quality }
export function albumOrigin(raw) {
  const maps = [...(raw.provider_mappings || [])].filter(m => m && m.provider_domain);
  if (!maps.length) return { sources: raw.provider && raw.provider !== 'library' ? [String(raw.provider).replace(/--.*$/, '')] : [], quality: '' };
  maps.sort((x, y) => scoreOf(y.audio_format) - scoreOf(x.audio_format));
  const sources = [...new Set(maps.map(m => m.provider_domain))];
  return { sources, quality: qualityLabel(maps[0].audio_format) };
}

// sources that are files you have (asking them for an album's tracks is quick and costs nothing);
// a streaming service is rate-limited, so MASS never asks it for anything in the background
const OWN = new Set(['plex', 'jellyfin', 'subsonic', 'opensubsonic', 'emby', 'builtin']);
export const isOwnSource = d => !!d && (d.startsWith('filesystem') || OWN.has(d));
