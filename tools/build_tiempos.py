"""Genera el propio del tiempo fuera de diciembre a partir del PDF del breviario, con claves que sirven
para cualquier año (el calendario de index.html decide qué clave toca cada día):

- Tiempo de Navidad: navidad, nav-1226 … nav-1231, sagrada-familia, nav-0101, nav-dom2, nav-0102 … nav-0112,
  epifania, bautismo.
- Cuaresma: cua-ceniza, cua-0f5/0f6/0sab (tras Ceniza), cua-dom1 … cua-dom5, cua-w{1-5}-{f2…sab}, ramos,
  ss-f2 … ss-f5 (con la Misa vespertina de la Cena: Vísperas), viernes-santo, sabado-santo.
- Tiempo pascual: pascua, pas-oct-{f2…sab}, pas-dom2 … pas-dom7, pas-w{2-7}-{f2…sab}, ascension, pentecostes.
- Solemnidades del Señor en el T.O.: trinidad, corpus, sagrado-corazon, cristo-rey.
- Domingos del T.O.: to-dom2 … to-dom33 = domingo del salterio (semana ((N-1)%4)+1) con las antífonas
  del Benedictus y del Magníficat de los años A, B y C y la oración del domingo.

Uso: python3 tools/build_tiempos.py breviario.pdf [carpeta-caché] [clave …]
Requiere pymupdf y el WLC en ref/ (tools/hebcheck.py lo descarga). Los tramos están en tools/units_tiempos.py.
"""
import sys,os,json,re,copy,subprocess,tempfile
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(HERE)
sys.path.insert(0,HERE)
import build_dic2026 as B
from units_tiempos import UNITS
txt=B.txt
ROM=['','I','II','III','IV','V','VI','VII']
FER=['dom','f2','f3','f4','f5','f6','sab']

def hebcheck(raw,fn):
    subprocess.run([sys.executable,os.path.join(HERE,'hebcheck.py'),raw,fn],check=True,stdout=subprocess.DEVNULL)
B.hebcheck=hebcheck

def fixgloss(bs):
    """Líneas latinas sin glosa seguidas de su glosa en líneas sueltas (fallo de maquetación del PDF)."""
    out=[];i=0
    while i<len(bs):
        b=bs[i]
        if b['k']=='l' and b.get('c') and all(not e.get('g') for e in b['c']) and not b.get('he'):
            n=len(b['c']);gl=[];j=i+1
            while j<len(bs) and len(gl)<n:
                x=bs[j]
                if x['k']=='l' and x.get('c') and all(not e.get('g') for e in x['c']) and len(x['c'])==1 and re.match(r'^[¿¡a-záéíóúñ(]',x['c'][0]['o']) : gl.append(x['c'][0]['o'])
                elif x['k']=='rub' and re.match(r'^[¿¡a-záéíóúñ]',x['t']) and not re.search(r'[Ææœ]|Ad |Ant\.',x['t']): gl.append(x['t'])
                else: break
                j+=1
            if gl:
                b=copy.deepcopy(b)
                for e,g in zip(b['c'],gl): e['g']=g
                out.append(b);i=j;continue
        out.append(b);i+=1
    return out

# ---------------- domingos del Tiempo ordinario ----------------
SEC={'m1':re.compile(r'Ad Magnificat \(I Vesp'),'b':re.compile(r'Ad Benedictus'),'m2':re.compile(r'Ad Magnificat \(II Vesp')}
DOM=re.compile(r'Dominica ([IVXL]+) per annum(?: Anno ([ABC]))?')
def rom2int(r):
    v={'I':1,'V':5,'X':10,'L':50};n=0
    for a,b in zip(r,r[1:]+' '): n+=-v[a] if b!=' ' and v[b]>v[a] else v[a]
    return n
