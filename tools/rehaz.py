"""Rehace con el WLC los grupos hebreos que hebcheck no reconoce (palabras desordenadas o partidas).

Uso: python3 tools/rehaz.py data/<id>.json [...]

Para cada grupo («chunk») con alguna palabra fuera del vocabulario del WLC:
  1. localiza su línea en el WLC con el contexto (línea anterior, la línea, la siguiente);
  2. busca allí la secuencia de palabras cuyas consonantes coinciden con las del grupo
     (sin importar el orden: el PDF las desordena);
  3. sustituye el grupo por esas palabras del WLC y lo marca como reparado ("fix").
Lo que no se puede resolver con seguridad se deja igual y se avisa.
Anota cada cambio en data/<id>.reparaciones.txt.
"""
import sys, os, re, json, pickle, collections, difflib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wlc

LET = re.compile(r'[א-ת]')
cons = lambda t: ''.join(LET.findall(t)).translate(str.maketrans('ךםןףץ', 'כמנפצ'))
words = lambda t: [x for x in re.split(r'[\s־׀׃]+', t) if LET.search(x)]

# vocabulario de hebcheck (palabras del WLC sin acentos)
sys.argv, _argv = [sys.argv[0]], sys.argv
src = open(os.path.join(HERE, 'hebcheck.py')).read()
cut = src.index("d=json.load(open(")
hc = {'__file__': os.path.join(HERE, 'hebcheck.py'), '__name__': 'hebcheck', '__doc__': src.split('"""')[1]}
sys.argv = ['hebcheck.py', os.devnull]
exec(compile(src[:cut], 'hebcheck', 'exec'), hc)
sys.argv = _argv
ok = lambda w: hc['canon'](hc['norm'](w, False)) in hc['V1']

B = wlc.books(); BK = next(k for k in B if 'Ps' in k)


def wtext(bk, t0, t1):
    """Texto WLC de los tokens t0..t1 (palabras, maqaf, paseq, sof pasuq) como lo escribe la app."""
    out = ''
    for t, k, _ in B[bk]['toks'][t0:t1 + 1]:
        if k == 'w': out += ('' if not out or out.endswith('־') else ' ') + t
        elif k == 'maqqef': out += '־'
        elif k == 'paseq': out += '׀'
        elif k == 'sof-pasuq': out += '׃'
    return out


def locate(ctx):
    """Busca la cadena de consonantes ctx en todo el WLC; devuelve (libro, inicio, fin) o None."""
    best = None
    for bk, b in B.items():
        C = b['cons'].translate(str.maketrans('ךםןףץ', 'כמנפצ'))
        for a in range(0, max(1, len(ctx) - 5), 2):          # anclas de 6 letras
            key = ctx[a:a + 6]
            if len(key) < 6: break
            i = C.find(key)
            while i != -1:
                s = max(0, i - a - 6); e = min(len(C), i - a + len(ctx) + 6)
                r = difflib.SequenceMatcher(None, ctx, C[s:e], autojunk=False).ratio()
                if not best or r > best[0]: best = (r, bk, s, e)
                i = C.find(key, i + 1)
                if best and best[0] > 0.97: return best[1:]
    return best[1:] if best and best[0] > 0.6 else None


def fix_chunk(bk, s, e, ch, off=None):
    """Tokens del WLC en [s,e) (posiciones de consonantes) cuyo multiconjunto de consonantes = el del grupo."""
    b = B[bk]; want = collections.Counter(cons(ch))
    t_lo, t_hi = b['cmap'][s], b['cmap'][min(e, len(b['cmap'])) - 1]
    W = [i for i in range(t_lo, t_hi + 1) if b['toks'][i][1] == 'w']
    hits = []
    for i in range(len(W)):
        acc = collections.Counter()
        for j in range(i, len(W)):
            acc += collections.Counter(cons(b['toks'][W[j]][0]))
            if acc == want: hits.append((W[i], W[j])); break
            if sum(acc.values()) > sum(want.values()): break
    if not hits:   # puede faltar una letra (p. ej. la vav de רַכּוּ): una de diferencia, como mucho
        for i in range(len(W)):
            acc = collections.Counter()
            for j in range(i, len(W)):
                acc += collections.Counter(cons(b['toks'][W[j]][0]))
                d = (acc - want) + (want - acc)
                if sum(d.values()) == 1 and sum(acc.values()) == sum(want.values()) + 1: hits.append((W[i], W[j])); break
                if sum(acc.values()) > sum(want.values()) + 1: break
    hits = sorted(set(hits))
    if len(hits) > 1 and off is not None:   # varias soluciones: la que cae donde está el grupo en su contexto
        pos = lambda h: b['tstart'][h[0]]
        hits.sort(key=lambda h: abs(pos(h) - (s + off)))
        if abs(pos(hits[0]) - (s + off)) + 3 >= abs(pos(hits[1]) - (s + off)): return None
        hits = hits[:1]
    if len(hits) != 1: return None
    t0, t1 = hits[0]
    while t1 + 1 < len(b['toks']) and b['toks'][t1 + 1][1] in ('sof-pasuq', 'paseq'): t1 += 1
    return wtext(bk, t0, t1)


def run(p):
    d = json.load(open(p)); log = []
    for H in d['hours']:
        L = [b for b in H['b'] if b.get('he')]
        for li, b in enumerate(L):
            for e in b['c']:
                bad = [w for w in words(e['o']) if not ok(w)]
                if not bad: continue
                ctx = ''.join(cons(''.join(x['o'] for x in L[k]['c'])) for k in range(max(0, li - 1), min(len(L), li + 2)))
                r = locate(ctx)
                k0 = max(0, li - 1)
                off = sum(len(cons(''.join(x['o'] for x in L[k]['c']))) for k in range(k0, li))
                off += len(cons(''.join(x['o'] for x in b['c'][:b['c'].index(e)])))
                new = fix_chunk(*r, e['o'], off) if r else None
                if not new or not all(ok(w) for w in words(new)):
                    log.append(f"SIN RESOLVER {H['name']} v{b.get('n', '')}: {e['o']}"); continue
                log.append(f"{H['name']} v{b.get('n', '')}: {e['o']} → {new}")
                e.setdefault('fix', []).append(e['o']); e['o'] = new
    if log:
        json.dump(d, open(p, 'w'), ensure_ascii=False, separators=(',', ':'))
        rp = p.replace('.json', '.reparaciones.txt')
        with open(rp, 'a') as f: f.write('\n== Grupos rehechos con el WLC (tools/rehaz.py) ==\n' + '\n'.join(log) + '\n')
    return log


if __name__ == '__main__':
    for p in sys.argv[1:]:
        for l in run(p): print(os.path.basename(p), l)
