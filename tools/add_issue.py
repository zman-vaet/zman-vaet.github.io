# -*- coding: utf-8 -*-
"""
Add (or refresh) one issue on the site: render its pages for the reader, copy its reading PDF,
make its share image, record it in data/issues.json and rebuild the HTML.

usage:
  python tools/add_issue.py tools/issue_meta/<id>.json "<reading PDF>" [--hero booklets.png]

<reading PDF> is the file made by make_issue_files.py (front cover, pages 1..N, back cover).
--hero: an optional transparent PNG of the booklet(s) for the share image; otherwise the cover is used.
"""
import sys, os, json, shutil, subprocess, argparse
import pymupdf as fitz
from PIL import Image, ImageFilter, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument('meta'); ap.add_argument('pdf'); ap.add_argument('--hero')
ap.add_argument('--large', type=int, default=1400); ap.add_argument('--medium', type=int, default=700)
ap.add_argument('--thumb', type=int, default=220)
A = ap.parse_args()

M = json.load(open(A.meta, encoding='utf-8'))
iid = M['id']
idir = os.path.join(ROOT, 'issues', iid)
for sub in ('pages/l', 'pages/m', 'pages/t'):
    os.makedirs(os.path.join(idir, sub), exist_ok=True)

doc = fitz.open(A.pdf)
n_all = doc.page_count            # front cover + N + back cover
N = n_all - 2
pw, ph = doc[0].rect.width, doc[0].rect.height
print(f'{iid}: {N} pages + covers, page {pw:.1f}x{ph:.1f} pt')

# ------------------------------------------------------------------ page images: large (zoom), medium (book), thumbs
for i in range(n_all):
    pix = doc[i].get_pixmap(matrix=fitz.Matrix(A.large / pw, A.large / pw), alpha=False)
    im = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
    cover = i in (0, n_all - 1)
    q = 84 if cover else 80
    im.save(os.path.join(idir, 'pages/l', f'{i:03d}.webp'), quality=q, method=6)
    m = im.resize((A.medium, round(im.height * A.medium / im.width)), Image.LANCZOS)
    m.save(os.path.join(idir, 'pages/m', f'{i:03d}.webp'), quality=q, method=6)
    t = im.resize((A.thumb, round(im.height * A.thumb / im.width)), Image.LANCZOS)
    t.save(os.path.join(idir, 'pages/t', f'{i:03d}.webp'), quality=78, method=6)
    print(f'\r  rendered {i + 1}/{n_all}', end='')
print()

# ------------------------------------------------------------------ the reading PDF, under an ASCII name
pdf_name = f'zman-vaet-{iid}.pdf'
shutil.copyfile(A.pdf, os.path.join(idir, pdf_name))

# ------------------------------------------------------------------ share image (1200x630): booklets on warm paper
W, H = 1200, 630
bg = Image.new('RGB', (W, H), (244, 238, 226))
glow = Image.new('L', (W, H), 0); ImageDraw.Draw(glow).ellipse((W * .18, H * .05, W * .82, H * 1.1), fill=255)
glow = glow.filter(ImageFilter.GaussianBlur(120))
bg = Image.composite(Image.new('RGB', (W, H), (250, 244, 230)), bg, glow)
edge = Image.new('L', (W, H), 0); ImageDraw.Draw(edge).rectangle((0, 0, W, H), outline=255, width=60)
edge = edge.filter(ImageFilter.GaussianBlur(70))
bg = Image.composite(Image.new('RGB', (W, H), (226, 215, 194)), bg, edge)
if A.hero:
    art = Image.open(A.hero).convert('RGBA')
    h = 580; art = art.resize((round(art.width * h / art.height), h), Image.LANCZOS)
    bg.paste(art, ((W - art.width) // 2, (H - h) // 2 + 6), art)
else:
    cv = Image.open(os.path.join(idir, 'pages/l', '000.webp')).convert('RGB')
    h = 560; cv = cv.resize((round(cv.width * h / cv.height), h), Image.LANCZOS)
    x, y = (W - cv.width) // 2, (H - h) // 2
    sh = Image.new('L', (W, H), 0); ImageDraw.Draw(sh).rectangle((x + 6, y + 14, x + cv.width + 6, y + h + 14), fill=120)
    sh = sh.filter(ImageFilter.GaussianBlur(16))
    bg = Image.composite(Image.new('RGB', (W, H), (90, 70, 50)), bg, sh)
    bg.paste(cv, (x, y))
bg.save(os.path.join(idir, 'og.jpg'), quality=88, optimize=True, progressive=True)
if A.hero:                                                    # the home page's hero picture of this issue
    art = Image.open(A.hero).convert('RGBA')
    for w in (1100, 640):
        r = art if art.width <= w else art.resize((w, round(art.height * w / art.width)), Image.LANCZOS)
        r.save(os.path.join(idir, f'hero-{w}.webp'), quality=88, method=6)

# ------------------------------------------------------------------ record it
dp = os.path.join(ROOT, 'data', 'issues.json')
D = json.load(open(dp, encoding='utf-8')) if os.path.exists(dp) else {'issues': []}
# print_until = the last moment a print signup still gets this issue (ISO, Israel time), e.g. "2027-04-14T23:59:00+03:00".
# It is decided for each issue, at the latest the holiday itself. From then on the site and the sheet treat a print
# signup as one for the next issue.
if not M.get('print_until'):
    print('  ! no "print_until" in the meta file: the site will offer this issue in print with no end date')
entry = {
    'id': iid, 'kind': 'reader', 'series': M['series'], 'title': M['title'], 'subtitle': M['subtitle'],
    'holiday': M['holiday'], 'year': M['year'], 'year_plain': M['year_plain'], 'hebdate': M['hebdate'],
    'print_until': M.get('print_until', ''),
    'order': M.get('order', 0), 'publisher': M['publisher'], 'credits': M.get('credits', []),
    'pages': N, 'ratio': round(pw / ph, 5), 'pdf': pdf_name,
    'pdf_download': f'{M["series"]} - {M["holiday"]} {M["year_plain"]}.pdf',
    'front_pages': M.get('front_pages', []), 'intro': M.get('intro', ''),
    'articles': [{k: a[k] for k in ('title', 'sub', 'author', 'start', 'end')} for a in M['articles']],
}
D['issues'] = [x for x in D['issues'] if x['id'] != iid] + [entry]
D['issues'].sort(key=lambda x: -x.get('order', 0))
json.dump(D, open(dp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('  recorded in data/issues.json')

subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'build_site.py')], check=True)
