"""Make the alumni email for the latest issue: an HTML email (inline styles, works when pasted into Gmail or loaded
into a mailing tool), plus a plain-text version and a WhatsApp version.

    python tools/make_email.py "<message .docx>" "<output folder>" [campaign]

The .docx holds the message as written by the yeshiva: first paragraph = greeting, a paragraph with "להירשם" = the
signup line, everything else = body. The wording is kept as is. campaign defaults to email-<holiday id>, and is
added to the signup link (?src=) so the sheet shows where people came from.

Made after the issue's print deadline (issues.json → print_until), the issue is no longer sent in print, so the
signup line and block invite to the next issue instead ("את החוברת" in the signup line becomes "את הגיליון הבא").
"""
import datetime, html, json, os, re, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = json.load(open(os.path.join(ROOT, 'data', 'site.json'), encoding='utf-8'))
ISS = sorted(json.load(open(os.path.join(ROOT, 'data', 'issues.json'), encoding='utf-8'))['issues'], key=lambda x: -x.get('order', 0))
L = [i for i in ISS if i['kind'] == 'reader'][0]
URL = S['site_url'].rstrip('/')
e = lambda s: html.escape(str(s), quote=True)
HEB_NUM = 'א ב ג ד ה ו ז ח ט י'.split()
PU = L.get('print_until', '')
PRINT_OVER = bool(PU) and datetime.datetime.now(datetime.timezone.utc) >= datetime.datetime.fromisoformat(PU)

docx, out_dir = sys.argv[1], sys.argv[2]
camp = sys.argv[3] if len(sys.argv) > 3 else 'email-' + L['id'].split('-')[0]

# ---------------------------------------------------------------- the message
x = zipfile.ZipFile(docx).read('word/document.xml').decode('utf-8')
paras = [html.unescape(''.join(re.findall(r'<w:t[^>]*>([^<]*)</w:t>', p))).strip() for p in re.findall(r'<w:p[ >].*?</w:p>', x, re.S)]
paras = [p for p in paras if p]
greet, rest = paras[0], paras[1:]
join_line = next((p for p in rest if 'להירשם' in p), '')
body = [p for p in rest if p != join_line]
if PRINT_OVER:
    join_line = join_line.replace('את החוברת', 'את הגיליון הבא') if 'את החוברת' in join_line else 'הרוצה לקבל את הגיליון הבא לביתו מוזמן להירשם כאן'
JOIN_HEAD = 'הגיליון הבא – עד הבית' if PRINT_OVER else 'החוברת המודפסת – עד הבית'
JOIN_MORE = 'אפשר להירשם גם לקבלה במייל. ללא עלות.' if PRINT_OVER else 'אפשר להירשם גם לקבלת הגיליונות הבאים במייל. ללא עלות.'

iss = f'{L["holiday"]} {L["year"]}'
READ = f'{URL}/issues/{L["id"]}/'
PDF = READ + L['pdf']
SIGNUP = f'{URL}/signup/?src={camp}'
UNSUB = f'{URL}/unsubscribe/'
IMG = f'{URL}/issues/{L["id"]}/og.jpg'
c = S['contact']

texts = json.load(open(os.path.join(ROOT, 'data', 'text', f'{L["id"]}.json'), encoding='utf-8'))['articles']
arts = []
for n, a in enumerate(L['articles']):
    t = texts[n] if n < len(texts) else {}
    link = f'{READ}read/{t["slug"]}/' if t.get('checked') else f'{READ}#p={a["start"]}'
    arts.append((HEB_NUM[n], a['title'], a['author'], link))

SERIF = "'Frank Ruhl Libre','David Libre',David,Georgia,'Times New Roman',serif"
SANS = "Arial,'Helvetica Neue',Helvetica,sans-serif"
INK, GOLD, PAPER, CARD, MUTED = '#2a2631', '#8e6b2e', '#efe7d8', '#fbf7ef', '#7a7166'


def button(href, label, bg, fg):
    return (f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" align="center" class="btn"><tr>'
            f'<td align="center" bgcolor="{bg}" style="border-radius:999px;background:{bg};">'
            f'<a href="{href}" style="display:inline-block;padding:14px 38px;font-family:{SANS};font-size:17px;font-weight:bold;'
            f'line-height:1.2;color:{fg};text-decoration:none;border-radius:999px;">{label}</a></td></tr></table>')


join_html = e(join_line)
if join_line.endswith('כאן'):
    join_html = e(join_line[:-3]) + f'<a href="{SIGNUP}" style="color:#e6cd99;">כאן</a>'
rows = ''.join(
    f'<tr><td width="26" valign="top" style="padding:9px 0;font-family:{SERIF};font-size:17px;font-weight:bold;color:{GOLD};">{n}</td>'
    f'<td valign="top" style="padding:9px 0;border-bottom:1px solid #e7dcc7;font-family:{SANS};font-size:16px;line-height:1.45;">'
    f'<a href="{link}" style="color:{INK};text-decoration:none;font-weight:bold;">{e(t)}</a><br>'
    f'<span style="color:{MUTED};font-size:14.5px;">{e(au)}</span></td></tr>' for n, t, au, link in arts)
body_html = ''.join(f'<p style="margin:0 0 14px;">{e(p)}</p>' for p in body)
pre = f'{S["name"]} – {iss}: לקריאה בחוברת, ולהרשמה לקבלת {"הגיליון הבא" if PRINT_OVER else "החוברת"} הביתה.'