def propria_to(U):
    """{N:{'ant':{'A':{'m1':[…],'b':[…],'m2':[…]},…},'or':[…],'or_hm':rub}}"""
    P={}
    cur=None;yr=None;sec=None
    for b in fixgloss(U['to-ant']['hours'][0]['b']):
        t=txt(b)
        if b['k']=='rub':
            m=DOM.search(t)
            if m: cur=rom2int(m.group(1));yr=m.group(2);sec=None
            for k,r in SEC.items():
                if r.search(t): sec=k
            continue
        if b['k']=='l' and re.search(r'^oratio ▸|◂|▴',t): sec=None;continue
        if cur and yr and sec: P.setdefault(cur,{'ant':{}})['ant'].setdefault(yr,{}).setdefault(sec,[]).append(b)
    cur=None
    for b in fixgloss(U['to-or']['hours'][0]['b']):
        t=txt(b)
        if b['k']=='rub':
            m=DOM.search(t)
            if m: cur=rom2int(m.group(1));P.setdefault(cur,{'ant':{}})['or']=[];continue
            if t.startswith('In Hora media'): P[cur]['or_hm']=t;continue
        if b['k']=='l' and re.search(r'◂|▴',t): continue
        if cur: P[cur]['or'].append(b)
    return P

def is_ph(b,what):
    return b['k']=='l' and re.match(what,txt(b))
def to_dom(n,pr):
    wk=(n-1)%4+1
    ps=json.load(open(os.path.join(ROOT,'data',f'ps{wk}-dom.json')))
    doc={'title':f'DOMINICA {ROM[n] if n<8 else B_rom(n)} PER ANNUM','es':f'Domingo {B_rom(n)} del Tiempo ordinario','hours':[]}
    for h in ps['hours']:
        bs=[];sec={'AD I VESPERAS':'m1','AD LAUDES MATUTINAS':'b','AD II VESPERAS':'m2'}.get(h['name'])
        for b in h['b']:
            if is_ph(b,r'^Ant\. propria dominicæ et cycli') and sec:
                for y in 'ABC':
                    a=pr['ant'].get(y,{}).get(sec)
                    if a:
                        a=copy.deepcopy(a);a[0]['c']=[{'o':'Ant.','m':1}]+a[0]['c']
                        bs.append({'k':'year','t':y});bs+=a
                continue
            if is_ph(b,r'^Oratio propria dominicæ'):
                o=copy.deepcopy(pr.get('or') or [])
                if h['name']=='AD HORAM MEDIAM' and pr.get('or_hm'):
                    o=[x for x in o if not re.match(r'^(Per Dóminum|Fílium tuum|in unitáte|per ómnia|℟)',txt(x))]
                    o.append({'k':'l','c':[{'o':'Per Christum Dóminum nostrum.','g':'Por Cristo nuestro Señor.'}]})
                    o.append({'k':'l','c':[{'o':'℟. Amen.','g':'Amén.'}]})
                bs+=o;continue
            bs.append(b)
        doc['hours'].append({'name':h['name'],'b':bs})
    return doc
def B_rom(n):
    out='';
    for v,s in [(10,'X'),(9,'IX'),(5,'V'),(4,'IV'),(1,'I')]:
        while n>=v: out+=s;n-=v
    return out

# ---------------- propio del tiempo ----------------
def romans(s):
    """'I–IV' → {1,2,3,4}; 'I, III, V' / 'II Y VI' / 'II, III, IV & V' → conjunto."""
    s=s.replace('—','–');out=set()
    for a,b in re.findall(r'\b([IVX]+)\s*–\s*([IVX]+)\b',s): out|=set(range(rom2int(a),rom2int(b)+1))
    s=re.sub(r'\b([IVX]+)\s*–\s*([IVX]+)\b','',s)
    out|={rom2int(r) for r in re.findall(r'\b([IVX]+)\b',s)}
    return out
PSHEB=re.compile(r'^PSALMODIA HEBD\.\s*(.+?)(?:\s+PASCHÆ)?$')
CONT={'PASCHÆ','HEBDOMADA)','TERTIAM','SEXTAM','NONAM','ANNO LITURGICO)'}
def merge_heads(bs):
    """Une rótulos partidos en dos líneas («LECTIO BREVIS ET VERSUS — AD» + «TERTIAM»)."""
    out=[]
    for b in bs:
        if b['k']=='head' and out and out[-1]['k']=='head' and txt(b).strip() in CONT:
            out[-1]=dict(out[-1],t=out[-1]['t'].rstrip()+' '+b['t'].strip());continue
        out.append(b)
    return out
