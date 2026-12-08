"""Genera data/*.json a partir del PDF del breviario, según el índice de páginas de abajo.
Uso: python3 tools/build.py breviario.pdf [clave ...]
Requiere pymupdf y el WLC en ref/ (o HEBREF=/ruta) para hebcheck."""
import sys,os,json,re,subprocess,tempfile
import pymupdf as f
T=os.path.dirname(os.path.abspath(__file__));R=os.path.join(T,'..');DATA=os.path.join(R,'data')
sys.path.insert(0,T);import extract as E

# ---------- ÍNDICE DE PÁGINAS (numeración del visor, 1 = portada) ----------
PS=[ # salterio de 4 semanas: (clave, primera página)
 ('ps1-dom',11),('ps1-f2',75),('ps1-f3',124),('ps1-f4',173),('ps1-f5',220),('ps1-f6',270),('ps1-sab',320),
 ('ps2-dom',352),('ps2-f2',415),('ps2-f3',462),('ps2-f4',510),('ps2-f5',562),('ps2-f6',612),('ps2-sab',661),
 ('ps3-dom',695),('ps3-f2',758),('ps3-f3',807),('ps3-f4',855),('ps3-f5',903),('ps3-f6',952),('ps3-sab',1000),
 ('ps4-dom',1032),('ps4-f2',1092),('ps4-f3',1142),('ps4-f4',1192),('ps4-f5',1243),('ps4-f6',1291),('ps4-sab',1339),
 ('comp-dom1',1373),('comp-dom2',1386),('comp-f2',1399),('comp-f3',1411),('comp-f4',1421),('comp-f5',1432),('comp-f6',1442),(None,1452)]
DOCS={k:(a,PS[i+1][1]-1) for i,(k,a) in enumerate(PS[:-1])}
DOCS['ps4-sab']=(1339,1371)
DOCS.update({
 'adv-dom3':(2526,2586),'adv-dom4':(2587,2651),
 'adv-f2':(2652,2730),'adv-f3':(2731,2811),'adv-f4':(2812,2895),'adv-f5':(2896,2982),'adv-f6':(2983,3064),'adv-sab':(3065,3107),
 'adv-d17':(3235,3263),'adv-d18':(3264,3293),'adv-d19':(3294,3324),'adv-d20':(3325,3354),
 'adv-d21':(3355,3384),'adv-d22':(3385,3415),'adv-d23':(3416,3445),'adv-d24':(3446,3473),
 'inmaculada':(7774,7842),
})
TITLES={'inmaculada':'IN CONCEPTIONE IMMACULATA BEATÆ MARIÆ VIRGINIS'}
_NM={'dom':'DOMINICA','f2':'FERIA II','f3':'FERIA III','f4':'FERIA IV','f5':'FERIA V','f6':'FERIA VI','sab':'SABBATO'}
TITLES.update({f'ps{w}-{d}':f'{n} · HEBDOMADA {"I II III IV".split()[w-1]}' for w in range(1,5) for d,n in _NM.items()})
SPECIAL={'adv-ps1723':(3108,3234),'santos':(7474,7561)}
HOURS={'AD I VESPERAS','AD INVITATORIUM','INVITATORIUM','AD LAUDES MATUTINAS','AD HORAM MEDIAM','AD VESPERAS','AD II VESPERAS','AD COMPLETORIUM'}

def blocks(pdf,a,b):
    d=f.open(pdf);o=f.open();o.insert_pdf(d,from_page=a-1,to_page=b-1)
    tmp=tempfile.mktemp(suffix='.pdf');o.save(tmp)
    try: return E.tidy(E.blocks(E.doc(tmp)))
    finally: os.remove(tmp)
def hebfix(doc,key):
    """Pasa el JSON por hebcheck.py (reparación con el WLC)."""
    src=tempfile.mktemp(suffix='.json');dst=os.path.join(DATA,key+'.json')
    json.dump(doc,open(src,'w'),ensure_ascii=False)
    r=subprocess.run([sys.executable,os.path.join(T,'hebcheck.py'),src,dst],capture_output=True,text=True)
    os.remove(src)
    if r.returncode: print(r.stderr);sys.exit(1)
    log=dst+'.log'
    if os.path.exists(log):
        txt=open(log).read();os.remove(log)
        rep=os.path.join(DATA,key+'.reparaciones.txt')
        if txt.strip(): open(rep,'w').write(txt+'\n')
        elif os.path.exists(rep): os.remove(rep)
    print(key,r.stdout.splitlines()[0] if r.stdout else '')
def compact(path):
    d=json.load(open(path));json.dump(d,open(path,'w'),ensure_ascii=False,separators=(',',':'))

def hour_name(x):
    if x['k'] not in('title','hour','head'): return None
    n=re.sub(r'\s+',' ',x['t']).strip().upper()
    if n=='INVITATORIUM': n='AD INVITATORIUM'
    if n.startswith('AD I VESPERAS DOMINIC') or n.startswith('HYMNI AD COMPLETORIUM'): return 'STOP'
    return n if n in HOURS else None
