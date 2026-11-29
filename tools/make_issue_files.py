# -*- coding: utf-8 -*-
"""
Make the distribution files of one זמן ועט issue from its print files.

  1. The Asif package (ספריית אסיף):
       - the content as one closed PDF (the interior, no cover, no marks), with metadata and bookmarks
       - the cover as a separate file: a 2-page PDF (front, back) + a 300 dpi JPG of the front
       - each article as its own PDF (Asif publishes article by article)
       - a details sheet (xlsx) with the issue's catalogue data
  2. The digital-reading PDF for alumni and publicity: front cover, all pages, back cover, in one file,
     with page labels, bookmarks, clickable contents page, right-to-left reading order and lighter images.

usage:
  python make_issue_files.py META.json INTERIOR.pdf COVER_WRAP.pdf ASIF_DIR DIGITAL_DIR

COVER_WRAP.pdf is the print cover (one page, with bleed). Its TrimBox is the trimmed wrap, front cover on the
LEFT half (a Hebrew booklet is bound on the right), back cover on the right half.
META.json: see issue_meta/hanukkah-5787.json.
"""
import sys, os, json, re
import pymupdf as fitz

meta_p, interior_p, cover_p, asif_dir, dig_dir = sys.argv[1:6]
M = json.load(open(meta_p, encoding='utf-8'))
os.makedirs(asif_dir, exist_ok=True); os.makedirs(dig_dir, exist_ok=True)

name = f'{M["series"]} - {M["holiday"]} {M["year_plain"]}'            # e.g. "זמן ועט - חנוכה תשפז"
full_title = f'{M["title"]} – {M["subtitle"]} {M["year"]}'
authors = []
for a in M['articles']:
    if a['author_plain'] not in authors: authors.append(a['author_plain'])
base_meta = {
    'author': 'ישיבת הגולן',
    'subject': f'{M["subtitle"]}, מבית ישיבת הגולן. {M["publisher"]}. {M["hebdate"]}.',
    'keywords': ', '.join([M['series'], M['holiday'], M['year'], 'ישיבת הגולן', 'קול ברמה'] + authors),
    'creator': 'ישיבת הגולן – קול ברמה', 'producer': 'PyMuPDF',
}

src = fitz.open(interior_p)
N = src.page_count
cov = fitz.open(cover_p)
cp = cov[0]
tb = cp.trimbox if cp.trimbox != cp.rect else cp.rect
mid = (tb.x0 + tb.x1) / 2
FRONT = fitz.Rect(tb.x0, tb.y0, mid, tb.y1)
BACK = fitz.Rect(mid, tb.y0, tb.x1, tb.y1)
pw, ph = src[0].rect.width, src[0].rect.height
if abs(FRONT.width - pw) > 2 or abs(FRONT.height - ph) > 2:
    print(f'warning: cover half {FRONT.width:.1f}x{FRONT.height:.1f} pt, interior page {pw:.1f}x{ph:.1f} pt')


def toc_entries(offset):
    """bookmarks: front matter and the articles. offset = index of printed page 1 in the target file"""
    t = [[1, lbl, p + offset] for p, lbl in M.get('front_pages', [])]
    t += [[1, f'{a["title"]} – {a["author"]}', a['start'] + offset] for a in M['articles']]
    return t


def toc_links(doc, toc_index, offset):
    """make the printed contents page clickable: each entry's band links to its article"""
    page = doc[toc_index]
    for a in M['articles']:
        if 'toc_y' not in a: continue
        y0, y1 = a['toc_y']
        page.insert_link({'kind': fitz.LINK_GOTO, 'from': fitz.Rect(50, y0, pw - 50, y1),
                          'page': a['start'] - 1 + offset, 'to': fitz.Point(0, 0)})


def cmyk_to_rgb(doc):
    """rewrite_images() writes CMYK images as broken JPEGs: the back-cover logo (solid K 85% with a soft mask)
    came out pale grey and partly white. These files are for screens, so turn CMYK images into RGB first."""
    seen = set()
    for page in doc:
        for im in page.get_images(full=True):
            x = im[0]
            if x in seen: continue
            seen.add(x)
            pix = fitz.Pixmap(doc, x)
            if not pix.colorspace or pix.colorspace.n != 4: continue
            if pix.alpha: pix = fitz.Pixmap(pix, 0)       # the soft mask stays as its own object
            rgb = fitz.Pixmap(fitz.csRGB, pix)
            doc.update_stream(x, rgb.samples, compress=True)
            doc.xref_set_key(x, 'ColorSpace', '/DeviceRGB')
            for k in ('DecodeParms', 'Decode'): doc.xref_set_key(x, k, 'null')
            print(f'  CMYK image {x} ({pix.width}x{pix.height}) -> RGB')


def save(doc, path):
    doc.save(path, garbage=4, deflate=True, clean=True)
    print(f'  {os.path.basename(path)}  {os.path.getsize(path) / 1024:,.0f} KB, {doc.page_count} pages')


# ------------------------------------------------------------------------------------------------ Asif
print('Asif:')
d = fitz.open(); d.insert_pdf(src)
d.set_metadata({**base_meta, 'title': f'{full_title} – תוכן'})
d.set_toc(toc_entries(0))
toc_links(d, 2, 0)
save(d, os.path.join(asif_dir, f'{name} - תוכן.pdf'))

c = fitz.open()
for r in (FRONT, BACK):
    pg = c.new_page(width=r.width, height=r.height)
    pg.show_pdf_page(pg.rect, cov, 0, clip=r)
