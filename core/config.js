// Settings for this display. For now they come from config.js (window.MASS_CONFIG) and the URL;
// a setup screen and a settings file on the Pi will replace config.js later.

const CFG = window.MASS_CONFIG || window.SPINE_CONFIG || {};   // SPINE_CONFIG still accepted so older config.js files keep working
export const QP = new URLSearchParams(location.search);

export const config = {
  demo: QP.has('demo') || CFG.mode !== 'music-assistant',
  server: String(CFG.server || '').replace(/\/+$/, ''),
  token: CFG.token || '',
  playerId: CFG.player_id || '',
  radioPresets: Array.isArray(CFG.radio_presets) ? CFG.radio_presets : [],   // station names for the preset keys, in order
  speed: +QP.get('speed') || 1,                       // demo playback speed
  browseMs: (+QP.get('browse') || 30) * 1000,         // idle time before a browsed item goes back
};
