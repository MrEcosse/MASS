// Settings for this display.
//
// With MASS's own server (serve.py) the settings live in settings.json on the Pi: loadSettings() fetches them
// before the app starts, and saveSettings() changes them (the phone setup page changes them too). Without it
// (plain `python3 -m http.server`, or the tests' mock server) they come from config.js as before.
// URL options still win: ?demo, ?speed=, ?browse=.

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
  hasServer: false,      // MASS's own server is there: settings can be changed and are kept on the Pi
  settings: null,        // what it holds (see serve.py DEFAULTS)
  firstRun: false,       // it has no Music Assistant connection yet: show the phone setup QR code
};

const API = 'api/';
async function call(path, body) {
  const r = await fetch(API + path, body === undefined ? { cache: 'no-store' }
    : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body), cache: 'no-store' });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.error || 'MASS server: ' + r.status);
  return j;
}

function apply(s) {
  config.settings = s;
  config.server = String(s.ma.server || '').replace(/\/+$/, '');
  config.token = s.ma.token || '';
  config.playerId = s.player || '';
  if (!QP.has('browse')) config.browseMs = (s.browseSeconds || 30) * 1000;
  config.firstRun = !s.configured;
  config.demo = QP.has('demo');
}

export async function loadSettings() {
  if (QP.has('demo')) return config;
  let s;
  try { s = await call('settings'); } catch (e) { return config; }   // no MASS server: config.js as before
  config.hasServer = true;
  // the first time with MASS's server: bring over what config.js and this browser held
  const patch = {};
  if (!s.configured && CFG.mode === 'music-assistant' && CFG.server && CFG.token && !/PASTE_TOKEN/.test(CFG.token))
    Object.assign(patch, { ma: { server: CFG.server, token: CFG.token }, player: CFG.player_id || s.player || null });
  if (s.radioPresets == null) {
    try { const old = JSON.parse(localStorage.getItem('mass.radio.presets')); if (Array.isArray(old)) patch.radioPresets = old; } catch (e) { /* nothing kept */ }
  }
  if (Object.keys(patch).length) { try { s = await call('settings', patch); } catch (e) { console.warn('Settings:', e); } }
  apply(s);
  return config;
}

// change some settings; returns the saved settings
export async function saveSettings(patch) {
  if (!config.hasServer) throw new Error('Settings can only be changed when MASS is started with serve.py');
  const s = await call('settings', patch);
  apply(s);
  return s;
}
// a note for diag.log beside settings.json (with MASS's server), and the browser's console: what Music Assistant
// said when something on screen went unexpectedly. Batched, at most a few a second.
let diagQ = [], diagT = 0;
export function diag(line) {
  console.info('MASS:', line);
  if (!config.hasServer) return;
  diagQ.push(String(line));
  if (!diagT) diagT = setTimeout(() => { const lines = diagQ.splice(0, 50); diagT = 0; call('diag', { lines }).catch(() => {}); }, 500);
}
export const settingsRev = () => call('rev').then(r => r.rev);
export const serverRev = () => call('rev');   // {rev, version (of the server's MASS), update (a newer version, if any)}
// MASS's own updates (updates.py): their state, and check / update / back
export const updateStatus = () => call('update');
export const updateAct = (action, extra) => call('update', { action, ...extra });
export const reportToServer = body => config.hasServer ? call('report', body).catch(() => null) : Promise.resolve(null);
export const newSetupCode = () => call('pair', {});
// the Room page: Home Assistant, through MASS's server (which keeps the token and says what may be touched)
export const roomState = () => call('room/state');
export const roomAct = body => call('room/act', body);
// the Sources page: a WHARP remote, through MASS's server (the room's Activity Selector, and keys through its Send Key script)
export const wharpState = () => call('wharp/state');
// the weather for the sleeping screen (the Home Assistant weather entity chosen on the phone)
export const weatherNow = () => call('weather');
// what this computer and copy of MASS are, for a problem report (nothing that identifies the home)
export const displayDetails = () => call('details');
// a short-lived, read-only code for the phone to fetch them with (the Help tab's Report a problem QR code)
export const problemCode = (text, form) => call('problem-code', { text, form });
export const wharpKey = key => call('wharp/key', { key });
export const wharpSource = option => call('wharp/source', { option });
// the screen's power, for sleep (serve.py switches it with wlopm where it can)
export const screenPower = (on, mode) => call('screen', { on, mode });
export const screenWait = () => call('screen/wait');   // asleep: answers when a touch has woken the screen (or after 25 s)
export const checkPin = pin => call('pin', { pin }).then(r => r.ok);
