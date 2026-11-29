# Parse the five article docx files into structured JSON (title/sub/author/abstract + typed body items).
import zipfile, json, re, sys
import xml.etree.ElementTree as ET
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'


def val(e, tag, a='val'):
    x = e.find(W + tag) if e is not None else None
    return x.get(W + a) if x is not None else None


def runs_of(p, fns):
    runs = []
    for r in p.iter(W + 'r'):
        rp = r.find(W + 'rPr')
        fr_ = r.find(W + 'footnoteReference')
        if fr_ is not None:
            runs.append(['FN', fns.get(fr_.get(W + 'id'), '')])
            continue
        if rp is not None and rp.find(W + 'vanish') is not None:
            continue
        t = ''.join(x.text or '' for x in r.iter(W + 't'))
        if not t:
            continue
        b = rp is not None and ((rp.find(W + 'b') is not None and val(rp, 'b') not in ('0', 'false'))
                                or (rp.find(W + 'bCs') is not None and val(rp, 'bCs') not in ('0', 'false')))
        if runs and runs[-1][0] != 'FN' and runs[-1][1] == b:
            runs[-1][0] += t
        else:
            runs.append([t, b])
    return runs


def load(path):
    z = zipfile.ZipFile(path)
    fns = {}
    if 'word/footnotes.xml' in z.namelist():
        fr = ET.fromstring(z.read('word/footnotes.xml'))
        for fn in fr.iter(W + 'footnote'):
            if fn.get(W + 'type') in ('separator', 'continuationSeparator', 'continuationNotice'):
                continue
            ps = []
            for p in fn.iter(W + 'p'):
                t = ''.join(x.text or '' for x in p.iter(W + 't'))
                if t.strip():
                    ps.append(t.strip())
            if ps:
                fns[fn.get(W + 'id')] = ' '.join(ps)
    root = ET.fromstring(z.read('word/document.xml'))
    out = []
    for p in root.find(W + 'body').iter(W + 'p'):
        ppr = p.find(W + 'pPr')
        ind = ppr.find(W + 'ind') if ppr is not None else None
        indent = 0
        if ind is not None:
            indent = max(int(ind.get(W + 'left') or ind.get(W + 'start') or 0), int(ind.get(W + 'right') or ind.get(W + 'end') or 0))
        szs = [int(val(r.find(W + 'rPr'), 'szCs') or val(r.find(W + 'rPr'), 'sz') or 0) for r in p.iter(W + 'r')
               if ''.join(x.text or '' for x in r.iter(W + 't')).strip()]
        runs = runs_of(p, fns)
        txt = ''.join(t for t, b in runs if t != 'FN')
        if not txt.strip():
            continue
        out.append(dict(style=val(ppr, 'pStyle'), indent=indent, sz=max(szs) if szs else 0, runs=runs, text=txt.strip()))
    return out, fns


def classify(key, paras):
    head = paras[:4]
    body = paras[4:]
    art = dict(title=head[0]['text'], sub=head[1]['text'], author=head[2]['text'], abstract=head[3]['text'], items=[])
    if key == 'shm':
        art['opening'] = body[0]['runs']
        body = body[1:]
    for p in body:
        t = p['text']
        short = len(t) <= 48 and not t.endswith(('.', ':', '?"', '."')) and not any(r[0] == 'FN' for r in p['runs'])
        if p['indent'] >= 600:
            kind = 'block'
        elif short and t.endswith(':'):
            kind = 'p'
        elif p['style'] == '2' and len(t) < 60:
            kind = 'sub'
        elif short and (key != 'shm' or p['sz'] >= 28):
            kind = 'sub'
        elif short and key == 'shm':
            kind = 'h3'
        else:
            kind = 'p'
        art['items'].append([kind, p['runs']])
    return art


ARTS = [('manovitz', 'src/a1_manovitz.docx'), ('eisenthal', 'src/a2_eisenthal.docx'), ('shm', 'src/a3_shm.docx'),
        ('surani', 'src/a4_surani.docx'), ('nati', 'src/a5_nati.docx')]
data = {}
with open('src/fulltext.txt', 'w', encoding='utf-8') as f:
    for key, path in ARTS:
        paras, fns = load(path)
        art = classify(key, paras)
        data[key] = art
        f.write(f'\n######## {key}  ({len(fns)} footnotes)\nTITLE {art["title"]}\nSUB {art["sub"]}\nAUTH {art["author"]}\nABS {art["abstract"]}\n')
        if 'opening' in art:
            f.write('OPEN ' + ''.join(r[0] if r[0] != 'FN' else '[FN]' for r in art['opening']) + '\n')
        for i, (k, runs) in enumerate(art['items']):
            s = ''.join(('[FN:' + r[1][:60] + ']') if r[0] == 'FN' else ('*' + r[0] + '*' if r[1] else r[0]) for r in runs)
            f.write(f'{i:02d} {k:5s} {s}\n')
json.dump(data, open('articles.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
for k, a in data.items():
    from collections import Counter
    print(k, Counter(x[0] for x in a['items']), sum(len(''.join(r[0] for r in x[1] if r[0] != 'FN')) for x in a['items']), 'chars')
