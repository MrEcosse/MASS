// Shelf view: a row of spines. Tap one and it swings open in place into a cover and a list
// (tracks, episodes or chapters). Opening only browses; playback starts from the play button,
// the cover, or a row. Used by albums, podcasts and audiobooks, each with its own skin.

import { esc, fmt, norm, lum } from '../core/util.js';
import { player, isLoaded, childElapsed, childDuration, play, jump, jumpQueue, next, prev, seek, toggle, stop, setVolume, rowsFor, enqueue } from '../core/player.js';
import { onHold, wasHeld } from './hold.js';
import { dragScroll, flick } from '../core/dragscroll.js';
import { irMode, hasIrMute, ramp, toggleMute } from '../core/amp.js';
import { serviceOf, isOwnSource, tierBadge } from '../core/sources.js';
import { styleItem, stageAccent, loadPalette, glyphOf, discOf, spineFontsReady, cachedPalette, rememberPalette, palKey } from './look.js';
import { hash } from '../core/util.js';
import { SKINS } from '../skins/index.js';
import { t, mark } from '../core/i18n.js';
// what a section's rows are called, in a sentence ("3 more tracks")
mark('tracks'); mark('episodes'); mark('chapters');

const SW = 50, GAP = 2, PAD = 48, OPEN_W = 1500;
const GLIDE = 1500;   // the longest stretch of shelf that slides past when jumping a long way
const SPINES_LEFT = 4, LEFT_ROOM = 300;   // spines left showing to the left of an open item, and the most room they take
const ICON = {
  play: '<svg class="i-play" viewBox="0 0 24 24"><path d="M7 4.5v15l13-7.5z"/></svg><svg class="i-pause" viewBox="0 0 24 24"><path d="M6 4h4.5v16H6zM13.5 4H18v16h-4.5z"/></svg>',
  prev: '<svg viewBox="0 0 24 24"><path d="M5.5 5H8v14H5.5zM20 5v14L9 12z"/></svg>',
  next: '<svg viewBox="0 0 24 24"><path d="M16 5h2.5v14H16zM4 5l11 7L4 19z"/></svg>',
  back15: '<svg viewBox="0 0 24 24"><path d="M12 4a8 8 0 1 1-7.4 5h2.2A6 6 0 1 0 12 6v3L7.5 5 12 1z"/><text x="12" y="16" text-anchor="middle" font-size="7" font-family="sans-serif" font-weight="700">15</text></svg>',
  fwd30: '<svg viewBox="0 0 24 24"><path d="M12 4a8 8 0 1 0 7.4 5h-2.2A6 6 0 1 1 12 6v3l4.5-4L12 1z"/><text x="12" y="16" text-anchor="middle" font-size="7" font-family="sans-serif" font-weight="700">30</text></svg>',
  close: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><path d="M5 5l14 14M19 5L5 19"/></svg>',
  vol: '<svg class="i-on" viewBox="0 0 24 24"><path d="M3 9.5v5h4l5 4v-13l-5 4zM15.5 9a4.2 4.2 0 0 1 0 6M18 6.5a8 8 0 0 1 0 11"/></svg>' +
    '<svg class="i-off" viewBox="0 0 24 24"><path d="M3 9.5v5h4l5 4v-13l-5 4zM15.5 9.5l5 5M20.5 9.5l-5 5"/></svg>',
  minus: '<svg viewBox="0 0 24 24"><path d="M5 12h14"/></svg>',
  plus: '<svg viewBox="0 0 24 24"><path d="M5 12h14M12 5v14"/></svg>',
};
const letterOf = key => { const c = (key || '#')[0].toUpperCase(); return /[A-Z]/.test(c) ? c : '#'; };

export class ShelfView {
  constructor(section, ctx) {
    this.section = section; this.ctx = ctx; this.skin = SKINS[section.skin];
    this.items = []; this.books = []; this.index = new Map();
    this.open = -1; this.children = []; this.el = null; this.anim = 0;
    this.drag = null; this.suppressClick = false; this.seekT = 0; this.stopCoast = () => false;
    this.palQueue = []; this.palBg = []; this.palActive = 0; this.activeL = '';
    this.fitNow = []; this.fitBg = []; this.fitT = 0;

    this.root = document.createElement('div');
    this.root.className = 'shelf view'; this.root.setAttribute('aria-label', section.label);
    ctx.stage.insertBefore(this.root, ctx.stage.querySelector('#board'));
    this.lettersEl = document.createElement('div');
    ctx.letters.appendChild(this.lettersEl);

    this.io = new IntersectionObserver(entries => {
      for (const en of entries) {
        en.target.classList.toggle('far', !en.isIntersecting && !en.target.classList.contains('open'));
        if (en.isIntersecting) { this.wantPalette(+en.target.dataset.i); this.wantQuality(+en.target.dataset.i); this.wantFit(+en.target.dataset.i); }
      }
    }, { root: this.root, rootMargin: '0px 1600px' });
    this.bindInput();
  }

