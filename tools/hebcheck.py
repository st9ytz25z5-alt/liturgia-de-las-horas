"""Compara cada palabra hebrea del JSON con el Códice de Leningrado (WLC, morphhb).
Nivel 1 (consonantes+vocales) = probable error; nivel 2 (acentos) = aviso."""
import json,sys,re,glob,unicodedata as u,pickle,os
REF=os.environ.get('HEBREF',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','ref'))
ACC=re.compile(r'[֑-ֽ֯׀׃ׅׄ׳״]')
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
def words(t): return [x for x in re.split(r'[\s־׀׃]+',t) if re.search(r'[א-ת]',x)]
pk=REF+'/vocab.pkl'
if os.path.exists(pk): V1,V2=pickle.load(open(pk,'rb'))
else:
    V1,V2=set(),set()
    for fn in glob.glob(REF+'/*.xml'):
        for w in re.findall(r'<w [^>]*>([^<]+)</w>',open(fn,encoding='utf-8').read()):
            for x in words(w.replace('/','')):
                V2.add(canon(norm(x)));V1.add(canon(norm(x,False)))
    pickle.dump((V1,V2),open(pk,'wb'))
d=json.load(open(sys.argv[1]));err=[];warn=0;tot=0
for h in d['hours']:
    for b in h['b']:
        for e in b.get('c',[]):
            for x in words(e['o']):
                tot+=1
                if canon(norm(x,False)) not in V1: err.append((h['name'],b.get('n',''),x,e['o']))
                elif canon(norm(x)) not in V2: warn+=1
print(tot,'palabras hebreas;',len(err),'sin coincidencia de vocales;',warn,'con acentos distintos del WLC')
for r in err: print(r)

# ---------- reparación de marcas perdidas en la última letra ----------
def clusters(w):
    out=[]
    for c in u.normalize('NFD',w):
        if 'א'<=c<='ת': out.append([c,set()])
        elif out and '֑'<=c<='ׇ': out[-1][1].add(c)
    return out
if len(sys.argv)>2:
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
    for fn in glob.glob(REF+'/*.xml'):
        for w in re.findall(r'<w [^>]*>([^<]+)</w>',open(fn,encoding='utf-8').read()):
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
    json.dump(d,open(sys.argv[2],'w'),ensure_ascii=False,indent=0)
    open(sys.argv[2]+'.log','w').write('\n'.join(log))
    print('\n'.join(log))
