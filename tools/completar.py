"""Completa los salmos que el breviario abrevia.

Uso: python3 tools/completar.py data/<id>.json [...]

Inserta los versículos o medios versículos que el PDF omite, con el texto
hebreo del Códice de Leningrado (WLC) y una glosa española escrita aparte
(no procede del breviario). Cada línea o grupo añadido lleva "add":1, y la
app los muestra sombreados. Se puede ejecutar varias veces: lo que ya está
no se vuelve a añadir.
"""
import json, re, sys, copy, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wlc

cons = lambda t: re.sub(r'[^א-ת]', '', t)

def L(n, *chunks):
    """Línea hebrea: chunks = (hebreo, glosa) o (hebreo, glosa, '*')."""
    b = {'k': 'l', 'c': [], 'he': 1, 'add': 1}
    if n: b['n'] = str(n)
    for ch in chunks:
        e = {'o': ch[0], 'g': ch[1]}
        if len(ch) > 2: e['a'] = 1
        b['c'].append(e)
    return b

# (docs, salmo [cabecera contiene], ancla [consonantes con que empieza la línea], modo, líneas)
#  modo 'after': inserta tras la línea ancla; 'end': tras la última línea hebrea del salmo;
#  'append': añade grupos al final de la línea ancla.
ADD = [
    # Ps 141 (140), 1-9
    (['adv-dom1'], '140 (141)', 'אלתטלבי', 'after', [
        L(None, ('לְהִתְע֘וֹלֵ֤ל עֲלִל֨וֹת׀', 'para cometer acciones'), ('בְּרֶ֗שַׁע', 'con maldad'))]),
    (['adv-dom1'], '140 (141)', 'יהלמני', 'after', [
        L(None, ('שֶׁ֣מֶן רֹ֭אשׁ', 'es óleo para la cabeza'), ('אַל־יָנִ֣י רֹאשִׁ֑י', 'no lo rehúse mi cabeza', '*'))]),
    (['adv-dom1'], '140 (141)', None, 'end', [
        L(10, ('יִפְּל֣וּ', 'caigan'), ('בְמַכְמֹרָ֣יו', 'en sus propias redes'), ('רְשָׁעִ֑ים', 'los malvados', '*')),
        L(None, ('יַ֥חַד אָ֝נֹכִ֗י', 'mientras yo, a la vez,'), ('עַֽד־אֶעֱבֽוֹר׃', 'paso de largo'))]),
    # Ps 63 (62), 2-9
    (['adv-dom1', 'inmaculada'], '62 (63)', None, 'end', [
        L(10, ('וְהֵ֗מָּה', 'pero ellos'), ('לְ֭שׁוֹאָה', 'para mi ruina'), ('יְבַקְשׁ֣וּ נַפְשִׁ֑י', 'buscan mi vida', '*')),
        L(None, ('יָ֝בֹ֗אוּ', 'irán'), ('בְּֽתַחְתִּיּ֥וֹת הָאָֽרֶץ׃', 'a lo profundo de la tierra')),
        L(11, ('יַגִּירֻ֥הוּ', 'serán entregados'), ('עַל־יְדֵי־חָ֑רֶב', 'al filo de la espada', '*')),
        L(None, ('מְנָ֖ת שֻׁעָלִ֣ים', 'pasto de chacales'), ('יִהְיֽוּ׃', 'serán')),
        L(12, ('וְהַמֶּלֶךְ֮', 'y el rey'), ('יִשְׂמַ֪ח', 'se alegrará'), ('בֵּאלֹ֫הִ֥ים', 'en Dios')),
        L(None, ('יִ֭תְהַלֵּל', 'se gloriará'), ('כׇּל־הַנִּשְׁבָּ֣ע בּ֑וֹ', 'todo el que jura por él', '*')),
        L(None, ('כִּ֥י יִ֝סָּכֵ֗ר', 'porque será cerrada'), ('פִּ֣י דֽוֹבְרֵי־שָֽׁקֶר׃', 'la boca de los mentirosos'))]),
    # Ps 118 (117), 27b
    (['adv-dom1', 'adv-dom2', 'adv-dom3'], '117 (118)', 'אליהוה', 'after', [
        L(None, ('אִסְרוּ־חַ֥ג', 'atad la víctima de la fiesta'), ('בַּעֲבֹתִ֑ים', 'con cuerdas', '*'))]),
    # Ps 110 (109), 4b y 6
    (['adv-dom1', 'adv-dom2', 'adv-dom3'], '109 (110)', 'נשבעיהוה', 'after', [
        L(None, ('אַתָּֽה־כֹהֵ֥ן', 'tú eres sacerdote'), ('לְעוֹלָ֑ם', 'para siempre', '*'))]),
    (['adv-dom1', 'adv-dom2', 'adv-dom3'], '109 (110)', 'מחץביום', 'after', [
        L(6, ('יָדִ֣ין', 'juzgará'), ('בַּ֭גּוֹיִם', 'a las naciones'), ('מָלֵ֣א גְוִיּ֑וֹת', 'las llenará de cadáveres', '*')),
        L(None, ('מָ֥חַץ רֹ֝֗אשׁ', 'quebrantará cabezas'), ('עַל־אֶ֥רֶץ רַבָּֽה׃', 'sobre la ancha tierra'))]),
    # Ps 23 (22), 4b
    (['adv-dom2'], '22 (23)', 'לאאירא', 'append', [
        L(None, ('כִּי־אַתָּ֥ה עִמָּדִ֑י', 'porque tú estás conmigo', '*'))]),
    # Ps 93 (92), 1b
    (['adv-dom3'], '92 (93)', 'יהוהמלך', 'after', [
        L(None, ('לָבֵ֣שׁ יְ֭הוָה', 'YHWH se ha vestido'), ('עֹ֣ז הִתְאַזָּ֑ר', 'se ha ceñido de poder', '*'))]),
    # Ps 111 (110), 10b
    (['adv-dom3'], '110 (111)', 'ראשיתחכמה', 'after', [
        L(None, ('שֵׂ֣כֶל ט֭וֹב', 'buen juicio (tienen)'), ('לְכׇל־עֹשֵׂיהֶ֑ם', 'todos los que los practican', '*'))]),
]

