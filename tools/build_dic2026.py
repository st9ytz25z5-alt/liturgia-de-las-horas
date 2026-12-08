"""Genera data/2026-12-DD.json (un archivo por día de diciembre de 2026) a partir del PDF del breviario.

Uso: python3 tools/build_dic2026.py "Liturgia Horarum (...) December MMXXVI.pdf"
Requiere pymupdf y el WLC en ref/ (XML de morphhb) para tools/hebcheck.py.

El PDF une secciones con maquetaciones distintas: los tramos de cada día se fijan a mano en UNITS
(página impresa + 1, y la altura donde empieza el título). Cada tramo se extrae con tools/extract.py,
se repara el hebreo con hebcheck.py y luego se arma el día: semana de Adviento, salmodia de feria
para el 17-23 de diciembre, memorias, y las I Vísperas del día siguiente cuando tocan.
"""
import sys,os,json,re,copy,subprocess,tempfile
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(HERE)
sys.path.insert(0,HERE)
import pymupdf as f
f.TOOLS.mupdf_display_errors(False)
import extract as X

# tramo: (página inicial, y inicial, página final, y final) — páginas del visor (1 = portada)
UNITS={
 'adv-dom3':(2526,0,2587,0),'adv-dom4':(2587,0,2652,31),
 'adv-f2':(2652,31,2731,300),'adv-f3':(2731,300,2812,378),'adv-f4':(2812,378,2896,92),
 'adv-f5':(2896,92,2983,191),'adv-f6':(2983,191,3065,91),'adv-sab':(3065,91,3108,29),
 'psal1723':(3108,101,3235,49),
 'd17':(3235,49,3264,31),'d18':(3264,31,3294,31),'d19':(3294,31,3325,31),
 'd21':(3355,31,3385,24),'d22':(3385,24,3416,31),'d23':(3416,31,3446,31),'d24':(3446,31,3473,0),
 'nativ':(1467,19,1533,61),'mmdg':(1533,61,1597,19),
 'stephan':(3477,28,3518,28),'innoc':(3561,28,3603,24),
 'd29':(3603,24,3647,24),'d30':(3647,24,3689,24),'d31':(3689,24,3716,364),'famil':(3716,364,3780,24),
 's-fxav':(7554,282,7555,95),'s-ambr':(7555,95,7555,354),'s-ioacr':(7556,361,7557,202),
 # salterio (sección Type3): salmodia de la Hora intermedia que el 17-24 dic. toma de la feria
 'pm-3sab':(1019,16,1031,220),'pm-4f2':(1114,16,1126,16),'pm-4f3':(1164,16,1177,16),
 'pm-4f4':(1213,16,1226,16),'pm-4f5':(1264,16,1276,16),
}
ROM={1:'I',2:'II',3:'III',4:'IV'}
FER=['DOMINICA','FERIA II','FERIA III','FERIA IV','FERIA V','FERIA VI','SABBATO']

def lines(D,p0,y0,p1,y1,ctx):
    """Como extract.doc(), pero solo entre (p0,y0) y (p1,y1)."""
    L=[];X.LOC.set_scope(None);X.LOC.last=None
    for pn in range(p0,p1+1):
        for l in X.merge_frag(X.build_lines(X.page_spans(D[pn-1]))):
            if pn==p0 and l['y']<y0-1: continue
            if pn==p1 and l['y']>=y1-1: continue
            ht=''.join(s['t'] for s in sorted(l['s'],key=lambda s:s['x0']) if s['r']=='head')
            if ht:
                m=re.search(r'salmus\s*(\d+)\s*(?:[AB]\s*)?(?:\((\d+))?',ht,re.I)
                X.LOC.set_scope(f"Ps.{m.group(2) or m.group(1)}." if m else None)
            ch,he=X.chunks_of(l,f'{ctx} p{pn}')
            if ch: L.append((ch,he,min(c['x0'] for c in ch)))
    return L