def wfilter(bs,w):
    """Deja solo lo de la semana w (Cuaresma I–V, Pascua II–VII); fuera los marcadores de semana."""
    out=[];scope=None;kind=None
    for b in merge_heads(bs):
        t=txt(b).strip()
        if b['k']=='head':
            m=PSHEB.match(t)
            if m:
                scope=romans(m.group(1));kind='ps'
                if w in scope: out.append({'k':'head','t':'PSALMODIA'})
                continue
            if re.match(r'^LECTIO BREVIS —',t) and kind=='opt': pass     # lectura propia de una semana
            elif B.END.match(t) or t.startswith(('CANTICUM EVANGELICUM','HYMNI')): scope=None
            elif kind=='opt': scope=None   # p. ej. el salmo del Invitatorio tras las antífonas de cada semana
        if b['k']=='opt':
            if re.search(r'Post Ascensionem',t): scope=set();kind='opt';continue
            if re.search(r'Ante Ascensionem|Ante Asc\.',t) and not re.search(r'Hebd',t):
                scope=None
                if re.search(r'libitum',t): out.append({'k':'rub','t':'Vel ad libitum:'})
                continue
            if re.search(r'Hebd',t):
                scope=romans(t.split('Hebd',1)[1]);kind='opt'
                if w in scope and re.search(r'ad lib',t): out.append({'k':'rub','t':'Vel ad libitum:'})
                continue
        if scope is not None and w not in scope: continue
        out.append(b)
    return conclusio_last(out)
CONCL_L=re.compile(r'^(V/|R/|℣|℟|Benedic|Deo grát|Dóminus nos|Dómino|et ad vitam|grátias|Amen|Allel)')
def conclusio_last(bs):
    i=next((i for i,b in enumerate(bs) if b['k']=='head' and txt(b).strip().upper().startswith('CONCLUSIO')),None)
    if i is None: return bs
    j=i+1
    while j<len(bs) and bs[j]['k']=='l' and CONCL_L.match(txt(bs[j]).strip()): j+=1
    if j==len(bs): return bs
    return bs[:i]+bs[j:]+bs[i:j]

def has_psalms(bs):
    return any(b['k']=='head' and re.match(r'^(PSALMUS|CANTICUM(?! EVANGELICUM))',txt(b).strip(),re.I) for b in bs)
PSM={'k':'ps'}   # index.html pone aquí la salmodia del salterio (semana y feria del día)
def psalter_slot(name,bs):
    """Ferias de Navidad: la salmodia es la del salterio. Se quita la del PDF (variantes por feria) y se deja el hueco."""
    if name not in('AD LAUDES MATUTINAS','AD HORAM MEDIAM','AD VESPERAS'): return bs
    i=next((i for i,b in enumerate(bs) if b['k']=='head' and txt(b).strip().upper().startswith('PSALMODIA')),None)
    if i is not None:
        j=next((j for j in range(i+1,len(bs)) if bs[j]['k']=='head' and re.match(r'^(LECTIO BREVIS|AD TERTIAM)',txt(bs[j]).strip().upper())),len(bs))
        return bs[:i]+[{'k':'head','t':'PSALMODIA'},dict(PSM)]+bs[j:]
    # sin salmodia: tras el himno (o al principio de la Hora intermedia)
    k=next((k for k,b in enumerate(bs) if (b['k']=='head' and re.match(r'^(LECTIO BREVIS)',txt(b).strip().upper())) or b['k']=='opt'),None)
    if k is None: return bs
    return bs[:k]+[{'k':'head','t':'PSALMODIA'},dict(PSM)]+bs[k:]

PSH=re.compile(r'^(PSALMUS|CANTICUM(?! EVANGELICUM))',re.I)
def complete_hm(bs,wk,dow):
    """Tiempo pascual: el PDF da en la Hora intermedia solo el primer salmo («los demás, del salterio»).
    Se añaden los que faltan de la Hora intermedia del salterio (semana wk, día dow), sin sus antífonas:
    en Pascua toda la salmodia va con la antífona del tiempo."""
    ps=json.load(open(os.path.join(ROOT,'data',f'ps{wk}-{FER[dow]}.json')))
    hb=next(h for h in ps['hours'] if h['name']=='AD HORAM MEDIAM')['b']
    a=next(k for k,b in enumerate(hb) if b['k']=='head' and txt(b).strip().lower()=='psalmodia')
    z=next(k for k in range(a+1,len(hb)) if hb[k]['k']=='head' and re.match(r'^(ad tertiam|lectio brevis)',txt(hb[k]).strip(),re.I))
    secs=[];cur=None
    for b in hb[a+1:z]:
        if b['k']=='head' and PSH.match(txt(b).strip()): cur=[b];secs.append(cur);continue
        if cur is not None and not (b['k']=='l' and txt(b).startswith('Ant')): cur.append(b)
    have=[k for k,b in enumerate(bs) if b['k']=='head' and PSH.match(txt(b).strip())]
    if not have or len(have)>=len(secs): return bs
    # tras el último salmo del propio, antes de la antífona final
    end=next((k for k in range(have[-1]+1,len(bs)) if (bs[k]['k']=='l' and txt(bs[k]).startswith('Ant')) or bs[k]['k']=='head'),len(bs))
    add=[{'k':'rub','t':f'Salmos siguientes del salterio (semana {ROM[wk]}), con la antífona del tiempo:'}]+[b for sec in secs[len(have):] for b in sec]
    return bs[:end]+add+bs[end:]