# Ps 95 del Invitatorio: el breviario completo trae los vv. 6-9 con su glosa y su latín (Domingo III)
PS95 = ('inmaculada', 'adv-dom3')


def psalm_ranges(B, key):
    """Rangos [i0, i1) de las líneas de cada cabecera que contiene key (un salmo puede venir en secciones I, II, III)."""
    out = []
    for i0, b in enumerate(B):
        if b['k'] == 'head' and key in b['t']:
            i1 = next((i for i in range(i0 + 1, len(B)) if B[i]['k'] == 'head' or (B[i]['k'] == 'l' and not B[i].get('he') and 'Glória' in json.dumps(B[i], ensure_ascii=False))), len(B))
            out.append((i0, i1))
    return out


def apply(doc_id, d):
    n = 0
    for docs, ps, anc, mode, lines in ADD:
        if doc_id not in docs: continue
        for H in d['hours']:
            B = H['b']
            R = psalm_ranges(B, ps)
            if not R: continue
            have = cons(''.join(e['o'] for i0, i1 in R for b in B[i0:i1] if b.get('he') for e in b['c']))
            if cons(''.join(e['o'] for e in lines[0]['c'])) in have: continue
            if mode == 'end':
                i0, i1 = R[-1]
                pos = max(i for i in range(i0, i1) if B[i].get('he')) + 1
                B[pos:pos] = copy.deepcopy(lines)
            else:
                hits = [i for i0, i1 in R for i in range(i0, i1) if B[i].get('he') and cons(''.join(e['o'] for e in B[i]['c'])).startswith(anc)]
                if not hits: sys.exit(f'{doc_id}: no encuentro la línea «{anc}» en {ps}')
                pos = hits[0]
                if mode == 'after': B[pos + 1:pos + 1] = copy.deepcopy(lines)
                else: B[pos]['c'] += [dict(e, add=1) for e in copy.deepcopy(lines[0]['c'])]
            n += 1
    if doc_id == PS95[0]:
        src = json.load(open(f'data/{PS95[1]}.json'))
        S = next(H for H in src['hours'] if H['name'] == 'AD INVITATORIUM')['b']
        T = next(H for H in d['hours'] if H['name'] == 'AD INVITATORIUM')['b']
        if not any(b.get('n') == '6' for b in T):
            s6 = next(i for i, b in enumerate(S) if b.get('n') == '6')
            s10 = next(i for i, b in enumerate(S) if b.get('n') == '10')
            t7 = next(i for i, b in enumerate(T) if b.get('n') == '7')
            t10 = next(i for i, b in enumerate(T) if b.get('n') == '10')
            key = lambda b: cons(''.join(e['o'] for e in b['c'])) if b.get('he') else re.sub(r'\W', '', b.get('t', ''))
            old = {key(b) for b in T[t7:t10]}
            T[t7:t10] = [copy.deepcopy(b) if key(b) in old else dict(copy.deepcopy(b), add=1) for b in S[s6:s10]]
            n += 1
    return n