c.set_metadata({**base_meta, 'title': f'{full_title} – כריכה'})
c.set_toc([[1, 'כריכה קדמית', 1], [1, 'כריכה אחורית', 2]])
cmyk_to_rgb(c)
c.rewrite_images(dpi_threshold=400, dpi_target=300, quality=93)    # keep ~300 dpi, lighter compression
save(c, os.path.join(asif_dir, f'{name} - כריכה.pdf'))
pix = c[0].get_pixmap(dpi=300)
jpg = os.path.join(asif_dir, f'{name} - כריכה קדמית.jpg')
pix.pil_save(jpg, quality=92, dpi=(300, 300))
print(f'  {os.path.basename(jpg)}  {pix.width}x{pix.height}')

art_dir = os.path.join(asif_dir, 'מאמרים בנפרד')
os.makedirs(art_dir, exist_ok=True)
safe = lambda s: re.sub(r'[\\/:*?"<>|]', '', s).strip()
for i, a in enumerate(M['articles'], 1):
    d = fitz.open(); d.insert_pdf(src, from_page=a['start'] - 1, to_page=a['end'] - 1)
    d.set_metadata({**base_meta, 'title': f'{a["title"]} – {a["author_plain"]}',
                    'author': a['author_plain'], 'subject': f'{a["sub"]}. מתוך {full_title}, ישיבת הגולן.'})
    save(d, os.path.join(art_dir, f'{i:02d} - {safe(a["title"])} - {safe(a["author_plain"])} (עמ {a["start"]}-{a["end"]}).pdf'))

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill
    wb = Workbook(); ws = wb.active; ws.title = 'מאמרים'; ws.sheet_view.rightToLeft = True
    head = ['#', 'כותרת', 'כותרת משנה', 'מחבר', 'עמודים', 'גיליון', 'ישיבה', 'שנה', 'קובץ']
    ws.append(head)
    for i, a in enumerate(M['articles'], 1):
        ws.append([i, a['title'], a['sub'], a['author_plain'], f'{a["start"]}–{a["end"]}',
                   f'{M["series"]} – {M["holiday"]} {M["year"]}', 'הגולן', M['year_plain'],
                   f'{i:02d} - {safe(a["title"])} - {safe(a["author_plain"])} (עמ {a["start"]}-{a["end"]}).pdf'])
    ws2 = wb.create_sheet('פרטי הגיליון'); ws2.sheet_view.rightToLeft = True
    rows = [['שם הגיליון', f'{M["title"]} – {M["subtitle"]}'], ['מועד', M['holiday']], ['שנה', M['year']],
            ['תאריך הוצאה', M['hebdate']], ['ישיבה', 'ישיבת הגולן (חיספין)'], ['הוצאה', M['publisher']],
            ['מספר עמודים', f'{N} + כריכה'], ['פורמט', 'A5 (148×210 מ״מ)']]
    rows += [[k, v] for k, v in M.get('credits', [])]
    rows += [['קובץ התוכן', f'{name} - תוכן.pdf'], ['קובץ הכריכה', f'{name} - כריכה.pdf (קדמית ואחורית)']]
    for r in rows: ws2.append(r)
    bold = Font(bold=True, name='Arial'); fill = PatternFill('solid', fgColor='EFE7D6')
    for cell in ws[1]: cell.font = bold; cell.fill = fill
    for col, w in zip('ABCDEFGHI', [4, 28, 44, 22, 9, 26, 9, 8, 60]): ws.column_dimensions[col].width = w
    ws2.column_dimensions['A'].width = 18; ws2.column_dimensions['B'].width = 60
    for r in ws2.iter_rows(min_col=1, max_col=1):
        for cell in r: cell.font = bold
    for sh in (ws, ws2):
        for row in sh.iter_rows():
            for cell in row: cell.alignment = Alignment(horizontal='right', vertical='top', wrap_text=True)
    x = os.path.join(asif_dir, f'{name} - פרטי הגיליון לאסיף.xlsx'); wb.save(x); print('  ' + os.path.basename(x))
except ImportError:
    print('  (openpyxl missing: no details sheet)')

# ------------------------------------------------------------------------------------------------ digital reading
print('Digital reading:')
d = fitz.open()
pg = d.new_page(width=pw, height=ph); pg.show_pdf_page(pg.rect, cov, 0, clip=FRONT)
d.insert_pdf(src)
pg = d.new_page(width=pw, height=ph); pg.show_pdf_page(pg.rect, cov, 0, clip=BACK)
last = d.page_count - 1
# page labels: "כריכה", 1..N, "כריכה אחורית" (written by hand: the prefixes must be UTF-16 PDF strings)
d.xref_set_key(d.pdf_catalog(), 'PageLabels',
               f'<</Nums[0<</P{fitz.get_pdf_str("כריכה")}>>1<</S/D>>{last}<</P{fitz.get_pdf_str("כריכה אחורית")}>>]>>')
d.set_toc([[1, 'כריכה', 1]] + toc_entries(1) + [[1, 'כריכה אחורית', last + 1]])
toc_links(d, 3, 1)
d.set_metadata({**base_meta, 'title': full_title})
cat = d.pdf_catalog()
d.xref_set_key(cat, 'ViewerPreferences', '<</Direction/R2L/DisplayDocTitle true>>')
d.xref_set_key(cat, 'PageLayout', '/OneColumn')
d.xref_set_key(cat, 'Lang', fitz.get_pdf_str('he'))
cmyk_to_rgb(d)
d.rewrite_images(dpi_threshold=190, dpi_target=170, quality=82)  # the cover art: screen resolution, not print
out = os.path.join(dig_dir, f'{name} - לקריאה.pdf')
save(d, out)