  /* ---------- items ---------- */
  setItems(items) {
    const sec = this.section;
    this.groupSets(items);
    items.forEach(a => { styleItem(a); this.skin.restyle?.(a); a._sort = sec.sort(a); a._letter = letterOf(sec.letter(a)); });
    // colours found at an earlier start
    items.forEach(a => { if (a.palDone) return; const p = cachedPalette(palKey(a)); if (p) for (const m of a._set || [a]) { m.pal = p; m.palDone = true; } });
    items.sort((x, y) => x._sort.localeCompare(y._sort));
    items.forEach((a, i) => { a.cat = a._set && a._set[0] !== a ? '' : this.skin.catalogue(a, i); a._w = Math.round(this.skin.spineWidth ? this.skin.spineWidth(a) : SW);
      a._h = this.skin.spineHeight ? Math.round(this.skin.spineHeight(a)) : 0; });
    // the discs of a set share the first disc's catalogue number, with the disc number added
    if (sec.kind === 'album') items.forEach(a => { a.cat = a.quality || ''; });
    else {
      items.forEach(a => { if (a._set && a._set[0] !== a) a.cat = (a._set[0].cat || '') + '/' + (a._set.indexOf(a) + 1); });
      if (items.some(a => a._set && a._set[0] === a)) items.forEach(a => { if (a._set && a._set[0] === a) a.cat += '/1'; });
    }
    // where each spine starts on the shelf (spines can differ in width)
    this.x = []; let x = 0;
    items.forEach((a, i) => { this.x[i] = x; x += a._w + GAP; });
    this.items = items;
    this.index = new Map(items.map((a, i) => [a.key, i]));
    this.build(); this.buildLetters(); this.updateLetter();
    if (this.skin.tag) this.loadCounts();
    this.warmUp();
  }
  // albums released as several discs ("Title (Disc 1)", "Title (Disc 2)") share one spine design and colours
  groupSets(items) {
    if (this.section.kind !== 'album') return;
    const groups = new Map();
    for (const a of items) {
      const { base, disc } = discOf(a.title);
      const key = norm(base) + '|' + norm(a.artist);
      a._disc = disc;
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(a);
    }
    for (const [key, g] of groups) {
      if (g.length < 2 || !g.some(a => a._disc)) continue;
      g.sort((x, y) => x._disc - y._disc);
      g.forEach(a => { a._set = g; a.styleSeed = hash(key); a.pal = null; });
    }
  }
  get count() { return this.items.length; }
  find(key) { return this.index.has(key) ? this.items[this.index.get(key)] : null; }
  playIdx() { return player.item && this.index.has(player.item.key) ? this.index.get(player.item.key) : -1; }

  build() {
    this.io.disconnect(); this.root.innerHTML = '';
    if (!this.items.length) {
      this.root.innerHTML = `<div class="empty">${esc(this.ctx.emptyText(this.section))}</div>`;
      return;
    }
    this.books = this.items.map((a, i) => {
      const b = document.createElement('div');
      b.className = 'book'; b.dataset.i = i; b.style.setProperty('--sw', a._w + 'px'); if (a._h) b.style.setProperty('--bh', a._h + 'px'); b.setAttribute('role', 'button'); b.setAttribute('aria-label', a.artist + ' — ' + a.title);
      b.innerHTML = this.spineHTML(a) + '<div class="cover"><img alt="" draggable="false"></div><div class="info"></div>';
      this.root.appendChild(b); this.setColors(i, b); this.io.observe(b);
      return b;
    });
  }

  spineHTML(a) {
    if (this.skin.tile) return this.skin.tile(a, this.ctx.backend.imageURL(a, 512));   // face-out (newsstand)
    // a disc of a set shows the set's title, and its disc number under the symbol
    const title = a._set ? discOf(a.title).base : a.title;
    const [fam, w] = a.font, n = a.artist.length + title.length;
    const k = Math.min(1.15, (a._w || SW) / SW);   // wider spines can take slightly bigger type
    let body = '', fs;
    if (a.v === 0) { fs = Math.max(13, Math.min(23 * k, 455 / (n * w + 4)));
      body = `<div class="s-txt"><div><span class="a">${esc(a.artist)}</span> <span class="t">${esc(title)}</span></div></div>`; }
    else if (a.v === 1) { fs = Math.max(12, Math.min(17 * k, 455 / (Math.max(a.artist.length, title.length) * w + 1)));
      body = `<div class="s-txt"><div class="a">${esc(a.artist)}</div><div class="t">${esc(title)}</div></div>`; }
    else { fs = Math.max(14, Math.min(26 * k, 400 / (title.length * w + 1)));
      body = `<div class="s-t">${esc(title)}</div><div class="s-a">${esc(a.artist)}</div>`; }
    return `<div class="spine v${a.v}${a.bar ? ' topbar' : ''} ${this.skin.spineClass}" style="font-family:${fam};font-size:${fs.toFixed(1)}px">` +
      `<div class="s-logo"${a.family ? ` title="${esc(t(a.family.label))}"` : ''}><svg viewBox="0 0 28 28" fill="currentColor">${glyphOf(a)}</svg></div>` +
      (a._set ? `<div class="s-disc" aria-label="${esc(t('Disc {n}', { n: a._disc || 1 }))}">${a._disc || 1}</div>` : '') +
      `<div class="s-body">${body}</div>` +
      this.footHTML(a) + `</div>`;
  }

  // the foot of the spine: albums show a bar per source and the quality badge (LQ / SQ / HQ / HR);
  // other items their catalogue line
  footHTML(a) {
    if (!a.sources) return `<div class="s-cat"><i></i><span>${esc(a.cat)}</span></div>`;
    return `<div class="s-cat src"${a.quality ? ` title="${esc(a.quality)}"` : ''}>${this.footBars(a)}${tierBadge(a.tier, a.tier, 'sm')}</div>`;
  }
  // a bar in each source's colour (the copy that plays first), or the spine's accent
  footBars(a) {
    if (!a.sources) return '<i></i>';
    if (!a.sources.length) return '<i class="none"></i>';
    return `<b class="bars">${a.sources.slice(0, 3).map(d => { const v = serviceOf(d); return `<i style="background:${v.colour[0]}" title="${esc(v.name)}"></i>`; }).join('')}</b>`;
  }

  setColors(i, b = this.books[i]) {
    const a = this.items[i]; if (!b) return;
    b.style.setProperty('--sbg', a.pal[0]); b.style.setProperty('--sfg', a.pal[1]); b.style.setProperty('--sac', a.pal[2]);
    // text on the background: the accent when it stands out enough, else the plain foreground
    b.style.setProperty('--stx', Math.abs(lum(a.pal[2]) - lum(a.pal[0])) >= .4 ? a.pal[2] : a.pal[1]);
    if (this.open === i) {
      if (this.el) this.el.root.style.setProperty('--ia', stageAccent(a.pal));
      this.glow(stageAccent(a.pal));
    }
  }