# Títulos de los salmos (v. 1 del texto hebreo), que el breviario no trae.
# salmo: [(número de palabras del WLC, glosa), ...]; si cubren todo el v. 1, el título es el versículo entero.
TITLES = {
    '16': [(2, 'poema de David')],
    '23': [(2, 'salmo de David')],
    '63': [(2, 'salmo de David'), (3, 'cuando estaba en el desierto de Judá')],
    '76': [(1, 'al maestro de coro'), (1, 'con instrumentos de cuerda'), (2, 'salmo de Asaf'), (1, 'cántico')],
    '110': [(2, 'de David, salmo')],
    '122': [(2, 'cántico de las subidas'), (1, 'de David')],
    '127': [(2, 'cántico de las subidas'), (1, 'de Salomón')],
    '141': [(2, 'salmo de David')],
    '142': [(2, 'poema de David'), (2, 'cuando estaba en la cueva'), (1, 'oración')],
}


def wlc_words(ref):
    """Palabras del versículo tal como las escribe la app (maqaf, paseq y sof pasuq pegados)."""
    B = wlc.books(); bk = next(k for k in B if k.startswith('Ps') or 'Ps' in k)
    out = []
    for t, k, r in B[bk]['toks']:
        if r != ref: continue
        if k == 'w':
            if out and out[-1].endswith('־'): out[-1] += t
            else: out.append(t)
        elif k == 'maqqef': out[-1] += '־'
        elif k == 'paseq': out[-1] += '׀'
        elif k == 'sof-pasuq': out[-1] += '׃'
    return out


def titles(doc_id, d):
    n = 0
    for H in d['hours']:
        B = H['b']
        for i, b in enumerate(B):
            if b['k'] != 'head': continue
            m = re.search(r'salmus\s*(\d+)\s*(?:[AB]\s*)?(?:\((\d+))?', b['t'], re.I)
            if not m: continue
            ps = m.group(2) or m.group(1)
            if ps not in TITLES: continue
            j = next((k for k in range(i + 1, len(B)) if B[k].get('he')), None)
            if j is None or B[j].get('tit'): continue
            words = wlc_words(f'Ps.{ps}.1')
            whole = sum(c for c, _ in TITLES[ps]) == len(words)
            if B[j].get('n') != ('2' if whole else '1'): continue   # solo al comienzo del salmo
            line = {'k': 'l', 'c': [], 'he': 1, 'add': 1, 'tit': 1, 'n': '1'}
            w = 0
            for c, g in TITLES[ps]:
                line['c'].append({'o': ' '.join(words[w:w + c]).replace('־ ', '־'), 'g': g}); w += c
            if not whole: B[j].pop('n', None)
            B.insert(j, line); n += 1
    return n


if __name__ == '__main__':
    for p in sys.argv[1:]:
        doc_id = re.sub(r'^.*/|\.json$', '', p)
        d = json.load(open(p))
        n = apply(doc_id, d) + titles(doc_id, d)
        json.dump(d, open(p, 'w'), ensure_ascii=False, separators=(',', ':'))
        print(p, n, 'pasajes añadidos')
