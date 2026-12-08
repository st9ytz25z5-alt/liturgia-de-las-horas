"""Ketiv/qere como los escribe el Códice de Leningrado.

El códice no trae la qere en el texto: pone las vocales y acentos de la qere
sobre las consonantes de la ketiv (por ejemplo דְּבָרָ֣ו en Sal 147,19, ketiv
דברו, qere דְּבָרָ֣יו).  El WLC separa las dos lecturas; aquí se rehace la
forma del códice para que las herramientas la usen en lugar de la ketiv sin
vocales.
"""
import re, unicodedata as u
from difflib import SequenceMatcher

LET = re.compile(r'[א-ת]')


def clusters(w):
    out = []
    for c in u.normalize('NFD', w):
        if LET.match(c): out.append([c, ''])
        elif out: out[-1][1] += c
    return out


def lform(ketiv, qere):
    k = LET.findall(ketiv); q = clusters(qere.replace('/', ''))
    marks = [''] * len(k)
    sm = SequenceMatcher(None, k, [c for c, _ in q], autojunk=False)
    for tag, a1, a2, b1, b2 in sm.get_opcodes():
        if tag == 'equal' or (tag == 'replace' and a2 - a1 == b2 - b1):
            for x in range(a2 - a1): marks[a1 + x] = q[b1 + x][1]
        elif tag == 'replace':   # longitudes distintas: reparte en orden y lo que sobre va a la última
            for x in range(a2 - a1): marks[a1 + x] = q[b1 + x][1] if b1 + x < b2 else ''
            if b2 - b1 > a2 - a1: marks[a2 - 1] += ''.join(m for _, m in q[b1 + a2 - a1:b2])
    for i in range(1, len(k)):
        # el shuruq o el holam de una vav de la qere, si caen sobre otra letra de la ketiv, pasan a la consonante
        # anterior como qibbuts u holam (שִׁילֹ֔ה, וְלֹ֣א, אֶזְכֹּ֥יר), como en las ediciones del códice
        if k[i] != '\u05D5' and not any('\u05B0' <= c <= '\u05BB' and c != '\u05B9' for c in marks[i]):
            if marks[i].startswith('\u05BC') and k[i] in '\u05D9': marks[i] = marks[i][1:]; marks[i - 1] += '\u05BB'
            elif '\u05B9' in marks[i]: marks[i] = marks[i].replace('\u05B9', ''); marks[i - 1] += '\u05B9'
    return u.normalize('NFC', ''.join(c + m for c, m in zip(k, marks)))


def pairs(xml):
    """(ketiv, forma del códice) de un libro del WLC en XML."""
    for m in re.finditer(r'<w type="x-ketiv"[^>]*>([^<]*)</w><note type="variant"><catchWord>[^<]*</catchWord>'
                         r'<rdg type="x-qere">((?:<w[^>]*>[^<]*</w>|<seg[^>]*>[^<]*</seg>|\s)*)</rdg>', xml):
        qs = re.findall(r'<w[^>]*>([^<]*)</w>', m.group(2))
        ks = m.group(1)
        if len(qs) == 1:
            yield ks.replace('/', ''), lform(ks, qs[0])


def codice(x):
    """Texto XML del WLC con cada ketiv escrita como en el códice y la qere quitada; la letra suspendida se conserva."""
    def kq(m):
        qs = re.findall(r'<w[^>]*>([^<]*)</w>', m.group(3))
        return m.group(1) + (lform(m.group(2), qs[0]) if len(qs) == 1 else m.group(2)) + '</w>'
    x = re.sub(r'(<w type="x-ketiv"[^>]*>)([^<]*)</w><note type="variant"><catchWord>[^<]*</catchWord>'
               r'<rdg type="x-qere">((?:<w[^>]*>[^<]*</w>|<seg[^>]*>[^<]*</seg>|\s)*)</rdg></note>', kq, x)
    return re.sub(r'<seg type="x-suspended">([^<]*)</seg>', r'\1', x)