def ps4(w): return (w-1)%4+1

def hours(U,key,skip=('AD COMPLETORIUM',)):
    return [{'name':h['name'],'b':h['b']} for h in U[key]['hours'] if h['name'] not in skip]
def doc(title,es,hs,src):
    return {'title':title,'es':es,'hours':[B.H(h['name'],fixgloss(merge_heads(h['b'])),h.get('es')) for h in hs],'src':src}

def split_dom1(U):
    """Domingo I de Cuaresma: al PDF le faltan las páginas de «AD INVITATORIUM» y el comienzo de Laudes;
    sus restos quedaron pegados a las I Vísperas. Se separan y se completa la salmodia con el domingo I del salterio."""
    h0=U['cua-dom1']['hours'][0];bs=h0['b']
    i=next(i for i,b in enumerate(bs) if b['k']=='head' and txt(b).strip().startswith('Psalmus 94'))
    # el oficio de I Vísperas termina en su «Per Dóminum…» (la conclusión se perdió con las páginas)
    j=next(j for j in range(i+1,len(bs)) if b_head(bs[j],'PRECES'))
    vesp=bs[:i]+[{'k':'l','c':[{'o':'Fílium tuum, qui tecum vivit et regnat','g':'tu Hijo, que vive y reina contigo'}]},
                 {'k':'l','c':[{'o':'in unitáte Spíritus Sancti, Deus,','g':'en la unidad del Espíritu Santo, (y es) Dios,'}]},
                 {'k':'l','c':[{'o':'per ómnia sǽcula sæculórum.','g':'por los siglos de los siglos.'}]},
                 {'k':'l','c':[{'o':'℟. Amen.','g':'Amén.'}]}]
    NOTE='El PDF de origen no trae esta parte del domingo I de Cuaresma (faltan páginas). Se muestra lo que sí trae.'
    inv=[{'k':'rub','t':NOTE+' Falta la antífona propia del Invitatorio.'}]+bs[i:j]
    inv=[b for b in inv if not (b['k']=='rub' and txt(b).startswith('Repetir'))]
    ps=json.load(open(os.path.join(ROOT,'data','ps1-dom.json')))
    lp=next(h for h in ps['hours'] if h['name']=='AD LAUDES MATUTINAS')['b']
    a=next(k for k,b in enumerate(lp) if b['k']=='head' and txt(b).strip().lower()=='psalmodia')
    z=next(k for k,b in enumerate(lp) if b['k']=='head' and txt(b).strip().lower().startswith('lectio brevis'))
    psal=[b for b in lp[a:z] if not (b['k']=='head' and txt(b).startswith('Proprium de tempore'))]
    laud=[{'k':'rub','t':NOTE+' Faltan el himno, las antífonas propias, la lectura breve, el responsorio y la antífona del Benedictus. Salmodia del domingo I del salterio (con sus antífonas de Tiempo ordinario).'}]+psal+bs[j:]
    return [{'name':'AD I VESPERAS','b':vesp},{'name':'AD INVITATORIUM','b':inv},{'name':'AD LAUDES MATUTINAS','b':laud}]+[h for h in U['cua-dom1']['hours'][1:]]
def b_head(b,pre): return b['k']=='head' and txt(b).strip().upper().startswith(pre)

