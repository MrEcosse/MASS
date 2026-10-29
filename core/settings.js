// Choices made on the display itself (for now: the radio preset keys).
// Kept in the browser's storage for now; the settings page will move them to a settings file on the
// Pi, so they survive a browser reset and can be edited from a phone. Callers only use get/set.

const PREFIX = 'mass.';

export function getSetting(name, fallback = null) {
  try {
    const raw = localStorage.getItem(PREFIX + name);
    return raw == null ? fallback : JSON.parse(raw);
  } catch (e) { return fallback; }
}

export function setSetting(name, value) {
  try { localStorage.setItem(PREFIX + name, JSON.stringify(value)); return true; }
  catch (e) { return false; }
}
