// Drag a list up and down with a finger even when the finger arrives as a mouse.
//
// On some set-ups (Chromium under X11/XWayland on a Pi's desktop) a touch screen's touches reach the page as mouse
// events: taps work, but the browser never scrolls a list for a "mouse" drag. So for a mouse-type pointer, a drag up
// or down inside one of these lists scrolls it here, and the click at the end of the drag (which would play a track)
// is swallowed. Real touch events are left to the browser's own scrolling (touch-action: pan-y on the lists).
//   dragScroll(root, selector, scale): root holds the lists (matched by selector); scale() is the stage's scale.

let lastDrag = 0;
export const justDragged = () => Date.now() - lastDrag < 50;

export function dragScroll(root, selector, scale = () => 1) {
  let d = null;
  root.addEventListener('pointerdown', e => {
    if (e.pointerType !== 'mouse' || e.button !== 0) return;
    const list = e.target.closest(selector);
    if (!list || list.scrollHeight <= list.clientHeight + 1) return;
    d = { list, y: e.clientY, top: list.scrollTop, moved: false, t: performance.now(), v: 0 };
  });
  addEventListener('pointermove', e => {
    if (!d) return;
    const dy = (e.clientY - d.y) / scale();
    if (!d.moved && Math.abs(dy) < 8) return;
    if (!d.moved) { d.moved = true; d.list.classList.add('dragging'); }
    const now = performance.now(), top = d.top - dy;
    d.v = (top - d.list.scrollTop) / Math.max(1, now - d.t); d.t = now;   // for a flick at the end
    d.list.scrollTop = top;
  });
  const end = () => {
    if (!d) return;
    const { list, moved, v } = d; d = null;
    if (!moved) return;
    lastDrag = Date.now();
    // carry on a little after a flick, slowing down; then let the rows settle (scroll snapping is off while dragging)
    let vel = Math.max(-4, Math.min(4, v)) * 16, last = performance.now();
    const done = () => list.classList.remove('dragging');
    const coast = now => { const dt = now - last; last = now; vel *= Math.pow(.92, dt / 16); list.scrollTop += vel * dt / 16;
      if (Math.abs(vel) > .3) requestAnimationFrame(coast); else done(); };
    if (Math.abs(vel) > 2) requestAnimationFrame(coast); else done();
  };
  addEventListener('pointerup', end); addEventListener('pointercancel', end);
  // the click that ends a drag isn't a tap on a row
  root.addEventListener('click', e => { if (justDragged()) { e.stopPropagation(); e.preventDefault(); } }, true);
}
