# -*- coding: utf-8 -*-
"""
Build the static site from data/site.json and data/issues.json:
  index.html                   home: the latest issue, its contents, the archive, about
  issues/<id>/index.html       the booklet reader of each issue that has page images ("kind": "reader")
  archive/<id>/index.html      a page for each earlier booklet kept in the Asif library ("kind": "archive")
  404.html, sitemap.xml, robots.txt
usage: python tools/build_site.py
"""
import os, json, html, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = json.load(open(os.path.join(ROOT, 'data', 'site.json'), encoding='utf-8'))
ISS = json.load(open(os.path.join(ROOT, 'data', 'issues.json'), encoding='utf-8'))['issues']
ISS.sort(key=lambda x: -x.get('order', 0))
READERS = [i for i in ISS if i['kind'] == 'reader']
LATEST = READERS[0] if READERS else None
URL = S['site_url'].rstrip('/')
SIGN = S.get('signup', {})
SIGN_EP = os.environ.get('ZV_SIGNUP_ENDPOINT') or SIGN.get('endpoint', '')   # env override = local testing only
SIGN_ON = bool(SIGN_EP)
WA_CHANNEL = SIGN.get('whatsapp_channel', '')
e = lambda s: html.escape(str(s), quote=True)

# The latest issue goes out in print until its print deadline (issues.json → print_until, decided for each issue, at
# the latest the holiday itself). From then on it is read on the site only, and every invitation to sign up is for the next issue.
PRINT_UNTIL = (LATEST or {}).get('print_until', '')
PRINT_OVER = bool(PRINT_UNTIL) and datetime.datetime.now(datetime.timezone.utc) >= datetime.datetime.fromisoformat(PRINT_UNTIL)


def phase(before, after, tag='span'):
    """Text that changes at the latest issue's print deadline. Built after that moment, only the 'after' text is
    written. Built before it, both are, and site.js swaps them at that moment, so the live site turns over by itself."""
    if not PRINT_UNTIL:
        return before
    if PRINT_OVER:
        return after
    u = e(PRINT_UNTIL)
    return f'<{tag} data-phase="before" data-until="{u}">{before}</{tag}><{tag} data-phase="after" data-until="{u}" hidden>{after}</{tag}>'
ACCENT = {'חנוכה': '#8e6b2e', 'פסח': '#7d3431', 'פורים': '#5d3d6e', 'ימי התשובה': '#2f4d6e', 'סוכות': '#4f6b3a',
          'שבועות': '#3f6b62', 'תשעה באב': '#4a4a52', 'יום העצמאות': '#2f5d8a'}
HEB_NUM = 'א ב ג ד ה ו ז ח ט י יא יב יג יד טו טז יז יח יט כ'.split()

ICON = {
    'back': '<path d="M9 6l6 6-6 6"/>',
    'next': '<path d="M15 6l-6 6 6 6"/>',
    'prev': '<path d="M9 6l6 6-6 6"/>',
    'toc': '<path d="M9 6h11M9 12h11M9 18h11"/><circle cx="4.5" cy="6" r="1"/><circle cx="4.5" cy="12" r="1"/><circle cx="4.5" cy="18" r="1"/>',
    'grid': '<rect x="4" y="4" width="6.5" height="6.5" rx="1"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="1"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1"/>',
    'book': '<path d="M12 6.5C10 5 7 4.5 3.5 5v13c3.5-.5 6.5 0 8.5 1.5 2-1.5 5-2 8.5-1.5V5C17 4.5 14 5 12 6.5z"/><path d="M12 6.5v13"/>',
    'scroll': '<rect x="6" y="3" width="12" height="8" rx="1"/><rect x="6" y="13" width="12" height="8" rx="1"/>',
    'download': '<path d="M12 4v11"/><path d="M7.5 10.5L12 15l4.5-4.5"/><path d="M4.5 19.5h15"/>',
    'share': '<circle cx="17.5" cy="5.5" r="2.5"/><circle cx="6.5" cy="12" r="2.5"/><circle cx="17.5" cy="18.5" r="2.5"/><path d="M8.7 10.8l6.6-4M8.7 13.2l6.6 4"/>',
    'full': '<path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5"/>',
    'zoom': '<circle cx="10.5" cy="10.5" r="6"/><path d="M15 15l5 5M8 10.5h5M10.5 8v5"/>',
    'close': '<path d="M6 6l12 12M18 6L6 18"/>',
    'ext': '<path d="M14 4h6v6M20 4l-9 9"/><path d="M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
    'minus': '<path d="M6 12h12"/>', 'plus': '<path d="M6 12h12M12 6v12"/>',
    'text': '<path d="M5 6h14M5 10h14M5 14h14M5 18h8"/>',
    'type': '<path d="M3.5 18.5L8.5 6l5 12.5M5.3 14h6.4"/><path d="M14.5 18.5l3-7.5 3 7.5M15.6 16h3.8"/>',
    'mail': '<rect x="3.5" y="5.5" width="17" height="13" rx="2"/><path d="M4.5 7l7.5 6 7.5-6"/>',
    'pkg': '<path d="M3.5 7.8L12 4l8.5 3.8v8.4L12 20l-8.5-3.8z"/><path d="M3.5 7.8L12 11.6l8.5-3.8M12 11.6V20"/><path d="M7.8 5.9l8.5 3.8"/>',
    'check': '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    'more': '<circle cx="5.5" cy="12" r="1.6" fill="currentColor"/><circle cx="12" cy="12" r="1.6" fill="currentColor"/><circle cx="18.5" cy="12" r="1.6" fill="currentColor"/>',
}


_VER = {}
def V(path):
    """Short content hash for cache-busting assets/<path>."""
    if path not in _VER:
        import hashlib
        _VER[path] = hashlib.md5(open(os.path.join(ROOT, 'assets', path), 'rb').read()).hexdigest()[:8]
    return _VER[path]