  // colours from real artwork, loaded lazily for spines near the viewport
  wantPalette(i) {
    const a = this.items[i]; if (!a || a.palDone || a._palAsked || !a.image) return;
    a._palAsked = true; this.palQueue.push(i); this.pumpPalettes();
  }
  // Behind the scenes, once the shelf is up: the rest of the library's colours (a few at a time, gently) and the
  // text fitting, so that jumping to a far letter finds spines already finished instead of working them out then.
  // Colours are kept in the browser (look.js), so this is only slow the first time.
  warmUp() {
    this.palBg = this.items.map((a, i) => i).filter(i => this.items[i].image && !this.items[i].palDone);
    this.fitBg = this.skin.tile ? [] : this.items.map((a, i) => i);
    this.warmed = false; clearTimeout(this.warmT);
    this.warmT = setTimeout(() => { this.warmed = true; this.pumpPalettes(); this.pumpFit(); }, 4000);
  }
  pumpPalettes() {
    const MAX = 3;
    while (this.palActive < MAX) {
      let i = this.palQueue.shift(), bg = false;
      if (i == null) {   // nothing is asked for: carry on with the rest of the library, two at a time
        if (this.palActive >= 2 || !this.palBg.length) break;
        i = this.palBg.shift(); bg = true;
      }
      const a = this.items[i]; if (!a || a.palDone) continue;
      a._palAsked = true; this.palActive++;
      loadPalette(this.ctx.backend.imageURL(a, 64)).then(p => {
        if (!p) return;
        rememberPalette(palKey(a), p);
        for (const m of a._set || [a]) { m.pal = p; m.palDone = true; const k = this.index.get(m.key); if (k != null) this.setColors(k); }
      })
        .finally(() => { this.palActive--; if (bg) setTimeout(() => this.pumpPalettes(), 100); else this.pumpPalettes(); });
    }
  }

  /* ---------- fitting the spine text ---------- */
  // A title that is too long for its spine would end in '...'. Once the fonts have loaded, measure it and,
  // step by step: set the type smaller (down to a size that is still readable), try a narrow typeface,
  // put artist and title on separate lines, then let the title run onto a second line.
  // spines on screen (or just off it) first; all the others in the background (4 seconds after the shelf is built)
  wantFit(i) {
    const b = this.books[i];
    if (!b || this.skin.tile || b._fitted) return;
    if (!b._fitQ) { b._fitQ = true; this.fitNow.push(i); }
    this.pumpFit();
  }
  // Fitting is time-sliced: a few milliseconds of work a frame, so the screen never freezes (a jump to a far letter
  // used to fit a hundred spines in one go, which took seconds on a Raspberry Pi). Only while the view is shown:
  // text in a hidden view can't be measured.
  pumpFit() {
    if (this.fitT || !this.root.classList.contains('active') || !(this.fitNow.length || this.fitBg.length)) return;
    if (!this.warmed && !this.fitNow.length) return;    // the background work waits for its turn (warmUp)
    spineFontsReady().then(() => {
      if (this.fitT) return;
      const run = () => {
        this.fitT = 0;
        if (!this.root.classList.contains('active')) return;
        const t0 = performance.now(); let n = 0;
        while ((this.fitNow.length || this.fitBg.length) && (n === 0 || performance.now() - t0 < 6)) { this.fitOne(this.fitNow.length ? this.fitNow.shift() : this.fitBg.shift()); n++; }
        if (this.fitNow.length || this.fitBg.length) this.fitT = this.fitNow.length ? requestAnimationFrame(run) : setTimeout(run, 30);
      };
      this.fitT = setTimeout(run, 0);
    });
  }
  // Fit one spine, even when it is off screen (switched off for speed). It is measured on a copy in a hidden
  // one-spine shelf and the fitted spine put back: measuring in place means a layout of the whole shelf each time.
  fitOne(i) {
    const b = this.books[i], sp = b && b.querySelector('.spine');
    if (!sp || b._fitted || b.classList.contains('open')) return;
    b._fitted = true;
    const g = document.createElement('div'); g.className = 'book'; g.style.cssText = b.style.cssText;
    g.appendChild(sp.cloneNode(true));
    this.sandbox().appendChild(g);
    try { this.fitSpine(i, g); b.querySelector('.spine').replaceWith(g.querySelector('.spine')); }
    finally { g.remove(); }
  }
  sandbox() {
    if (!this._sb) {
      const e = this._sb = document.createElement('div');
      e.className = this.root.className.replace(/\bactive\b/, '') + ' active';   // the same skin, so a spine measures the same
      e.style.cssText = this.root.style.cssText + ';left:-30000px;top:0;right:auto;width:700px;height:700px;contain:strict;padding:0;visibility:hidden;pointer-events:none;overflow:hidden;transition:none';
      e.setAttribute('aria-hidden', 'true');
      this.ctx.stage.appendChild(e);
    }
    return this._sb;
  }
  fitSpine(i, b = this.books[i]) {
    const a = this.items[i]; if (!a || !b) return;
    let sp = b.querySelector('.spine'); if (!sp || b.classList.contains('open')) return;
    const texts = () => [...sp.querySelectorAll('.s-txt>div,.s-t,.s-a')];
    const over = el => el.scrollHeight > el.clientHeight + 1 || el.scrollWidth > el.clientWidth + 1;
    const tooLong = () => texts().some(over);
    if (!tooLong()) return;
    const MIN = 12, start = parseFloat(sp.style.fontSize) || 16;
    // the largest size, in half pixels from `max` down to `min`, at which nothing overflows (a binary search: fewer
    // measurements than trying each size in turn); leaves the smallest size when even that is too big
    const largest = (el, max, min, bad) => {
      if (max < min) return !bad();
      el.style.fontSize = min + 'px'; if (bad()) return false;
      el.style.fontSize = max + 'px'; if (!bad()) return true;
      let lo = Math.ceil(min * 2), hi = Math.floor(max * 2) + 1;     // lo fits, hi doesn't
      while (hi - lo > 1) { const m = (lo + hi) >> 1; el.style.fontSize = m / 2 + 'px'; if (bad()) hi = m; else lo = m; }
      el.style.fontSize = lo / 2 + 'px'; return true;
    };
    const shrink = () => {
      // the main text first; v2's small artist line has its own size
      largest(sp, start, MIN, tooLong);
      const sa = sp.querySelector('.s-a');
      if (sa && over(sa)) largest(sa, parseFloat(getComputedStyle(sa).fontSize), 9.5, () => over(sa));
      return !tooLong();
    };
    if (shrink()) return;
    // a narrow typeface
    sp.style.fontFamily = "'Barlow Condensed','Oswald','Arial Narrow',sans-serif"; sp.style.fontSize = start + 'px';
    if (shrink()) return;
    // artist and title on one line: give them a line each
    if (a.v === 0) {
      const v = a.v; a.v = 1; const html = this.spineHTML(a); a.v = v;
      sp.outerHTML = html; sp = b.querySelector('.spine');
      sp.style.fontFamily = "'Barlow Condensed','Oswald','Arial Narrow',sans-serif";
      largest(sp, parseFloat(sp.style.fontSize) || 16, MIN, tooLong);
      if (!tooLong()) return;
    }
    // last: the title may take two lines
    for (const el of texts()) if (over(el)) { el.style.whiteSpace = 'normal'; el.style.lineHeight = '1.02'; el.style.maxWidth = (a._w || SW) - 10 + 'px'; }
  }

