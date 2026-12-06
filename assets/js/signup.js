/* זמן ועט – signup and unsubscribe forms. Posts JSON (as text/plain, so no CORS preflight) to the Google Apps Script web app. */
(() => {
  'use strict';
  const $ = (s, r = document) => r.querySelector(s);
  const T0 = Date.now();
  const digits = s => String(s || '').replace(/\D/g, '');
  const normPhone = s => { let d = digits(s); if (d.startsWith('972')) d = '0' + d.slice(3); return d; };
  const okPhone = s => /^0\d{8,9}$/.test(normPhone(s));
  const okEmail = s => /^[^\s@]+@[^\s@.]+(\.[^\s@.]+)*\.[a-z]{2,}$/i.test(String(s).trim());

  async function post(endpoint, data) {
    const r = await fetch(endpoint, { method: 'POST', body: JSON.stringify(data) });
    if (!r.ok) throw new Error('http ' + r.status);
    return r.json();
  }

  function say(el, msg, bad) { el.textContent = msg || ''; el.classList.toggle('err', !!bad); }

  function busy(btn, on, label) {
    const sp = btn.querySelector('span');
    if (on) { btn.dataset.label = sp.textContent; sp.textContent = label; btn.disabled = true; }
    else { sp.textContent = btn.dataset.label || sp.textContent; btn.disabled = false; }
  }

  // mark / clear one field. box = the .f (or fieldset) wrapper
  function mark(box, msg) {
    let p = box.querySelector(':scope > .ferr');
    const inp = box.querySelector('input:not([type=hidden])');
    if (!msg) {
      box.classList.remove('bad'); if (p && !p.id) p.remove(); else if (p) p.hidden = true;
      if (inp && box.tagName !== 'FIELDSET') { inp.removeAttribute('aria-invalid'); }
      return;
    }
    box.classList.add('bad');
    if (!p) { p = document.createElement('p'); p.className = 'ferr'; box.appendChild(p); }
    p.hidden = false; p.textContent = msg;
    if (!p.id) p.id = 'err-' + Math.random().toString(36).slice(2, 8);
    if (inp && box.tagName !== 'FIELDSET') { inp.setAttribute('aria-invalid', 'true'); inp.setAttribute('aria-describedby', p.id); }
  }

  // ---------------------------------------------------------------- signup
  const F = $('#sform');
  if (F) {
    const el = F.elements, ep = F.dataset.endpoint, st = $('#status'), btn = F.querySelector('button[type=submit]');
    const addr = $('.addr', F), cohort = $('[data-cohort]', F), how = $('.how', F);
    el.src.value = (new URLSearchParams(location.search).get('src') || '').slice(0, 60);
    let tried = false;
    // after the issue's print deadline it is no longer sent in print: a print signup is for the next issue
    const until = Date.parse(F.dataset.printUntil || '');
    const printOver = () => !isNaN(until) && Date.now() >= until;

    const sync = () => {
      const p = el.print.checked, d = el.digital.checked;
      addr.hidden = !p;
      $('[data-opt="email"]', F).hidden = d;   // "(רשות)" only when it is optional
      $('[data-opt="phone"]', F).hidden = p;
      const rel = F.querySelector('input[name=rel]:checked');
      cohort.hidden = !(rel && rel.value === 'בוגר הישיבה');
    };

    const box = name => el[name].closest('.f');
    function check() {
      const errs = [];
      const add = (b, m) => { mark(b, m); if (m) errs.push(b); };
      const d = el.digital.checked, p = el.print.checked;
      const e = $('#e-how');
      if (!d && !p) { how.classList.add('bad'); e.hidden = false; e.textContent = 'בחרו לפחות דרך אחת.'; errs.push(how); }
      else { how.classList.remove('bad'); e.hidden = true; }
      add(box('first'), el.first.value.trim() ? '' : 'נא למלא שם פרטי.');
      add(box('last'), el.last.value.trim() ? '' : 'נא למלא שם משפחה.');
      const em = el.email.value.trim();
      add(box('email'), em ? (okEmail(em) ? '' : 'כתובת המייל לא נראית תקינה.') : (d ? 'נא למלא מייל, כדי שנוכל לשלוח אליו.' : ''));
      const ph = el.phone.value.trim();
      add(box('phone'), ph ? (okPhone(ph) ? '' : 'מספר הטלפון לא נראה תקין.') : (p ? 'נא למלא טלפון, לתיאום המשלוח.' : ''));
      if (p) {
        add(box('street'), el.street.value.trim() ? '' : 'נא למלא רחוב ומספר בית.');
        add(box('city'), el.city.value.trim() ? '' : 'נא למלא יישוב.');
        const z = digits(el.zip.value);
        add(box('zip'), !el.zip.value.trim() || z.length === 5 || z.length === 7 ? '' : 'מיקוד הוא 7 ספרות.');
      } else { ['street', 'city', 'zip'].forEach(n => mark(box(n), '')); }
      add($('.consent-f', F), el.consent.checked ? '' : 'כדי שנוכל לשלוח, צריך לאשר את שמירת הפרטים.');
      return errs;
    }

    const recheck = () => { if (tried && !check().length && st.classList.contains('err')) say(st, ''); };
    F.addEventListener('change', () => { sync(); recheck(); });
    F.addEventListener('input', ev => { if (ev.target.closest('.bad')) recheck(); });
    sync();

    F.addEventListener('submit', async ev => {
      ev.preventDefault();
      tried = true;
      const errs = check();
      if (errs.length) {
        say(st, errs.length === 1 ? 'יש לתקן את השדה המסומן.' : 'יש לתקן את השדות המסומנים.', true);
        const first = errs[0].querySelector('input:not([type=hidden])'); if (first) first.focus();
        return;
      }
      if (!ep) { say(st, 'ההרשמה עוד לא פתוחה. נסו שוב בקרוב.', true); return; }
      const rel = F.querySelector('input[name=rel]:checked');
      const data = {
        action: 'signup', first: el.first.value.trim(), last: el.last.value.trim(), email: el.email.value.trim(),
        phone: el.phone.value.trim(), digital: el.digital.checked, print: el.print.checked,
        street: el.print.checked ? el.street.value.trim() : '', city: el.print.checked ? el.city.value.trim() : '',
        zip: el.print.checked ? digits(el.zip.value) : '', rel: rel ? rel.value : '',
        cohort: rel && rel.value === 'בוגר הישיבה' ? el.cohort.value.trim() : '',
        consent: true, src: el.src.value, website: el.website.value, ms: Date.now() - T0,
        issue: F.dataset.issue || '', print_until: F.dataset.printUntil || ''
      };
      say(st, ''); busy(btn, true, 'שולחים…');
      try {
        const r = await post(ep, data);
        if (!r || !r.ok) throw new Error((r && r.error) || 'failed');
        done(data, r);
      } catch (x) {
        busy(btn, false);
        say(st, 'לא הצלחנו לשלוח. נסו שוב בעוד רגע, ואם זה חוזר, כתבו לנו: ' + F.dataset.contact, true);
      }
    });

    function done(d, r) {
      const ul = $('#doneList'); ul.textContent = '';
      const li = (...parts) => {
        const x = document.createElement('li');
        parts.forEach(p => { if (typeof p === 'string') x.append(p); else { const b = document.createElement('b'); b.textContent = p.b; x.append(b); } });
        ul.append(x);
      };
      if (r.updated) li('הפרטים שלכם היו אצלנו כבר, ועדכנו אותם.');
      if (d.print) {
        const to = { b: d.street + ', ' + d.city };
        if (printOver()) li('את הגיליון הבא נשלח אליכם מודפס, אל ', to, '.');
        else li('גיליון ' + F.dataset.issue + ' יישלח אליכם בקרוב, מודפס, אל ', to, '.');
      }
      if (d.digital) li('כל גיליון חדש יגיע אליכם למייל ', { b: d.email }, '.');
      $('#doneH').textContent = 'תודה, ' + d.first + '! נרשמתם.';
      const main = F.closest('.fp'); main.classList.add('is-done');
      const dn = $('#done'); dn.hidden = false;
      window.scrollTo({ top: 0, behavior: 'smooth' }); dn.focus({ preventScroll: true });
    }
  }

  // ---------------------------------------------------------------- unsubscribe
  const U = $('#unsub');
  if (U) {
    const ep = U.dataset.endpoint, st = $('#status');
    const t = (new URLSearchParams(location.search).get('t') || '').replace(/[^\w-]/g, '').slice(0, 64);
    const byTok = $('#u-token'), byKey = $('#u-key'), dn = $('#done');
    if (t) { byTok.hidden = false; byKey.hidden = true; }

    const finish = msg => {
      byTok.hidden = true; byKey.hidden = true; say(st, '');
      if (msg) { const p = document.createElement('p'); p.textContent = msg; $('#doneMsg').before(p); }
      dn.hidden = false; dn.focus();
    };
    const fail = btn => { busy(btn, false); say(st, 'לא הצלחנו להסיר. נסו שוב בעוד רגע, או כתבו לנו: ' + U.dataset.contact, true); };

    $('#u-go').addEventListener('click', async ev => {
      const btn = ev.currentTarget;
      if (!ep) { say(st, 'ההסרה עוד לא פעילה. כתבו לנו: ' + U.dataset.contact, true); return; }
      busy(btn, true, 'מסירים…');
      try {
        const r = await post(ep, { action: 'unsub', t });
        if (!r || !r.ok) throw new Error('failed');
        if (r.found === false) {      // unknown or old link: offer removal by address instead
          busy(btn, false); byTok.hidden = true; byKey.hidden = false;
          say(st, 'הקישור הזה לא מוכר לנו. אפשר להסיר לפי מייל או טלפון.', true); $('#u-val').focus();
          return;
        }
        finish('');
      } catch (x) { fail(btn); }
    });

    byKey.addEventListener('submit', async ev => {
      ev.preventDefault();
      const inp = $('#u-val'), v = inp.value.trim(), b = inp.closest('.f'), btn = byKey.querySelector('button');
      const ok = okEmail(v) || okPhone(v);
      mark(b, ok ? '' : (v ? 'זה לא נראה כמו מייל או טלפון.' : 'נא למלא מייל או טלפון.'));
      if (!ok) { inp.focus(); return; }
      if (!ep) { say(st, 'ההסרה עוד לא פעילה. כתבו לנו: ' + U.dataset.contact, true); return; }
      busy(btn, true, 'מסירים…');
      try {
        const r = await post(ep, { action: 'unsub', key: v });
        if (!r || !r.ok) throw new Error('failed');
        finish('אם הפרטים היו ברשימה, הם הוסרו.');
      } catch (x) { fail(btn); }
    });
  }
})();
