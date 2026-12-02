/**
 * זמן ועט – removes people who reply "הסר" to a mailing. Lives next to Code.gs in the same Apps Script project
 * and uses its helpers (sheet, record, log, stamp, C, SUBS, GONE).
 *
 * Turn on once: run installReplyCheck() (asks for Gmail permission). It then runs checkReplies() every 10 minutes.
 * Turn off: run stopReplyCheck().
 *
 * What it does with each new message in the inbox that answers a זמן ועט mailing:
 *   - a short reply asking to be removed ("הסר", "הסירו אותי", "unsubscribe"…) → the sender is marked הוסר in נרשמים,
 *     the request is recorded in הסרות (דרך: תשובה במייל), and the thread gets the label "זמן ועט/הוסר".
 *     Someone not on the list is still recorded in הסרות, so the sender can leave them out of other mailings.
 *   - a reply that mentions removal but is not clear (long, or with a negation) → label "זמן ועט/לבדיקה", for a person.
 *   - anything else is left alone.
 * Only the new text of a reply counts: the quoted original contains the words "השיבו במילה ״הסר״" itself.
 */

const LABEL_ROOT = 'זמן ועט', LABEL_DONE = 'זמן ועט/הוסר', LABEL_CHECK = 'זמן ועט/לבדיקה';
const REPLY_VIA = 'תשובה במייל';

function installReplyCheck() {
  stopReplyCheck();
  ScriptApp.newTrigger('checkReplies').timeBased().everyMinutes(10).create();
  [LABEL_ROOT, LABEL_DONE, LABEL_CHECK].forEach(gmailLabel);
  checkReplies();
  log('מערכת', 'בדיקת תשובות "הסר" הופעלה (כל 10 דקות)', '');
}

function stopReplyCheck() {
  ScriptApp.getProjectTriggers().filter(t => t.getHandlerFunction() === 'checkReplies').forEach(t => ScriptApp.deleteTrigger(t));
}

function checkReplies() {
  const props = PropertiesService.getScriptProperties();
  const st = JSON.parse(props.getProperty('replies') || '{}');
  const now = Date.now(), HOUR = 3600 * 1000;
  const from = (st.since || now - 48 * HOUR) - HOUR;          // an hour of overlap: Gmail search can lag a little
  const seen = new Set(st.seen || []), keep = [];
  const me = Session.getEffectiveUser().getEmail().toLowerCase();
  let removed = 0, flagged = 0;

  GmailApp.search('in:inbox after:' + Math.floor(from / 1000), 0, 100).forEach(th => {
    th.getMessages().forEach(m => {
      if (m.getDate().getTime() < from) return;
      const id = m.getId();
      keep.push(id);
      if (seen.has(id)) return;
      const r = judge(m, me);
      if (r.what === 'remove') {
        removeByReply(r.email, r.name);
        th.addLabel(gmailLabel(LABEL_DONE));
        removed++;
      } else if (r.what === 'check') {
        log('תשובה במייל', 'לבדיקה ידנית (תווית ' + LABEL_CHECK + ')', r.email);
        th.addLabel(gmailLabel(LABEL_CHECK));
        flagged++;
      }
    });
  });
  props.setProperty('replies', JSON.stringify({ since: now, seen: keep.slice(-400) }));
  return { removed: removed, flagged: flagged };
}

// one message → { what: 'skip' | 'none' | 'remove' | 'check', email, name }
function judge(m, me) {
  const from = String(m.getFrom() || '');
  const email = ((from.match(/<([^>]+)>/) || [0, from])[1] || '').trim().toLowerCase();
  const name = from.replace(/<[^>]*>/, '').replace(/["']/g, '').trim();
  if (!okEmail(email) || email === me || /mailer-daemon|postmaster|no-?reply/i.test(email)) return { what: 'skip' };
  const auto = String(m.getHeader('Auto-Submitted') || '').toLowerCase();
  if (auto && auto !== 'no') return { what: 'skip' };                      // out-of-office and other automatic replies
  const body = m.getPlainBody() || '';
  if (String(m.getSubject()).indexOf('זמן ועט') < 0 && body.indexOf('זמן ועט') < 0) return { what: 'skip' };
  return { what: classifyReply(replyText(body)), email: email, name: name === email ? '' : name };
}

// the part of a reply the person wrote: everything above the quoted original or a phone signature
function replyText(body) {
  const t = String(body).replace(/[‎‏‪-‮⁦-⁩]/g, '').replace(/\r/g, '');
  const cuts = [
    /^[ \t]*>/m,                                                     // quoted lines
    /^On\s[\s\S]{0,300}?wrote:[ \t]*$/m,                             // Gmail, English
    /^בתאריך\s[\s\S]{0,300}?:[ \t]*$/m,                              // Gmail, Hebrew
    /^-{2,}\s*(Original Message|Forwarded message|הודעה מקורית|הודעה שהועברה)/mi,
    /^(From|מאת|Sent|נשלח):\s/m,                                    // Outlook header block
    /^_{8,}/m,
    /^(Sent from my|Get Outlook for|נשלח מה|נשלח מ-|נשלח מטלפון)/mi  // phone signatures
  ];
  let end = t.length;
  cuts.forEach(re => { const x = re.exec(t); if (x && x.index < end) end = x.index; });
  return t.slice(0, end).trim();
}

const REMOVE_WORDS = /(^|[^א-ת])[וש]?(הסר|הסירו|הסירי|הסירוני|להסיר|להסירני|תסיר|תסירו|תסירי|הסרה|הוציאו|להוציא|תוציאו)(?=[^א-ת]|$)|\b(unsubscribe|remove me|remove)\b/i;
const NOT_WORDS = /(^|\s)(אל|לא)\s+(ת|ל)?(הסיר|הוציא|סיר)|don'?t|do not|לא\s+רוצה\s+להסיר/i;

// 'remove' = a clear, short request; 'check' = mentions removal but needs a person; 'none' = not about removal
function classifyReply(text) {
  if (!REMOVE_WORDS.test(text)) return 'none';
  if (/השיבו למייל זה/.test(text)) return 'check';                  // the quote was not cut off: don't guess
  if (text.length <= 80 && !NOT_WORDS.test(text)) return 'remove';
  return 'check';
}

function removeByReply(email, name) {
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    const sh = sheet(SUBS), now = stamp();
    const rows = sh.getDataRange().getValues();
    let n = 0;
    for (let r = 1; r < rows.length; r++) {
      const row = rows[r];
      if (String(row[C['מייל']]).toLowerCase() !== email) continue;
      n++;
      if (row[C['סטטוס']] !== GONE) {
        sh.getRange(r + 1, C['סטטוס'] + 1, 1, 2).setValues([[GONE, now]]);
        sh.getRange(r + 1, C['עודכן'] + 1).setValue(now);
      }
      record(now, row[C['מייל']], row[C['טלפון']], row[C['שם פרטי']] + ' ' + row[C['שם משפחה']], REPLY_VIA, 'הוסר');
    }
    if (!n) record(now, email, '', name, REPLY_VIA, 'לא ברשימה – לשמור כבקשת הסרה');
    log('הסרה', (n ? 'הוסר' : 'לא נמצא ברשימה') + ' (' + REPLY_VIA + ')', email);
    return n;
  } finally {
    lock.releaseLock();
  }
}

function gmailLabel(name) { return GmailApp.getUserLabelByName(name) || GmailApp.createLabel(name); }