  // album quality that the listing didn't say: ask for the tracks of albums near the viewport, two at a time
  wantQuality(i) {
    const a = this.items[i];
    if (!a || this.section.kind !== 'album' || a.quality || a._qAsked || a.children) return;
    // only your own files: asking a streaming service uses up the requests it allows Music Assistant
    if (!(a.sources || []).some(isOwnSource)) return;
    a._qAsked = true; (this.qQueue = this.qQueue || []).push(i); this.pumpQuality();
  }
  pumpQuality() {
    this.qActive = this.qActive || 0;
    while (this.qActive < 2 && this.qQueue.length) {
      const i = this.qQueue.shift(), a = this.items[i]; this.qActive++;
      this.ctx.backend.children(a).then(() => this.showQuality(i)).catch(() => {}).finally(() => { this.qActive--; this.pumpQuality(); });
    }
  }
  showQuality(i) {
    const a = this.items[i], foot = this.books[i] && this.books[i].querySelector('.s-cat'); if (!a || !foot || !a.quality) return;
    a.cat = a.quality;
    foot.outerHTML = this.footHTML(a);
  }

  // genre families arrive after the shelf is drawn: swap in their symbols
  refreshGlyphs() {
    this.items.forEach((a, i) => {
      const logo = this.books[i] && this.books[i].querySelector('.s-logo'); if (!logo) return;
      logo.querySelector('svg').innerHTML = glyphOf(a);
      if (a.family) logo.title = t(a.family.label);
    });
  }

  // face-out skins show an episode count: fetch each item's list in the background, two at a time
  loadCounts() {
    const todo = this.items.map((a, i) => i).filter(i => !this.items[i].children);
    const run = async () => {
      while (todo.length) {
        const i = todo.shift(), a = this.items[i];
        try { await this.ctx.backend.children(a); this.updateTag(i); } catch (e) { /* keep the count it has */ }
      }
    };
    run(); run();
  }
  updateTag(i) {
    const sp = this.books[i] && this.books[i].querySelector('.spine.tile'); if (!sp || !this.skin.tag) return;
    const old = sp.querySelector('.t-tag'); if (old) old.remove();
    sp.querySelector('.t-rod').insertAdjacentHTML('beforebegin', this.skin.tag(this.items[i]));
  }

  generatedCover(a) { if (!a._cover) a._cover = this.skin.cover(a); return a._cover; }

  buildLetters() {
    this.lettersEl.innerHTML = ''; this.firstOf = {};
    this.items.forEach((a, i) => { if (!(a._letter in this.firstOf)) this.firstOf[a._letter] = i; });
    ['#', ...'ABCDEFGHIJKLMNOPQRSTUVWXYZ'].forEach(L => {
      const btn = document.createElement('button'); btn.textContent = L; btn.dataset.l = L;
      if (!(L in this.firstOf)) btn.disabled = true;
      btn.addEventListener('click', () => this.scrollToX(this.finalLeft(this.firstOf[L], this.open)));
      this.lettersEl.appendChild(btn);
    });
  }
  updateLetter() {
    const books = this.books; if (!books.length) return;
    const edge = this.root.scrollLeft + PAD + 8; let lo = 0, hi = books.length - 1;
    while (lo < hi) { const m = (lo + hi) >> 1; if (books[m].offsetLeft + books[m].offsetWidth > edge) hi = m; else lo = m + 1; }
    const L = this.items[lo]._letter;
    if (L !== this.activeL) { this.activeL = L; [...this.lettersEl.children].forEach(b => b.classList.toggle('on', b.dataset.l === L)); }
  }

  /* ---------- showing the view ---------- */
  activate() {
    this.root.classList.add('active'); this.lettersEl.classList.add('active');
    this.ctx.setGlow(this.open >= 0 ? stageAccent(this.items[this.open].pal) : null);
    this.render();
    this.pumpFit();   // work that waited while this view was hidden
  }
  glow(c) { if (this.root.classList.contains('active')) this.ctx.setGlow(c); }
  deactivate() { this.root.classList.remove('active'); this.lettersEl.classList.remove('active'); }

