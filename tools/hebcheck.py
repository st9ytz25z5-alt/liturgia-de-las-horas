"""Compara cada palabra hebrea del JSON con el Códice de Leningrado (WLC, morphhb).
Nivel 1 (consonantes+vocales) = probable error; nivel 2 (acentos) = aviso.

Uso:
  python3 tools/hebcheck.py dia.json                  # solo verifica
  python3 tools/hebcheck.py dia.json data/<id>.json   # verifica y repara

Datos de referencia: los 39 libros de https://github.com/openscriptures/morphhb (wlc/*.xml).
Se buscan en --ref, o en $HEBCHECK_REF, o en ref/ en la raíz del repo; si faltan,
se descargan solos la primera vez (unos 25 MB). Versión fijada con $MORPHHB_REV.
"""
import json,sys,re,glob,unicodedata as u,os,argparse,urllib.request
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOKS=('Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Ezra Neh Esth Job Ps '
       'Prov Eccl Song Isa Jer Lam Ezek Dan Hos Joel Amos Obad Jonah Mic Nah Hab Zeph Hag Zech Mal').split()
REV=os.environ.get('MORPHHB_REV','master')
URL='https://raw.githubusercontent.com/openscriptures/morphhb/{rev}/wlc/{book}.xml'

ap=argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
ap.add_argument('entrada',help='JSON de un día (salida de extract.py)')
ap.add_argument('salida',nargs='?',help='si se da, escribe aquí el JSON reparado y <salida>.log')
ap.add_argument('--ref',default=os.environ.get('HEBCHECK_REF',os.environ.get('HEBREF',os.path.join(ROOT,'ref'))),
                help='carpeta con los wlc/*.xml de morphhb (por defecto: $HEBCHECK_REF o ref/)')
ap.add_argument('--no-download',action='store_true',help='no descargar el WLC si falta')
args=ap.parse_args()
REF=args.ref

def ensure_ref():
    os.makedirs(REF,exist_ok=True)
    missing=[b for b in BOOKS if not os.path.exists(os.path.join(REF,b+'.xml'))]
    if not missing: return
    if args.no_download:
        sys.exit(f'Faltan {len(missing)} libros del WLC en {REF} (p. ej. {missing[0]}.xml) y se pidió --no-download.')
    print(f'Descargando {len(missing)} libros del WLC (morphhb@{REV}) en {REF} …',file=sys.stderr)
    for b in missing:
        dst=os.path.join(REF,b+'.xml');tmp=dst+'.part'
        try:
            with urllib.request.urlopen(URL.format(rev=REV,book=b),timeout=60) as r, open(tmp,'wb') as f:
                f.write(r.read())
        except Exception as ex:
            if os.path.exists(tmp): os.remove(tmp)
            sys.exit(f'No se pudo descargar {b}.xml: {ex}\nDescárgalo a mano en {REF} o usa --ref.')
        os.replace(tmp,dst)
    # el vocabulario en caché ya no corresponde a los XML nuevos
    if os.path.exists(os.path.join(REF,'vocab.json')): os.remove(os.path.join(REF,'vocab.json'))
ensure_ref()
XMLS=sorted(glob.glob(os.path.join(REF,'*.xml')))
ACC=re.compile(r'[֑-ֽ֯׀׃ׅׄ׳״]')
def norm(w,acc=True):
    w=u.normalize('NFD',w).replace('ׇ','ָ').replace('/','')
    w=re.sub(r'[^֑-ׇא-ת]','',w)
    if not acc: w=ACC.sub('',w)
    else: w=w.replace('ֽ','')
    return ''.join(sorted(w,key=lambda c:0) )  # keep order
def canon(w):  # orden canónico de marcas por letra, para comparar
    out=[];cur=None
    for c in u.normalize('NFD',w):
        if 'א'<=c<='ת': 
            if cur: out.append(cur)
            cur=[c,[]]
        elif cur: cur[1].append(c)
    if cur: out.append(cur)
    return ''.join(b+''.join(sorted(m)) for b,m in out)
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from ketiv import codice
def words(t): return [x for x in re.split(r'[\s־׀׃]+',t) if re.search(r'[א-ת]',x)]
CACHE=os.path.join(REF,'vocab.json')
if os.path.exists(CACHE):
    V1,V2=(set(x) for x in json.load(open(CACHE,encoding='utf-8')))
else:
    V1,V2=set(),set()
    for fn in XMLS:
        for w in re.findall(r'<w [^>]*>([^<]+)</w>',codice(open(fn,encoding='utf-8').read())):
            for x in words(w.replace('/','')):
                V2.add(canon(norm(x)));V1.add(canon(norm(x,False)))
    json.dump([sorted(V1),sorted(V2)],open(CACHE,'w',encoding='utf-8'),ensure_ascii=False)
