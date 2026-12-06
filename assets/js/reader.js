/* זמן ועט – booklet reader.
   A right-to-left saddle-stitched booklet: each sheet (leaf) is hinged at the spine and turns from the left
   half of the spread over to the right half. Wide screens show spreads (with the blank insides of the cover,
   as in the printed booklet); narrow screens show one page at a time, hinged at its right edge. A scroll view
   lists all pages one under the other. No libraries. */
(() => {
  'use strict';
  const $ = (s, r = document) => r.querySelector(s);
  const D = JSON.parse($('#issue-data').textContent);
  const N = D.pages, LAST = N + 1, RATIO = D.ratio;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const reader = $('#reader'), stage = $('#stage'), wrap = $('#bookWrap'), book = $('#book'), scroller = $('#scroller');
  const plabel = $('#plabel'), slider = $('#slider');
  const btnPrev = $('[data-act="prev"]'), btnNext = $('[data-act="next"]');
  const pad3 = i => String(i).padStart(3, '0');
  const src = (i, size) => `pages/${size}/${pad3(i)}.webp`;
  const label = i => (i <= 0 ? 'כריכה' : i >= LAST ? 'כריכה אחורית' : `עמוד ${i}`);
  const clampPos = p => Math.max(0, Math.min(LAST, p | 0));
  const store = {
    get(k) { try { return localStorage.getItem('zv:' + k); } catch (e) { return null; } },
    set(k, v) { try { localStorage.setItem('zv:' + k, v); } catch (e) { /* private mode */ } },
  };

  let view = 'flip';          // 'flip' | 'scroll'
  let layout = null;          // 'spread' | 'single'
  let pos = 0;                // image index of the page being read: 0 = cover, 1..N, LAST = back cover
  let seq = [], leaves = [], S = 0, cur = 0, pw = 0, ph = 0;
  let raf = 0, animLeaf = null, queued = 0, peeked = null, drag = null;

  // ------------------------------------------------------------------ the booklet
  function makeSeq(kind) {
    const s = [];
    if (kind === 'spread') {
      s.push({ i: 0 }, { blank: 1 });
      for (let p = 1; p <= N; p++) s.push({ i: p });
      s.push({ blank: 1 }, { i: LAST });
      if (s.length % 2) s.splice(s.length - 1, 0, { blank: 1 });
    } else for (let p = 0; p <= LAST; p++) s.push({ i: p });
    return s;
  }

  function makeFace(item, side) {
    const f = document.createElement('div');
    f.className = 'face ' + side + (!item || item.blank ? ' card' : '') + (item && (item.i === 0 || item.i === LAST) ? ' cover' : '');
    if (item && item.i != null) {
      const im = new Image(); im.alt = label(item.i); im.decoding = 'async'; im.draggable = false;
      f.appendChild(im); f._img = im; f._i = item.i;
    }
    const dim = document.createElement('i'); dim.className = 'dim'; f.appendChild(dim); f._dim = dim;
    return f;
  }

  function build(kind) {
    layout = kind; book.textContent = ''; leaves = [];
    book.className = 'book ' + kind;
    seq = makeSeq(kind);
    S = kind === 'spread' ? seq.length / 2 : seq.length;
    for (const c of ['under l', 'under r', 'edge l', 'edge r', 'cast l', 'cast r']) {
      const d = document.createElement('div'); d.className = c; book.appendChild(d);
    }
    book._cast = { l: $('.cast.l', book), r: $('.cast.r', book) };
    for (let s = 0; s < S; s++) {
      const el = document.createElement('div'); el.className = 'leaf';
      const fr = makeFace(kind === 'spread' ? seq[2 * s] : seq[s], 'front');
      const bk = makeFace(kind === 'spread' ? seq[2 * s + 1] : null, 'back');
      el.append(fr, bk); book.appendChild(el);
      leaves.push({ el, fr, bk, th: 0, s });
    }
  }

  const maxCur = () => (layout === 'spread' ? S : S - 1);
  function curFromPos(p) {
    if (layout === 'spread') { const q = seq.findIndex(x => x.i === p); return Math.floor((q + 1) / 2); }
    return Math.max(0, Math.min(S - 1, p));
  }
  function posFromCur(c) {
    if (layout !== 'spread') return seq[c].i;
    const r = seq[2 * c - 1], l = seq[2 * c];
    if (r && r.i != null) return r.i;
    if (l && l.i != null) return l.i;
    return 0;
  }

  function setTheta(L, th) {
    L.th = th;
    L.el.style.transform = th ? `perspective(${Math.round(pw * 3.4)}px) rotateY(${th}deg)` : '';
    const c = Math.cos(th * Math.PI / 180);
    L.fr._dim.style.opacity = th > 0 && th < 90 ? ((1 - c) * 0.34).toFixed(3) : 0;
    L.bk._dim.style.opacity = th > 90 && th < 180 ? ((1 + c) * 0.34).toFixed(3) : 0;
  }
  const restZ = L => (L.s < cur ? 2 * L.s + 2 : 2 * (S - L.s) + 2);

  function castShadow(th) {
    const c = book._cast; if (!c) return;
    if (th < 0) { c.l.style.opacity = 0; c.r.style.opacity = 0; return; }
    const s = Math.sin(th * Math.PI / 180);
    c.l.style.opacity = (th < 90 ? s * 0.85 : s * 0.25).toFixed(3);
    c.r.style.opacity = (th > 90 ? s * 0.85 : s * 0.25).toFixed(3);
    c.l.style.zIndex = c.r.style.zIndex = 4 * S + 9;
  }

  function landing(th) {          // the page's own shadow appears on a side once the page is about to lie there
    if (layout !== 'spread') return;
    if (th > 125) book.classList.add('has-r');
    if (th < 55) book.classList.add('has-l');
  }
  function sideFlags(c) {
    if (layout !== 'spread') { book.classList.add('has-l'); book.classList.remove('has-r'); book.style.transform = ''; return; }
    const hasL = c < S, hasR = c > 0;
    book.style.transform = `translateX(${!hasR ? pw / 2 : !hasL ? -pw / 2 : 0}px)`;
  }

  function render() {
    leaves.forEach(L => {
      if (L !== animLeaf && L !== peeked) { setTheta(L, L.s < cur ? 180 : 0); L.el.style.zIndex = restZ(L); }
      const near = layout === 'spread' ? L.s >= cur - 2 && L.s <= cur + 1 : L.s >= cur && L.s <= cur + 1;
      L.el.style.visibility = near || L === animLeaf ? '' : 'hidden';
    });
    sideFlags(cur);
    if (layout === 'spread') {
      book.classList.toggle('has-l', cur < S); book.classList.toggle('has-r', cur > 0);
      book.style.setProperty('--ewl', Math.min(4, (S - cur) * 0.15).toFixed(2) + 'px');
      book.style.setProperty('--ewr', Math.min(4, cur * 0.15).toFixed(2) + 'px');
    }
    load();
  }

  function load() {
    const want = pw * (window.devicePixelRatio || 1) > 760 ? 'l' : 'm';
    for (const L of leaves) {
      if (Math.abs(L.s - cur) > 3) continue;
      for (const f of [L.fr, L.bk]) {
        const im = f._img; if (!im) continue;
        const u = src(f._i, want);
        if (im.dataset.u === u) continue;
        if (im.classList.contains('ok')) {               // swap only once the sharper image is ready
          const t = new Image(); t.onload = () => { im.src = u; }; t.src = u; im.dataset.u = u;
        } else {
          im.dataset.u = u; im.onload = () => im.classList.add('ok'); im.src = u;
        }
      }
    }
  }

  // ------------------------------------------------------------------ turning pages
  const ease = k => (k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2);
  function tween(L, from, to, dur, done) {
    cancelAnimationFrame(raf);
    if (peeked === L) peeked = null;
    L.el.classList.remove('peek');
    animLeaf = L; L.el.style.zIndex = 4 * S + 10; L.el.style.visibility = '';
    const t0 = performance.now();
    const step = now => {
      const k = dur > 0 ? Math.min(1, (now - t0) / dur) : 1;
      const th = from + (to - from) * ease(k);
      setTheta(L, th); castShadow(th); landing(th);
      if (k < 1) raf = requestAnimationFrame(step);
      else { raf = 0; animLeaf = null; castShadow(-1); done && done(); }
    };
    raf = requestAnimationFrame(step);
  }

  function turn(d) {
    if (view === 'scroll') { scrollToPos(clampPos(pos + d)); return; }
    if (raf) { queued = d; return; }
    if ((d > 0 && cur >= maxCur()) || (d < 0 && cur <= 0)) return;
    hideHint();
    const L = d > 0 ? leaves[cur] : leaves[cur - 1];
    if (peeked === L) { peeked = null; L.el.classList.remove('peek'); } else unpeek(true);
    const nb = d > 0 ? leaves[cur + 1] : leaves[cur - 2];
    if (nb) nb.el.style.visibility = '';
    const to = d > 0 ? 180 : 0, nc = cur + d;
    sideFlags(nc);
    tween(L, L.th, to, reduce ? 0 : layout === 'spread' ? 760 : 620, () => settle(nc));
  }
  function settle(nc) {
    cur = nc; render(); pos = posFromCur(cur); ui(); hash();
    if (queued) { const q = queued; queued = 0; turn(q); }
  }

  function goTo(p, opt = {}) {
    p = clampPos(p);
    if (view === 'scroll') { scrollToPos(p, opt.instant); return; }
    const c = curFromPos(p);
    if (c === cur) { pos = p; ui(); hash(); return; }
    if (Math.abs(c - cur) === 1 && !opt.instant && !raf) { turn(c - cur); return; }
    if (raf) { cancelAnimationFrame(raf); raf = 0; animLeaf = null; castShadow(-1); }
    const apply = () => { cur = c; render(); pos = p; ui(); hash(); book.classList.remove('jump'); };
    if (opt.instant || reduce) { apply(); return; }
    book.classList.add('jump'); setTimeout(apply, 170);
  }

  // corner lift on hover (desktop): a hint that the page can be turned
  function peekLeaf(L, th) {
    if (peeked === L || raf || drag) return;
    unpeek(); if (!L) return;
    peeked = L; L.el.classList.add('peek'); L.el.style.zIndex = 4 * S + 10; L.el.style.visibility = '';
    setTheta(L, th);
  }
  function unpeek(now) {
    if (!peeked) return;
    const L = peeked; peeked = null;
    if (now) L.el.classList.remove('peek');
    setTheta(L, L.s < cur ? 180 : 0);
    setTimeout(() => { if (L !== peeked && L !== animLeaf) { L.el.classList.remove('peek'); L.el.style.zIndex = restZ(L); } }, 280);
  }

  // ------------------------------------------------------------------ pointer: drag the page, click the margins
  const spineX = r => (layout === 'spread' ? r.left + r.width / 2 : r.right);
  const thetaAt = (x, r) => Math.acos(Math.max(-1, Math.min(1, (spineX(r) - x) / pw))) * 180 / Math.PI;

  book.addEventListener('pointerdown', e => {
    if (e.button !== 0 || raf) return;
    drag = { x0: e.clientX, y0: e.clientY, t0: e.timeStamp, r: book.getBoundingClientRect(), moved: false, vx: 0 };
  });
  book.addEventListener('pointermove', e => {
    if (!drag) { hover(e); return; }
    const dx = e.clientX - drag.x0, dy = e.clientY - drag.y0;
    if (!drag.moved) {
      if (Math.abs(dx) < 8 || Math.abs(dx) < Math.abs(dy) * 1.2) return;
      const dir = layout === 'spread' ? (drag.x0 < spineX(drag.r) ? 1 : -1) : dx > 0 ? 1 : -1;
      if ((dir > 0 && cur >= maxCur()) || (dir < 0 && cur <= 0)) { drag = null; return; }
      hideHint();
      const L = dir > 0 ? leaves[cur] : leaves[cur - 1];
      if (peeked === L) { peeked = null; L.el.classList.remove('peek'); } else unpeek(true);
      const nb = dir > 0 ? leaves[cur + 1] : leaves[cur - 2];
      if (nb) nb.el.style.visibility = '';
      Object.assign(drag, { moved: true, dir, L, th0: L.th, thA: thetaAt(drag.x0, drag.r), lx: e.clientX, lt: e.timeStamp });
      animLeaf = L; L.el.classList.remove('peek'); L.el.style.zIndex = 4 * S + 10; L.el.style.visibility = '';
      try { book.setPointerCapture(e.pointerId); } catch (err) { /* ignore */ }
    }
    let th = layout === 'spread' ? drag.th0 + (thetaAt(e.clientX, drag.r) - drag.thA)
      : drag.dir > 0 ? (Math.max(0, dx) / pw) * 180 : 180 - (Math.max(0, -dx) / pw) * 180;
    th = Math.max(0, Math.min(180, th));
    setTheta(drag.L, th); castShadow(th); landing(th);
    const dt = e.timeStamp - drag.lt;
    if (dt > 0) { drag.vx = 0.7 * drag.vx + 0.3 * ((e.clientX - drag.lx) / dt); drag.lx = e.clientX; drag.lt = e.timeStamp; }
  });
  function endDrag(e) {
    if (!drag) return;
    const d = drag; drag = null;
    if (!d.moved) { if (e.type === 'pointerup') clickAt(e, d.r); return; }
    const L = d.L, th = L.th, v = d.vx;
    const done = d.dir > 0 ? (th > 62 || v > 0.45) && v > -0.25 : (th < 118 || v < -0.45) && v < 0.25;
    const target = d.dir > 0 ? (done ? 180 : 0) : done ? 0 : 180;
    const nc = done ? cur + d.dir : cur;
    if (done) sideFlags(nc);
    tween(L, th, target, reduce ? 0 : 140 + (440 * Math.abs(target - th)) / 180, () => {
      if (done) settle(nc); else { render(); }
    });
  }
  book.addEventListener('pointerup', endDrag);
  book.addEventListener('pointercancel', endDrag);
  book.addEventListener('pointerleave', e => { if (!drag && e.pointerType === 'mouse') unpeek(); });

  function zoneAt(e, r) {          // 'next' | 'prev' | 'zoom' and the page under the pointer
    if (layout === 'spread') {
      const sx = spineX(r), left = e.clientX < sx;
      const frac = Math.abs(e.clientX - sx) / pw;                    // 0 at the spine, 1 at the outer edge
      const it = left ? seq[2 * cur] : seq[2 * cur - 1];
      if (cur === 0 || cur === S || !it || it.i == null) return { z: left ? 'next' : 'prev' };
      return { z: frac > 0.66 ? (left ? 'next' : 'prev') : 'zoom', p: it.i };
    }
    const x = (e.clientX - r.left) / r.width;
    if (pos === 0) return { z: x > 0.7 ? 'zoom' : 'next', p: 0 };
    return { z: x < 0.32 ? 'next' : x > 0.68 ? 'prev' : 'zoom', p: pos };
  }
  function clickAt(e, r) {
    const z = zoneAt(e, r);
    if (z.z === 'next') turn(1); else if (z.z === 'prev') turn(-1); else openZoom(z.p);
  }
  function hover(e) {
    if (e.pointerType !== 'mouse') return;
    const r = book.getBoundingClientRect(), z = zoneAt(e, r);
    book.style.cursor = z.z === 'zoom' ? 'zoom-in' : (z.z === 'next' && cur >= maxCur()) || (z.z === 'prev' && cur <= 0) ? 'default' : 'pointer';
    if (layout !== 'spread' || raf) return;
    const sx = spineX(r), frac = Math.abs(e.clientX - sx) / pw, low = e.clientY > r.top + r.height * 0.62;
    if (frac > 0.86 && low) {
      if (e.clientX < sx && cur < S) peekLeaf(leaves[cur], 10);
      else if (e.clientX > sx && cur > 0) peekLeaf(leaves[cur - 1], 170);
    } else unpeek();
  }

  let wheelLock = 0;
  stage.addEventListener('wheel', e => {
    if (view !== 'flip' || e.ctrlKey) return;
    const d = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? -e.deltaX : e.deltaY;
    if (Math.abs(d) < 25) return;
    e.preventDefault();
    const now = performance.now(); if (now < wheelLock) return;
    wheelLock = now + 650; turn(d > 0 ? 1 : -1);
  }, { passive: false });

  // ------------------------------------------------------------------ sizes
  function measure() {
    const r = stage.getBoundingClientRect();
    const aw = r.width - 28, ah = r.height - 28;
    const spread = aw >= 620 && aw >= 2 * RATIO * ah * 0.78;
    const h = Math.max(120, Math.floor(spread ? Math.min(ah, (aw - 16) / (2 * RATIO)) : Math.min(ah, aw / RATIO)));
    return { kind: spread ? 'spread' : 'single', ph: h, pw: Math.floor(h * RATIO) };
  }
  function relayout(force) {
    if (view !== 'flip') return;
    const m = measure();
    pw = m.pw; ph = m.ph;
    book.style.setProperty('--pw', pw + 'px'); book.style.setProperty('--ph', ph + 'px');
    book.classList.add('still');
    if (force || m.kind !== layout) {
      if (raf) { cancelAnimationFrame(raf); raf = 0; animLeaf = null; }
      const p = pos; build(m.kind); book.classList.add('still');
      cur = curFromPos(p); render(); pos = p;
    } else render();
    void book.offsetWidth; book.classList.remove('still');
    ui();
  }
  let rt = 0;
  window.addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => relayout(false), 120); });

  // ------------------------------------------------------------------ scroll view
  let figs = [], sTick = 0;
  function buildScroller() {
    if (figs.length) return;
    const frag = document.createDocumentFragment();
    for (let p = 0; p <= LAST; p++) {
      const f = document.createElement('figure'); f.dataset.p = p;
      const im = new Image(); im.alt = label(p); im.loading = 'lazy'; im.decoding = 'async';
      im.width = 700; im.height = Math.round(700 / RATIO);
      im.srcset = `${src(p, 'm')} 700w, ${src(p, 'l')} 1400w`; im.sizes = '(max-width: 860px) 100vw, 820px';
      im.src = src(p, 'm');
      const c = document.createElement('figcaption'); c.textContent = p === 0 ? 'כריכה' : p === LAST ? 'כריכה אחורית' : p;
      f.append(im, c); frag.appendChild(f); figs.push(f);
    }
    scroller.appendChild(frag);
    scroller.addEventListener('scroll', () => {
      if (sTick) return;
      sTick = requestAnimationFrame(() => {
        sTick = 0;
        const line = scroller.scrollTop + scroller.clientHeight * 0.4;
        let best = 0;
        for (const f of figs) { if (f.offsetTop <= line) best = +f.dataset.p; else break; }
        if (best !== pos) { pos = best; ui(); hash(); }
      });
    }, { passive: true });
    scroller.addEventListener('dblclick', e => { const f = e.target.closest('figure'); if (f) openZoom(+f.dataset.p); });
  }
  function scrollToPos(p, instant) {
    const f = figs[p]; if (!f) return;
    scroller.scrollTo({ top: f.offsetTop - 14, behavior: instant || reduce ? 'auto' : 'smooth' });
    pos = p; ui(); hash();
  }

  function setView(v, save) {
    view = v; reader.dataset.view = v;
    if (v === 'scroll') {
      wrap.hidden = true; scroller.hidden = false; buildScroller();
      requestAnimationFrame(() => scrollToPos(pos, true));
    } else {
      scroller.hidden = true; wrap.hidden = false; relayout(true);
    }
    if (save) store.set('view', v);
    ui();
  }

  // ------------------------------------------------------------------ page label, slider, address
  function ui() {
    let t;
    if (view === 'flip' && layout === 'spread') {
      const ps = [seq[2 * cur - 1], seq[2 * cur]].filter(x => x && x.i >= 1 && x.i <= N).map(x => x.i);
      t = cur === 0 ? 'כריכה' : cur === S ? 'כריכה אחורית' : ps.length === 2 ? `עמודים ${ps[0]}–${ps[1]}` : ps.length ? `עמוד ${ps[0]}` : '';
    } else t = label(pos);
    plabel.innerHTML = '';
    const m2 = t.match(/^(.*?)(\d+–\d+)$/);            // a page range reads left to right: 14–15
    if (m2) { const bd = document.createElement('bdi'); bd.dir = 'ltr'; bd.textContent = m2[2]; plabel.append(m2[1], bd); }
    else plabel.append(t);
    if (pos >= 1 && pos <= N) { const m = document.createElement('small'); m.textContent = ` מתוך ${N}`; plabel.append(m); }
    slider.value = pos;
    slider.style.setProperty('--fill', (pos / LAST * 100).toFixed(1) + '%');
    const atStart = view === 'flip' ? cur <= 0 : pos <= 0, atEnd = view === 'flip' ? cur >= maxCur() : pos >= LAST;
    btnPrev.disabled = atStart; btnNext.disabled = atEnd;
    let a = -1;
    D.articles.forEach((x, k) => { if (pos >= x.start && pos <= x.end) a = k; });
    document.querySelectorAll('.dtoc li.art').forEach((li, k) => li.classList.toggle('cur', k === a));
    const tl = $('[data-act="text"]');            // "text" opens the article on screen, or the next one
    if (tl) {
      let k = a >= 0 ? a : D.articles.findIndex(x => x.start > pos);
      if (k < 0) k = D.articles.length - 1;
      if (D.articles[k] && D.articles[k].text) tl.href = D.articles[k].text;
    }
  }
  function hash() {
    const h = pos === 0 ? '' : pos === LAST ? '#p=back' : '#p=' + pos;
    if (location.hash !== h) history.replaceState(null, '', location.pathname + location.search + h);
  }
  function readHash() {
    const m = location.hash.match(/p=(\w+)/); if (!m) return 0;
    if (m[1] === 'back') return LAST; if (m[1] === 'cover') return 0;
    const n = parseInt(m[1], 10); return Number.isNaN(n) ? 0 : clampPos(n);
  }
  slider.addEventListener('input', () => {
    const p = +slider.value; plabel.textContent = label(p);
    slider.style.setProperty('--fill', (p / LAST * 100).toFixed(1) + '%');
  });
  slider.addEventListener('change', () => goTo(+slider.value));
  window.addEventListener('hashchange', () => goTo(readHash()));

  // ------------------------------------------------------------------ panels: contents, all pages, zoom
  const drawer = $('#tocDrawer'), grid = $('#gridOverlay'), zoom = $('#zoom'), thumbs = $('#thumbs');
  const zImg = $('#zoomImg'), zLabel = $('#zoomLabel'), zScroll = $('#zoomScroll');
  let lastFocus = null;
  function openPanel(el) {
    closePanels(); lastFocus = document.activeElement;
    el.hidden = false; requestAnimationFrame(() => el.classList.add('open'));
    const f = el.querySelector('.cur button, button, a'); f && f.focus({ preventScroll: true });
  }
  function closePanels() {
    for (const el of [drawer, grid, zoom]) { el.classList.remove('open'); el.hidden = true; }
    if (lastFocus && lastFocus.focus) { lastFocus.focus({ preventScroll: true }); lastFocus = null; }
  }
  const anyPanel = () => !drawer.hidden || !grid.hidden || !zoom.hidden;
  drawer.addEventListener('click', e => {
    const b = e.target.closest('[data-go]'); if (b) { closePanels(); goTo(+b.dataset.go); }
  });
  function openGrid() {
    if (!thumbs.children.length) {
      for (let p = 0; p <= LAST; p++) {
        const b = document.createElement('button'); b.type = 'button'; b.dataset.go = p;
        const im = new Image(); im.loading = 'lazy'; im.alt = ''; im.src = src(p, 't');
        im.width = 220; im.height = Math.round(220 / RATIO);
        const s = document.createElement('span'); s.textContent = p === 0 ? 'כריכה' : p === LAST ? 'כריכה אחורית' : p;
        b.append(im, s); thumbs.appendChild(b);
      }
      thumbs.addEventListener('click', e => {
        const b = e.target.closest('[data-go]'); if (b) { closePanels(); goTo(+b.dataset.go); }
      });
    }
    [...thumbs.children].forEach(b => b.classList.toggle('cur', +b.dataset.go === pos));
    openPanel(grid);
    const c = thumbs.querySelector('.cur'); c && c.scrollIntoView({ block: 'center' });
  }

  let zPos = 0, zLevel = 0;
  const Z = [1, 1.6, 2.3];
  function openZoom(p) { zPos = clampPos(p); zLevel = 0; openPanel(zoom); showZoom(); }
  function showZoom() {
    zImg.src = src(zPos, 'l'); zImg.alt = label(zPos);
    zImg.style.width = `min(${(96 * Z[zLevel]).toFixed(0)}vw, ${Math.round(880 * Z[zLevel])}px)`;
    zLabel.textContent = label(zPos); zScroll.scrollTop = 0;
    zoom.querySelector('[data-zoom="prev"]').disabled = zPos <= 0;
    zoom.querySelector('[data-zoom="next"]').disabled = zPos >= LAST;
  }
  zoom.addEventListener('click', e => {
    const b = e.target.closest('[data-zoom]');
    if (!b) { if (e.target === zScroll) closeZoom(); return; }
    const a = b.dataset.zoom;
    if (a === 'close') closeZoom();
    else if (a === 'prev' && zPos > 0) { zPos--; showZoom(); }
    else if (a === 'next' && zPos < LAST) { zPos++; showZoom(); }
    else if (a === 'in' && zLevel < Z.length - 1) { zLevel++; showZoom(); }
    else if (a === 'out' && zLevel > 0) { zLevel--; showZoom(); }
  });
  function closeZoom() { const p = zPos; closePanels(); if (p !== pos) goTo(p); }

  // ------------------------------------------------------------------ the "more" menu
  const menu = $('#moreMenu'), menuBtn = $('[data-act="menu"]');
  function setMenu(open) {
    menu.hidden = !open; menuBtn.setAttribute('aria-expanded', String(open));
    if (open) { const f = menu.querySelector('button, a'); f && f.focus({ preventScroll: true }); }
  }
  document.addEventListener('pointerdown', e => {
    if (!menu.hidden && !e.target.closest('#moreMenu, [data-act="menu"]')) setMenu(false);
  });

  // ------------------------------------------------------------------ toolbar and keys
  reader.addEventListener('click', e => {
    const b = e.target.closest('[data-act]'); if (!b) return;
    const a = b.dataset.act;
    if (a === 'menu') { setMenu(menu.hidden); return; }
    if (menu.contains(b)) { setMenu(false); menuBtn.focus({ preventScroll: true }); }
    if (a === 'prev') turn(-1);
    else if (a === 'next') turn(1);
    else if (a === 'toc') drawer.hidden ? openPanel(drawer) : closePanels();
    else if (a === 'grid') openGrid();
    else if (a === 'mode') setView(view === 'flip' ? 'scroll' : 'flip', true);
    else if (a === 'close') closePanels();
    else if (a === 'share') {
      const t = `${D.site} – ${D.subtitle} ${D.year}`;
      if (window.ZVshare) window.ZVshare(t, D.url);
    } else if (a === 'full') {
      if (document.fullscreenElement) document.exitFullscreen();
      else if (document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().catch(() => {});
    }
  });
  if (!document.documentElement.requestFullscreen) { const f = $('[data-act="full"]'); f && f.remove(); }

  document.addEventListener('keydown', e => {
    if (e.altKey || e.ctrlKey || e.metaKey) return;
    if (!menu.hidden) {
      if (e.key === 'Escape') { setMenu(false); menuBtn.focus(); e.preventDefault(); }
      return;
    }
    if (anyPanel()) {
      if (e.key === 'Escape') { zoom.hidden ? closePanels() : closeZoom(); e.preventDefault(); }
      else if (!zoom.hidden && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) {
        const d = e.key === 'ArrowLeft' ? 1 : -1;
        if (zPos + d >= 0 && zPos + d <= LAST) { zPos += d; showZoom(); }
        e.preventDefault();
      }
      return;
    }
    if (e.target === slider) return;
    const k = e.key;
    if (k === 'ArrowLeft' || (view === 'flip' && (k === 'PageDown' || k === ' '))) turn(1);
    else if (k === 'ArrowRight' || (view === 'flip' && k === 'PageUp')) turn(-1);
    else if (k === 'Home') goTo(0);
    else if (k === 'End') goTo(LAST);
    else return;
    e.preventDefault();
  });

  // ------------------------------------------------------------------ first-visit hint
  const hint = $('#hint'); let hintT = 0;
  function hideHint() { if (!hint.hidden) { hint.classList.remove('show'); clearTimeout(hintT); hintT = setTimeout(() => { hint.hidden = true; }, 400); } }
  function showHint() {
    if (store.get('hinted') || view !== 'flip') return;
    store.set('hinted', '1');
    hint.textContent = layout === 'spread'
      ? 'לדפדוף: לחיצה על שולי הדף, גרירת הדף או מקשי החצים. לחיצה במרכז הדף מגדילה אותו.'
      : 'לדפדוף: החליקו את הדף ימינה או שמאלה, או הקישו על צידי הדף. הקשה במרכז מגדילה.';
    hint.hidden = false; requestAnimationFrame(() => hint.classList.add('show'));
    hintT = setTimeout(hideHint, 6500);
  }

  // ------------------------------------------------------------------ start
  pos = readHash();
  setView(store.get('view') === 'scroll' ? 'scroll' : 'flip');
  if (view === 'flip') setTimeout(showHint, 900);
  reader.classList.add('ready');
})();