  /* ---------- opening / closing ---------- */
  scrollToX(x, ms = 950) {
    cancelAnimationFrame(this.anim); this.stopCoast(); const el = this.root;
    // a long way: jump to just short of it and glide the last stretch. Gliding all the way would draw every spine
    // on the way past, which a Raspberry Pi can't do in time: the screen freezes for seconds
    const far = x - el.scrollLeft;
    if (Math.abs(far) > GLIDE) {
      // spines a long way off are left undrawn (.far) until they come near; those on the glide are needed now, or the
      // shelf shows black for a moment until they are drawn
      const from = Math.min(x, x - Math.sign(far) * GLIDE) - 200, to = Math.max(x, x - Math.sign(far) * GLIDE) + (el.clientWidth || 2560) + 200;
      this.books.forEach((b, i) => { const bx = this.x[i]; if (b && bx >= from && bx <= to) b.classList.remove('far'); });
      el.scrollLeft = x - Math.sign(far) * GLIDE;
    }
    const sx = el.scrollLeft, t0 = performance.now();
    const step = now => { const p = Math.min(1, (now - t0) / ms), e = 1 - Math.pow(1 - p, 3);
      el.scrollLeft = sx + (x - sx) * e; if (p < 1) this.anim = requestAnimationFrame(step); };
    this.anim = requestAnimationFrame(step);
  }
  // scrollLeft that puts book i at the left margin, given which book (if any) is open
  finalLeft(i, openIdx) { return (this.x[i] || 0) + (openIdx >= 0 && openIdx < i ? OPEN_W - this.items[openIdx]._w : 0); }
  // where to scroll for an open item: a few spines stay on the shelf to its left (fewer at the start of the shelf):
  // up to SPINES_LEFT narrow ones, but no more than LEFT_ROOM of them, so wide spines (the podcasts' magazines) leave
  // just one, and never so many that the open item runs off the screen
  openLeft(i) {
    const room = Math.min(LEFT_ROOM, (this.root.clientWidth || 2560) - OPEN_W - PAD);
    let k = Math.max(0, i - SPINES_LEFT);
    while (k < i - 1 && (this.x[i] - this.x[k]) > room) k++;
    return this.finalLeft(k, i);
  }

  closeOpen(switching = false) {
    const i = this.open, b = this.books[i];
    if (b) { b.classList.remove('open'); setTimeout(() => { if (this.open !== i) b.querySelector('.info').innerHTML = ''; }, 1000); }
    if (!switching) { this.open = -1; this.el = null; this.children = []; this.glow(null); }
  }

  // open an item on the shelf to look at it; this never starts playback
  async openItem(i) {
    this.ctx.touch();
    if (this.open === i || !this.items[i]) return;
    const a = this.items[i], tok = this.openToken = (this.openToken || 0) + 1;
    // a streaming service can keep Music Assistant waiting for minutes: open after a moment anyway,
    // and fill the list in when it comes
    const failMsg = e => (/Timed out/.test(e.message) ? 'it took too long' : e.message);
    const p = this.ctx.backend.children(a);
    let children = await Promise.race([p, new Promise(r => setTimeout(() => r(null), 2500))]).catch(e => { a._failed = failMsg(e); return []; });
    if (tok !== this.openToken) return;
    if (children) { if (children.length) a._failed = null; a._waiting = false; }
    else {
      children = []; a._waiting = true; a._failed = null;
      p.then(list => { a._waiting = false; this.listArrived(a, list); })
       .catch(e => { a._waiting = false; a._failed = failMsg(e); console.warn('Could not load ' + this.section.unit + ' of ' + a.title + ':', e); this.listArrived(a, []); });
    }
    if (this.section.kind === 'album' && a.quality && a.cat !== a.quality) this.showQuality(i);
    if (this.open >= 0) this.closeOpen(true);
    const b = this.books[i];
    this.open = i; this.children = children;
    this.updateTag(i);
    if (this.skin.view === 'shelf' && a._cover && this.section.kind === 'podcast') a._cover = null;   // magazine cover lines come from the episodes
    this.buildInfo(b, a);
    const img = b.querySelector('.cover img');
    const coverUrl = this.ctx.backend.imageURL(a, 600);
    img.onerror = () => { img.onerror = null; console.warn('Cover failed to load, using generated art:', coverUrl, 'image data:', a.image); img.src = this.generatedCover(a); };
    img.src = coverUrl || this.generatedCover(a);
    b.classList.remove('far');
    void b.offsetWidth;
    b.classList.add('open');
    // a title that wraps onto two lines is set smaller, so the list stays clear of the controls
    const h1 = b.querySelector('.info h1');
    if (h1 && h1.offsetHeight > parseFloat(getComputedStyle(h1).fontSize) * 1.6) h1.classList.add('two');
    this.glow(stageAccent(a.pal));
    this.scrollToX(this.openLeft(i));
    this.ctx.touch();
    this.render();
  }

  // the list of an open item came late: show it
  listArrived(a, list) {
    const i = this.index.get(a.key);
    if (i == null) return;
    if (a.quality) this.showQuality(i);
    if (this.open !== i) return;
    this.children = list;
    this.buildInfo(this.books[i], a);
    this.render();
  }

  // the shelve button: taking the playing item off stops it
  shelve() {
    if (this.open < 0) return;
    if (this.open === this.playIdx()) this.ctx.act(() => stop());
    this.closeOpen(false);
    this.render();
  }

