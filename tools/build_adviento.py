"""Ferias de Adviento para cualquier año (claves por semana y día, y por fecha del 17 al 24).

Uso: python3 tools/build_adviento.py "Liturgia Horarum (...) December MMXXVI.pdf" [carpeta-caché] [clave …]

Genera:
  adv-w{1,2,3}-{f2,f3,f4,f5,f6,sab}  ferias de las semanas I–III (antes del 17 de diciembre)
  adv-d17 … adv-d24                   propio de cada fecha; la salmodia se deja como hueco:
                                       {"k":"ps","adv":"LAUDES"|"VESP."} → data/adv-ps1723.json
                                       (salmodia de feria 17-23 dic., semana III o IV, según el día);
                                       {"k":"ps","propria":1} en la Hora intermedia → salmos del salterio
                                       de la feria sin sus antífonas (las da el propio para cada Hora).
                                       Las Laudes del 24 vienen completas en el PDF (salmos del domingo IV).
  adv-ps1723                          salmodia de Laudes y Vísperas 17-23 dic.: horas «III|f5|LAUDES»…
  adv-dom4                            domingo IV con sus I Vísperas (de los archivos de 2026 ya revisados)
y data/adviento.js (ADVIENTO: claves disponibles). Los tramos de páginas son los de tools/build_dic2026.py.
Tras generar pasa los tools de corrección (rehaz, acentos, ketiv, huecos, glosas, latin_acentos).
No toca los archivos por fecha de 2026 (data/2026-12-DD.json), que la app sigue usando para ese año.
"""
import sys,os,json,re,subprocess,tempfile,copy
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(HERE)
sys.path.insert(0,HERE)
import build_dic2026 as B

B.UNITS['d20']=(3325,31,3355,31)
NEED=['adv-f2','adv-f3','adv-f4','adv-f5','adv-f6','adv-sab','psal1723']+[f'd{d}' for d in range(17,25)]
DOW={1:'f2',2:'f3',3:'f4',4:'f5',5:'f6',6:'sab'}
FER=dict(zip(['FERIA II','FERIA III','FERIA IV','FERIA V','FERIA VI','SABBATO'],['f2','f3','f4','f5','f6','sab']))
FES=['Domingo','Lunes','Martes','Miércoles','Jueves','Viernes','Sábado']
txt=B.txt

def ps1723(U):
    """Todas las salmodias de feria 17-23 dic.: {'III|f5|LAUDES': bloques}."""
    bs=[b for h in U['psal1723']['hours'] for b in h['b']];out={};fer=None;cur=None
    for b in bs:
        t=txt(b).strip()
        m=re.match(r'^(FERIA [IV]+|SABBATO) \(',t) if b['k']=='head' else None
        if m: fer=FER[m.group(1)];cur=None;continue
        m=re.match(r'^PSALMODIA HEBD\. (III|IV) (LAUDES|VESP\.)',t) if b['k']=='head' else None
        if m and fer:
            cur=f'{m.group(1)}|{fer}|{m.group(2)}';out[cur]=[{'k':'head','t':'PSALMODIA'}];continue
        if cur: out[cur].append(b)
    return out

def hueco(bs,adv=None):
    """Pone el hueco de la salmodia justo antes de la lectura breve (la app lo llena según el año)."""
    ph=[{'k':'ps','adv':adv}] if adv else [{'k':'head','t':'PSALMODIA'},{'k':'ps','propria':1}]
    return B.insert_before(bs,'LECTIO BREVIS',ph)

def build(U):
    D={}
    for dow,k in DOW.items():
        for wk in ((1,2) if k=='sab' else (1,2,3)):   # el sábado de la III semana cae siempre entre el 17 y el 23
            es=f'{FES[dow]} de la {B.ROM[wk]} semana de Adviento'
            d=B.adv_feria(U,dow,wk,f'{B.FER[dow]} HEBDOMADÆ {B.ROM[wk]} ADVENTUS',es)
            # el sábado por la tarde son las I Vísperas del domingo: el archivo del sábado no trae Vísperas
            D[f'adv-w{wk}-{k}']=d
    D['adv-ps1723']={'title':'PSALMODIA DE FERIA OCCURRENTI (17–23 DEC.)','es':'Salmodia de feria, 17-23 de diciembre',
        'hours':[{'name':n,'b':B.clean(b)} for n,b in ps1723(U).items()],'src':['psal1723']}
    for dd in range(17,25):
        hs=[]
        for h in U[f'd{dd}']['hours']:
            bs=B.clean(h['b'])
            if not bs: continue
            if h['name']=='AD LAUDES MATUTINAS' and dd<24: bs=hueco(bs,'LAUDES')
            if h['name']=='AD VESPERAS': bs=hueco(bs,'VESP.')
            if h['name']=='AD HORAM MEDIAM': bs=hueco(bs)
            hs.append(B.H(h['name'],bs))
        D[f'adv-d{dd}']={'title':f'DIE {dd} DECEMBRIS','es':f'{dd} de diciembre (feria mayor de Adviento)','hours':hs,'src':[f'd{dd}']}
    return D