page = f'''<!doctype html>
<html lang="he" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="x-apple-disable-message-reformatting">
<title>{e(S["name"])} – {e(iss)}</title>
<style>
  body {{ margin:0; padding:0; background:{PAPER}; }}
  @media (max-width:620px) {{
    .px {{ padding-left:22px !important; padding-right:22px !important; }}
    .h1 {{ font-size:26px !important; }}
  }}
</style>
</head>
<body dir="rtl" style="margin:0;padding:0;background:{PAPER};">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;color:transparent;">{e(pre)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" dir="rtl" style="background:{PAPER};">
<tr><td align="center" style="padding:24px 10px 30px;">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" dir="rtl" style="width:100%;max-width:600px;background:{CARD};border:1px solid #e3d7c0;border-radius:16px;">
  <tr><td class="px" dir="rtl" style="padding:16px 40px 8px;font-family:{SANS};font-size:12px;color:{GOLD};text-align:right;">בס״ד</td></tr>
  <tr><td style="padding:0;"><a href="{READ}"><img src="{IMG}" width="600" alt="{e(S["name"])} – קובץ מאמרים לימי {e(L["holiday"])} {e(L["year"])}, מבית ישיבת הגולן" style="display:block;width:100%;max-width:600px;height:auto;border:0;"></a></td></tr>
  <tr><td class="px" dir="rtl" style="padding:30px 44px 8px;text-align:right;font-family:{SANS};font-size:17px;line-height:1.7;color:{INK};">
    <h1 class="h1" style="margin:0 0 14px;font-family:{SERIF};font-size:30px;line-height:1.25;font-weight:bold;color:{INK};">{e(greet)}</h1>
    {body_html}
  </td></tr>
  <tr><td style="padding:8px 30px 6px;">{button(READ, "לקריאת החוברת", INK, "#f8f1e2")}</td></tr>
  <tr><td align="center" style="padding:6px 30px 26px;font-family:{SANS};font-size:14.5px;color:{MUTED};">
    או <a href="{PDF}" style="color:{GOLD};">להורדת הקובץ (PDF)</a></td></tr>
  <tr><td class="px" dir="rtl" style="padding:0 44px 26px;">
    <p style="margin:0 0 4px;font-family:{SERIF};font-size:20px;font-weight:bold;color:{INK};text-align:right;">בגיליון</p>
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" dir="rtl">{rows}</table>
  </td></tr>
  <tr><td class="px" style="padding:0 30px 30px;">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" dir="rtl" style="background:{INK};border-radius:14px;">
      <tr><td dir="rtl" style="padding:26px 26px 28px;text-align:center;font-family:{SANS};">
        <p style="margin:0 0 6px;font-family:{SERIF};font-size:23px;font-weight:bold;line-height:1.3;color:#f8f1e2;">{JOIN_HEAD}</p>
        <p style="margin:0 0 18px;font-size:16px;line-height:1.6;color:#d9ccb3;">{join_html}.<br>{JOIN_MORE}</p>
        {button(SIGNUP, "להרשמה", "#d8bd86", INK)}
      </td></tr>
    </table>
  </td></tr>
  <tr><td class="px" dir="rtl" style="padding:0 44px 30px;text-align:right;font-family:{SANS};font-size:17px;line-height:1.6;color:{INK};">
    חג אורים שמח!<br><span style="font-family:{SERIF};font-weight:bold;font-size:18px;">ישיבת הגולן</span>
  </td></tr>
</table>
<table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" dir="rtl" style="width:100%;max-width:600px;">
  <tr><td dir="rtl" style="padding:18px 20px 0;text-align:center;font-family:{SANS};font-size:12.5px;line-height:1.7;color:{MUTED};">
    {e(S["publisher"])}<br>
    טל׳ <a href="tel:{c["phone"].replace("-", "")}" style="color:{MUTED};">{c["phone"]}</a> · <a href="mailto:{c["email"]}" style="color:{MUTED};">{c["email"]}</a><br>
    לא רוצים לקבל מאיתנו מיילים? <a href="{UNSUB}" style="color:{MUTED};">להסרה מרשימת התפוצה</a>, או השיבו למייל זה במילה ״הסר״.
  </td></tr>
</table>
</td></tr>
</table>
</body>
</html>
'''

txt_list = '\n'.join(f'• {t} – {au}' for _, t, au, _ in arts)
plain = f'''בס״ד

{greet}

{chr(10).join(body)}

לקריאת החוברת:
{READ}

להורדת הקובץ (PDF):
{PDF}

בגיליון:
{txt_list}

{join_line}:
{SIGNUP}
({JOIN_MORE})

חג אורים שמח!
ישיבת הגולן

—
{S["publisher"]} · טל׳ {c["phone"]} · {c["email"]}
להסרה מרשימת התפוצה: {UNSUB}
או השיבו למייל זה במילה ״הסר״.
'''
wa = f'''בס״ד

*{greet}*

{chr(10).join(body)}

לקריאת החוברת:
{READ}

{join_line}:
{URL}/signup/?src=whatsapp-{camp.split("-", 1)[-1]}

חג אורים שמח!
ישיבת הגולן
'''
subjects = [f'{S["name"]} – גיליון {iss} מישיבת הגולן', f'{"לכבוד" if PRINT_OVER else "לקראת"} {L["holiday"]}: {S["name"]}, קובץ מאמרים מרבני ישיבת הגולן']

os.makedirs(out_dir, exist_ok=True)
open(os.path.join(out_dir, 'מייל לבוגרים.html'), 'w', encoding='utf-8', newline='\n').write(page)
open(os.path.join(out_dir, 'מייל לבוגרים - טקסט.txt'), 'w', encoding='utf-8', newline='\n').write(
    '══════════ שורת נושא (לבחירה) ══════════\n\n' + '\n'.join(subjects) +
    '\n\n\n══════════ גרסת טקסט (למי שאין לו HTML) ══════════\n\n' + plain +
    '\n\n══════════ הודעת ווטסאפ ══════════\n\n' + wa)
print('wrote', out_dir, '| signup link:', SIGNUP)
