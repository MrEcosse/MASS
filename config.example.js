// Copy this file to config.js on the Pi and fill it in.
// Without a config.js the shelf runs on its built-in demo library.
window.MASS_CONFIG = {
  mode: 'music-assistant',
  // Where the Music Assistant add-on is reachable from the Pi (the add-on's web/API port is 8095).
  server: 'http://homeassistant.local:8095',
  // Long-lived token: Music Assistant web UI > your profile > create token.
  token: 'PASTE_TOKEN_HERE',
  // Optional. The player to control (its player_id). Leave empty to pick the playing or first available player.
  player_id: '',
  // Optional. Up to seven radio stations for the preset keys, by name, in order. Every station is still on the dial.
  // Leave empty to use your favourite stations. (This will move to the settings screen.)
  radio_presets: []   // e.g. ['BBC Radio 2', 'BBC Radio 4', 'BBC Radio 6 Music', 'KEXP 90.3 FM Seattle']
};