def dom4():
    """Domingo IV: horas del 20-12-2026 y sus I Vísperas del 19-12-2026 (ya revisados a mano)."""
    a=json.load(open(os.path.join(ROOT,'data','2026-12-20.json')));b=json.load(open(os.path.join(ROOT,'data','2026-12-19.json')))
    v1=[dict(h) for h in b['hours'] if h['name']=='AD I VESPERAS'];assert len(v1)==1
    v1[0].pop('es',None)
    return {'title':a['title'],'es':'Domingo IV de Adviento','hours':v1+a['hours']}

LET=re.compile(r'[א-ת]')
def skel(t): return ''.join(c for c in LET.findall(t) if c not in 'ויה').translate(str.maketrans('ךםןףץ','כמנפצ'))
def gnorm(g): return re.sub(r'!(?:a!)+$','!',g or '')
def hkey(b): return (tuple(gnorm(e.get('g')) for e in b['c']),skel(' '.join(e['o'] for e in b['c'])))
import difflib
from datetime import date
def akey(b):
    """Clave para alinear: el hebreo por sus consonantes (sin matres), el latín y el griego por el texto original."""
    if b.get('c') and b.get('he'): return 'H'+skel(' '.join(e['o'] for e in b['c']))
    if b.get('c'): return 'L'+' '.join(' '.join(e['o'] for e in b['c']).split())
    return json.dumps(b,ensure_ascii=False,sort_keys=True)
def data(k):
    p=os.path.join(ROOT,'data',k+'.json')
    return json.load(open(p)) if os.path.exists(p) else None
HN={'LAUDES':'AD LAUDES MATUTINAS','VESP.':'AD VESPERAS'}
def refs(k,name):
    """Horas ya revisadas con las que alinear la hora `name` de la clave nueva `k` (por orden de preferencia)."""
    out=[]
    def hr(d,n,alt=()):
        if not d: return
        for h in d['hours']:
            if (h['name']==n or h['name'] in alt) and not h.get('es'): out.append(h['b']);return
    m=re.match(r'^adv-w(\d)-(\w+)$',k)
    if m:
        w,dw=int(m.group(1)),m.group(2);i=list(DOW.values()).index(dw)+1
        for dd in range(1,17):   # 29 nov 2026 = domingo I
            if (date(2026,12,dd).weekday()+1)%7==i and (dd+1)//7+1==w: hr(data(f'2026-12-{dd:02d}'),name)
        hr(data(f'ps{w}-{dw}'),name,('AD II VESPERAS',))
    m=re.match(r'^adv-d(\d\d)$',k)
    if m: hr(data(f'2026-12-{m.group(1)}'),name)
    if k=='adv-ps1723':
        w,dw,hh=name.split('|');i=list(DOW.values()).index(dw)+1;W={'III':3,'IV':4}[w]
        for dd in range(17,24):
            if (date(2026,12,dd).weekday()+1)%7==i and (W==3)==(dd<20): hr(data(f'2026-12-{dd}'),HN[hh])
        hr(data(f'ps{W}-{dw}'),HN[hh],('AD II VESPERAS',))
    return out
def alinea(bs,ref):
    """Alinea con una hora ya revisada: toma su hebreo corregido, sus glosas revisadas y los versos que se añadieron (add)."""
    x=[akey(b) for b in bs];y=[akey(b) for b in ref];out=[];n=0
    for op,i1,i2,j1,j2 in difflib.SequenceMatcher(None,x,y,autojunk=False).get_opcodes():
        if op=='equal':
            for i,j in zip(range(i1,i2),range(j1,j2)):
                ng=lambda x:sum(1 for e in x.get('c',[]) if e.get('g'))
                if bs[i]!=ref[j] and (bs[i].get('he') or ng(ref[j])>=ng(bs[i])):   # hebreo corregido, glosas revisadas
                    out.append(copy.deepcopy(ref[j]));n+=1
                else: out.append(bs[i])
        elif op=='insert' and all(b.get('add') for b in ref[j1:j2]): out+=copy.deepcopy(ref[j1:j2]);n+=j2-j1
        elif op=='replace' and all(b.get('he') for b in bs[i1:i2]+ref[j1:j2]) and any(b.get('add') for b in ref[j1:j2]):
            out+=copy.deepcopy(ref[j1:j2]);n+=1
        elif op in('delete','replace','insert'): out+=bs[i1:i2]
    return out,n