def psal_compl(U):
    """Salmodia complementaria: un «hour» por serie (AD TERTIAM, AD SEXTAM, AD NONAM).
    index.html la pone en la Hora intermedia de las solemnidades y de los días que remiten a ella."""
    bs=U['psal-compl']['hours'][0]['b'];out=[];i=0
    GL=lambda x:(x['k']=='rub' and re.match(r'^[a-záéíóúñ¿¡]',x['t'])) or (x['k']=='l' and not x.get('he') and len(x.get('c',[]))==1 and not x['c'][0].get('g') and re.match(r'^[a-záéíóúñ¿¡]',x['c'][0]['o']))
    while i<len(bs):
        b=bs[i]
        if b['k']=='rub' and b['t'].strip() in('( )','()'): i+=1;continue
        if b['k']=='l' and b.get('he') and len(b['c'])==1 and not b['c'][0].get('g'):
            j=i+1;gl=[]
            while j<len(bs) and GL(bs[j]): gl.append(bs[j].get('t') or bs[j]['c'][0]['o']);j+=1
            if gl:   # glosa de una línea hebrea partida en dos renglones (de derecha a izquierda)
                b=copy.deepcopy(b);b['c'][0]['g']=' '.join(reversed(gl));out.append(b);i=j;continue
        out.append(b);i+=1
    hs=[];cur=None
    for b in out:
        if b['k']=='head' and re.match(r'^SERIES (I|II|III) AD (TERTIAM|SEXTAM|NONAM)',b['t']):
            cur={'name':'AD '+b['t'].split(' AD ')[1],'b':[]};hs.append(cur);continue
        if cur: cur['b'].append(b)
    return {'title':'PSALMODIA COMPLEMENTARIS','es':'Salmodia complementaria','hours':hs,'src':['psal-compl']}

