"""Corrige acentos latinos mal puestos (errores del PDF o de la extracción).

Cada corrección lleva la forma correcta según la acentuación de la Liturgia
Horarum (y, casi siempre, según la forma que el mismo breviario usa en los
demás lugares).  Uso: python3 tools/latin_acentos.py [--corrige] data/*.json
"""
import json, re, sys, os, unicodedata as u

FIX = {
    'Allelú́ia': 'Allelúia', 'allelú́ia': 'allelúia',   # acento duplicado
    'púerórum': 'puerórum', 'téneritúdo': 'teneritúdo', 'confessí': 'conféssi',
    'instrúis': 'ínstruis', 'permánens': 'pérmanens', 'Quícumque': 'Quicúmque', 'quícumque': 'quicúmque',
    'paupérum': 'páuperum', 'libéra': 'líbera', 'homínum': 'hóminum', 'púrifica': 'purífica',
    'candída': 'cándida', 'paupértate': 'paupertáte', 'Moýses': 'Móyses', 'dulcedínem': 'dulcédinem',
    'indígentibus': 'indigéntibus', 'misericórdiarum': 'misericordiárum', 'difficíle': 'diffícile',
    'regímen': 'régimen', 'festivítate': 'festivitáte', 'própinquam': 'propínquam', 'própinqua': 'propínqua',
    'mansérint': 'mánserint', 'viscéra': 'víscera', 'sanguínis': 'sánguinis', 'quáerite': 'quǽrite',
}
B = r'[\wáéíóúýǽæœǼ]'


def run(p, corrige):
    d = json.load(open(p)); log = []
    for H in d['hours']:
        for b in H['b']:
            if b.get('he'): continue
            for e in b.get('c') or []:
                o = u.normalize('NFC', e['o'])
                for bad, good in FIX.items():
                    pat = r'(?<!' + B + ')' + re.escape(u.normalize('NFC', bad)) + r'(?!' + B + ')'
                    if re.search(pat, o):
                        o = re.sub(pat, good, o); log.append(f"{H['name']}: {bad} → {good}")
                        e.setdefault('fix', []).append(bad)
                if corrige: e['o'] = o if o != u.normalize('NFC', e['o']) else e['o']
    if corrige and log:
        json.dump(d, open(p, 'w'), ensure_ascii=False, separators=(',', ':'))
        with open(p.replace('.json', '.reparaciones.txt'), 'a') as f:
            f.write('\n== Acentos latinos corregidos (tools/latin_acentos.py) ==\n' + '\n'.join(log) + '\n')
    return log


if __name__ == '__main__':
    c = '--corrige' in sys.argv
    for p in [a for a in sys.argv[1:] if not a.startswith('--')]:
        for l in run(p, c): print(os.path.basename(p) + '\t' + l)
