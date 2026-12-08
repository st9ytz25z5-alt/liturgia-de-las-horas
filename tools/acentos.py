"""Revisa una a una las palabras hebreas cuyos acentos difieren del WLC.

Uso: python3 tools/acentos.py data/<id>.json [...]            # informe
     python3 tools/acentos.py --corrige data/<id>.json [...]  # además restaura los acentos perdidos

Para cada palabra que hebcheck marca «con acentos distintos» localiza su versículo en el WLC
(con la línea anterior y la siguiente) y la compara con la palabra del WLC de iguales
consonantes y vocales. Clasifica:
  acento      solo difieren los acentos (acento perdido o distinto, pashtá doble escrita como
             pashtá+pashtá en vez de qadmá+pashtá): con --corrige se toma la forma del WLC.
  mappiq     falta el punto de la he final (לָה → לָהּ): con --corrige se corrige.
  ortografia dagesh, holam de vav, puntos extraordinarios, ketiv/qere: se informa y se deja.
"""
import sys, os, re, json, unicodedata as u
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
_argv = sys.argv; sys.argv = [sys.argv[0]]
import rehaz as R
sys.argv = _argv

hc = R.hc
ACC = re.compile(r'[֑-ֽ֯׀׃]')   # acentos, meteg, paseq, sof pasuq
PASHTA = '֙'
HEBW = '[\u0591-\u05BD\u05BF\u05C1\u05C2\u05C4-\u05C7\u05D0-\u05EA]'   # letra o marca (no maqaf, paseq ni sof pasuq)
v1 = lambda w: hc['canon'](hc['norm'](w, False))
v2 = lambda w: hc['canon'](hc['norm'](w))


def marks(w):
    """Multiconjunto de acentos por letra: [(letra, frozenset(acentos))]."""
    out = []
    for c in u.normalize('NFD', w):
        if 'א' <= c <= 'ת': out.append([c, []])
        elif out and ACC.match(c): out[-1][1].append(c)
    return [(l, tuple(sorted(a))) for l, a in out]


def wlc_word(L, li, b, e, w):
    """La palabra del WLC que corresponde a w (mismas consonantes y vocales), o None."""
    ctx = ''.join(R.cons(''.join(x['o'] for x in L[k]['c'])) for k in range(max(0, li - 1), min(len(L), li + 2)))
    r = R.locate(ctx)
    if not r: return None
    bk, s, e2 = r; B = R.B[bk]
    off = sum(len(R.cons(''.join(x['o'] for x in L[k]['c']))) for k in range(max(0, li - 1), li))
    pre = ''.join(x['o'] for x in b['c'][:b['c'].index(e)]) + e['o'][:e['o'].find(w)]
    off += len(R.cons(pre))
    t_lo, t_hi = B['cmap'][s], B['cmap'][min(e2, len(B['cmap'])) - 1]
    cand = [i for i in range(t_lo, t_hi + 1) if B['toks'][i][1] == 'w' and v1(B['toks'][i][0]) == v1(w)]
    if not cand: return None
    i = min(cand, key=lambda i: abs(B['tstart'][i] - (s + off)))
    return B['toks'][i][0], B['toks'][i][2]


def bare(w):
    """La palabra sin acentos ni méteg, con qamats qatan = qamats (para comparar)."""
    return ''.join(c for c in u.normalize('NFD', w).replace('\u05C7', '\u05B8') if not ACC.match(c))


def classify(pdf, ref):
    if bare(pdf) == bare(ref): return 'acento'                  # solo cambian los acentos (incluida la pashtá doble)
    if bare(ref).replace('\u05BC', '') == bare(pdf).replace('\u05BC', '') and re.search('\u05D4\u05BC', u.normalize('NFD', ref)) and not re.search('\u05D4\u05BC', u.normalize('NFD', pdf)):
        return 'mappiq'                                         # falta el punto de la he final (לָה → לָהּ)
    return 'ortografia'                                         # dagesh, holam de vav, puntos extraordinarios...


def to_wlc(pdf, ref):
    """La forma del WLC, conservando el qamats qatan del PDF en la misma letra."""
    if '\u05C7' not in pdf: return u.normalize('NFC', ref)
    lp = [m for m in re.finditer(r'[\u05D0-\u05EA][^\u05D0-\u05EA]*', u.normalize('NFD', pdf))]
    lr = [m.group(0) for m in re.finditer(r'[\u05D0-\u05EA][^\u05D0-\u05EA]*', u.normalize('NFD', ref))]
    out = [r.replace('\u05B8', '\u05C7') if '\u05C7' in p.group(0) else r for p, r in zip(lp, lr)]
    return u.normalize('NFC', ''.join(out))


def run(p, corrige, exacto=False):
    d = json.load(open(p)); rows = []; changed = 0
    for H in d['hours']:
        L = [b for b in H['b'] if b.get('he')]
        for li, b in enumerate(L):
            for e in b['c']:
                for w in R.words(e['o']):
                    if v2(w) in hc['V2'] or v1(w) not in hc['V1']: continue
                    m = wlc_word(L, li, b, e, w)
                    if not m: rows.append((H['name'], b.get('n', ''), w, '?', '?', 'sin-localizar')); continue
                    ref, vref = m
                    k = classify(w, ref)
                    if k == 'ortografia' and exacto and re.search('[\u05B0-\u05BB\u05C7]', ref):   # no la ketiv sin vocales
                        k = 'exacto'
                    rows.append((H['name'], b.get('n', ''), w, ref, vref, k))
                    if corrige and k in ('acento', 'mappiq', 'exacto'):
                        # el WLC sin qamats qatan: conserva el del PDF si lo hay
                        new = to_wlc(w, ref) if k == 'exacto' else ref.replace('ָ', 'ׇ') if 'ׇ' in w and 'ׇ' not in ref and ref.count('ָ') == 1 else ref
                        e['o'] = re.sub(r'(?<!' + HEBW + r')' + re.escape(w) + r'(?!' + HEBW + r')', new, e['o'], count=1)
                        e.setdefault('fix', []).append(w); changed += 1
    if changed:
        json.dump(d, open(p, 'w'), ensure_ascii=False, separators=(',', ':'))
        with open(p.replace('.json', '.reparaciones.txt'), 'a') as f:
            f.write(('\n== Ortografía igualada al WLC (tools/acentos.py --exacto) ==\n' if exacto else '\n== Acentos restaurados según el WLC (tools/acentos.py) ==\n') +
                    '\n'.join(f'{h} v{n}: {w} → {r} ({v})' for h, n, w, r, v, k in rows if k in ('acento', 'mappiq', 'exacto')) + '\n')
    return rows


if __name__ == '__main__':
    corrige = '--corrige' in sys.argv; exacto = '--exacto' in sys.argv   # --exacto: también dagesh, holam de vav, puntos extraordinarios
    for p in [a for a in sys.argv[1:] if not a.startswith('--')]:
        for h, n, w, r, v, k in run(p, corrige, exacto):
            print(f'{os.path.basename(p)}\t{k}\t{v}\t{h} v{n}\tPDF {w}\tWLC {r}')