FES=['Domingo','Lunes','Martes','Miércoles','Jueves','Viernes','Sábado']
FERLAT=['DOMINICA','FERIA II','FERIA III','FERIA IV','FERIA V','FERIA VI','SABBATO']
ORDN=['','primera','segunda','tercera','cuarta','quinta','sexta','séptima']
def build(U):
    D={}
    # --- Navidad ---
    simple={'navidad':('IN NATIVITATE DOMINI','Natividad del Señor'),
     'nav-1226':('S. STEPHANI, PROTOMARTYRIS','San Esteban, protomártir'),
     'nav-1227':('S. IOANNIS, APOSTOLI ET EVANGELISTÆ','San Juan, apóstol y evangelista'),
     'nav-1228':('SS. INNOCENTIUM, MARTYRUM','Santos Inocentes, mártires'),
     'nav-1229':('DIE 29 DECEMBRIS · DE DIE V INFRA OCTAVAM NATIVITATIS','29 de diciembre, V día de la octava de Navidad'),
     'nav-1230':('DIE 30 DECEMBRIS · DE DIE VI INFRA OCTAVAM NATIVITATIS','30 de diciembre, VI día de la octava de Navidad'),
     'nav-1231':('DIE 31 DECEMBRIS · DE DIE VII INFRA OCTAVAM NATIVITATIS','31 de diciembre, VII día de la octava de Navidad'),
     'sagrada-familia':('SANCTÆ FAMILIÆ IESU, MARIÆ ET IOSEPH','Sagrada Familia de Jesús, María y José'),
     'nav-0101':('SANCTA DEI GENETRIX MARIA','Santa María, Madre de Dios'),
     'nav-dom2':('DOMINICA II POST NATIVITATEM','Domingo II después de Navidad'),
     'epifania':('IN EPIPHANIA DOMINI','Epifanía del Señor'),
     'bautismo':('IN BAPTISMATE DOMINI','Bautismo del Señor'),
     'ascension':('IN ASCENSIONE DOMINI','Ascensión del Señor'),
     'pentecostes':('DOMINICA PENTECOSTES','Domingo de Pentecostés'),
     'trinidad':('SANCTISSIMA TRINITAS','Santísima Trinidad'),
     'corpus':('SS. CORPUS ET SANGUIS CHRISTI','Santísimo Cuerpo y Sangre de Cristo'),
     'sagrado-corazon':('SACRATISSIMUM COR IESU','Sagrado Corazón de Jesús'),
     'cristo-rey':('D. N. IESU CHRISTI, UNIVERSORUM REGIS','Jesucristo, Rey del universo'),
     'san-jose':('S. IOSEPH, SPONSI B. MARIÆ V.','San José, esposo de la Virgen María'),
     'anunciacion':('IN ANNUNTIATIONE DOMINI','Anunciación del Señor'),
     'cua-ceniza':('FERIA IV CINERUM','Miércoles de Ceniza'),
     'cua-0f5':('FERIA V POST CINERES','Jueves después de Ceniza'),
     'cua-0f6':('FERIA VI POST CINERES','Viernes después de Ceniza'),
     'cua-0sab':('SABBATO POST CINERES','Sábado después de Ceniza'),
     'ramos':('DOMINICA IN PALMIS DE PASSIONE DOMINI','Domingo de Ramos en la Pasión del Señor'),
     'ss-f2':('FERIA II HEBDOMADÆ SANCTÆ','Lunes Santo'),'ss-f3':('FERIA III HEBDOMADÆ SANCTÆ','Martes Santo'),
     'ss-f4':('FERIA IV HEBDOMADÆ SANCTÆ','Miércoles Santo'),
     'viernes-santo':('FERIA VI IN PASSIONE DOMINI','Viernes Santo de la Pasión del Señor'),
     'sabado-santo':('SABBATO SANCTO','Sábado Santo'),
     'pascua':('DOMINICA PASCHÆ IN RESURRECTIONE DOMINI','Domingo de Pascua de la Resurrección del Señor'),
     'pas-6f6':('FERIA VI HEBDOMADÆ VI PASCHÆ','Viernes de la sexta semana de Pascua'),
     'pas-6sab':('SABBATO HEBDOMADÆ VI PASCHÆ','Sábado de la sexta semana de Pascua'),
    }
    for n in range(2,6): simple[f'cua-dom{n}']=(f'DOMINICA {ROM[n]} QUADRAGESIMÆ',f'Domingo {ROM[n]} de Cuaresma')
    for n in range(2,8): simple[f'pas-dom{n}']=(f'DOMINICA {ROM[n]} PASCHÆ',f'Domingo {ROM[n]} de Pascua'+(' (de la Divina Misericordia)' if n==2 else ''))
    for d in range(1,7): simple[f'pas-oct-{FER[d]}']=(f'{FERLAT[d]} INFRA OCTAVAM PASCHÆ',f'{FES[d]} de la octava de Pascua')
    for d in range(1,7): simple[f'pas-7{FER[d]}']=(f'{FERLAT[d]} HEBDOMADÆ VII PASCHÆ',f'{FES[d]} de la séptima semana de Pascua')
    MES=['','enero']
    for dd in range(2,13):
        k=f'nav-01{dd:02d}'
        if k in U: simple[k]=(f'DIE {dd} IANUARII',f'{dd} de enero (Tiempo de Navidad)')
    for k,(t,es) in simple.items():
        if k not in U: continue
        hs=hours(U,k)
        if re.match(r'nav-01(0[2-9]|1[0-2])$',k) or k in('nav-1229','nav-1230','nav-1231'):
            hs=[{'name':h['name'],'b':psalter_slot(h['name'],h['b']) if (re.match(r'nav-01',k) or not has_psalms(h['b'])) else h['b']} for h in hs]
        D[k]=doc(t,es,hs,[k])
    if 'cua-dom1' in U: D['cua-dom1']=doc('DOMINICA I QUADRAGESIMÆ','Domingo I de Cuaresma',split_dom1(U),['cua-dom1'])
    # Jueves Santo: mañana + Vísperas (tras la Misa de la Cena del Señor)
    if 'ss-f5' in U:
        D['ss-f5']=doc('FERIA V HEBDOMADÆ SANCTÆ','Jueves Santo',[h for h in hours(U,'ss-f5') if 'VESPERAS' not in h['name']]+hours(U,'ss-cena'),['ss-f5','ss-cena'])
    # ferias de Cuaresma (semanas I–V) y de Pascua (II–VI)
    for d in range(1,7):
        src=f'cua-{FER[d]}'
        if src in U:
            for w in range(1,6):
                D[f'cua-w{w}-{FER[d]}']=doc(f'{FERLAT[d]} HEBDOMADÆ {ROM[w]} QUADRAGESIMÆ',f'{FES[d]} de la {ORDN[w]} semana de Cuaresma',
                    [{'name':h['name'],'b':wfilter(h['b'],w)} for h in hours(U,src)],[src])
        src=f'pas-{FER[d]}'
        if src in U:
            for w in range(2,7):
                D[f'pas-w{w}-{FER[d]}']=doc(f'{FERLAT[d]} HEBDOMADÆ {ROM[w]} PASCHÆ',f'{FES[d]} de la {ORDN[w]} semana de Pascua',
                    [{'name':h['name'],'b':wfilter(h['b'],w)} for h in hours(U,src)],[src])
    # Hora intermedia del Tiempo pascual: salmos que faltan, del salterio
    for k,d in D.items():
        m=re.match(r'^pas-(?:dom(\d)|w(\d)-(\w+)|([67])(\w+))$',k)
        if not m: continue
        if m.group(1): wk,dow=ps4(int(m.group(1))),0
        elif m.group(2): wk,dow=ps4(int(m.group(2))),FER.index(m.group(3))
        else: wk,dow={'6':2,'7':3}[m.group(4)],FER.index(m.group(5))
        for h in d['hours']:
            if h['name']=='AD HORAM MEDIAM': h['b']=complete_hm(h['b'],wk,dow)
    if 'psal-compl' in U: D['psal-compl']=psal_compl(U)
    # domingos del T.O.
    if 'to-ant' in U:
        P=propria_to(U)
        for n in range(2,34): D[f'to-dom{n}']=dict(to_dom(n,P[n]),src=['to-ant','to-or'])
    return D