HOURTXT=re.compile(r'^(AD )?(I |II )?(VESPERAS|LAUDES MATUTINAS|HORAM MEDIAM|INVITATORIUM|COMPLETORIUM)( DOMINICÆ)?$')
def hours_of(B):
    """Las horas se reconocen por el texto: según la sección del PDF van en 9-13 pt (hour, head o title)."""
    for b in B:
        if b['k'] in('head','title','hour'):
            t0=re.sub(r'^(AD )?HORAM MEDIAM \(TERTIA.*$','AD HORAM MEDIAM',b['t'].strip())
            if re.match(r'^(AD )?SEXTA NONA\)$',t0): b['k']='skip';continue
            m=HOURTXT.match(t0)
            if m: b['k']='hour';b['t']='AD '+(m.group(2) or '')+m.group(3)
            else: b['k']='head'   # títulos de día y rótulos grandes: no abren horas ni «apéndices»   # títulos de día dentro del tramo: no abren «apéndices»
    hs=[];B=[b for b in B if b['k']!='skip']
    for h in X.split_hours(B,''):
        if hs and hs[-1]['name']==h['name']: hs[-1]['b']+=h['b']
        else: hs.append(h)
    return hs

def zw(x):   # espacios de ancho cero que el PDF usa como relleno (igual que extract.py)
    if isinstance(x,str): return re.sub(r'\s+',' ',x.replace('\u200b','')).strip() if '\u200b' in x else x
    if isinstance(x,list): return [zw(y) for y in x]
    if isinstance(x,dict): return {k:zw(v) for k,v in x.items()}
    return x

def hebcheck(raw,fn):
    """tools/hebcheck.py con el WLC de ref/ (en main su ruta aún apunta a una carpeta temporal antigua)."""
    src=open(os.path.join(HERE,'hebcheck.py')).read()
    src=re.sub(r"^REF='[^']*'$","REF=%r"%os.path.join(ROOT,'ref'),src,flags=re.M)
    argv=sys.argv;sys.argv=['hebcheck.py',raw,fn];out=sys.stdout;sys.stdout=open(os.devnull,'w')
    try: exec(compile(src,'hebcheck.py','exec'),{'__name__':'__main__'})
    finally: sys.stdout.close();sys.stdout=out;sys.argv=argv

def extract_all(pdf,cache):
    os.makedirs(cache,exist_ok=True)
    D=f.open(pdf);out={}
    for k,(a,b,c,d) in UNITS.items():
        fn=os.path.join(cache,k+'.json')
        if not os.path.exists(fn):
            raw=os.path.join(cache,k+'.raw.json')
            if not os.path.exists(raw):
                X.GEOLOG.clear()
                B=X.tidy(X.blocks(lines(D,a,b,c,d,k)))
                json.dump(zw({'title':'','hours':hours_of(B) or [{'name':'_','b':B}]}),open(raw,'w'),ensure_ascii=False)
                open(raw+'.geo.log','w').write('\n'.join(X.GEOLOG))
            hebcheck(raw,fn)
        out[k]=json.load(open(fn))
        log=open(fn+'.log').read() if os.path.exists(fn+'.log') else ''
        geo=open(os.path.join(cache,k+'.raw.json.geo.log')).read() if os.path.exists(os.path.join(cache,k+'.raw.json.geo.log')) else ''
        out[k]['log']=log+('\n# Hebreo FreeSerif reconstruido con el WLC\n'+geo if geo.strip() else '')
    return out

def txt(b): return b.get('t') or ' '.join(e['o'] for e in b.get('c',[]))
NAV=re.compile(r'(▶|▸|◂|^(Salmodia|Psalmodia|Ant\.|Oratio|Preces|Responsorium|Lectio)\s*:?\s*Hebd|Psalmodia de feria occurrenti|^Sabbato vespere)')
def clean(bs):
    """Quita la navegación del PDF (enlaces, «Ir al cántico», listas de semanas)."""
    out=[]
    for b in bs:
        t=txt(b)
        if b['k'] in('rub','head','l','alt') and NAV.search(t) and not any(e.get('g') for e in b.get('c',[])): continue
        if b['k']=='l' and t.strip() in('◂ Sanctis','Sanctis'): continue
        if b['k']=='rub' and re.search(r'\s*Psalmodia:\s*Hebd.*$',t): b=dict(b,t=re.sub(r'\s*Psalmodia:\s*Hebd.*$','',t))
        out.append(b)
    return out

END=re.compile(r'^(LECTIO BREVIS|RESPONS|AD BENEDICTUS|AD MAGNIFICAT|CANTICUM EVANGELICUM|PRECES|PATER NOSTER|ORATIO|CONCLUSIO|AD TERTIAM|AD SEXTAM|AD NONAM|HYMN)')
def week(bs,w):
    """Deja solo lo de la semana w de Adviento (I, II o III) en las ferias I–III."""
    out=[];scope=None
    for b in bs:
        t=txt(b).strip()
        if b['k']=='head':
            m=re.match(r'^PSALMODIA HEBD\. ([IV]+)$',t)
            if m: scope={m.group(1)};
            elif END.match(t): scope=None
            if m:
                if w in scope: out.append({'k':'head','t':'PSALMODIA'})
                continue
        if b['k']=='opt':
            m=re.match(r'^Hebd\. ([IV &]+)$',t)
            if m: scope=set(re.findall(r'[IV]+',m.group(1)));continue
        if scope is not None and w not in scope: continue
        out.append(b)
    return out