def day(pdf,key):
    a,b=DOCS[key];B=blocks(pdf,a,b)
    title='';hours=[];cur=None
    for x in B:
        n=hour_name(x)
        if n=='STOP': break
        if n:
            if key.startswith('comp-'): n='AD COMPLETORIUM'
            if key.startswith('comp-') and hours: continue
            cur={'name':n,'b':[]};hours.append(cur)
            continue
        if x['k'] in('title','hour') and not cur:
            if not title and not re.match(r'(TEMPUS|PSALMODIA|COMPLETORIUM$|PROPRIUM)',x['t'].upper()): title=x['t']
            elif title and x['k']=='hour': title+=' '+x['t']
            continue
        if x['k']=='title': continue
        if cur is not None: cur['b'].append(x)
    if key.startswith('comp-') and not hours:
        hours=[{'name':'AD COMPLETORIUM','b':[x for x in B if x['k']!='title']}]
    if not key.startswith('comp-'):
        # una hora puede aparecer dos veces (índice + oficio): vale la más larga, en el orden del día
        ORD=['AD I VESPERAS','AD INVITATORIUM','AD LAUDES MATUTINAS','AD HORAM MEDIAM','AD VESPERAS','AD II VESPERAS']
        best={}
        for h in hours:
            if h['name'] in ORD and len(h['b'])>3 and len(h['b'])>len(best.get(h['name'],{'b':[]})['b']): best[h['name']]=h
        hours=[best[n] for n in ORD if n in best]
    hebfix({'title':TITLES.get(key,title),'hours':hours},key)

def ps1723(pdf):
    """Salmodia de la feria corriente 17–23 dic.: {f2:{'III-L':[...],'IV-V':[...]},...}"""
    a,b=SPECIAL['adv-ps1723'];B=blocks(pdf,a,b)
    DAY={'FERIA II':'f2','FERIA III':'f3','FERIA IV':'f4','FERIA V':'f5','FERIA VI':'f6','SABBATO':'sab'}
    out={};dk=None;sk=None
    for x in B:
        if x['k']=='head':
            m=re.match(r'(FERIA (?:II|III|IV|V|VI)|SABBATO)\b',x['t'])
            if m and '(' in x['t']: dk=DAY[m.group(1)];out[dk]={};sk=None;continue
            m=re.match(r'PSALMODIA HEBD\. (III|IV) (LAUDES|VESP)',x['t'])
            if m and dk: sk=m.group(1)+'-'+m.group(2)[0];out[dk][sk]=[];continue
        if x['k']=='rub' and x['t'].startswith(('Salmodia:','Hebd.')): continue
        if dk and sk: out[dk][sk].append(x)
    hebfix({'title':'Psalmodia de feria occurrenti (17–23 dec.)','hours':[{'name':d+'|'+s,'b':v} for d,ss in out.items() for s,v in ss.items()]},'adv-ps1723')

MES={'Ianuarii':1,'Februarii':2,'Martii':3,'Aprilis':4,'Maii':5,'Iunii':6,'Iulii':7,'Augusti':8,'Septembris':9,'Octobris':10,'Novembris':11,'Decembris':12}
def santos(pdf):
    """Propio de los santos (memorias y fiestas): una 'hora' por fecha, nombre = 'MM-DD|título'."""
    a,b=SPECIAL['santos'];B=blocks(pdf,a,b)
    hours=[];cur=None
    for x in B:
        if x['k']=='head':
            m=re.match(r'(\d+) ('+'|'.join(MES)+r')\b\s*(.*)',x['t'])
            if m:
                cur={'name':f"{MES[m.group(2)]:02d}-{int(m.group(1)):02d}|{m.group(3)}",'b':[]};hours.append(cur);continue
            if cur and not cur['b'] and x['t'].startswith('('):
                cur['name']+=' '+x['t'];continue
            if cur and len(cur['b'])==0 and not re.match(r'(AD |ORATIO|HYMNUS|LECTIO|RESPONS)',x['t']):
                cur['name']+=' '+x['t'];continue
        if x['k']=='l' and len(x['c'])<=2 and x['c'][0]['o'] in ('◂',) : continue
        if cur: cur['b'].append(x)
    hebfix({'title':'Proprium de Sanctis','hours':hours},'santos')

if __name__=='__main__':
    # por omisión: salterio y Completas (los días propios de diciembre se generan aparte)
    pdf=sys.argv[1];keys=sys.argv[2:] or [k for k in DOCS if k.startswith(('ps','comp-'))]
    for k in keys:
        if k=='adv-ps1723': ps1723(pdf)
        elif k=='santos': santos(pdf)
        else: day(pdf,k)
        compact(os.path.join(DATA,k+'.json'))