  /* ---------- the open panel ---------- */
  buildInfo(b, a) {
    const sec = this.section, kids = this.children, info = b.querySelector('.info');
    const total = kids.reduce((s, t) => s + (t.dur || 0), 0);
    info.style.setProperty('--ia', stageAccent(a.pal));
    // up to 12 tracks fit in two columns; a longer album lists them all, in two columns that scroll
    const bits = []; if (a.year) bits.push(a.year); if (a.family) bits.push(t(a.family.label)); if (kids.length) bits.push(t('{n} {unit}', { n: kids.length, unit: t(sec.unit) }));
    if (total) bits.push(total >= 7200 ? t('{n} hrs', { n: (total / 3600).toFixed(1) }) : t('{n} min', { n: Math.round(total / 60) }));
    const pod = sec.kind === 'podcast';
    info.innerHTML =
      `<div class="ebrow"><p class="eyebrow"></p><span class="qslot"></span>` +
      `<button class="close" data-act="close" aria-label="${esc(t('Shelve'))}">${ICON.close}<span class="cl">${esc(t('Shelve'))}</span></button></div>` +
      `<h1>${esc(a.title)}</h1><h2>${esc(a.artist)}</h2>` +
      `<ol class="tracks"></ol>` +
      `<div class="transport"><div class="bar"><span class="el">0:00</span><div class="seek"><div class="rail"><div class="fill"><div class="knob"></div></div></div></div><span class="rem">0:00</span></div>` +
      `<div class="btns"><button class="b-skip" data-act="prev" aria-label="${esc(pod ? t('Back 15 seconds') : t('Previous'))}">${pod ? ICON.back15 : ICON.prev}</button>` +
      `<button class="b-play" data-act="toggle" aria-label="${esc(t('Play or pause'))}">${ICON.play}</button>` +
      `<button class="b-skip" data-act="next" aria-label="${esc(pod ? t('Forward 30 seconds') : t('Next'))}">${pod ? ICON.fwd30 : ICON.next}</button>` +
      `<div class="hint"></div>` +
      `<div class="vol"><button class="v-mute" data-act="mute" aria-label="${esc(t('Mute'))}">${ICON.vol}</button>` +
      `<input type="range" min="0" max="100" value="${player.volume}" aria-label="${esc(t('Volume'))}">` +
      `<button class="v-step" data-vstep="-1" aria-label="${esc(t('Volume down'))}">${ICON.minus}</button><button class="v-step" data-vstep="1" aria-label="${esc(t('Volume up'))}">${ICON.plus}</button></div>` +
      // under the volume: where it comes from (Spotify, local files...)
      `<div class="from"></div></div></div>`;
    this.el = { root: info, fill: info.querySelector('.fill'), el: info.querySelector('.el'), rem: info.querySelector('.rem'),
      rows: [...info.querySelectorAll('.row')], seek: info.querySelector('.seek'), vol: info.querySelector('.vol input'), volBox: info.querySelector('.vol'),
      eyebrow: info.querySelector('.eyebrow'), from: info.querySelector('.from'), fromSig: null, hint: info.querySelector('.hint'), closeLbl: info.querySelector('.cl'), meta: bits.join(' · '),
      list: info.querySelector('.tracks'), rowsSig: null, qslot: info.querySelector('.qslot'), q: '' };
    this.fillRows(a);
    this.renderVolume();
  }

  // the list: the item's own (up to 12 in two columns; longer lists scroll), or the shuffled play order
  fillRows(a) {
    const e = this.el, sec = this.section, view = rowsFor(a, this.children);
    const sig = view.shuffled ? 'q|' + view.rows.length + '|' + view.rows.map(r => r.title).join('|') : 'list';
    if (sig === e.rowsSig) return view;
    e.rowsSig = sig; this.lastNowRow = null;
    const lim = sec.long ? 60 : 300, shown = view.rows.slice(0, lim), scroll = !sec.long && view.rows.length > 12, l = e.list;
    l.className = 'tracks' + (sec.long ? ' long' : '') + (scroll ? ' scroll' : '') + (view.shuffled ? ' shuffled' : '');
    l.style.setProperty('--rows', Math.ceil(shown.length / 2));
    l.innerHTML = shown.map((t, k) => `<li class="row${t.played ? ' played' : ''}" ${view.shuffled ? `data-q="${t.q}"` : `data-track="${k}"`}><span class="n"><em>${view.shuffled ? k + 1 : t.n || k + 1}</em><i class="eq"><b></b><b></b><b></b></i></span><span class="tt">${esc(t.title)}</span><span class="d">${t.dur ? fmt(t.dur) : ''}</span></li>`).join('')
      + (view.rows.length > lim ? `<li class="more">${esc(t('+ {n} more {unit}', { n: view.rows.length - lim, unit: t(sec.unit) }))}</li>` : '')
      + (!view.rows.length ? `<li class="more">${this.emptyNote(a)}</li>` : '');
    e.rows = [...l.querySelectorAll('.row')];
    // the fade at the foot only while there is more to scroll to, so the last row is never covered
    const more = () => l.classList.toggle('more-below', l.scrollHeight - l.scrollTop - l.clientHeight > 2);
    if (!l._moreBound) { l._moreBound = true; l.addEventListener('scroll', more, { passive: true }); }
    requestAnimationFrame(more);
    return view;
  }

  emptyNote(a) {
    const unit = t(this.section.unit), svc = a.sources && a.sources.length ? serviceOf(a.sources[0]).name : '';
    if (a._waiting) return esc(svc ? t('Getting the {unit} from {service}… Music Assistant is waiting on the service, and they will appear here. Play works meanwhile.', { unit, service: svc })
      : t('Getting the {unit}… Music Assistant is waiting on the service, and they will appear here. Play works meanwhile.', { unit }));
    if (a._failed) return esc(t("Music Assistant couldn't get the {unit} ({why}). Play may still work.", { unit, why: a._failed }));
    return esc(t('No {unit} listed.', { unit }));
  }