def hour(doc,name):
    return next((h for h in doc['hours'] if h['name']==name),None)
def H(name,bs,es=None):
    h={'name':name,'b':clean(bs)}
    if es: h['es']=es
    return h

def psal1723(U,fer,wk,which):
    """Salmodia de feria (17-23 dic.): bloques entre «PSALMODIA HEBD. III LAUDES» y la siguiente cabecera de sección."""
    B=[b for h in U['psal1723']['hours'] for b in h['b']];out=None;infer=False
    want=f'PSALMODIA HEBD. {wk} {which}'
    for b in B:
        t=txt(b).strip()
        if b['k']=='head' and re.match(r'^(FERIA [IV]+|SABBATO) \(',t): infer=t.startswith(fer+' ')
        if b['k']=='head' and t.startswith('PSALMODIA HEBD.'):
            if out is not None: break
            if infer and t==want: out=[{'k':'head','t':'PSALMODIA'}];continue
        if out is not None:
            if b['k']=='head' and re.match(r'^(FERIA [IV]+|SABBATO) \(',t): break
            out.append(b)
    assert out,(fer,wk,which)
    return out

def media_psalmody(U,src,wk=None):
    """Salmodia de la Hora intermedia (desde «PSALMODIA» hasta la primera lectura breve)."""
    h=hour(U[src],'AD HORAM MEDIAM') or U[src]['hours'][0]
    bs=h['b']
    if wk: bs=week(bs,wk)
    i=next(i for i,b in enumerate(bs) if b['k']=='head' and txt(b).strip().upper().startswith('PSALMODIA'))
    j=next(j for j in range(i+1,len(bs)) if bs[j]['k']=='head' and 'LECTIO BREVIS' in txt(bs[j]).upper())
    return [{'k':'head','t':'PSALMODIA'}]+bs[i+1:j]
def b_is(b,pre): return b['k']=='head' and txt(b).strip().upper().startswith(pre)

def insert_before(bs,pre,new):
    i=next(i for i,b in enumerate(bs) if b_is(b,pre))
    return bs[:i]+new+bs[i:]
def insert_after(bs,pre,new):
    i=next(i for i,b in enumerate(bs) if b_is(b,pre))
    return bs[:i+1]+new+bs[i+1:]

def adv_feria(U,dow,wk,title,es):
    src={1:'adv-f2',2:'adv-f3',3:'adv-f4',4:'adv-f5',5:'adv-f6',6:'adv-sab'}[dow]
    d=U[src];w=ROM[wk]
    hs=[H(h['name'],week(h['b'],w)) for h in d['hours']]
    return {'title':title,'es':es,'hours':hs,'src':[src]}

def maior(U,key,dow,wk,es,title):
    """Ferias mayores 17-23 dic.: propio del día + salmodia de la feria (semana III o IV)."""
    d=U[key];fer=FER[dow];w=ROM[wk];hs=[]
    for h in d['hours']:
        bs=clean(h['b'])
        if h['name']=='AD LAUDES MATUTINAS': bs=insert_before(bs,'LECTIO BREVIS',psal1723(U,fer,w,'LAUDES'))
        if h['name']=='AD VESPERAS':
            if dow==6: continue
            bs=insert_before(bs,'LECTIO BREVIS',psal1723(U,fer,w,'VESP.'))
        if h['name']=='AD HORAM MEDIAM':
            src={(3,4):('adv-f5','III'),(3,5):('adv-f6','III'),(3,6):('pm-3sab',None),(4,1):('pm-4f2',None),(4,2):('pm-4f3',None),(4,3):('pm-4f4',None),(4,4):('pm-4f5',None)}[(wk,dow)]
            bs=insert_before(bs,'LECTIO BREVIS',media_psalmody(U,*src))   # tras la antífona propia de Tercia
        hs.append(H(h['name'],bs))
    return {'title':title,'es':es,'hours':hs,'src':[key,'psal1723']}

def drop(doc,*names):
    doc['hours']=[h for h in doc['hours'] if h['name'] not in names];return doc
def first_vespers(doc,es):
    h=hour(doc,'AD I VESPERAS');return H('AD I VESPERAS',h['b'],es)
