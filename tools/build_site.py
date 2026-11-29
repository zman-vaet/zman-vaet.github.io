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
e = lambda s: html.escape(str(s), quote=True)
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
}


def icon(name, cls='i'):
    return (f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" '
            f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{ICON[name]}</svg>')


def head(title, desc, rel, og_img=None, og_url=None, extra_css=(), body_cls=''):
    og_img = og_img or (f'{URL}/issues/{LATEST["id"]}/og.jpg' if LATEST else '')
    og_url = og_url or URL + '/'
    css = ''.join(f'<link rel="stylesheet" href="{rel}assets/css/{c}">' for c in ('site.css',) + tuple(extra_css))
    return f'''<!doctype html>
<html lang="he" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="theme-color" content="#2a2631">
<meta property="og:type" content="website">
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
<link rel="preload" href="{rel}assets/fonts/FrankRuhlLibre-Regular.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{rel}assets/fonts/FrankRuhlLibre-Bold.woff2" as="font" type="font/woff2" crossorigin>
{css}
</head>
<body class="{body_cls}">
'''


def topbar(rel, current=''):
    nav = [('#issue', 'הגיליון'), ('#archive', 'ארכיון'), ('#about', 'אודות')]
    links = ''.join(f'<a href="{rel}{h}">{t}</a>' for h, t in nav)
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
      <p class="small">כל הזכויות שמורות לישיבת הגולן © {y}</p>
    </div>
  </div>
</footer>
<script src="{rel}assets/js/site.js" defer></script>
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
        for n, a in enumerate(L['articles']):
            rows.append(f'''    <li><a href="{reader}#p={a["start"]}">
      <span class="n">{HEB_NUM[n]}</span>
      <span class="t"><strong>{e(a["title"])}</strong><em>{e(a["sub"])}</em></span>
      <span class="a">{e(a["author"])}</span>
      <span class="p"><span class="sr">עמוד </span>{a["start"]}</span>
    </a></li>''')
        cred = ' <span class="sep">·</span> '.join(f'{e(k)}: {e(v)}' for k, v in L.get('credits', []))
        parts.append(f'''<section id="issue" class="issue">
  <div class="sec-head"><h2>בגיליון {e(L["holiday"])} {e(L["year"])}</h2><span class="rule" aria-hidden="true"></span></div>
  <ol class="toc">
{chr(10).join(rows)}
  </ol>
  <p class="credits">{cred}</p>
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
    toc = [f'<li><button type="button" data-go="0"><span class="t">כריכה</span></button></li>']
    toc += [f'<li><button type="button" data-go="{p}"><span class="t">{e(t)}</span><span class="p">{p}</span></button></li>'
            for p, t in i.get('front_pages', [])]
    toc += [f'<li class="art"><button type="button" data-go="{a["start"]}"><span class="t"><strong>{e(a["title"])}</strong>'
            f'<em>{e(a["author"])}</em></span><span class="p">{a["start"]}</span></button></li>' for a in i['articles']]
    toc += [f'<li><button type="button" data-go="{i["pages"] + 1}"><span class="t">כריכה אחורית</span></button></li>']
    nos = ''.join(f'<li>{e(a["title"])} – {e(a["author"])} (עמ׳ {a["start"]})</li>' for a in i['articles'])
    return head(title, desc, rel, og_img=f'{url}og.jpg', og_url=url, extra_css=('reader.css',), body_cls='reader-page') + f'''<div class="reader" id="reader">
  <header class="rbar">
    <a class="rb-home" href="{rel}" aria-label="לדף הבית של {e(S["name"])}">{icon("back")}<span>{e(S["name"])}</span></a>
    <div class="rb-title"><strong>{e(i["holiday"])} {e(i["year"])}</strong><span>{e(i["subtitle"])}</span></div>
    <div class="rb-tools">
      <button type="button" data-act="toc" aria-label="תוכן העניינים" title="תוכן העניינים">{icon("toc")}<span>תוכן</span></button>
      <button type="button" data-act="grid" aria-label="כל העמודים" title="כל העמודים">{icon("grid")}</button>
      <button type="button" data-act="mode" aria-label="מעבר לקריאה בגלילה" title="מעבר לקריאה בגלילה">{icon("scroll", "i m-scroll")}{icon("book", "i m-flip")}<span class="m-scroll">גלילה</span><span class="m-flip">דפדוף</span></button>
      <a data-act="pdf" href="{i["pdf"]}" download="{e(i["pdf_download"])}" aria-label="הורדת PDF" title="הורדת PDF">{icon("download")}<span>PDF</span></a>
      <button type="button" data-act="share" aria-label="שיתוף" title="שיתוף">{icon("share")}</button>
      <button type="button" data-act="full" aria-label="מסך מלא" title="מסך מלא">{icon("full")}</button>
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
<script src="{rel}assets/js/site.js" defer></script>
<script src="{rel}assets/js/reader.js" defer></script>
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


def write(rel_path, text):
    p = os.path.join(ROOT, rel_path); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8', newline='\n').write(text); print('  wrote', rel_path.replace('\\', '/'))


write('index.html', build_home())
for i in ISS:
    if i['kind'] == 'reader': write(os.path.join('issues', i['id'], 'index.html'), build_reader(i))
    else: write(os.path.join('archive', i['id'], 'index.html'), build_archive(i))
write('404.html', head(f'הדף לא נמצא – {S["name"]}', S['tagline'], '/' if False else '', body_cls='notfound').replace('href="assets/', f'href="{URL}/assets/') +
      f'<main class="nf"><p class="brand-mark">{e(S["name"])}</p><h1>הדף לא נמצא</h1><p><a class="btn primary" href="{URL}/">לדף הבית</a></p></main></body></html>\n')
urls = [URL + '/'] + [f'{URL}/issues/{i["id"]}/' if i['kind'] == 'reader' else f'{URL}/archive/{i["id"]}/' for i in ISS]
write('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
      ''.join(f'  <url><loc>{u}</loc></url>\n' for u in urls) + '</urlset>\n')
write('robots.txt', f'User-agent: *\nAllow: /\nSitemap: {URL}/sitemap.xml\n')
open(os.path.join(ROOT, '.nojekyll'), 'w').close()
print('built', len(ISS), 'issues')