  render() {
    if (this.open < 0 || !this.el) return;
    const e = this.el, isPlay = this.open === this.playIdx();
    const view = this.fillRows(this.items[this.open]);
    e.root.classList.toggle('browse', !isPlay);
    e.root.classList.toggle('is-playing', isPlay && player.playing);
    e.closeLbl.textContent = isPlay ? t('Stop & shelve') : t('Shelve');
    this.renderFrom(isPlay);
    const qb = isPlay && player.quality ? tierBadge(player.quality.min, player.quality.max) : '';
    if (qb !== e.q) { e.q = qb; e.qslot.innerHTML = qb; }
    // the play button shows whether it plays; this line only says what the button can't: starting, shuffled
    const state = isPlay && player.starting ? t('Starting…') : isPlay && !player.playing ? t('Paused') : isPlay && view.shuffled ? t('Shuffled') : '';
    e.eyebrow.textContent = (state ? state + ' · ' : '') + e.meta;
    if (isPlay) {
      e.rows.forEach((r, k) => { r.classList.toggle('now', k === view.now); r.classList.toggle('done', this.section.kind !== 'podcast' && k < view.now); });
      // keep the playing row in sight in a long list
      const nowRow = e.rows[view.now];
      if (nowRow && nowRow !== this.lastNowRow && nowRow.parentElement.matches('.long,.scroll')) {
        this.lastNowRow = nowRow;
        const list = nowRow.parentElement, top = nowRow.offsetTop - list.offsetTop;
        if (top < list.scrollTop || top > list.scrollTop + list.clientHeight - 40) list.scrollTop = Math.max(0, top - 34);
      }
      e.hint.textContent = '';
    } else {
      e.rows.forEach(r => r.classList.remove('now', 'done'));
    }
    this.renderTime();
  }
  // under the volume: where it comes from, as one badge like the quality badge: while it plays, the service
  // Music Assistant streams it from; otherwise the copy it would play (chosen the way Music Assistant chooses)
  renderFrom(isPlay = this.open === this.playIdx()) {
    const e = this.el; if (!e || !e.from) return;
    const a = this.items[this.open], d = (isPlay && player.from) || (a && (a.playFrom || (a.sources && a.sources[0]))) || null;
    if (d === e.fromSig) return;
    e.fromSig = d; e.from.hidden = !d;
    if (!d) { e.from.innerHTML = ''; return; }
    const v = serviceOf(d), name = v.name || d;
    e.from.innerHTML = `<span class="qb" style="--qc:${v.colour[0]}" title="${esc(name)}"><i></i>${esc(name)}</span>`;
    e.from.setAttribute('aria-label', t('From {service}', { service: name }));
  }
  renderTime() {
    if (this.open < 0 || !this.el) return;
    const e = this.el;
    if (this.open === this.playIdx()) {
      const d = childDuration(), t0 = player.seeking ? this.seekT : childElapsed(), t = Math.min(t0, d || t0);
      e.fill.style.width = (d ? Math.min(100, t / d * 100) : 0) + '%';
      e.el.textContent = fmt(t); e.rem.textContent = d ? '-' + fmt(d - t) : '';
    } else { e.fill.style.width = '0%'; e.el.textContent = '0:00'; e.rem.textContent = ''; }
  }
  renderVolume() {
    if (!this.el) return;
    this.el.vol.value = player.volume; this.el.vol.style.setProperty('--v', player.volume + '%');
    // Music Assistant: the slider, and the speaker shows (and toggles) mute. An IR amp: - and +, and a mute toggle with no state
    const ir = irMode(), b = this.el.volBox;
    b.classList.toggle('ir', ir); b.classList.toggle('no-mute', ir && !hasIrMute());
    b.classList.toggle('muted', !ir && player.muted);
    b.querySelector('.v-mute').setAttribute('aria-label', ir ? t('Mute or unmute the amp') : player.muted ? t('Unmute') : t('Mute'));
  }
  hint(secondsLeft) {
    if (!this.el || this.open === this.playIdx()) return;
    this.el.hint.innerHTML = esc(player.item ? t('Back to now playing') : t('Back to the shelf')) + '<br>' + esc(t('in {n}s', { n: secondsLeft }));
  }

  /* ---------- following the player ---------- */
  isBrowsing() { return this.open >= 0 && this.open !== this.playIdx(); }
  // a different item is loaded on the player
  onPlayerChanged(prevItem) {
    const prevIdx = prevItem && this.index.has(prevItem.key) ? this.index.get(prevItem.key) : -1;
    const i = this.playIdx();
    if (i >= 0) { if (this.open < 0 || this.open === prevIdx) this.openItem(i); }
    else if (this.open >= 0 && this.open === prevIdx) this.closeOpen(false);   // the item that stopped goes back on the shelf
    this.render();
  }
  showPlaying() {
    const i = this.playIdx(); if (i < 0) return;
    if (this.open !== i) this.openItem(i); else this.scrollToX(this.openLeft(i));
  }

