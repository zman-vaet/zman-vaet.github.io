/* זמן ועט – small shared helpers: the share sheet (WhatsApp, copy link, e-mail). */
(() => {
  'use strict';
  let sheet = null;
  function makeSheet() {
    sheet = document.createElement('div');
    sheet.className = 'sharesheet'; sheet.hidden = true;
    sheet.innerHTML = `
      <div class="ss-card" role="dialog" aria-modal="true" aria-labelledby="ssTitle">
        <p class="ss-title" id="ssTitle">שיתוף</p>
        <p class="ss-sub"></p>
        <div class="ss-opts">
          <a class="ss-opt ss-wa" target="_blank" rel="noopener"><svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 2.2A9.7 9.7 0 0 0 3.7 16.9L2.3 21.8l5-1.3A9.7 9.7 0 1 0 12 2.2zm0 17.7c-1.5 0-3-.4-4.2-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8 8 0 1 1 12 19.9zm4.4-6c-.2-.1-1.4-.7-1.7-.8-.2-.1-.4-.1-.5.1l-.8 1c-.1.2-.3.2-.5.1a6.6 6.6 0 0 1-3.3-2.9c-.2-.4.2-.4.7-1.3.1-.1 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.5-.4h-.5a.9.9 0 0 0-.7.3 2.8 2.8 0 0 0-.9 2.1 4.9 4.9 0 0 0 1 2.6 11.2 11.2 0 0 0 4.3 3.8c1.6.7 2.2.7 3 .6.5-.1 1.4-.6 1.6-1.1.2-.6.2-1 .1-1.1l-.5-.3z"/></svg><span>ווטסאפ</span></a>
          <button type="button" class="ss-opt ss-copy"><svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/></svg><span>העתקת קישור</span></button>
          <a class="ss-opt ss-mail"><svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3.5 6.5L12 13l8.5-6.5"/></svg><span>דוא״ל</span></a>
        </div>
        <button type="button" class="ss-close">סגירה</button>
      </div>`;
    document.body.appendChild(sheet);
    sheet.addEventListener('click', e => {
      if (e.target === sheet || e.target.closest('.ss-close')) close();
    });
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && !sheet.hidden) close(); });
  }
  let back = null;
  function close() { sheet.classList.remove('open'); sheet.hidden = true; if (back) { back.focus(); back = null; } }

  window.ZVshare = async (title, url) => {
    const text = `${title} – מבית ישיבת הגולן`;
    if (navigator.share && matchMedia('(pointer: coarse)').matches) {
      try { await navigator.share({ title, text, url }); return; } catch (e) { if (e && e.name === 'AbortError') return; }
    }
    if (!sheet) makeSheet();
    back = document.activeElement;
    sheet.querySelector('.ss-sub').textContent = title;
    sheet.querySelector('.ss-wa').href = 'https://wa.me/?text=' + encodeURIComponent(`${text}\n${url}`);
    sheet.querySelector('.ss-mail').href = `mailto:?subject=${encodeURIComponent(title)}&body=${encodeURIComponent(`${text}\n${url}`)}`;
    const cp = sheet.querySelector('.ss-copy');
    cp.querySelector('span').textContent = 'העתקת קישור';
    cp.onclick = async () => {
      try { await navigator.clipboard.writeText(url); cp.querySelector('span').textContent = 'הקישור הועתק ✓'; }
      catch (e) { window.prompt('העתיקו את הקישור:', url); }
    };
    sheet.hidden = false; requestAnimationFrame(() => sheet.classList.add('open'));
    sheet.querySelector('.ss-wa').focus();
  };

  document.addEventListener('click', e => {
    const b = e.target.closest('[data-share]');
    if (b) { e.preventDefault(); window.ZVshare(b.dataset.title || document.title, b.dataset.url || location.href); }
  });

  // Texts that change at the latest issue's print deadline: from then on the issue is read here only, and
  // the invitations to sign up are for the next issue. The build writes both texts while that moment is ahead.
  const swap = () => {
    let next = Infinity;
    document.querySelectorAll('[data-phase]').forEach(el => {
      const t = Date.parse(el.dataset.until);
      if (isNaN(t)) return;
      const over = Date.now() >= t;
      el.hidden = (el.dataset.phase === 'after') !== over;
      if (!over) next = Math.min(next, t);
    });
    const wait = next - Date.now();
    if (wait < 2 ** 31 - 1) setTimeout(swap, wait + 1000);     // a page left open turns over on time too
  };
  swap();
})();