def memoria(U,key,es):
    return H('MEMORIA',U[key]['hours'][0]['b'],es)
def whole(U,key,title,es,skip=('AD COMPLETORIUM',)):
    d=U[key]
    return {'title':title,'es':es,'hours':[H(h['name'],h['b']) for h in d['hours'] if h['name'] not in skip],'src':[key]}
def old(fn):
    return json.load(open(os.path.join(ROOT,'data',fn)))

def build(U):
    from datetime import date
    days={}
    def put(dd,doc): days[f'2026-12-{dd:02d}']=doc
    FES=['Domingo','Lunes','Martes','Miércoles','Jueves','Viernes','Sábado']
    dom2=old('adv-dom2.json');dom3=old('adv-dom3.json');dom4=U['adv-dom4']
    for dd in range(1,17):
        dt=date(2026,12,dd);dow=(dt.weekday()+1)%7;wk=(dd+1)//7+1   # 29 nov = domingo I
        if dow==0 or dd==8: continue   # 8: Inmaculada (data/inmaculada.json)
        es=f'{FES[dow]} de la {ROM[wk]} semana de Adviento'
        title=f'{FER[dow]} HEBDOMADÆ {ROM[wk]} ADVENTUS'
        put(dd,adv_feria(U,dow,wk,title,es))
    # domingos (sin sus I Vísperas, que van al sábado)
    put(6,{'title':dom2['title'],'es':'Domingo II de Adviento','hours':[h for h in dom2['hours'] if h['name']!='AD I VESPERAS'],'src':['data/adv-dom2.json']})
    put(13,{'title':dom3['title'],'es':'Domingo III de Adviento (Gaudete)','hours':[h for h in dom3['hours'] if h['name']!='AD I VESPERAS'],'src':['data/adv-dom3.json']})
    put(20,drop(whole(U,'adv-dom4','DOMINICA IV ADVENTUS','Domingo IV de Adviento'),'AD I VESPERAS'))
    # sábados: I Vísperas del domingo
    days['2026-12-05']['hours'].append(first_vespers(dom2,'I Vísperas del Domingo II'))
    days['2026-12-12']['hours'].append(first_vespers(dom3,'I Vísperas del Domingo III'))
    # memorias
    days['2026-12-03']['hours'].append(memoria(U,'s-fxav','Memoria de san Francisco Javier'))
    days['2026-12-03']['es']+=' · San Francisco Javier'
    days['2026-12-07']['hours'].append(memoria(U,'s-ambr','Memoria de san Ambrosio'))
    days['2026-12-07']['es']+=' · San Ambrosio'
    days['2026-12-14']['hours'].append(memoria(U,'s-ioacr','Memoria de san Juan de la Cruz'))
    days['2026-12-14']['es']+=' · San Juan de la Cruz'
    # Inmaculada (data/inmaculada.json, ya en la app como fiesta fija): el 7 por la tarde, sus I Vísperas
    days['2026-12-07']['hours']=[h for h in days['2026-12-07']['hours'] if h['name']!='AD VESPERAS']
    days['2026-12-07']['hours'].append(first_vespers(old('inmaculada.json'),'I Vísperas de la Inmaculada'))
    # 17-24 de diciembre
    NOM={17:'17 de diciembre',18:'18 de diciembre',19:'19 de diciembre',21:'21 de diciembre',22:'22 de diciembre',23:'23 de diciembre'}
    for dd,dow,wk in [(17,4,3),(18,5,3),(19,6,3),(21,1,4),(22,2,4),(23,3,4)]:
        put(dd,maior(U,f'd{dd}',dow,wk,f'{FES[dow]} {NOM[dd]} (feria mayor de Adviento)',f'DIE {dd} DECEMBRIS'))
    days['2026-12-19']['hours'].append(first_vespers(dom4,'I Vísperas del Domingo IV'))
    d24={'title':'DIE 24 DECEMBRIS','es':'Jueves 24 de diciembre (por la mañana)','src':['d24','pm-4f5','nativ'],'hours':[]}
    for h in U['d24']['hours']:
        bs=clean(h['b'])
        if h['name']=='AD HORAM MEDIAM': bs=insert_before(bs,'LECTIO BREVIS',media_psalmody(U,'pm-4f5'))
        d24['hours'].append(H(h['name'],bs))
    d24['hours'].append(first_vespers(U['nativ'],'I Vísperas de Navidad'))
    put(24,d24)
    # Navidad y octava
    put(25,drop(whole(U,'nativ','IN NATIVITATE DOMINI','Natividad del Señor'),'AD I VESPERAS'))
    st=whole(U,'stephan','S. STEPHANI, PROTOMARTYRIS','San Esteban, protomártir');drop(st,'AD VESPERAS')
    st['hours'].append(first_vespers(U['famil'],'I Vísperas de la Sagrada Familia'));put(26,st)
    put(27,drop(whole(U,'famil','SANCTÆ FAMILIÆ IESU, MARIÆ ET IOSEPH','Sagrada Familia de Jesús, María y José'),'AD I VESPERAS'))
    put(28,whole(U,'innoc','SS. INNOCENTIUM, MARTYRUM','Santos Inocentes, mártires'))
    put(29,whole(U,'d29','DIE 29 DECEMBRIS · DE DIE V INFRA OCTAVAM NATIVITATIS','29 de diciembre, V día de la octava de Navidad'))
    put(30,whole(U,'d30','DIE 30 DECEMBRIS · DE DIE VI INFRA OCTAVAM NATIVITATIS','30 de diciembre, VI día de la octava de Navidad'))
    d31=whole(U,'d31','DIE 31 DECEMBRIS · DE DIE VII INFRA OCTAVAM NATIVITATIS','31 de diciembre, VII día de la octava de Navidad')
    d31['hours'].append(first_vespers(U['mmdg'],'I Vísperas de Santa María, Madre de Dios'));put(31,d31)
    return days