  /* ---------- input ---------- */
  // held Play, or a track: play it now, next, or at the end of the queue (albums and playlists)
  queueMenu(el) {
    if (this.open < 0 || !['album', 'playlist'].includes(this.section.kind)) return;
    const a = this.items[this.open], isPlay = this.open === this.playIdx(), ctx = this.ctx, row = el.closest('.row');
    const k = row ? +row.dataset.track : null, tr = row ? this.children[k] : null, name = tr ? tr.title : a.title;
    ctx.menu(row || el, name, [
      { label: t('Play now'), sub: row ? t('From this track') : '', run: () => row && isPlay ? jump(k) : this.playOpen(k) },
      { label: t('Play next'), sub: t('After the track that is playing'), run: () => enqueue(a, 'next', k).then(() => ctx.toast(t('Plays next: {name}', { name }))) },
      { label: t('Add to end of queue'), run: () => enqueue(a, 'add', k).then(() => ctx.toast(t('Added to the queue: {name}', { name }))) },
    ]);
  }
  playOpen(k = null) { const a = this.items[this.open]; return play(a, k); }
  bindInput() {
    const el = this.root, ctx = this.ctx;
    onHold(el, '.book.open .b-play, .book.open .row[data-track]', t => this.queueMenu(t));
    el.addEventListener('click', e => {
      if (wasHeld(el)) return;   // the release after holding Play or a track
      if (this.suppressClick) return;
      const b = e.target.closest('.book'); if (!b) return;
      const i = +b.dataset.i;
      if (this.open !== i) { this.openItem(i); return; }
      const isPlay = this.open === this.playIdx();
      const playOrToggle = () => isPlay ? toggle() : this.playOpen();
      const a = e.target.closest('[data-act]');
      if (a) {
        const k = a.dataset.act;
        if (k === 'close') this.shelve();
        else if (k === 'mute') ctx.act(toggleMute);
        else if (k === 'toggle') ctx.act(playOrToggle);
        else if (isPlay && k === 'next') ctx.act(next);
        else if (isPlay && k === 'prev') ctx.act(prev);
        return;
      }
      const qr = e.target.closest('[data-q]');
      if (qr && isPlay) { const q = +qr.dataset.q; ctx.act(() => jumpQueue(q)); return; }
      const row = e.target.closest('[data-track]');
      if (row) { const k = +row.dataset.track; ctx.act(() => isPlay ? jump(k) : this.playOpen(k)); return; }
      if (e.target.closest('.cover')) ctx.act(playOrToggle);
    });
    const seekFrom = e => {
      const r = this.el.seek.getBoundingClientRect();
      this.seekT = Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)) * childDuration(); this.renderTime();
    };
    // an IR amp's - and +: press and hold to keep going
    const endRamp = () => { if (this.stopRamp) { this.stopRamp(); this.stopRamp = null; } };
    el.addEventListener('pointerdown', e => {
      const v = e.target.closest('[data-vstep]'); if (!v) return;
      ctx.touch(); endRamp(); this.stopRamp = ramp(+v.dataset.vstep);
    });
    ['pointerup', 'pointercancel', 'pointerleave', 'pointerout'].forEach(ev => el.addEventListener(ev, e => { if (ev === 'pointerup' || ev === 'pointercancel' || e.target.closest?.('[data-vstep]')) endRamp(); }));
    addEventListener('blur', endRamp);
    el.addEventListener('contextmenu', e => { if (e.target.closest('[data-vstep]')) e.preventDefault(); });
    const fl = flick(); let stopCoast = () => false;
    this.stopCoast = () => stopCoast();   // (a jump along the shelf stops a glide)
    el.addEventListener('pointerdown', e => {
      cancelAnimationFrame(this.anim);
      if (stopCoast()) { this.suppressClick = true; addEventListener('pointerup', () => setTimeout(() => this.suppressClick = false, 0), { once: true }); }   // stopping a glide isn't a tap
      const sk = e.target.closest('.seek');
      if (sk && this.el && this.open === this.playIdx()) { player.seeking = true; this.seeking = true; sk.setPointerCapture(e.pointerId); seekFrom(e); return; }
      if (e.pointerType !== 'mouse' || e.target.closest('input,button,.tracks.long,.tracks.scroll')) return;
      this.drag = { x: e.clientX, left: el.scrollLeft, moved: false };
    });
    addEventListener('pointermove', e => {
      if (this.seeking) { seekFrom(e); return; }
      if (!this.drag) return;
      const dx = (e.clientX - this.drag.x) / ctx.scale();
      if (Math.abs(dx) > 6) this.drag.moved = true;
      if (this.drag.moved) { el.scrollLeft = this.drag.left - dx; fl.track(dx); }
    });
    addEventListener('pointerup', () => {
      if (this.seeking) { this.seeking = false; player.seeking = false; const t = this.seekT; ctx.act(() => seek(t)); }
      if (this.drag) {
        const m = this.drag.moved; this.drag = null;
        if (m) { this.suppressClick = true; setTimeout(() => this.suppressClick = false, 0); stopCoast = fl.coast(el, 'scrollLeft', -1, .955, 8); }   // a flick glides on along the shelf
      }
    });
    el.addEventListener('input', e => {
      if (e.target.matches('.vol input')) { e.target.style.setProperty('--v', e.target.value + '%'); setVolume(+e.target.value); }
    });
    el.addEventListener('touchstart', () => cancelAnimationFrame(this.anim), { passive: true });
    dragScroll(el, '.tracks.long, .tracks.scroll', ctx.scale);   // a long track or episode list, dragged up and down
    el.addEventListener('wheel', e => {
      if (e.target.closest('.tracks.long,.tracks.scroll')) return;   // let a long list scroll itself
      if (Math.abs(e.deltaY) > Math.abs(e.deltaX)) { e.preventDefault(); cancelAnimationFrame(this.anim); el.scrollLeft += e.deltaY; }
    }, { passive: false });
    el.addEventListener('scroll', () => this.updateLetter(), { passive: true });
    // face-out artwork that fails to load gets generated art instead
    el.addEventListener('error', e => {
      const img = e.target; if (!img.matches || !img.matches('.t-art img') || img.dataset.fell) return;
      const b = img.closest('.book'); img.dataset.fell = '1';
      if (b && this.skin.art) img.src = this.skin.art(this.items[+b.dataset.i]);
    }, true);
  }
  key(e) {
    if (this.open < 0) return;
    const isPlay = this.open === this.playIdx();
    if (e.key === ' ') { e.preventDefault(); this.ctx.act(() => isPlay ? toggle() : this.playOpen()); }
    else if (e.key === 'ArrowRight' && isPlay) this.ctx.act(next);
    else if (e.key === 'ArrowLeft' && isPlay) this.ctx.act(prev);
    else if (e.key === 'Escape') this.shelve();
  }

  // for the console helper
  search(q) { return this.items.findIndex(x => norm(x.title + ' ' + x.artist).includes(norm(q))); }
}
