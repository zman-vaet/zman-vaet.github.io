# -*- coding: utf-8 -*-
"""
Compare each article's live text (data/text/<id>.json) word for word with the final interior .docx: the printed text is
the authority. Prints every difference (expected ones: the pull quotes and the next article's title block, which the
print adds). Nikud and footnotes are compared too. When an article matches, set its "checked" date in the JSON.
usage: python tools/check_text.py <issue id> "<final interior .docx>" [slug ...]
"""
import sys, json, re, difflib, zipfile, os
SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISSUE, DOCX = sys.argv[1], sys.argv[2]
T = json.load(open(os.path.join(SITE, 'data', 'text', ISSUE + '.json'), encoding='utf-8'))['articles']
z = zipfile.ZipFile(DOCX)
body = z.read('word/document.xml').decode('utf8')
fx = z.read('word/footnotes.xml').decode('utf8')
ent = lambda s: s.replace('&quot;', '"').replace('&amp;', '&').replace('&apos;', "'").replace('&lt;', '<').replace('&gt;', '>')
def runs_text(x):   # text with a marker where a footnote reference sits
    out = []
    for m in re.finditer(r'<w:t(?: [^>]*)?>([^<]*)</w:t>|<w:footnoteReference [^>]*w:id="(\d+)"|<w:br/>|<w:tab/>', x):
        if m.group(1) is not None: out.append(ent(m.group(1)))
        elif m.group(2): out.append(f' ⟦FN{m.group(2)}⟧ ')
        else: out.append(' ')
    return ''.join(out)
paras = [runs_text(p) for p in re.findall(r'<w:p[ >].*?</w:p>', body, re.S)]
fnotes = {m.group(1): ' '.join(ent(t) for t in re.findall(r'<w:t(?: [^>]*)?>([^<]*)</w:t>', m.group(2)))
          for m in re.finditer(r'<w:footnote [^>]*w:id="(\d+)"[^>]*>(.*?)</w:footnote>', fx, re.S)}
fnotes = {k: ''.join(re.findall(r'<w:t(?: [^>]*)?>([^<]*)</w:t>', m)) for k, m in
          ((m.group(1), m.group(2)) for m in re.finditer(r'<w:footnote [^>]*w:id="(\d+)"[^>]*>(.*?)</w:footnote>', fx, re.S))}
D = re.findall(r'\S+', ' '.join(paras).replace('\u00a0', ' '))
def art_tokens(t):
    s, fns = [t['abstract']] + ([t['opening']['text'], '—', t['opening']['cite']] if t.get('opening') else []), []
    for kind, runs in t['items']:
        x = ''
        for r in runs:
            if r[0] == 'FN': fns.append(r[1]); x += ' ⟦FN⟧ '
            else: x += r[0]
        s.append(x)
    return re.findall(r'\S+', ' '.join(s).replace('\u00a0', ' ')), fns
def find(seq, sub):
    n = len(sub)
    for i in range(len(seq) - n + 1):
        if seq[i:i + n] == sub: return i
    return None
starts = []
for t in T:
    S, _ = art_tokens(t)
    starts.append(find(D, S[:8]))
print('abstract positions in the docx:', starts)
which = sys.argv[3:] or [t['slug'] for t in T]
order = sorted(range(len(T)), key=lambda k: starts[k])
for k, t in enumerate(T):
    if t['slug'] not in which: continue
    S, fns = art_tokens(t)
    i0 = starts[k]; later = [starts[m] for m in order if starts[m] > i0]
    i1 = min(later) if later else len(D)
    R = D[i0:i1]
    Dn = [re.sub(r'⟦FN\d+⟧', '⟦FN⟧', w) for w in R]
    print(f'\n==== {t["slug"]}: source {len(S)} words, print {len(Dn)} words')
    for op, a0, a1, b0, b1 in difflib.SequenceMatcher(None, S, Dn, autojunk=False).get_opcodes():
        if op == 'equal': continue
        ctx = ' '.join(S[max(0, a0 - 4):a0])
        print(f'  {op:7s} …{ctx[-40:]} | SRC[{" ".join(S[a0:a1])[:200]}]  PRINT[{" ".join(Dn[b0:b1])[:200]}]')
    ids = re.findall(r'⟦FN(\d+)⟧', ' '.join(R))
    pf = [fnotes.get(x, '?') for x in ids]
    print(f'  footnotes: source {len(fns)}, print {len(pf)}')
    for n, (a, b) in enumerate(zip(fns, pf), 1):
        if a.split() != b.split():
            for op, a0, a1, b0, b1 in difflib.SequenceMatcher(None, a.split(), b.split(), autojunk=False).get_opcodes():
                if op != 'equal': print(f'    fn{n} {op}: SRC[{" ".join(a.split()[a0:a1])}] PRINT[{" ".join(b.split()[b0:b1])}]')