d=json.load(open(args.entrada,encoding='utf-8'));err=[];warn=0;tot=0
for h in d['hours']:
    for b in h['b']:
        for e in b.get('c',[]):
            for x in words(e['o']):
                tot+=1
                if canon(norm(x,False)) not in V1: err.append((h['name'],b.get('n',''),x,e['o']))
                elif canon(norm(x)) not in V2:
                    warn+=1
                    if os.environ.get('VERACC'): print('acento:',h['name'],b.get('n',''),x)
print(tot,'palabras hebreas;',len(err),'sin coincidencia de vocales;',warn,'con acentos distintos del WLC')
for r in err: print(r)

# ---------- reparación de marcas perdidas en la última letra ----------
def clusters(w):
    out=[]
    for c in u.normalize('NFD',w):
        if 'א'<=c<='ת': out.append([c,set()])
        elif out and '֑'<=c<='ׇ': out[-1][1].add(c)
    return out
if args.salida:
    # 0) palabras partidas por espacios espurios del PDF: une trozos contiguos si juntos forman una palabra del WLC
    def ok(w): return canon(norm(w,False)) in V1
    for h in d['hours']:
        for b in h['b']:
            for e in b.get('c',[]):
                if not re.search(r'[\u05D0-\u05EA]',e['o']): continue
                toks=e['o'].split(' ');i=0;changed=False
                while i<len(toks):
                    done=False
                    for n in (3,2):
                        if i+n<=len(toks):
                            j=''.join(toks[i:i+n])
                            if not ok(words(toks[i])[0] if words(toks[i]) else toks[i]) and all(words(x) for x in toks[i:i+n]) and all(ok(w) for w in words(j)):
                                e.setdefault('fix',[]).append(' '.join(toks[i:i+n]));toks[i:i+n]=[j];changed=done=True;break
                    i+=1
                if changed: e['o']=' '.join(toks)
    idx={}
    for fn in XMLS:
        for w in re.findall(r'<w [^>]*>([^<]+)</w>',codice(open(fn,encoding='utf-8').read())):
            for x in words(w.replace('/','')):
                cl=clusters(x.replace('ׇ','ָ'))
                key=tuple((b,frozenset(ACC.sub('',''.join(m)))) for b,m in cl[:-1])+((cl[-1][0],),)
                idx.setdefault(key,set()).add(x)
    log=[]
    for h in d['hours']:
        for b in h['b']:
            for e in b.get('c',[]):
                for x in words(e['o']):
                    if canon(norm(x,False)) in V1: continue
                    cl=clusters(x.replace('ׇ','ָ'))
                    key=tuple((bb,frozenset(ACC.sub('',''.join(m)))) for bb,m in cl[:-1])+((cl[-1][0],),)
                    have=cl[-1][1]
                    cands={c for c in idx.get(key,()) if clusters(c)[-1][1]>=have}
                    extra={frozenset(ACC.sub('',''.join(clusters(c)[-1][1]-have))) for c in cands}
                    if len(extra)==1 and next(iter(extra)):
                        add=''.join(sorted(next(iter(extra))))
                        fixed=u.normalize('NFC',x+add)
                        e['o']=e['o'].replace(x,fixed,1);e.setdefault('fix',[]).append(x)
                        log.append(f"{h['name']} v{b.get('n','')}: {x} → {fixed}")
                    else: log.append(f"{h['name']} v{b.get('n','')}: {x} → SIN REPARAR ({len(cands)} candidatos)")
    # segunda pasada: acentos perdidos en la última letra (resto de la palabra idéntico, acentos incluidos)
    idx2={}
    for c in {x for v in idx.values() for x in v}:
        cl=clusters(c);idx2.setdefault(tuple((b,frozenset(m)) for b,m in cl[:-1])+((cl[-1][0],),),set()).add(c)
    for h in d['hours']:
        for b in h['b']:
            for e in b.get('c',[]):
                for x in words(e['o']):
                    if canon(norm(x)) in V2: continue
                    cl=clusters(x.replace('\u05C7','\u05B8'))
                    if not cl: continue
                    key=tuple((bb,frozenset(m)) for bb,m in cl[:-1])+((cl[-1][0],),)
                    have=cl[-1][1]
                    extra={frozenset(clusters(c)[-1][1]-have) for c in idx2.get(key,()) if clusters(c)[-1][1]>=have}
                    if len(extra)==1 and next(iter(extra)):
                        fixed=u.normalize('NFC',x+''.join(sorted(next(iter(extra)))))
                        e['o']=e['o'].replace(x,fixed,1);e.setdefault('fix',[]).append(x)
                        log.append(f"{h['name']} v{b.get('n','')}: {x} → {fixed} (acento)")
    json.dump(d,open(args.salida,'w',encoding='utf-8'),ensure_ascii=False,indent=0)
    open(args.salida+'.log','w',encoding='utf-8').write('\n'.join(log))
    print('\n'.join(log))
