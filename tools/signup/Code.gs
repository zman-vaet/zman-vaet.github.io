/**
 * זמן ועט – receives signups and removals from the site (zman-vaet.github.io) into this spreadsheet.
 *
 * Setup (once): Extensions → Apps Script, paste this file, run setup(), then
 * Deploy → New deployment → Web app → Execute as: Me, Who has access: Anyone.
 * Put the /exec URL in data/site.json → signup.endpoint and rebuild the site.
 *
 * Sheets:
 *   נרשמים         – one row per person (by email, or by phone for print-only)
 *   הסרות          – every removal request, kept as a record (also requests for people not on this list)
 *   יומן           – short technical log
 *   למשלוח במייל   – live view of active email subscribers (with each person's removal link)
 *   למשלוח מודפס   – live view of active print subscribers (address labels), with the issue each one starts from
 *
 * Print: an issue is sent in print until its print deadline (decided for each issue). The site sends the issue's name and that moment
 * (print_until); a print signup made before it gets that issue, one made after it starts from the next issue.
 * The column "מודפס מגיליון" says which.
 */

const SITE = 'https://zman-vaet.github.io';
const TZ = 'Asia/Jerusalem';
const SUBS = 'נרשמים', REMOVED = 'הסרות', LOG = 'יומן', VIEW_MAIL = 'למשלוח במייל', VIEW_PRINT = 'למשלוח מודפס';
const HEAD = ['נרשם בתאריך', 'עודכן', 'שם פרטי', 'שם משפחה', 'מייל', 'טלפון', 'במייל', 'מודפס',
              'רחוב ומספר', 'יישוב', 'מיקוד', 'קשר לישיבה', 'מחזור', 'מקור', 'סטטוס', 'הוסר בתאריך', 'קישור הסרה', 'מזהה',
              'מודפס מגיליון'];
const C = {};
HEAD.forEach((h, i) => { C[h] = i; });
const ACTIVE = 'פעיל', GONE = 'הוסר', YES = 'כן', NO = 'לא';

// ------------------------------------------------------------------ web app
function doPost(e) {
  let d;
  try { d = JSON.parse((e && e.postData && e.postData.contents) || '{}'); }
  catch (x) { return out({ ok: false, error: 'bad-json' }); }
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(20000)) return out({ ok: false, error: 'busy' });
  try {
    return out(d.action === 'unsub' ? unsub(d) : signup(d));
  } catch (err) {
    log('שגיאה', String(err && err.stack || err), '');
    return out({ ok: false, error: 'server' });
  } finally {
    lock.releaseLock();
  }
}

function doGet() { return out({ ok: true, service: 'zman-vaet-signup', v: 2 }); }      // v2: column מודפס מגיליון

function out(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }

// ------------------------------------------------------------------ signup
function signup(d) {
  if (d.website) { log('ספאם', 'שדה מלכודת מולא', ''); return { ok: true }; }      // bots fill the hidden field
  if (Number(d.ms) > 0 && Number(d.ms) < 1500) { log('ספאם', 'נשלח מהר מדי', ''); return { ok: true }; }

  const v = {
    first: clean(d.first, 60), last: clean(d.last, 60), email: clean(d.email, 120).toLowerCase(), phone: normPhone(d.phone),
    digital: d.digital === true, print: d.print === true, street: clean(d.street, 120), city: clean(d.city, 60),
    zip: String(d.zip || '').replace(/\D/g, '').slice(0, 7), rel: clean(d.rel, 40), cohort: clean(d.cohort, 30), src: clean(d.src, 60)
  };
  v.printFrom = printFrom(clean(d.issue, 40), clean(d.print_until, 40));
  const bad = [];
  if (!v.first || !v.last) bad.push('name');
  if (!v.digital && !v.print) bad.push('how');
  if (v.email && !okEmail(v.email)) bad.push('email');
  if (v.digital && !v.email) bad.push('email');
  if (d.phone && !v.phone) bad.push('phone');
  if (v.print && (!v.phone || !v.street || !v.city)) bad.push('address');
  if (d.consent !== true) bad.push('consent');
  if (bad.length) { log('נדחה', bad.join(','), v.email || v.phone); return { ok: false, error: 'invalid', fields: bad }; }

  const sh = sheet(SUBS), now = stamp();
  const rows = sh.getDataRange().getValues();
  let at = -1;
  for (let r = 1; r < rows.length; r++) {
    const em = String(rows[r][C['מייל']]).toLowerCase(), ph = normPhone(rows[r][C['טלפון']]);
    if ((v.email && em === v.email) || (!v.email && v.phone && !em && ph === v.phone)) { at = r; break; }
  }

  if (at < 0) {
    const id = Utilities.getUuid().replace(/-/g, '');
    const row = HEAD.map(() => '');
    row[C['נרשם בתאריך']] = now; row[C['עודכן']] = now;
    fill(row, v, true);
    row[C['מקור']] = v.src; row[C['סטטוס']] = ACTIVE;
    row[C['קישור הסרה']] = SITE + '/unsubscribe/?t=' + id; row[C['מזהה']] = id;
    sh.appendRow(row.map(safe));
    log('הרשמה', 'חדש', v.email || v.phone);
    return { ok: true, updated: false };
  }

  // already here: keep what they had, add what is new (a removal is undone by signing up again)
  const row = rows[at].slice();
  while (row.length < HEAD.length) row.push('');
  const wasGone = row[C['סטטוס']] === GONE;
  fill(row, v, wasGone);
  row[C['עודכן']] = now; row[C['סטטוס']] = ACTIVE; row[C['הוסר בתאריך']] = '';
  if (v.src) row[C['מקור']] = row[C['מקור']] ? row[C['מקור']] + ', ' + v.src : v.src;
  sh.getRange(at + 1, 1, 1, HEAD.length).setValues([row.map(safe)]);
  log('הרשמה', wasGone ? 'חזר להירשם' : 'עדכון', v.email || v.phone);
  return { ok: true, updated: !wasGone };
}

// write the submitted values into a row. fresh = replace the delivery choice instead of adding to it
function fill(row, v, fresh) {
  const hadPrint = !fresh && row[C['מודפס']] === YES;
  if (v.print && !(hadPrint && row[C['מודפס מגיליון']])) row[C['מודפס מגיליון']] = v.printFrom;
  row[C['שם פרטי']] = v.first; row[C['שם משפחה']] = v.last;
  if (v.email) row[C['מייל']] = v.email;
  if (v.phone) row[C['טלפון']] = v.phone;
  row[C['במייל']] = (v.digital || (!fresh && row[C['במייל']] === YES)) ? YES : NO;
  row[C['מודפס']] = (v.print || (!fresh && row[C['מודפס']] === YES)) ? YES : NO;
  if (v.print) { row[C['רחוב ומספר']] = v.street; row[C['יישוב']] = v.city; row[C['מיקוד']] = v.zip; }
  if (v.rel) row[C['קשר לישיבה']] = v.rel;
  if (v.cohort) row[C['מחזור']] = v.cohort;
}

// the first issue a print signup made now will get: this one until its print deadline, then the next one
function printFrom(issue, until) {
  if (!issue) return '';
  const t = Date.parse(until);
  return isNaN(t) || Date.now() < t ? issue : 'הבא (אחרי ' + issue + ')';
}

// ------------------------------------------------------------------ removal
function unsub(d) {
  const token = String(d.t || '').replace(/[^\w-]/g, '').slice(0, 64);
  const key = clean(d.key, 120), email = okEmail(key) ? key.toLowerCase() : '', phone = email ? '' : normPhone(key);
  if (!token && !email && !phone) return { ok: false, error: 'invalid' };

  const sh = sheet(SUBS), now = stamp();
  const rows = sh.getDataRange().getValues();
  let n = 0;
  for (let r = 1; r < rows.length; r++) {
    const row = rows[r];
    const hit = token ? row[C['מזהה']] === token
      : email ? String(row[C['מייל']]).toLowerCase() === email
      : normPhone(row[C['טלפון']]) === phone;
    if (!hit) continue;
    n++;
    if (row[C['סטטוס']] !== GONE) {
      sh.getRange(r + 1, C['סטטוס'] + 1, 1, 2).setValues([[GONE, now]]);
      sh.getRange(r + 1, C['עודכן'] + 1).setValue(now);
    }
    record(now, row[C['מייל']], row[C['טלפון']], row[C['שם פרטי']] + ' ' + row[C['שם משפחה']], token ? 'קישור במייל' : 'טופס באתר', 'הוסר');
  }
  // not on this list (e.g. someone who got the alumni mailing): still keep the request, so the sender can exclude them
  if (!n) record(now, email, phone, '', token ? 'קישור במייל' : 'טופס באתר', token ? 'קישור לא מוכר' : 'לא ברשימה – לשמור כבקשת הסרה');
  log('הסרה', n ? 'הוסר' : 'לא נמצא', email || phone || 'קישור');
  return token ? { ok: true, found: n > 0 } : { ok: true };
}

