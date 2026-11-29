/* זמן ועט – the text reading page: display settings, reading progress, footnote pop-ups. */
(() => {
  'use strict';
  const root = document.documentElement;
  const SIZES = [.84, .92, 1, 1.09, 1.18, 1.3];
  const KEY = 'zv-text';
  let st = {};
  try { st = JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch (e) { st = {}; }
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(st)); } catch (e) { /* private mode */ } };

  // ------------------------------------------------------------ display settings
  const panel = document.getElementById('tpanel');
  const btn = document.getElementById('typeBtn');
  const dots = document.getElementById('sizeDots');
  dots.innerHTML = SIZES.map(() => '<i></i>').join('');
  function apply() {
    const size = st.size == null ? 2 : st.size;
    root.style.setProperty('--fz', SIZES[size]);
    if (st.theme && st.theme !== 'paper') root.dataset.theme = st.theme; else delete root.dataset.theme;
    if (st.font === 'serif') root.dataset.font = 'serif'; else delete root.dataset.font;
    dots.querySelectorAll('i').forEach((d, k) => d.classList.toggle('on', k <= size));
    panel.querySelector('[data-size="-1"]').disabled = size === 0;
    panel.querySelector('[data-size="1"]').disabled = size === SIZES.length - 1;
    panel.querySelectorAll('[data-theme]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.theme === (st.theme || 'paper'))));
    panel.querySelectorAll('[data-font]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.font === (st.font || 'sans'))));
    const night = root.dataset.theme === 'night';
    document.querySelector('meta[name="theme-color"]').content = night ? '#1b191e' : root.dataset.theme === 'light' ? '#fdfcf9' : '#f5efe3';
  }
  function keepPlace(fn) {          // changing the size must not lose the reader's place
    const a = document.getElementById('article');
    const r = a.getBoundingClientRect();
    const frac = Math.min(1, Math.max(0, -r.top / Math.max(1, r.height)));
    fn();
    const r2 = a.getBoundingClientRect();
    if (frac > 0) window.scrollTo({ top: window.scrollY + r2.top + frac * r2.height, behavior: 'instant' });
  }
  panel.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.size) {
      const cur = st.size == null ? 2 : st.size;
      st.size = Math.min(SIZES.length - 1, Math.max(0, cur + Number(b.dataset.size)));
      keepPlace(apply);
    } else if (b.dataset.theme) { st.theme = b.dataset.theme; apply(); }
    else if (b.dataset.font) { st.font = b.dataset.font; keepPlace(apply); }
    save();
  });
  function openPanel(open) {
    panel.hidden = !open; btn.setAttribute('aria-expanded', String(open));
    if (open) { hidePop(); panel.querySelector('button').focus(); }
  }
  btn.addEventListener('click', () => openPanel(panel.hidden));
  document.addEventListener('click', e => {
    if (!panel.hidden && !panel.contains(e.target) && !btn.contains(e.target)) openPanel(false);
  });
  apply();

  // ------------------------------------------------------------ progress, and the bar steps aside while reading down
  const bar = document.getElementById('tbar');
  const prog = document.getElementById('prog');
  const art = document.getElementById('article');
  let lastY = window.scrollY, ticking = false;
  function onScroll() {
    ticking = false;
    const r = art.getBoundingClientRect();
    const total = r.height - window.innerHeight * .6;
    const p = Math.min(1, Math.max(0, -r.top / Math.max(1, total)));
    prog.style.transform = `scaleX(${p})`;
    const y = window.scrollY;
    if (Math.abs(y - lastY) > 6) {
      const down = y > lastY && y > 160;
      bar.classList.toggle('away', down && panel.hidden && pop.hidden);
      lastY = y;
    }
  }
  window.addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, { passive: true });

  // ------------------------------------------------------------ footnotes: a pop-up by the number (a sheet on phones)
  const pop = document.getElementById('fnpop');
  const popBody = document.getElementById('fpBody');
  const popTitle = document.getElementById('fpTitle');
  let popRef = null;
  function hidePop() {
    if (pop.hidden) return;
    pop.hidden = true;
    if (popRef) { popRef.classList.remove('on'); popRef.setAttribute('aria-expanded', 'false'); }
  }
  function showPop(a) {
    const n = a.dataset.fn;
    const li = document.getElementById('n' + n);
    if (!li) return;
    if (popRef === a && !pop.hidden) { hidePop(); return; }
    hidePop();
    popRef = a; a.classList.add('on'); a.setAttribute('aria-expanded', 'true');
    popTitle.textContent = 'הערה ' + n;
    popBody.textContent = li.querySelector('.nt').textContent;
    pop.hidden = false;
    if (matchMedia('(max-width: 620px)').matches) { pop.style.top = pop.style.left = ''; return; }
    const r = a.getBoundingClientRect(), w = pop.offsetWidth;
    const col = art.getBoundingClientRect();
    let x = Math.min(Math.max(r.left + r.width / 2 - w / 2, col.left - 40, 12), window.innerWidth - w - 12);
    pop.style.left = (x + window.scrollX) + 'px';
    pop.style.top = (r.bottom + window.scrollY + 10) + 'px';
  }
  document.querySelectorAll('[data-fn]').forEach(a => {
    a.setAttribute('aria-haspopup', 'dialog'); a.setAttribute('aria-expanded', 'false');
    a.addEventListener('click', e => { e.preventDefault(); showPop(a); });
  });
  document.getElementById('fpClose').addEventListener('click', () => { const r = popRef; hidePop(); if (r) r.focus(); });
  document.addEventListener('click', e => { if (!pop.hidden && !pop.contains(e.target) && !e.target.closest('[data-fn]')) hidePop(); });
  document.addEventListener('keydown', e => {
    if (e.key !== 'Escape') return;
    if (!pop.hidden) { const r = popRef; hidePop(); if (r) r.focus(); }
    else if (!panel.hidden) { openPanel(false); btn.focus(); }
  });
  window.addEventListener('resize', hidePop);
})();
