"""Devuelve a su verso hebreo las glosas que la extracción dejó sueltas.

Cuando la glosa de una línea hebrea ocupaba dos renglones en el PDF, a veces
quedó como líneas aparte (con el texto español como si fuera original) o como
rúbrica.  Este script la une de nuevo al verso hebreo que no tiene glosa.
Uso: python3 tools/glosas.py [--corrige] data/*.json
"""
import json, re, sys, os

LAT = re.compile(r'[æœǽÆ]|Glória|Ant\.|℟|℣|\b(et|est|in|qui|quæ|Dómin\w*|Deus|nobis|tuo|tua)\b')
NUM = re.compile(r'^[\d:,.\-abc ]+$')


def esp_line(b):
    if b.get('he') or b.get('k') != 'l' or not b.get('c'): return False
    if any(e.get('m') for e in b['c']): return False
    t = ' '.join(e['o'] for e in b['c'])
    if re.search(r'[Ͱ-Ͽἀ-῿֐-׿]', t) or LAT.search(t): return False
    return True


def key(c): return re.sub(r'[\s\u05C0]', '', ''.join(e['o'] for e in c))


def buenas(paths):
    """Versos hebreos bien glosados en algún archivo: texto → trozos con su glosa."""
    out = {}
    for p in paths:
        for H in json.load(open(p))['hours']:
            for b in H['b']:
                c = b.get('c') or []
                if b.get('he') and c and all('g' in e or NUM.match(e['o']) for e in c) and not any(NUM.match(e['o']) for e in c):
                    out.setdefault(key(c), c)
    return out


BUENAS = {}


def run(p, corrige):
    d = json.load(open(p)); log = []
    for H in d['hours']:
        B = H['b']; i = 0
        while i < len(B):
            b = B[i]
            falt = [e for e in b.get('c') or [] if 'g' not in e and not NUM.match(e['o'])] if b.get('he') else []
            if len(falt) == 1:
                j = i + 1; piezas = []
                while j < len(B):
                    x = B[j]
                    if x.get('k') == 'rub' and x.get('t') and not LAT.search(x['t']) and not re.search(r'\d', x['t']):
                        piezas.append(x['t'])
                    elif esp_line(x):
                        for e in x['c']:
                            piezas += [e['o']] + ([e['g']] if e.get('g') else [])
                    else: break
                    j += 1
                if piezas:
                    ok = BUENAS.get(key(b['c'])) if len(b['c']) == 1 else None
                    if ok:   # el mismo verso, bien glosado en otro día
                        g = ' | '.join(e['g'] for e in ok)
                    else:
                        g = ' '.join(s.strip() for s in reversed(piezas) if s.strip('\u200b '))   # los trozos salen de izquierda a derecha
                    log.append(f"{H['name']} v{b.get('n', '')}: {falt[0]['o']} ← «{g}»" + (' (como en otros días)' if ok else ''))
                    if corrige:
                        if ok:
                            b['c'] = [dict(e, fix=[]) if False else {k: v for k, v in e.items() if k != 'fix'} for e in ok]
                        else:
                            falt[0]['g'] = g
                        del B[i + 1:j]
            i += 1
    if corrige and log:
        json.dump(d, open(p, 'w'), ensure_ascii=False, separators=(',', ':'))
        with open(p.replace('.json', '.reparaciones.txt'), 'a') as f:
            f.write('\n== Glosas sueltas devueltas a su verso (tools/glosas.py) ==\n' + '\n'.join(log) + '\n')
    return log


if __name__ == '__main__':
    corrige = '--corrige' in sys.argv
    BUENAS.update(buenas([a for a in sys.argv[1:] if not a.startswith('--')]))
    for p in [a for a in sys.argv[1:] if not a.startswith('--')]:
        for l in run(p, corrige): print(os.path.basename(p) + '\t' + l)