function record(when, email, phone, name, how, result) {
  sheet(REMOVED).appendRow([when, email, phone, name, how, result].map(safe));
}

// ------------------------------------------------------------------ helpers
function clean(s, max) { return String(s == null ? '' : s).replace(/[\u0000-\u001f\u007f]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, max || 200); }
function okEmail(s) { return /^[^\s@]+@[^\s@.]+(\.[^\s@.]+)*\.[a-z]{2,}$/i.test(s); }
function normPhone(s) {
  let d = String(s == null ? '' : s).replace(/\D/g, '');
  if (d.indexOf('972') === 0) d = '0' + d.slice(3);
  if (!/^0\d{8,9}$/.test(d)) return '';
  return d.length === 10 ? d.slice(0, 3) + '-' + d.slice(3) : d.slice(0, 2) + '-' + d.slice(2);
}
// text that a spreadsheet would read as a formula is stored as plain text
function safe(x) { return typeof x === 'string' && /^[=+\-@]/.test(x) ? "'" + x : x; }
function stamp() { return Utilities.formatDate(new Date(), TZ, 'dd/MM/yyyy HH:mm'); }
function log(what, result, who) { sheet(LOG).appendRow([stamp(), what, result, who].map(safe)); }

function sheet(name) {
  const ss = SpreadsheetApp.getActive();
  return ss.getSheetByName(name) || setup().getSheetByName(name);
}

// ------------------------------------------------------------------ one-time setup (safe to run again)
function setup() {
  const ss = SpreadsheetApp.getActive();
  ss.setSpreadsheetTimeZone(TZ);
  const make = (name, head, widths) => {
    let sh = ss.getSheetByName(name);
    if (!sh) sh = ss.insertSheet(name);
    sh.setRightToLeft(true);
    if (head) {
      sh.getRange(1, 1, 1, head.length).setValues([head]).setFontWeight('bold').setBackground('#2a2631').setFontColor('#f3e8d2');
      sh.setFrozenRows(1);
      sh.getRange('A:' + col(head.length)).setNumberFormat('@');      // keep phones, zips and dates as typed
      (widths || []).forEach((w, i) => { if (w) sh.setColumnWidth(i + 1, w); });
    }
    return sh;
  };
  make(SUBS, HEAD, [120, 120, 90, 100, 200, 110, 60, 60, 170, 100, 70, 130, 80, 110, 60, 120, 330, 80, 170]);
  make(REMOVED, ['תאריך', 'מייל', 'טלפון', 'שם', 'דרך', 'תוצאה'], [120, 200, 110, 140, 110, 230]);
  make(LOG, ['תאריך', 'פעולה', 'תוצאה', 'מי'], [120, 90, 260, 200]);

  const q = (cols, where) => `=QUERY('${SUBS}'!A:S, "select ${cols} where ${where} and O = '${ACTIVE}'", 1)`;
  const v1 = make(VIEW_MAIL); v1.clear(); v1.getRange('A1').setFormula(q('C, D, E, Q', `G = '${YES}'`));
  const v2 = make(VIEW_PRINT); v2.clear(); v2.getRange('A1').setFormula(q('C, D, I, J, K, F, S', `H = '${YES}'`));
  [v1, v2].forEach(sh => sh.getRange(1, 1, 1, 7).setFontWeight('bold'));

  const first = ss.getSheets()[0];
  if (first.getName() !== SUBS && first.getLastRow() === 0 && /^(Sheet|גיליון)\s*1$/.test(first.getName())) ss.deleteSheet(first);
  ss.setActiveSheet(ss.getSheetByName(SUBS));
  return ss;
}

function col(n) { let s = ''; while (n > 0) { const m = (n - 1) % 26; s = String.fromCharCode(65 + m) + s; n = Math.floor((n - 1) / 26); } return s; }
