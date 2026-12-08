"""Acceso al Códice de Leningrado (WLC, morphhb) para alinear líneas hebreas.

Cada libro se convierte en una secuencia de tokens (palabras, maqaf, paseq,
sof pasuq) y en una cadena de consonantes con un mapa consonante → token, de
modo que una línea del PDF puede localizarse por sus consonantes aunque el PDF
haya perdido o inventado espacios.
"""
import glob, os, pickle, re, sys, unicodedata as u
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from difflib import SequenceMatcher

REF = os.environ.get('WLC_DIR', os.path.join(os.path.dirname(__file__), '..', 'ref'))
LET = re.compile(r'[א-ת]')
ORDER = ['Ps', 'Isa', 'Gen', 'Exod', 'Deut', 'Jer', 'Ezek', 'Prov', 'Job', 'Song', 'Zeph', 'Zech', 'Mic', 'Hos', 'Joel', 'Amos',
         'Hab', 'Hag', 'Mal', 'Lam', 'Eccl', 'Dan', 'Jonah', 'Nah', 'Obad', 'Lev', 'Num', 'Josh', 'Judg', 'Ruth', '1Sam', '2Sam',
         '1Kgs', '2Kgs', '1Chr', '2Chr', 'Ezra', 'Neh', 'Esth']
_BOOKS = None


def _parse(fn):
    x = open(fn, encoding='utf-8').read()
    from ketiv import codice
    x = codice(x)   # ketiv como en el códice (consonantes de la ketiv, vocales de la qere)
    x = re.sub(r'<note\b.*?</note>', '', x, flags=re.S)
    toks = []  # (texto, tipo, ref)
    for vm in re.finditer(r'<verse osisID="([^"]+)">(.*?)</verse>', x, flags=re.S):
        ref = vm.group(1)
        for m in re.finditer(r'<w\b[^>]*>([^<]*)</w>|<seg type="x-(maqqef|paseq|sof-pasuq)">([^<]*)</seg>', vm.group(2)):
            if m.group(1) is not None:
                toks.append((u.normalize('NFC', m.group(1).replace('/', '')), 'w', ref))
            else:
                toks.append((m.group(3), m.group(2), ref))
    cons, cmap, tstart = [], [], []
    for i, (t, k, _) in enumerate(toks):
        tstart.append(len(cons))
        if k == 'w':
            for c in LET.findall(t):
                cons.append(c); cmap.append(i)
    return {'toks': toks, 'cons': ''.join(cons), 'cmap': cmap, 'tstart': tstart}


def books():
    global _BOOKS
    if _BOOKS is None:
        pk = os.path.join(REF, 'wlc_books.pkl')
        if os.path.exists(pk):
            _BOOKS = pickle.load(open(pk, 'rb'))
        else:
            _BOOKS = {os.path.basename(f)[:-4]: _parse(f) for f in glob.glob(os.path.join(REF, '*.xml'))}
            pickle.dump(_BOOKS, open(pk, 'wb'))
    return _BOOKS


def consonants(t):
    return ''.join(LET.findall(u.normalize('NFD', t)))


class Locator:
    """Localiza líneas sucesivas: prefiere la continuación del último pasaje encontrado."""

    def __init__(self):
        self.last = None   # (libro, posición final en la cadena de consonantes)
        self.scope = None  # p. ej. 'Ps.113.' cuando el título del salmo lo indica
        self.emitted = None  # (libro, último token emitido)

    def set_scope(self, scope):
        if scope != self.scope:
            self.scope = scope; self.emitted = None
            if scope and self.last and not self._ref(*self.last).startswith(scope):
                self.last = None

    def _ref(self, bk, pos):
        b = books()[bk]; pos = min(max(pos, 0), len(b['cmap']) - 1)
        return b['toks'][b['cmap'][pos]][2]

    def find(self, cons):
        if len(cons) < 2:
            return None
        B = books()
        cands = []
        for bk in ORDER:
            if bk not in B:
                continue
            s = B[bk]['cons']; i = s.find(cons)
            while i >= 0:
                cands.append((bk, i)); i = s.find(cons, i + 1)
                if len(cands) > 400:
                    break
        if not cands:
            return None
        if self.last:
            lb, lp = self.last
            near = [c for c in cands if c[0] == lb and 0 <= c[1] - lp < 4000]
            if near:
                cands = [min(near, key=lambda c: c[1] - lp)]
        bk, i = cands[0]
        self.last = (bk, i + len(cons))
        return bk, i, i + len(cons)