A_MANO={'עַד־מָתַ֖ירְ שָׁעִ֥ים׀ יְהוָ֑ה':'עַד־מָתַ֖י רְשָׁעִ֥ים׀ יְהוָ֑ה'}   # Ps 94,3: rehaz.py no lo separa bien

if __name__=='__main__':
    pdf=sys.argv[1];cache=sys.argv[2] if len(sys.argv)>2 else os.path.join(tempfile.gettempdir(),'tiempos')
    only=set(sys.argv[3:])
    B.UNITS.clear();B.UNITS.update({k:v for k,v in UNITS.items() if not only or k in only})
    B.UNITS.update({'to-ant':(2275,0,2374,0),'to-or':(2374,0,2395,0)})
    U=B.extract_all(pdf,cache)
    D=build(U);keys=[]
    for k in sorted(D):
        d=D[k];src=d.pop('src',[])
        d['hours']=[h for h in d['hours'] if h['b']]
        json.dump(d,open(os.path.join(ROOT,'data',k+'.json'),'w'),ensure_ascii=False,separators=(',',':'))
        log='\n'.join(f'## {s}\n'+U[s]['log'] for s in src if U.get(s,{}).get('log','').strip())
        rp=os.path.join(ROOT,'data',k+'.reparaciones.txt')
        if log: open(rp,'w').write(log+'\n')
        keys.append(k)
        print(k,d['es'],[(h['name'].replace('AD ',''),len(h['b'])) for h in d['hours']])
    # grupos hebreos desordenados: tools/rehaz.py los rehace con el WLC; lo que no resuelve va en A_MANO
    subprocess.run([sys.executable,os.path.join(HERE,'rehaz.py')]+[os.path.join(ROOT,'data',k+'.json') for k in keys],check=True)
    for k in keys:
        fn=os.path.join(ROOT,'data',k+'.json');d=json.load(open(fn));n=0
        for h in d['hours']:
            for b in h['b']:
                for e in b.get('c',[]):
                    if e['o'] in A_MANO: e.setdefault('fix',[]).append(e['o']);e['o']=A_MANO[e['o']];n+=1
        if n:
            json.dump(d,open(fn,'w'),ensure_ascii=False,separators=(',',':'))
            open(os.path.join(ROOT,'data',k+'.reparaciones.txt'),'a').write('## a mano (según el WLC)\n'+''.join(f'{a} → {b}\n' for a,b in A_MANO.items())) 
    js=os.path.join(ROOT,'data','tiempos.js')
    v1=[k for k in keys if any(h['name']=='AD I VESPERAS' for h in json.load(open(os.path.join(ROOT,'data',k+'.json')))['hours'])]
    open(js,'w').write('/* Claves del propio del tiempo (cualquier año) y las que tienen I Vísperas. Generado por tools/build_tiempos.py */\n'
        'const TIEMPOS='+json.dumps(keys)+';\nconst TIEMPOS_V1='+json.dumps(v1)+';\n')
