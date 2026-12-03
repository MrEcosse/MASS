// Drag a list up and down with a finger even when the finger arrives as a mouse.
//
// On some set-ups (Chromium under X11/XWayland on a Pi's desktop) a touch screen's touches reach the page as mouse
// events: taps work, but the browser never scrolls a list for a "mouse" drag. So for a mouse-type pointer, a drag up
// or down inside one of these lists scrolls it here, and the click at the end of the drag (which would play a track)
// is swallowed. Real touch events are left to the browser's own scrolling (touch-action: pan-y on the lists).
//   dragScroll(root, selector, scale): root holds the lists (matched by selector); scale() is the stage's scale.

let lastDrag = 0;

// A flick: how fast a drag was going as the finger let go, and the scroll carrying on from there, slowing down.
//   const f = flick(); f.track(pos) on every move; f.coast(el, 'scrollLeft', sign, glide) on release. It returns a
//   stop(), which says whether it was still gliding: a touch that stops a glide only stops it.
//   glide is how long it carries on: 0.92 a short way (lists), 0.95 further (the shelves).
export function flick() {
  let pts = [];
  return {
    track(pos) { const t = performance.now(); pts.push([t, pos]); while (pts.length > 2 && t - pts[0][0] > 90) pts.shift(); },
    coast(el, prop, sign = -1, glide = .95, max = 6) {
      const n = pts.length, now = performance.now();
      if (n < 2 || now - pts[n - 1][0] > 80) { pts = []; return () => false; }   // stopped before letting go: no flick
      let v = (pts[n - 1][1] - pts[0][1]) / Math.max(1, pts[n - 1][0] - pts[0][0]); pts = [];   // px per ms
      v = Math.max(-max, Math.min(max, v)) * sign;
      if (Math.abs(v) < .15) return () => false;
      let last = now, raf = 0;
      const step = t => { const dt = Math.min(40, t - last); last = t; v *= Math.pow(glide, dt / 16);
        const before = el[prop]; el[prop] += v * dt;
        raf = Math.abs(v) > .02 && el[prop] !== before ? requestAnimationFrame(step) : 0; };
      raf = requestAnimationFrame(step);
      return () => { const was = !!raf; cancelAnimationFrame(raf); raf = 0; return was; };
    },
  };
}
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
