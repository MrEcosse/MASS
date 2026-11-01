// Holding something down (a button, a row) for a moment, as an alternative to tapping it.
//   onHold(root, selector, handler): handler(element) runs once the press has lasted HOLD_MS without moving;
//   the tap that the release would otherwise make is then swallowed (check wasHeld(root) in click handlers).
export const HOLD_MS = 600;

export function onHold(root, selector, handler) {
  let t = 0, start = null;
  const cancel = () => { clearTimeout(t); t = 0; start = null; };
  root.addEventListener('pointerdown', e => {
    const el = e.target.closest(selector); if (!el || !root.contains(el)) return;
    root._held = false; start = { x: e.clientX, y: e.clientY };
    t = setTimeout(() => { t = 0; root._held = true; handler(el, start); }, HOLD_MS);
  });
  root.addEventListener('pointermove', e => { if (t && start && Math.hypot(e.clientX - start.x, e.clientY - start.y) > 12) cancel(); });
  ['pointerup', 'pointercancel', 'pointerleave'].forEach(ev => root.addEventListener(ev, () => { if (t) cancel(); }));
  root.addEventListener('contextmenu', e => { if (e.target.closest(selector)) e.preventDefault(); });
}
// true (once) for the click that follows a hold: it is part of the hold, not a tap
export function wasHeld(root) { const h = !!root._held; root._held = false; return h; }