ORDER={'AD I VESPERAS':0,'AD INVITATORIUM':1,'AD LAUDES MATUTINAS':2,'AD HORAM MEDIAM':3,'AD VESPERAS':4,'AD II VESPERAS':4,'MEMORIA':6}
def finish(dd,doc,U):
    # I Vísperas del día siguiente: al final, como «Vísperas» de la tarde
    first=dd.endswith('-06') or dd.endswith('-13') or dd.endswith('-20')
    hs=doc['hours']
    hs.sort(key=lambda h:(5 if h.get('es','').startswith('I Vísperas') else ORDER.get(h['name'],9)))
    log=[]
    for s in doc.pop('src',[]):
        k=s if s in U else None
        if k and U[k].get('log'): log.append(f'## {k}\n'+U[k]['log'])
    return doc,'\n'.join(log)

if __name__=='__main__':
    pdf=sys.argv[1];cache=sys.argv[2] if len(sys.argv)>2 else os.path.join(tempfile.gettempdir(),'dic2026')
    U=extract_all(pdf,cache)
    days=build(U)
    idx=[]
    for k in sorted(days):
        doc,log=finish(k,days[k],U)
        json.dump(doc,open(os.path.join(ROOT,'data',k+'.json'),'w'),ensure_ascii=False,separators=(',',':'))
        if log: open(os.path.join(ROOT,'data',k+'.reparaciones.txt'),'w').write(log+'\n')
        idx.append((k,doc['es']))
        print(k,doc['es'],[(h.get('es') or h['name'],len(h['b'])) for h in doc['hours']])
    # registro: data/dias.js (lo carga index.html) y la lista de precarga de sw.js
    def color(k):   # color litúrgico de la cabecera
        dd=int(k[-2:])
        if dd==13: return '#b5577a'                # Gaudete
        if dd in(26,28): return '#9b1b1b'          # mártires
        return '#a07a22' if dd>=25 else '#5b2a86'
    reg={k:{'f':f'data/{k}.json','es':es,'c':color(k)} for k,es in idx}
    js=os.path.join(ROOT,'data','dias.js');prev={}
    if os.path.exists(js):
        m=re.search(r'const DIAS=(\{.*\});',open(js).read(),re.S)
        if m: prev=json.loads(m.group(1))
    prev.update(reg)
    open(js,'w').write('/* Días completos por fecha. Generado por tools/build_dic2026.py */\nconst DIAS='+json.dumps(prev,ensure_ascii=False,indent=0)+';\n')
    sw=os.path.join(ROOT,'sw.js');t=open(sw).read()
    m=re.search(r"const C='horas-v(\d+)',F=\[(.*?)\];",t)
    files=[x.strip("'") for x in m.group(2).split(',')]
    for x in ['./data/dias.js']+[f'./data/{k}.json' for k in sorted(prev)]:
        if x not in files: files.append(x)
    t=t.replace(m.group(0),"const C='horas-v%d',F=[%s];"%(int(m.group(1))+1,','.join("'%s'"%x for x in files)))
    open(sw,'w').write(t)
