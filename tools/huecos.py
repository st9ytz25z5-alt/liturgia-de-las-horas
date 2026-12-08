"""Repone medias líneas hebreas que el PDF se salta (p. ej. Sal 110,4a «אַתָּה כֹהֵן לְעוֹלָם»).

Uso: python3 tools/huecos.py [--corrige] data/<id>.json [...]

Para cada salmo o cántico (bloques hebreos entre dos títulos) alinea sus palabras con el WLC.
Cuando falta parte de un versículo (no el versículo entero, que suele ser un corte litúrgico),
busca en los demás archivos una línea con exactamente esas palabras del mismo versículo y, con
--corrige, la copia con su glosa en el lugar que le corresponde. Anota cada cambio en
data/<id>.reparaciones.txt.  Sin --corrige sólo informa.
"""
import sys, os, re, json, glob, copy, difflib, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wlc

LET = re.compile(r'[א-ת]')
cons = lambda t: ''.join(LET.findall(t)).translate(str.maketrans('ךםןףץ', 'כמנפצ'))
words = lambda t: [x for x in re.split(r'[\s־׀׃]+', t) if LET.search(x)]
B = wlc.books()
DATA = os.path.join(os.path.dirname(HERE), 'data')


def bwords(b):
    return [cons(w) for c in b['c'] for w in words(c['o'])]


def segments(h):
    """Grupos de índices de bloques hebreos entre títulos."""
    seg = []
    for i, b in enumerate(h['b']):
        if b['k'] == 'head':
            if seg: yield seg
            seg = []
        elif b['k'] == 'l' and b.get('he'):
            seg.append(i)
    if seg: yield seg


def wlc_span(got):
    r = wlc.locate(wlc.Locator(), ''.join(got))
    if not r: return None
    bk, mp, a, b = r; bb = B[bk]; t0 = bb['cmap'][a]
    return [(cons(t), ref, bk, t0 + j) for j, (t, k, ref) in enumerate(bb['toks'][t0:bb['cmap'][b - 1] + 1]) if k == 'w']


def wtext(bk, t0, t1):
    """Texto WLC de los tokens t0..t1 tal como lo escribe la app."""
    out = ''
    for t, k, _ in B[bk]['toks'][t0:t1 + 1]:
        if k == 'w': out += ('' if not out or out.endswith('־') else ' ') + t
        elif k == 'maqqef': out += '־'
        elif k == 'paseq': out += '׀'
        elif k == 'sof-pasuq': out += '׃'
    return out


# Donantes: todas las líneas hebreas de todos los archivos, por secuencia de consonantes
DON = collections.defaultdict(list)
for p in sorted(glob.glob(os.path.join(DATA, '*.json'))):
    for h in json.load(open(p))['hours']:
        for b in h['b']:
            if b['k'] == 'l' and b.get('he') and all(c.get('g') for c in b['c']):
                DON[tuple(bwords(b))].append((os.path.basename(p), b))


def gaps(h):
    for seg in segments(h):
        owner = []   # palabra -> índice de bloque
        for i in seg:
            owner += [i] * len(bwords(h['b'][i]))
        got = [w for i in seg for w in bwords(h['b'][i])]
        toks = wlc_span(got)
        if not toks: continue
        ref = [t[0] for t in toks]
        verse = collections.Counter(t[1] for t in toks)
        for op, a1, a2, b1, b2 in difflib.SequenceMatcher(None, ref, got, autojunk=False).get_opcodes():
            if op != 'delete' or b1 == 0: continue
            if b1 < len(owner) and owner[b1] == owner[b1 - 1]: continue   # hueco dentro de una línea
            refs = sorted({toks[i][1] for i in range(a1, a2)})
            if len(refs) != 1 or a2 - a1 == verse[refs[0]]: continue
            yield seg, owner[b1 - 1], tuple(ref[a1:a2]), refs[0], toks[a1 - 1][1] != refs[0], toks[a1:a2 + 1]


def fix(path, write):
    d = json.load(open(path)); log = []
    for h in d['hours']:
        todo = []
        for seg, after, miss, vref, starts, tk in gaps(h):
            don = DON.get(miss)
            if not don and len(miss) <= 2 and tk[0][1] == vref:
                # palabra(s) suelta(s) al final de una línea (p. ej. «יָהּ»): se añade al último grupo
                c = h['b'][after]['c'][-1]
                t = wtext(tk[0][2], tk[0][3], tk[len(miss) - 1][3]).strip()
                prev = B[tk[0][2]]['toks'][tk[0][3] - 1][1]
                c['o'] = c['o'].rstrip('׃') + ('־' if prev == 'maqqef' else ' ') + t; c['add'] = 1
                log.append(f'{h["name"]} — {vref}: añadida al final de la línea la palabra que faltaba «{t}»')
                print(f'  {os.path.basename(path)} {h["name"]} {vref}: … {c["o"]}')
                continue
            if not don:
                print(f'  {os.path.basename(path)} {h["name"]} {vref}: falta «{" ".join(miss)}» (sin copia completa)')
                continue
            src, nb = don[0]
            nb = copy.deepcopy(nb)
            nb.pop('n', None); nb['add'] = 1
            if starts: nb['n'] = vref.split('.')[-1]
            # texto exacto del WLC, repartido entre los grupos de la copia
            i = 0
            for c in nb['c']:
                c.pop('fix', None); n = len(words(c['o']))
                if n == 0: continue
                bk, ta = tk[i][2], tk[i][3]
                tb = tk[i + n - 1][3]
                while tb + 1 < len(B[bk]['toks']) and B[bk]['toks'][tb + 1][1] in ('sof-pasuq', 'paseq'): tb += 1
                t = wtext(bk, ta, tb).strip()
                if len(words(t)) != n: t = c['o']   # por si acaso, deja la copia
                c['o'] = t; i += n
            todo.append((after, nb, src, vref))
        for after, nb, src, vref in sorted(todo, key=lambda x: -x[0]):
            nxt = h['b'][after + 1] if after + 1 < len(h['b']) else None
            if nb.get('n') and nxt and nxt.get('n') == nb['n']: nxt.pop('n')
            h['b'].insert(after + 1, nb)
            txt = ' '.join(c['o'] for c in nb['c'])
            log.append(f'{h["name"]} — {vref}: repuesta la línea que faltaba «{txt}» (copiada de {src})')
            print(f'  {os.path.basename(path)} {h["name"]} {vref}: + {txt}')
    if write and log:
        json.dump(d, open(path, 'w'), ensure_ascii=False, separators=(',', ':'))
        with open(path[:-5] + '.reparaciones.txt', 'a') as f:
            f.write('\n# Medias líneas hebreas que faltaban en el PDF (tools/huecos.py)\n' + '\n'.join(log) + '\n')
    return len(log)


if __name__ == '__main__':
    write = '--corrige' in sys.argv
    n = sum(fix(p, write) for p in sys.argv[1:] if p.endswith('.json'))
    print(n, 'líneas', 'repuestas' if write else 'por reponer')
