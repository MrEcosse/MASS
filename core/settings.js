// Choices made on the display itself (for now: the radio preset keys). With MASS's server they are kept in
// its settings file on the Pi (so they survive a browser reset); without it, in this browser's storage.

import { config, saveSettings } from './config.js';

const PREFIX = 'mass.';
const ON_SERVER = { 'radio.presets': 'radioPresets' };   // setting name -> its field in the settings file

export function getSetting(name, fallback = null) {
  if (config.hasServer && ON_SERVER[name]) { const v = config.settings[ON_SERVER[name]]; return v == null ? fallback : v; }
  try {
    const raw = localStorage.getItem(PREFIX + name);
    return raw == null ? fallback : JSON.parse(raw);
  } catch (e) { return fallback; }
}

export function setSetting(name, value) {
  if (config.hasServer && ON_SERVER[name]) {
    config.settings[ON_SERVER[name]] = value;
    saveSettings({ [ON_SERVER[name]]: value }).catch(e => console.warn('Could not save the setting:', e));
    return true;
  }
  try { localStorage.setItem(PREFIX + name, JSON.stringify(value)); return true; }
  catch (e) { return false; }
}