def icon(name, cls='i'):
    return (f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" '
            f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{ICON[name]}</svg>')


def head(title, desc, rel, og_img=None, og_url=None, extra_css=(), body_cls='', og_type='website',
         fonts=('FrankRuhlLibre-Regular', 'FrankRuhlLibre-Bold'), head_extra=''):
    og_img = og_img or (f'{URL}/issues/{LATEST["id"]}/og.jpg' if LATEST else '')
    og_url = og_url or URL + '/'
    css = ''.join(f'<link rel="stylesheet" href="{rel}assets/css/{c}?v={V("css/" + c)}">' for c in ('site.css',) + tuple(extra_css))
    pre = '\n'.join(f'<link rel="preload" href="{rel}assets/fonts/{f}.woff2" as="font" type="font/woff2" crossorigin>' for f in fonts)
    return f'''<!doctype html>
<html lang="he" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="theme-color" content="#2a2631">
<meta property="og:type" content="{og_type}">
<meta property="og:locale" content="he_IL">
<meta property="og:site_name" content="{e(S["name"])} – ישיבת הגולן">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(og_url)}">
<meta property="og:image" content="{e(og_img)}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="canonical" href="{e(og_url)}">
<link rel="icon" href="{rel}assets/img/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{rel}assets/img/apple-touch-icon.png">
{pre}
{css}{head_extra}
</head>
<body class="{body_cls}">
'''


def topbar(rel, current=''):
    nav = [('#issue', 'הגיליון'), ('#archive', 'ארכיון'), ('#about', 'אודות')]
    links = ''.join(f'<a href="{rel}{h}">{t}</a>' for h, t in nav)
    if SIGN_ON and current != 'signup':
        links += f'<a class="nav-join" href="{rel}signup/?src=nav">הרשמה</a>'
    return f'''<header class="topbar">
  <a class="brand" href="{rel or './'}"><span class="brand-mark">{e(S["name"])}</span><span class="brand-sub">ישיבת הגולן</span></a>
  <nav class="topnav" aria-label="ניווט ראשי">{links}</nav>
</header>
'''


def footer(rel):
    c = S['contact']; y = datetime.date.today().year
    return f'''<footer class="footer">
  <div class="foot-in">
    <div class="foot-brand"><span class="brand-mark">{e(S["name"])}</span><span>{e(S["tagline"])}</span></div>
    <div class="foot-meta">
      <p>{e(S["publisher"])}</p>
      <p><span>טל׳ <a href="tel:{c["phone"].replace("-", "")}" dir="ltr">{c["phone"]}</a></span> <span class="sep">·</span>
         <span>פקס <span dir="ltr">{c["fax"]}</span></span> <span class="sep">·</span>
         <a href="mailto:{c["email"]}" dir="ltr">{c["email"]}</a></p>
      <p class="foot-links">{f'<a href="{rel}signup/?src=footer">הרשמה לקבלת זמן ועט</a> <span class="sep">·</span> ' if SIGN_ON else ''}<a href="{rel}privacy/">מדיניות פרטיות</a>{f' <span class="sep">·</span> <a href="{rel}unsubscribe/">הסרה מרשימת התפוצה</a>' if SIGN_ON else ''}</p>
      <p class="small">כל הזכויות שמורות לישיבת הגולן © {y}</p>
    </div>
  </div>
</footer>
<script src="{rel}assets/js/site.js?v={V("js/site.js")}" defer></script>
</body>
</html>
'''


def tcover(i, big=False):
    """a typographic cover for an earlier booklet that has no picture here"""
    acc = ACCENT.get(i['holiday'], '#6b5a3a')
    return f'''<span class="tcover{' big' if big else ''}" style="--accent:{acc}">
  <span class="tc-series">{e(i["series"])} · {e(i["number"])}</span>
  <span class="tc-title">{e(i["title"])}</span>
  <span class="tc-orn" aria-hidden="true"><i></i><b></b><i></i></span>
  <span class="tc-hol">{e(i.get("subtitle") or i["holiday"])}</span>
  <span class="tc-foot">ישיבת הגולן · {e(i["year"])}</span>
</span>'''


def exists(*p):
    return os.path.exists(os.path.join(ROOT, *p))


# ------------------------------------------------------------------------------------------------- home
def build_home():
    L = LATEST
    parts = [head(f'{S["name"]} – {S["tagline"]}',
                  f'{S["tagline"]}. ' + (f'הגיליון החדש: {L["holiday"]} {L["year"]} – לקריאה בדפדוף, להורדה ולשיתוף.' if L else ''),
                  '', body_cls='home'), '<a class="skip" href="#main">דילוג לתוכן</a>\n', topbar('')]
    parts.append('<main id="main">\n')
    if L:
        lid = L['id']; reader = f'issues/{lid}/'
        if exists('issues', lid, 'hero-1100.webp'):
            art = (f'<img src="issues/{lid}/hero-1100.webp" srcset="issues/{lid}/hero-640.webp 640w, issues/{lid}/hero-1100.webp 1100w" '
                   f'sizes="(max-width: 860px) 78vw, 480px" width="1096" height="1312" alt="שלושה עותקים של חוברת {e(L["title"])} – {e(L["holiday"])} {e(L["year"])}" fetchpriority="high">')
        else:
            art = f'<span class="cover3d"><img src="issues/{lid}/pages/m/000.webp" alt="כריכת {e(L["title"])} – {e(L["holiday"])} {e(L["year"])}"></span>'
        parts.append(f'''<section class="hero">
  <div class="hero-glow" aria-hidden="true"></div>
  <div class="hero-text">
    <p class="kicker"><span class="badge">גיליון חדש</span><span>{e(L["holiday"])} {e(L["year"])}</span></p>
    <h1 class="title">{e(S["name"])}</h1>
    <p class="tagline">{e(L["subtitle"])}</p>
    <p class="from"><span>מבית ישיבת הגולן</span></p>
  </div>
  <div class="hero-body">
    <p class="lead">{e(L.get("intro", ""))}</p>
    <div class="actions">
      <a class="btn primary" href="{reader}">{icon("book")}<span>לקריאה בחוברת</span></a>
      <a class="btn" href="{reader}{L["pdf"]}" download="{e(L["pdf_download"])}">{icon("download")}<span>הורדת PDF</span></a>
      <button class="btn ghost" type="button" data-share data-title="{e(L["title"])} – {e(L["subtitle"])} {e(L["year"])}" data-url="{URL}/{reader}">{icon("share")}<span>שיתוף</span></button>
    </div>
  </div>
  <a class="hero-art" href="{reader}" aria-label="לקריאה בחוברת">{art}</a>
</section>
''')
        rows = []
        texts = text_links(L)
        for n, a in enumerate(L['articles']):
            tx = (f'\n      <a class="tx" href="{reader}{texts[n]}" aria-label="{e(a["title"])} – במצב קריאה">{icon("text", "i sm")}<span>מצב קריאה</span></a>'
                  if texts[n] else '')
            rows.append(f'''    <li{' class="has-tx"' if tx else ''}><a class="row" href="{reader}#p={a["start"]}">
      <span class="n">{HEB_NUM[n]}</span>
      <span class="t"><strong>{e(a["title"])}</strong><em>{e(a["sub"])}</em></span>
      <span class="a">{e(a["author"])}</span>
      <span class="p"><span class="sr">עמוד </span>{a["start"]}</span>
    </a>{tx}</li>''')
        cred = ' <span class="sep">·</span> '.join(f'{e(k)}: {e(v)}' for k, v in L.get('credits', []))
        parts.append(f'''<section id="issue" class="issue">
  <div class="sec-head"><h2>בגיליון {e(L["holiday"])} {e(L["year"])}</h2><span class="rule" aria-hidden="true"></span></div>
  <ol class="toc">
{chr(10).join(rows)}
  </ol>
  <p class="credits">{cred}</p>
</section>
''')
        if SIGN_ON:
            parts.append(f'''<section class="joinband" aria-labelledby="joinbandH">
  <div class="jb-in">
    <span class="jb-icons" aria-hidden="true">{icon("mail")}{icon("pkg")}</span>
    <div class="jb-text"><h2 id="joinbandH">{phase('לקבל את זמן ועט', 'לקבל את הגיליון הבא')}</h2><p>{phase('כל גיליון חדש במייל, או החוברת המודפסת עד הבית. ללא עלות.', 'במייל, או החוברת המודפסת עד הבית. ללא עלות.')}</p></div>
    <a class="btn primary" href="signup/?src=home"><span>להרשמה</span></a>
  </div>
</section>
''')
    # archive shelf
    cards = []
    for i in ISS:
        if i['kind'] == 'reader':
            cards.append(f'''    <li><a class="shelf-item" href="issues/{i["id"]}/">
      <span class="cover-img"><img src="issues/{i["id"]}/pages/m/000.webp" alt="" loading="lazy" width="700" height="{round(700 / i["ratio"])}"></span>
      <span class="cap"><strong>{e(i["title"])}</strong><span>{e(i["holiday"])} {e(i["year"])}</span><em>לקריאה בדפדוף</em></span>
    </a></li>''')
        else:
            cards.append(f'''    <li><a class="shelf-item" href="archive/{i["id"]}/">
      {tcover(i)}
      <span class="cap"><strong>{e(i["title"])}</strong><span>{e(i["holiday"])} {e(i["year"])}</span><em>{len(i["articles"])} מאמרים · בספריית אסיף</em></span>
    </a></li>''')
    parts.append(f'''<section id="archive" class="archive">
  <div class="sec-head"><h2>קובצי המועדים</h2><span class="rule" aria-hidden="true"></span></div>
  <p class="note">{e(S["archive_note"])}</p>
  <ul class="shelf">
{chr(10).join(cards)}
  </ul>
  <p class="more"><a href="{e(S["asif_all"])}" target="_blank" rel="noopener">לכל גיליונות ״קול ברמה״ בספריית אסיף {icon("ext", "i sm")}</a></p>
</section>
''')
    about = ''.join(f'<p>{e(p)}</p>' for p in S['about'])
    parts.append(f'''<section id="about" class="about">
  <div class="sec-head"><h2>אודות</h2><span class="rule" aria-hidden="true"></span></div>
  <div class="about-body">{about}</div>
</section>
</main>
''')
    parts.append(footer(''))
    return ''.join(parts)


# ------------------------------------------------------------------------------------------------- reader
def build_reader(i):
    rel = '../../'
    url = f'{URL}/issues/{i["id"]}/'
    title = f'{i["title"]} – {i["subtitle"]} {i["year"]}'
    desc = f'{i["subtitle"]} {i["year"]}, מבית ישיבת הגולן: ' + ' · '.join(f'{a["title"]} ({a["author"]})' for a in i['articles'])
    data = {k: i[k] for k in ('id', 'title', 'subtitle', 'holiday', 'year', 'pages', 'ratio', 'pdf', 'pdf_download',
                              'articles', 'front_pages')}
    data['url'] = url; data['home'] = rel; data['site'] = S['name']
    texts = text_links(i)
    data['articles'] = [{**a, 'text': t} for a, t in zip(i['articles'], texts)]
    first_text = next((t for t in texts if t), '')
    toc = [f'<li><button type="button" data-go="0"><span class="t">כריכה</span></button></li>']
    toc += [f'<li><button type="button" data-go="{p}"><span class="t">{e(t)}</span><span class="p">{p}</span></button></li>'
            for p, t in i.get('front_pages', [])]
    toc += [f'<li class="art"><button type="button" data-go="{a["start"]}"><span class="t"><strong>{e(a["title"])}</strong>'
            f'<em>{e(a["author"])}</em></span><span class="p">{a["start"]}</span></button>'
            + (f'<a class="tx" href="{t}" aria-label="{e(a["title"])} – במצב קריאה">{icon("text", "i sm")}<span>מצב קריאה</span></a>' if t else '')
            + '</li>' for a, t in zip(i['articles'], texts)]
    toc += [f'<li><button type="button" data-go="{i["pages"] + 1}"><span class="t">כריכה אחורית</span></button></li>']
    nos = ''.join(f'<li>{e(a["title"])} – {e(a["author"])} (עמ׳ {a["start"]})</li>' for a in i['articles'])
    return head(title, desc, rel, og_img=f'{url}og.jpg', og_url=url, extra_css=('reader.css',), body_cls='reader-page') + f'''<div class="reader" id="reader">
  <header class="rbar">
    <div class="rb-start">
      <a class="rb-home" href="{rel}" aria-label="לדף הבית של {e(S["name"])}">{icon("back")}<span>{e(S["name"])}</span></a>
      <div class="rb-title"><strong>{e(i["holiday"])} {e(i["year"])}</strong><span>{e(i["subtitle"])}</span></div>
    </div>
    {f"""<div class="rb-switch" role="group" aria-label="אופן הקריאה">
      <span class="on" aria-current="page">{icon("book", "i sm")}<span>חוברת</span></span>
      <a data-act="text" href="{first_text}">{icon("text", "i sm")}<span>מצב קריאה</span></a>
    </div>""" if first_text else '<span></span>'}
    <div class="rb-tools">
      <button type="button" data-act="toc">{icon("toc")}<span>תוכן</span></button>
      <button type="button" data-act="menu" aria-label="עוד אפשרויות" aria-haspopup="true" aria-expanded="false" aria-controls="moreMenu">{icon("more")}<span>עוד</span></button>
    </div>
    <div class="rmenu" id="moreMenu" hidden>
      <button type="button" data-act="share">{icon("share")}<span>שיתוף</span></button>
      <a data-act="pdf" href="{i["pdf"]}" download="{e(i["pdf_download"])}">{icon("download")}<span>הורדת החוברת (PDF)</span></a>
      <button type="button" data-act="grid">{icon("grid")}<span>כל העמודים</span></button>
      <button type="button" data-act="mode">{icon("scroll", "i m-scroll")}{icon("book", "i m-flip")}<span class="m-scroll">העמודים זה מתחת לזה</span><span class="m-flip">חזרה לדפדוף</span></button>
      <button type="button" data-act="full">{icon("full")}<span>מסך מלא</span></button>
    </div>
  </header>
  <main class="stage" id="stage" aria-label="החוברת">
    <div class="book-wrap" id="bookWrap"><div class="book" id="book"></div></div>
    <div class="scroller" id="scroller" hidden></div>
    <div class="hint" id="hint" hidden>גררו את פינת הדף או השתמשו בחצים כדי לדפדף</div>
    <noscript><div class="noscript"><p>לקריאה בדפדוף יש להפעיל JavaScript. אפשר גם <a href="{i["pdf"]}">להוריד את החוברת כקובץ PDF</a>.</p><ol>{nos}</ol></div></noscript>
  </main>
  <footer class="rnav">
    <button type="button" class="nav-btn" data-act="prev" aria-label="העמוד הקודם">{icon("prev")}</button>
    <div class="nav-mid">
      <span class="plabel" id="plabel" aria-live="polite">כריכה</span>
      <input type="range" id="slider" dir="rtl" min="0" max="{i["pages"] + 1}" value="0" aria-label="מעבר לעמוד">
    </div>
    <button type="button" class="nav-btn" data-act="next" aria-label="העמוד הבא">{icon("next")}</button>
  </footer>
  <aside class="drawer" id="tocDrawer" aria-label="תוכן העניינים" hidden>
    <div class="drawer-head"><h2>תוכן העניינים</h2><button type="button" data-act="close" aria-label="סגירה">{icon("close")}</button></div>
    <ol class="dtoc">{''.join(toc)}</ol>
    <div class="drawer-foot"><a href="{i["pdf"]}" download="{e(i["pdf_download"])}">{icon("download")}<span>הורדת החוברת (PDF)</span></a></div>
  </aside>
  <div class="overlay" id="gridOverlay" hidden>
    <div class="ov-head"><h2>כל העמודים</h2><button type="button" data-act="close" aria-label="סגירה">{icon("close")}</button></div>
    <div class="thumbs" id="thumbs"></div>
  </div>
  <div class="lightbox" id="zoom" hidden>
    <div class="lb-bar">
      <button type="button" data-zoom="prev" aria-label="העמוד הקודם">{icon("prev")}</button>
      <span class="lb-label" id="zoomLabel"></span>
      <button type="button" data-zoom="next" aria-label="העמוד הבא">{icon("next")}</button>
      <span class="lb-gap"></span>
      <button type="button" data-zoom="out" aria-label="הקטנה">{icon("minus")}</button>
      <button type="button" data-zoom="in" aria-label="הגדלה">{icon("plus")}</button>
      <button type="button" data-zoom="close" aria-label="סגירה">{icon("close")}</button>
    </div>
    <div class="lb-scroll" id="zoomScroll"><img id="zoomImg" alt=""></div>
  </div>
  <div class="toast" id="toast" role="status" hidden></div>
</div>
<script type="application/json" id="issue-data">{json.dumps(data, ensure_ascii=False)}</script>
<script src="{rel}assets/js/site.js?v={V("js/site.js")}" defer></script>
<script src="{rel}assets/js/reader.js?v={V("js/reader.js")}" defer></script>
</body>
</html>
'''


# ------------------------------------------------------------------------------------------------- archive page
def build_archive(i):
    rel = '../../'
    url = f'{URL}/archive/{i["id"]}/'
    title = f'{i["series"]} {i["number"]} – {i["title"]} ({i["holiday"]} {i["year"]})'
    desc = f'קובץ מאמרים ל{i["holiday"]} מבית ישיבת הגולן, {i["year"]}. {len(i["articles"])} מאמרים, לקריאה בספריית אסיף.'
    rows = []
    for a in i['articles']:
        pg = f'<span class="p">עמ׳ <bdi dir="ltr">{e(a["pages"])}</bdi></span>' if a.get('pages') else ''
        rows.append(f'''    <li><a href="{e(a["url"])}" target="_blank" rel="noopener">
      <span class="t"><strong>{e(a["title"])}</strong><em>{e(a["author"])}</em></span>{pg}
      <span class="go">{icon("ext", "i sm")}</span>
    </a></li>''')
    return head(title, desc, rel, og_url=url, body_cls='archive-page') + '<a class="skip" href="#main">דילוג לתוכן</a>\n' + topbar(rel) + f'''<main id="main" class="arch">
  <nav class="crumbs" aria-label="מיקום"><a href="{rel}">{e(S["name"])}</a> <span>›</span> <a href="{rel}#archive">קובצי המועדים</a> <span>›</span> <span>{e(i["series"])} {e(i["number"])}</span></nav>
  <div class="arch-grid">
    <div class="arch-cover">{tcover(i, big=True)}</div>
    <div class="arch-body">
      <p class="kicker"><span>{e(i["series"])} {e(i["number"])}</span><span>{e(i["holiday"])} {e(i["year"])}</span></p>
      <h1>{e(i["title"])}</h1>
      {f'<p class="tagline">{e(i["subtitle"])}</p>' if i.get('subtitle') else ''}
      <p class="lead">הקובץ ראה אור בסדרת ״{e(i["series"])}״ של ישיבת הגולן, והוא שמור בספריית אסיף. כל מאמר נפתח שם כקובץ PDF.</p>
      <div class="actions"><a class="btn primary" href="{e(i["asif"])}" target="_blank" rel="noopener">{icon("ext")}<span>לקובץ המלא בספריית אסיף</span></a></div>
      <h2 class="list-h">המאמרים בקובץ</h2>
      <ol class="alist">
{chr(10).join(rows)}
      </ol>
      <p class="arch-back"><a href="{rel}#archive">{icon("back", "i sm")}<span>לכל קובצי המועדים</span></a></p>
    </div>
  </div>
</main>
''' + footer(rel)


# ------------------------------------------------------------------------------------------------- text reading pages
def load_texts(i):
    """data/text/<id>.json: the live text of the issue's articles, in the same order. Only articles marked "checked"
    (compared word for word with the printed booklet) get a text page."""
    p = os.path.join(ROOT, 'data', 'text', f'{i["id"]}.json')
    if not os.path.exists(p): return []
    T = json.load(open(p, encoding='utf-8'))['articles']
    assert len(T) == len(i['articles']), ('text and issue disagree on the number of articles', i['id'])
    for t, a in zip(T, i['articles']):
        assert t['title'].strip() == a['title'].strip(), ('article order differs', t['title'], a['title'])
    return T


def text_links(i):
    """for each article of an issue: its text page, relative to the issue's folder ('' when it has none)"""
    return [f'read/{t["slug"]}/' if t.get('checked') else '' for t in load_texts(i)] or [''] * len(i['articles'])


THEME_JS ='''<script>(function(){try{var s=JSON.parse(localStorage.getItem('zv-text')||'{}'),d=document.documentElement;
if(s.theme)d.dataset.theme=s.theme;if(s.font)d.dataset.font=s.font;if(s.size!=null)d.style.setProperty('--fz',[.84,.92,1,1.09,1.18,1.3][s.size]||1);}catch(e){}})();</script>'''


def article_body(t):
    """the article's blocks as HTML, its notes, and its word count"""
    notes, out, words = [], [], 0
    items = t['items']
    chap = any(k == 'h3' for k, _ in items)

    def runs_html(runs):
        nonlocal words
        h = ''
        for r in runs:
            if r[0] == 'FN':
                notes.append(r[1]); n = len(notes)
                h = h.rstrip() + f'<sup class="fnref"><a id="r{n}" href="#n{n}" data-fn="{n}" aria-label="הערה {n}">{n}</a></sup>'
            else:
                words += len(r[0].split())
                h += f'<strong>{e(r[0])}</strong>' if r[1] else e(r[0])
        return h.strip()

    plain = lambda runs: ''.join(r[0] for r in runs if r[0] != 'FN')
    pull_at = None
    if t.get('pull'):
        pt = t['pull'].replace('|', ' ')
        hits = [j for j, (k, r) in enumerate(items) if pt in plain(r)]
        assert hits, ('pull quote not found verbatim', t['slug'])
        h = hits[0]
        ok = lambda j: items[j][0] == 'p' and j + 1 < len(items) and items[j + 1][0] == 'p'
        pull_at = next((j for j in range(h, min(h + 5, len(items))) if ok(j)), h)
    if t.get('opening'):              # an opening source quote, as in the booklet: after the teaser
        o = t['opening']['text']
        head_, rest = (o.split(':', 1)[0] + ':', o.split(':', 1)[1]) if o.startswith('תנו רבנן:') else ('', o)
        words += len(o.split())
        out.append(f'<figure class="opening"><blockquote><p>{f"<strong>{e(head_)}</strong> " if head_ else ""}{e(rest.strip())}</p></blockquote>'
                   f'<figcaption>{e(t["opening"]["cite"])}</figcaption></figure>')
    for j, (k, runs) in enumerate(items):
        x = runs_html(runs)
        # an article with two levels (Shmerlovsky): "sub" = its chapters, "h3" = sections within a chapter
        if k == 'sub': out.append(f'<h2 class="chap">{x}</h2>' if chap else f'<h2 class="sub">{x}</h2>')
        elif k == 'h3': out.append(f'<h3 class="sub">{x}</h3>')
        elif k == 'block': out.append(f'<blockquote><p>{x}</p></blockquote>')
        else: out.append(f'<p>{x}</p>')
        if j == pull_at:
            lines = ''.join(f'<span>{e(s)}</span> ' for s in t['pull'].split('|')).strip()
            out.append(f'<aside class="pull" aria-hidden="true"><p>{lines}</p></aside>')
    return '\n'.join(out), notes, words


def build_text(i, k, T):
    t, a = T[k], i['articles'][k]
    rel = '../../../../'
    issue = f'{rel}issues/{i["id"]}/'
    url = f'{URL}/issues/{i["id"]}/read/{t["slug"]}/'
    body, notes, words = article_body(t)
    mins = max(1, round(words / 190))
    title = f'{t["title"]} – {a["author"]} | {i["title"]} {i["holiday"]} {i["year"]}'
    others = []
    for m, (tt, aa) in enumerate(zip(T, i['articles'])):
        if m == k: continue
        href = f'../{tt["slug"]}/' if tt.get('checked') else f'{issue}#p={aa["start"]}'
        others.append(f'<li><a href="{href}"><strong>{e(aa["title"])}</strong><em>{e(aa["author"])}</em></a></li>')
    nxt = next((m for m in range(k + 1, len(T)) if T[m].get('checked')), None)
    nxt_html = (f'<a class="next" href="../{T[nxt]["slug"]}/"><span class="lbl">המאמר הבא</span>'
                f'<strong>{e(i["articles"][nxt]["title"])}</strong><em>{e(i["articles"][nxt]["author"])}</em></a>') if nxt is not None else ''
    notes_html = ''
    if notes:
        notes_html = '<section class="notes" aria-labelledby="notesH"><h2 id="notesH">הערות</h2><ol>' + ''.join(
            f'<li id="n{n}"><span class="nt">{e(x)}</span> <a class="nb" href="#r{n}" aria-label="חזרה למקום ההערה">↩</a></li>'
            for n, x in enumerate(notes, 1)) + '</ol></section>'
    ld = {'@context': 'https://schema.org', '@type': 'Article', 'headline': t['title'], 'alternativeHeadline': t['sub'],
          'author': {'@type': 'Person', 'name': a['author']}, 'inLanguage': 'he', 'description': t['abstract'],
          'isPartOf': {'@type': 'PublicationIssue', 'name': f'{i["title"]} – {i["subtitle"]} {i["year"]}', 'url': f'{URL}/issues/{i["id"]}/'},
          'publisher': {'@type': 'Organization', 'name': 'ישיבת הגולן'}, 'wordCount': words, 'url': url}
    extra = THEME_JS + f'\n<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'
    pages = f'עמ׳ {a["start"]}–{a["end"]} בחוברת'
    return head(title, t['abstract'], rel, og_img=f'{URL}/issues/{i["id"]}/og.jpg', og_url=url, extra_css=('text.css',),
                body_cls='text-page', og_type='article', fonts=('Assistant-Regular', 'FrankRuhlLibre-Bold'), head_extra=extra) + f'''<a class="skip" href="#main">דילוג לטקסט</a>
<header class="tbar" id="tbar">
  <a class="tb-back" href="{issue}" aria-label="לחוברת {e(i["holiday"])} {e(i["year"])}">{icon("back")}<span class="tb-brand">{e(S["name"])}</span><span class="tb-issue">{e(i["holiday"])} {e(i["year"])}</span></a>
  <div class="tb-switch" role="group" aria-label="אופן הקריאה">
    <a href="{issue}#p={a["start"]}">{icon("book", "i sm")}<span>חוברת</span></a>
    <span class="on" aria-current="page">{icon("text", "i sm")}<span>מצב קריאה</span></span>
  </div>
  <div class="tb-tools">
    <button type="button" id="typeBtn" aria-label="גודל האותיות והתצוגה" aria-expanded="false" aria-controls="tpanel">{icon("type")}</button>
    <button type="button" data-share data-title="{e(t["title"])} – {e(a["author"])}" data-url="{url}" aria-label="שיתוף המאמר">{icon("share")}</button>
  </div>
  <div class="tb-progress" aria-hidden="true"><i id="prog"></i></div>
</header>
<div class="tpanel" id="tpanel" role="dialog" aria-label="תצוגת הטקסט" hidden>
  <div class="tp-row"><span class="tp-l">גודל</span>
    <div class="tp-size"><button type="button" data-size="-1" aria-label="אותיות קטנות יותר"><span class="a-s">א</span></button><span class="tp-dots" id="sizeDots"></span><button type="button" data-size="1" aria-label="אותיות גדולות יותר"><span class="a-l">א</span></button></div></div>
  <div class="tp-row"><span class="tp-l">רקע</span>
    <div class="tp-seg"><button type="button" data-theme="light" class="sw-light">בהיר</button><button type="button" data-theme="paper" class="sw-paper">נייר</button><button type="button" data-theme="night" class="sw-night">לילה</button></div></div>
  <div class="tp-row"><span class="tp-l">גופן</span>
    <div class="tp-seg"><button type="button" data-font="sans" class="f-sans">אסיסטנט</button><button type="button" data-font="serif" class="f-serif">פרנק רוהל</button></div></div>
</div>
<main id="main" class="article-wrap">
<article class="article" id="article">
  <header class="a-head">
    <p class="a-kicker"><a href="{issue}">{e(i["title"])} <span class="sep">·</span> {e(i["holiday"])} {e(i["year"])}</a></p>
    <h1 class="a-title">{e(t["title"])}</h1>
    <p class="a-dek">{e(t["sub"])}</p>
    <div class="a-orn" aria-hidden="true"><i></i><b></b><i></i></div>
    <p class="a-author">{e(a["author"])}</p>
    <p class="a-meta"><span>כ־{mins} דקות קריאה</span><span class="sep">·</span><a href="{issue}#p={a["start"]}">{pages}</a></p>
  </header>
  <p class="lede">{e(t["abstract"])}</p>
  <div class="a-body">
{body}
  </div>
  <div class="a-end" aria-hidden="true"><i></i><b></b><i></i></div>
  {notes_html}
</article>
<footer class="after">
  <div class="after-actions">
    <a class="btn" href="{issue}#p={a["start"]}">{icon("book")}<span>המאמר בחוברת</span></a>
    <button type="button" class="btn" data-share data-title="{e(t["title"])} – {e(a["author"])}" data-url="{url}">{icon("share")}<span>שיתוף המאמר</span></button>
  </div>
  {nxt_html}
  <section class="more" aria-labelledby="moreH"><h2 id="moreH">עוד בגיליון</h2><ol>{''.join(others)}</ol></section>
  <aside class="join" aria-labelledby="joinH">
    <p class="join-k">{e(i["title"])}</p>
    <h2 id="joinH">{phase('רוצים לקבל את זמן ועט?', 'רוצים לקבל את הגיליון הבא?')}</h2>
    <p>{'במייל, בווטסאפ' if WA_CHANNEL else 'במייל'} או מודפס עד הבית. ללא עלות.</p>
    {f'<a class="btn primary" href="{rel}signup/?src=text-{t["slug"]}">להרשמה</a>' if SIGN_ON else '<span class="btn primary is-soon" aria-disabled="true">להרשמה <small>(בקרוב)</small></span>'}
  </aside>
</footer>
</main>
<div class="fnpop" id="fnpop" role="dialog" aria-modal="false" hidden><div class="fp-head"><span id="fpTitle"></span><button type="button" id="fpClose" aria-label="סגירת ההערה">{icon("close", "i sm")}</button></div><div class="fp-body" id="fpBody"></div></div>
<script src="{rel}assets/js/site.js?v={V("js/site.js")}" defer></script>
<script src="{rel}assets/js/text.js?v={V("js/text.js")}" defer></script>
</body>
</html>
'''


# ------------------------------------------------------------------------------------------------- signup / privacy / unsubscribe
def form_head(title, desc, path, noindex=False):
    return head(title, desc, '../', og_url=f'{URL}/{path}', extra_css=('form.css',), body_cls='formpage',
                fonts=('Assistant-Regular', 'Assistant-SemiBold', 'FrankRuhlLibre-Bold'),
                head_extra='\n<meta name="robots" content="noindex">' if noindex else '')


def form_tail():
    return f'<script src="../assets/js/signup.js?v={V("js/signup.js")}" defer></script>\n'


def build_signup():
    L = LATEST; lid = L['id']; iss = f'{L["holiday"]} {L["year"]}'
    c = S['contact']
    closed = '' if SIGN_ON else '<p class="closed" role="note">ההרשמה תיפתח בקרוב.</p>'
    rel_opts = ''.join(f'<label class="chip"><input type="radio" name="rel" value="{v}"><span>{v}</span></label>'
                       for v in ('בוגר הישיבה', 'הורה לתלמיד או לבוגר', 'ידיד הישיבה', 'אחר'))
    return form_head(f'הרשמה לקבלת {S["name"]} – ישיבת הגולן',
                     f'הרשמה לקבלת {S["name"]}, {S["tagline"]}: במייל, או החוברת המודפסת עד הבית. ללא עלות.', 'signup/') + \
        '<a class="skip" href="#main">דילוג לתוכן</a>\n' + topbar('../', 'signup') + f'''<main id="main" class="fp">
  <header class="fp-head">
    <p class="kicker">{e(S["name"])} · {e(S["tagline"])}</p>
    <h1>לקבל את זמן ועט</h1>
    <p class="lede">{phase(f'כל גיליון חדש במייל, או החוברת המודפסת עד הבית. ללא עלות.<br>גיליון {e(iss)} כבר מוכן ומחכה לכם.',
                          f'הרשמה לגיליון הבא: במייל, או החוברת המודפסת עד הבית. ללא עלות.<br>את גיליון {e(iss)} אפשר לקרוא כבר עכשיו <a href="../issues/{lid}/">כאן באתר</a>.')}</p>
  </header>
  <div class="fp-grid">
    <form class="sform" id="sform" novalidate data-endpoint="{e(SIGN_EP)}" data-issue="{e(iss)}" data-print-until="{e(PRINT_UNTIL)}" data-contact="{e(c["email"])}">
      {closed}
      <fieldset class="how" aria-describedby="e-how">
        <legend>איך לשלוח לכם?</legend>
        <p class="hint">אפשר לבחור גם את שתיהן.</p>
        <div class="tiles">
          <label class="tile"><input type="checkbox" name="digital" checked><span class="tile-in">{icon("mail")}<strong>במייל</strong><small>קישור לכל גיליון חדש, לקריאה ולהורדה</small><span class="tick">{icon("check")}</span></span></label>
          <label class="tile"><input type="checkbox" name="print"><span class="tile-in">{icon("pkg")}<strong>מודפס עד הבית</strong><small>{phase('החוברת עצמה, בכל מקום בארץ', 'החל מהגיליון הבא, בכל מקום בארץ')}</small><span class="tick">{icon("check")}</span></span></label>
        </div>
        <p class="ferr" id="e-how" hidden></p>
      </fieldset>
      <fieldset>
        <legend>פרטים</legend>
        <div class="row2">
          <div class="f"><label for="f-first">שם פרטי</label><input id="f-first" name="first" autocomplete="given-name" maxlength="60" required></div>
          <div class="f"><label for="f-last">שם משפחה</label><input id="f-last" name="last" autocomplete="family-name" maxlength="60" required></div>
        </div>
        <div class="f"><label for="f-email">מייל <span class="opt" data-opt="email">(רשות)</span></label><input id="f-email" name="email" type="email" inputmode="email" autocomplete="email" maxlength="120" dir="ltr"></div>
        <div class="f"><label for="f-phone">טלפון נייד <span class="opt" data-opt="phone">(רשות)</span></label><input id="f-phone" name="phone" type="tel" inputmode="tel" autocomplete="tel" maxlength="20" dir="ltr"></div>
      </fieldset>
      <fieldset class="addr" hidden>
        <legend>כתובת למשלוח</legend>
        <div class="f"><label for="f-street">רחוב ומספר בית</label><input id="f-street" name="street" autocomplete="address-line1" maxlength="120"></div>
        <div class="row2 r-city">
          <div class="f"><label for="f-city">יישוב</label><input id="f-city" name="city" autocomplete="address-level2" maxlength="60"></div>
          <div class="f"><label for="f-zip">מיקוד <span class="opt">(רשות)</span></label><input id="f-zip" name="zip" inputmode="numeric" autocomplete="postal-code" maxlength="7" dir="ltr"></div>
        </div>
        <p class="hint">משלוחים בישראל בלבד. הטלפון ישמש רק לתיאום המשלוח.</p>
      </fieldset>
      <fieldset class="rel">
        <legend>הקשר שלכם לישיבה <span class="opt">(רשות)</span></legend>
        <div class="chips">{rel_opts}</div>
        <div class="f cohort" data-cohort hidden><label for="f-cohort">מחזור</label><input id="f-cohort" name="cohort" maxlength="30" placeholder="למשל: שנת העלייה לישיבה"></div>
      </fieldset>
      <div class="f consent-f">
        <label class="consent"><input type="checkbox" name="consent" id="f-consent"><span>אני מאשר/ת לישיבת הגולן לשמור את הפרטים ולשלוח לי את ״{e(S["name"])}״ ועדכונים על גיליונות חדשים. אפשר להסיר את עצמי בכל עת. <a href="../privacy/">מדיניות הפרטיות</a></span></label>
      </div>
      <div class="hp" aria-hidden="true"><label>אתר אינטרנט<input name="website" tabindex="-1" autocomplete="off"></label></div>
      <input type="hidden" name="src">
      <button class="btn primary big" type="submit"{"" if SIGN_ON else " disabled"}><span>הרשמה</span></button>
      <p class="status" id="status" role="status" aria-live="polite"></p>
    </form>
    <aside class="fp-art" aria-label="מה מקבלים">
      <img src="../issues/{lid}/hero-640.webp" width="640" height="766" alt="שלושה עותקים של חוברת {e(L["title"])} – {e(iss)}" loading="lazy">
      <ul class="perks">
        <li>{icon("check", "i sm")}<span>קובץ מאמרים לכל מועד, מפרי עטם של רבני הישיבה</span></li>
        <li>{icon("check", "i sm")}<span>{phase(f'גיליון {e(iss)} יישלח כבר עכשיו', 'הגיליון הבא יגיע אליכם עם צאתו')}</span></li>
        <li>{icon("check", "i sm")}<span>ללא עלות, ואפשר להסיר את עצמכם בכל רגע</span></li>
      </ul>
    </aside>
  </div>
  <section class="done" id="done" hidden tabindex="-1" aria-labelledby="doneH">
    <span class="done-mark">{icon("check")}</span>
    <h2 id="doneH">נרשמתם. תודה!</h2>
    <ul class="done-list" id="doneList"></ul>
    <p class="done-act"><a class="btn primary" href="../issues/{lid}/">{icon("book")}<span>לקריאה בגיליון {e(iss)}</span></a></p>
  </section>
</main>
''' + footer('../').replace('</body>', form_tail() + '</body>')


PRIVACY = [
    ('מי אנחנו', ['״{name}״ יוצא לאור בידי {publisher}. ישיבת הגולן אחראית על המידע שנמסר בטופס ההרשמה.']),
    ('מה נשמר', ['השם, המייל והטלפון. למי שבחר לקבל את החוברת המודפסת, גם הכתובת למשלוח. אם בחרתם לציין, גם הקשר שלכם לישיבה והמחזור. בנוסף נשמרים תאריך ההרשמה והדף שממנו נרשמתם.']),
    ('בשביל מה', ['רק כדי לשלוח לכם את ״{name}״ ועדכונים על גיליונות חדשים, בדרך שבחרתם. הטלפון משמש לתיאום משלוח מודפס. איננו משתמשים בפרטים לשום מטרה אחרת.',
                  'אין חובה חוקית למסור את הפרטים, אבל בלעדיהם לא נוכל לשלוח לכם את החוברת.']),
    ('איפה זה נשמר ומי רואה', ['הפרטים נשמרים בגיליון נתונים בחשבון Google של הישיבה, וגישה אליו יש רק לאנשי הישיבה שעוסקים במשלוח.',
                               'איננו מוכרים ואיננו מוסרים את הפרטים לאחרים. לצורך המשלוח בלבד ייתכן שימוש בשירות דיוור, בדואר או בחברת שליחויות, והם יקבלו רק את מה שנחוץ למשלוח.']),
    ('הסרה', ['בכל מייל שנשלח יש קישור להסרה, ואפשר גם להסיר את עצמכם <a href="../unsubscribe/">בדף ההסרה</a>. ההסרה מיידית, ונרשמת אצלנו כתיעוד.']),
    ('עיון, תיקון ומחיקה', ['אפשר לבקש לעיין במידע שנשמר עליכם, לתקן אותו או למחוק אותו: במייל <a href="mailto:{email}" dir="ltr">{email}</a> או בטלפון <a href="tel:{tel}" dir="ltr">{phone}</a>.']),
    ('האתר עצמו', ['אין באתר כלי מעקב, פרסומות או עוגיות. העדפות הקריאה (גודל האות, הרקע) נשמרות רק בדפדפן שלכם.']),
]


def build_privacy():
    c = S['contact']
    fill = dict(name=e(S['name']), publisher=e(S['publisher']), email=e(c['email']), phone=e(c['phone']), tel=c['phone'].replace('-', ''))
    body = ''.join(f'<section><h2>{h}</h2>' + ''.join(f'<p>{p.format(**fill)}</p>' for p in ps) + '</section>' for h, ps in PRIVACY)
    return form_head(f'מדיניות פרטיות – {S["name"]}', f'מה נשמר כשנרשמים לקבלת {S["name"]}, ולמה.', 'privacy/') + \
        '<a class="skip" href="#main">דילוג לתוכן</a>\n' + topbar('../') + f'''<main id="main" class="fp prose">
  <header class="fp-head"><p class="kicker">{e(S["name"])} · ישיבת הגולן</p><h1>מדיניות פרטיות</h1></header>
  <div class="prose-body">{body}<p class="updated">עודכן בדצמבר 2026</p></div>
</main>
''' + footer('../')


def build_unsub():
    c = S['contact']
    return form_head(f'הסרה מרשימת התפוצה – {S["name"]}', f'הסרה מרשימת התפוצה של {S["name"]}.', 'unsubscribe/', noindex=True) + \
        '<a class="skip" href="#main">דילוג לתוכן</a>\n' + topbar('../') + f'''<main id="main" class="fp narrow">
  <header class="fp-head"><p class="kicker">{e(S["name"])} · ישיבת הגולן</p><h1>הסרה מרשימת התפוצה</h1></header>
  <div class="sform" id="unsub" data-endpoint="{e(SIGN_EP)}" data-contact="{e(c["email"])}">
    <div id="u-token" hidden>
      <p class="u-q">להסיר אתכם מרשימת התפוצה של ״{e(S["name"])}״? לא נשלח אליכם עוד, לא במייל ולא בדואר.</p>
      <button class="btn primary big" type="button" id="u-go"><span>כן, הסירו אותי</span></button>
    </div>
    <form id="u-key" novalidate>
      <p class="u-q">הקלידו את המייל שלכם, או את הטלפון אם נרשמתם למשלוח מודפס, ונסיר אתכם מיד.</p>
      <div class="f"><label for="u-val">מייל או טלפון</label><input id="u-val" name="key" autocomplete="email" maxlength="120" dir="ltr"></div>
      <button class="btn primary big" type="submit"><span>הסרה</span></button>
    </form>
    <p class="status" id="status" role="status" aria-live="polite"></p>
    <div class="done small" id="done" hidden tabindex="-1">
      <span class="done-mark">{icon("check")}</span>
      <h2>הוסרתם מהרשימה</h2>
      <p id="doneMsg">ההסרה נרשמה אצלנו. אם תתחרטו, תמיד אפשר <a href="../signup/?src=unsub">להירשם שוב</a>.</p>
    </div>
  </div>
</main>
''' + footer('../').replace('</body>', form_tail() + '</body>')


def write(rel_path, text):
    p = os.path.join(ROOT, rel_path); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8', newline='\n').write(text); print('  wrote', rel_path.replace('\\', '/'))


write('index.html', build_home())
text_urls = []
for i in ISS:
    if i['kind'] == 'reader':
        write(os.path.join('issues', i['id'], 'index.html'), build_reader(i))
        T = load_texts(i)
        for k, t in enumerate(T):
            if not t.get('checked'): continue
            write(os.path.join('issues', i['id'], 'read', t['slug'], 'index.html'), build_text(i, k, T))
            text_urls.append(f'{URL}/issues/{i["id"]}/read/{t["slug"]}/')
    else: write(os.path.join('archive', i['id'], 'index.html'), build_archive(i))
write('404.html', head(f'הדף לא נמצא – {S["name"]}', S['tagline'], '/' if False else '', body_cls='notfound').replace('href="assets/', f'href="{URL}/assets/') +
      f'<main class="nf"><p class="brand-mark">{e(S["name"])}</p><h1>הדף לא נמצא</h1><p><a class="btn primary" href="{URL}/">לדף הבית</a></p></main></body></html>\n')
write(os.path.join('signup', 'index.html'), build_signup())
write(os.path.join('privacy', 'index.html'), build_privacy())
write(os.path.join('unsubscribe', 'index.html'), build_unsub())
urls = [URL + '/'] + ([URL + '/signup/'] if SIGN_ON else []) + [URL + '/privacy/'] + [f'{URL}/issues/{i["id"]}/' if i['kind'] == 'reader' else f'{URL}/archive/{i["id"]}/' for i in ISS] + text_urls
write('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
      ''.join(f'  <url><loc>{u}</loc></url>\n' for u in urls) + '</urlset>\n')
write('robots.txt', f'User-agent: *\nAllow: /\nSitemap: {URL}/sitemap.xml\n')
open(os.path.join(ROOT, '.nojekyll'), 'w').close()
print('built', len(ISS), 'issues')
