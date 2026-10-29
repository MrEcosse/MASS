// A tiny event bus so the core, sections and views don't need to know about each other.
const handlers = new Map();

export const bus = {
  on(name, fn) { if (!handlers.has(name)) handlers.set(name, new Set()); handlers.get(name).add(fn); return () => handlers.get(name).delete(fn); },
  emit(name, data) { for (const fn of handlers.get(name) || []) { try { fn(data); } catch (e) { console.error(e); } } },
};