def seccion(bs,head):
    i=next((i for i,b in enumerate(bs) if b['k']=='head' and txt(b).strip().upper().startswith(head)),None)
    if i is None: return None
    j=next((j for j in range(i+1,len(bs)) if bs[j]['k']=='head'),len(bs))
    return i,j
def padrenuestro(bs):
    """El Padrenuestro, tal como quedó revisado (griego y latín con glosa española), del 1-12-2026."""
    ref=next(h['b'] for h in data('2026-12-01')['hours'] if h['name']=='AD LAUDES MATUTINAS')
    a=seccion(ref,'PATER NOSTER');b=seccion(bs,'PATER NOSTER')
    if not a or not b: return bs
    return bs[:b[0]]+copy.deepcopy(ref[a[0]:a[1]])+bs[b[1]:]
def evangelico(bs):
    """Benedictus, Magníficat y Nunc dimittis solo en griego con su interlineal (sin la traducción latina «alt»), como el resto de la app."""
    out=[];ev=False
    for b in bs:
        if b['k']=='head': ev=txt(b).strip().upper().startswith('CANTICUM EVANGELICUM')
        if ev and b['k']=='alt': continue
        out.append(b)
    return out
def reusa(fn):
    """Toma el hebreo de los archivos ya revisados que traen el mismo texto; corrige «!a!a!a!» de la extracción."""
    k=os.path.basename(fn)[:-5];d=json.load(open(fn));n=0;g=0
    for h in d['hours']:
        for b in h['b']:
            for e in b.get('c',[]):
                if e.get('g') and gnorm(e['g'])!=e['g']: e['g']=gnorm(e['g']);g+=1
        h['b']=evangelico(padrenuestro(h['b']))
        for r in refs(k,h['name'])[:1]:   # la primera: el día de 2026; si no, el salterio
            h['b'],m=alinea(h['b'],r);n+=m
    json.dump(d,open(fn,'w'),ensure_ascii=False,separators=(',',':'))
    if n: open(fn[:-5]+'.reparaciones.txt','a').write(f'## {n} líneas tomadas de los archivos ya revisados (2026-12-DD, salterio) por alineación\n')
    return n,g

FIXTOOLS=[['completar.py'],['rehaz.py'],['acentos.py','--corrige','--exacto'],['huecos.py','--corrige'],['glosas.py','--corrige'],['latin_acentos.py','--corrige']]

if __name__=='__main__':
    pdf=sys.argv[1];cache=sys.argv[2] if len(sys.argv)>2 else os.path.join(tempfile.gettempdir(),'adviento')
    only=set(sys.argv[3:])
    keep={k:B.UNITS[k] for k in NEED};B.UNITS.clear();B.UNITS.update(keep)
    U=B.extract_all(pdf,cache)
    D=build(U);D['adv-dom4']=dom4();keys=[]
    for k in sorted(D):
        if only and k not in only: continue
        d=D[k];src=d.pop('src',[])
        d['hours']=[h for h in d['hours'] if h['b']]
        json.dump(d,open(os.path.join(ROOT,'data',k+'.json'),'w'),ensure_ascii=False,separators=(',',':'))
        log='\n'.join(f'## {s}\n'+U[s]['log'] for s in src if U.get(s,{}).get('log','').strip())
        if log: open(os.path.join(ROOT,'data',k+'.reparaciones.txt'),'w').write(log+'\n')
        keys.append(k);print(k,[(h['name'].replace('AD ',''),len(h['b'])) for h in d['hours']])
    fns=[os.path.join(ROOT,'data',k+'.json') for k in keys if k!='adv-dom4']
    if fns:
        for fn in fns: print(os.path.basename(fn),'reusadas/glosas:',reusa(fn))
        for t in FIXTOOLS: subprocess.run([sys.executable,os.path.join(HERE,t[0])]+t[1:]+fns,check=True,stdout=subprocess.DEVNULL)
    allk=sorted(set(k[:-5] for k in os.listdir(os.path.join(ROOT,'data')) if re.match(r'^adv-(w\d|d\d\d|ps1723|dom4)',k) and k.endswith('.json')))
    open(os.path.join(ROOT,'data','adviento.js'),'w').write('/* Ferias de Adviento para cualquier año. Generado por tools/build_adviento.py */\nconst ADVIENTO='+json.dumps(allk)+';\n')