def tokens_for(bk, i, j):
    """Tokens que cubren las consonantes [i, j) y, para cada palabra, el rango de consonantes que ocupa."""
    b = books()[bk]
    t0, t1 = b['cmap'][i], b['cmap'][j - 1]
    # incluir signos que siguen a la última palabra (sof pasuq, paseq, maqaf final)
    while t1 + 1 < len(b['toks']) and b['toks'][t1 + 1][1] in ('sof-pasuq', 'paseq'):
        t1 += 1
    out = []
    for k in range(t0, t1 + 1):
        t, kind, ref = b['toks'][k]
        out.append({'t': t, 'k': kind, 'ref': ref, 'n': len(LET.findall(t)) if kind == 'w' else 0})
    # recorte si la línea empieza o acaba a mitad de palabra
    return out, i - b['tstart'][t0], b['tstart'][t1] + out[-1]['n'] - j if out[-1]['k'] == 'w' else 0


def locate(loc, cons):
    """Alineación aproximada (tolera letras ausentes en el PDF).
    Devuelve (libro, {índice_pdf: índice_wlc}, inicio, fin) o None."""
    B = books(); cands = set()
    if loc.last:
        cands.add(loc.last)
    if loc.scope:   # comienzo del salmo indicado en el título
        bk = loc.scope.split('.')[0]
        if bk in B:
            b = B[bk]
            for ti, (t, k, ref) in enumerate(b['toks']):
                if k == 'w' and ref.startswith(loc.scope):
                    cands.add((bk, b['tstart'][ti])); break
    for L in (8, 6, 5, 4, 3):
        if len(cons) < L:
            continue
        for st in range(0, len(cons) - L + 1, max(1, L // 2)):
            sub = cons[st:st + L]
            for bk in ORDER:
                if bk not in B:
                    continue
                s = B[bk]['cons']; i = s.find(sub); n = 0
                while i >= 0 and n < 30:
                    cands.add((bk, max(0, i - st))); i = s.find(sub, i + 1); n += 1
        if len(cands) > 3:
            break
    if loc.scope:
        sc_c = {c for c in cands if loc._ref(*c).startswith(loc.scope) or loc._ref(c[0], c[1] + 1).startswith(loc.scope)}
        if sc_c:
            cands = sc_c
    best = None
    for bk, st in cands:
        w = B[bk]['cons'][st:st + len(cons) + 12]
        sm = SequenceMatcher(None, cons, w, autojunk=False)
        mp = {}
        for a, b, n in sm.get_matching_blocks():
            for q in range(n):
                mp[a + q] = st + b + q
        sc = len(mp) / max(1, len(cons))
        cont = loc.last == (bk, st)
        key = (round(sc, 3), cont, -ORDER.index(bk))
        if mp and (best is None or key > best[0]):
            best = (key, bk, mp)
    if not best or best[0][0] < 0.6:
        return None
    _, bk, mp = best
    b = B[bk]
    i0, i1 = min(mp.values()), max(mp.values()) + 1
    t0, t1 = b['cmap'][i0], b['cmap'][i1 - 1]
    start, end = b['tstart'][t0], b['tstart'][t1] + len(LET.findall(b['toks'][t1][0]))
    loc.last = (bk, end)
    return bk, mp, start, end
