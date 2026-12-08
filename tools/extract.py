"""Convierte un PDF del breviario interlineal en JSON estructurado.
Uso: python3 extract.py entrada.pdf salida.json"""
import pymupdf as f,json,sys,re,unicodedata as u
FL=f.TEXT_CLIP|f.TEXT_MEDIABOX_CLIP|f.TEXT_ACCURATE_BBOXES|f.TEXT_PRESERVE_WHITESPACE
def isred(c): r,g,b=c>>16,(c>>8)&255,c&255; return r>120 and g<110
HOUR_RE=re.compile(r'^(AD )?(I VESPERAS|II VESPERAS|INVITATORIUM|LAUDES MATUTINAS|HORAM MEDIAM|COMPLETORIUM|OFFICIUM LECTIONIS)\s*$')
def role(s):
    fn,sz,c,it=s['font'],round(s['size'],1),s['color'],bool(s['flags']&2)
    t=s['text'];ts=t.strip()
    if fn.startswith('Times') or (fn.startswith('Type3') and re.fullmatch(r'[lb\s]+',ts)) or 'index' in t or ts.startswith('▲'): return 'skip'
    if ts in ('·','▸','▶','→','◂') or re.fullmatch(r'[◂▸\s]*(Sollemnitates|Sanctis|Proprium)[◂▸\s]*',ts): return 'nav'
    gray=(c>>16)>=0x40 and not isred(c) and abs((c>>16)-(c&255))<12
    if gray and sz<7.2: return 'gl'          # glosa bajo un grupo
    if isred(c):
        if HOUR_RE.match(ts): return 'hour'
        if re.fullmatch(r'Ant\.?\s*\d*',ts): return 'ant'
        if ts in ('R/.','V/.','—','.','*'): return 'mk'
        if sz>=12.4 or (sz>=11 and fn.endswith('Bold')): return 'title'
        if sz>=11: return 'hour'
        if fn=='SBLBibLit' and t.strip() in ('R/.','V/.'): return 'mk'
        if fn=='SBLBibLit' or (sz>=8.8 and not it and len(ts)>2): return 'head'
        if not it and sz>=9.9 and len(ts)==1 and ts.isalpha(): return 'head'   # letra capitular («P»salmus)
        if not it and 7.7<=sz<8.8 and len(ts)>3 and ts.upper()==ts and not re.search(r'Dom\.|Feria|dec\.',ts): return 'head'
        if 'Apple' in fn or t.strip() in ('.','*'): return 'mk'
        if fn.startswith('Lucida') or t.strip() in ('▸','▶','·'): return 'nav'
        if not it and sz<=7.3 and re.fullmatch(r'\s*\d+\s*',t): return 'num'
        if not it and sz<6: return 'badge'
        if not it and sz<=7.4 and re.search(r'Anno [ABC]|cántico|Preces|Psalmodia|Siguiente|Tertia|Sexta|Nona|Ant\. Salmodia|Dom\.|Feria|Sabbato|dec\.',t): return 'nav'
        if (it and sz in (7.5,)) or (not it and 7.2<=sz<7.7 and len(ts)>3 and not re.search(r'Anno|cántico|Preces|Psalmodia|Siguiente|Tertia|Sexta|Nona',ts)): return 'alt'
        if it and re.match(r'\s*Ant\.?\s*\d*\s*$',t): return 'ant'
        if it: return 'rub'
        return 'rubr'
    if not it and sz in (8.2,7.7): return 'sub'
    if it and sz>=7.2: return 'epi'
    if not it and 7.0<=sz<8.6 and not gray:
        return 'sub' if re.sub(r'[^A-Za-zÁÉÍÓÚǼÆŒáéíóúǽæœ]','',ts).isupper() else 'epi'
    return 'o'
def fixheb(t):
    # una marca combinante al inicio pertenece a la última letra (orden visual)
    t=t.strip()
    m=re.match(r'^([֑-ׇ]+)',t)
    if m: t=t[m.end():]+m.group(1)
    return u.normalize('NFC',t)
def lang(t):
    if re.search(r'[֐-׿]',t): return 'he'
    if re.search(r'[Ͱ-Ͽἀ-῿]',t): return 'grc'
    return 'la'
HM=re.compile(r'[\u0591-\u05C7]')
def heb_fix_page(spans):
    """Recoloca marcas hebreas sueltas (al inicio de un fragmento o en fragmento propio) junto a la letra que tienen debajo."""
    hs=[s for s in spans if s['he'] and not s['geo']]
    strays=[]
    for s in hs:
        cl=[];lead=[]
        for ch in s['chars']:
            c=ch['c']
            if HM.fullmatch(c):
                if cl: cl[-1]['m'].append(c)
                else: lead.append({'c':c,'x':ch['origin'][0],'y':s['y']})
            else: cl.append({'b':c,'x0':ch['bbox'][0],'x1':ch['bbox'][2],'m':[]})
        letters=[c for c in cl if c['b'].strip()]
        if letters:   # marca inicial = pertenece a la última letra (la más a la izquierda)
            for m in lead: letters[-1]['m'].append(m['c'])
        else: strays+=lead
        s['cl']=cl
    for m in strays:
        best=None;bd=1e9
        for s in hs:
            if abs(s['y']-m['y'])>6: continue
            for c in s['cl']:
                if not c['b'].strip(): continue
                d=0 if c['x0']-0.6<=m['x']<=c['x1']+0.6 else min(abs(m['x']-c['x0']),abs(m['x']-c['x1']))
                d+=abs((c['x0']+c['x1'])/2-m['x'])*0.01
                if d<bd: bd,best=d,c
        if best is not None: best['m'].append(m['c'])
    for s in hs: s['t']=''.join(c['b']+''.join(c['m']) for c in s['cl'])
    return [s for s in spans if not s['he'] or s['t'].strip()]
def page_spans(p):
    out=[]
    for b in p.get_text('rawdict',flags=FL)['blocks']:
        for l in b.get('lines',[]):
            for s in l['spans']:
                t=''.join(c['c'] for c in s['chars'])
                if not t.strip(): continue
                s['text']=t
                r=role(s)
                if r=='skip': continue
                x0,y0,x1,y1=s['bbox']
                out.append({'r':r,'t':t,'x0':x0,'x1':x1,'top':y0,'bot':y1,'y':s['origin'][1],'sz':s['size'],'he':bool(re.search(r'[\u0590-\u05FF]',t)),'chars':s['chars'],'geo':any(g in s['font'] for g in GEO_FONTS) and not re.search(r'[\u0370-\u03FF\u1F00-\u1FFFA-Za-z]',t)})
    return heb_fix_page(out)
GEO_FONTS=('FreeSerif',)
import os as _os;sys.path.insert(0,_os.path.dirname(_os.path.abspath(__file__)));import wlc
LOC=wlc.Locator();GEOLOG=[]
HEBC=re.compile(r'[\u0590-\u05FF\uFB1D-\uFB4F]')
def geo_clusters(spans):
    """Letras con sus marcas: en estas fuentes cada letra y sus marcas comparten la misma x de origen."""
    items=[]
    for s in spans:
        for c in s['chars']:
            if not HEBC.match(c['c']): continue
            x=c['bbox'][0]
            for ch in u.normalize('NFD',c['c']):
                mark=u.category(ch)=='Mn'
                g=next((it for it in items if abs(it['x']-x)<0.15 and (mark or not it['b'])),None)
                if g is None: g={'x':x,'b':'','m':[],'x1':c['bbox'][2]};items.append(g)
                if mark: g['m'].append(ch)
                else: g['b']=ch;g['x1']=max(g['x1'],c['bbox'][2])
    items.sort(key=lambda it:-it['x'])
    cl=[]
    for it in items:
        if not it['b']:
            if cl: cl[-1]['m']+=it['m']
            continue
        cl.append(it)
    return cl
MS=lambda m:frozenset(x.replace('\u05C7','\u05B8') for x in m if x!='\u05BD')
def heb_geo_items(spans,ctx):
    cl=geo_clusters(spans)
    letters=[c for c in cl if '\u05D0'<=c['b']<='\u05EA']
    if not letters: return []
    cons=''.join(c['b'] for c in letters)
    r=wlc.locate(LOC,cons) if len(cons)>=2 else None
    words=[]
    if r:
        bk,mp,start,end=r;B=wlc.books()[bk];inv={v:k for k,v in mp.items()}
        t0,t1=B['cmap'][start],B['cmap'][end-1]
        while t1+1<len(B['toks']) and B['toks'][t1+1][1] in ('sof-pasuq','paseq'): t1+=1
        if LOC.emitted and LOC.emitted[0]==bk and t0<=LOC.emitted[1]<t0+40:
            GEOLOG.append(f"{ctx}: {LOC.emitted[1]-t0+1} token(s) ya incluidos en la línea anterior; no se repiten")
            t0=LOC.emitted[1]+1
        if t1>=t0: LOC.emitted=(bk,t1)
        missing=0
        for ti in range(t0,t1+1):
            t,kind,ref=B['toks'][ti]
            if kind!='w':
                if words: words[-1]['t']+={'maqqef':'־','sof-pasuq':'׃','paseq':' ׀'}[kind]
                continue
            ws=B['tstart'][ti];n=len(wlc.LET.findall(t))
            idx=[inv.get(ws+q) for q in range(n)]
            wl=[];cur=None
            for ch in u.normalize('NFD',t):
                if '\u05D0'<=ch<='\u05EA': cur=[ch,[]];wl.append(cur)
                elif cur: cur[1].append(ch)
            nd=0
            for (b,m),q in zip(wl,idx):
                if q is None: missing+=1;continue
                if '\u05C7' in letters[q]['m'] and '\u05B8' in m: m[m.index('\u05B8')]='\u05C7'
                if MS(m)!=MS(letters[q]['m']): nd+=1
            text=u.normalize('NFC',''.join(b+''.join(m) for b,m in wl))
            pdf=u.normalize('NFC',''.join(letters[q]['b']+''.join(letters[q]['m']) for q in idx if q is not None))
            if nd or None in idx: GEOLOG.append(f"{ctx} {ref}: PDF «{pdf}» → WLC «{text}»"+(f" ({idx.count(None)} letra(s) ausentes en el PDF)" if None in idx else '')+(f" ({nd} letra(s) con marcas distintas)" if nd else ''))
            xs=[letters[q]['x'] for q in idx if q is not None]
            if xs: w={'t':text,'x0':min(xs),'x1':max(xs)+6,'ref':ref}
            else:
                px=words[-1]['x0'] if words else (letters[0]['x']+6)
                w={'t':text,'x0':px-8,'x1':px-2,'ref':ref}
            words.append(w)
    else:
        GEOLOG.append(f"{ctx}: línea sin localizar en el WLC: {cons}")
        words=[{'t':u.normalize('NFC',''.join(c['b']+''.join(c['m']) for c in cl)),'x0':cl[-1]['x'],'x1':cl[0]['x']+6}]
    # glosas: frases bajo la línea, agrupadas por cercanía
    gl=sorted([g for s in spans for g in s.get('g',[])],key=lambda g:g['x0']);ph=[]
    for g in gl:
        if ph and g['x0']-ph[-1]['x1']<3.2 and abs(g['y']-ph[-1]['y'])<2: ph[-1]['t']+=' '+g['t'].strip();ph[-1]['x1']=g['x1']
        else: ph.append({'t':g['t'].strip(),'x0':g['x0'],'x1':g['x1'],'y':g['y']})
    def best(w):
        if not ph: return -1
        sc=[(min(w['x1'],p['x1'])-max(w['x0'],p['x0'])) if min(w['x1'],p['x1'])>max(w['x0'],p['x0']) else -abs((w['x0']+w['x1'])/2-(p['x0']+p['x1'])/2) for p in ph]
        return max(range(len(ph)),key=lambda i:sc[i])
    chunks=[]
    for w in words:
        b=best(w)
        if chunks and chunks[-1]['p']==b:
            c=chunks[-1];c['t']+=('' if c['t'].endswith('־') else ' ')+w['t'];c['x0']=min(c['x0'],w['x0'])
        else: chunks.append({'p':b,'t':w['t'],'x0':w['x0'],'x1':w['x1']})
    used={c['p'] for c in chunks}
    for i,p in enumerate(ph):   # frase sin palabras: a la más cercana
        if i not in used and chunks:
            c=min(chunks,key=lambda c:abs((c['x0']+c['x1'])/2-(p['x0']+p['x1'])/2));c.setdefault('extra',[]).append(p['t'])
    out=[]
    seen=set()
    for c in chunks:
        g=ph[c['p']]['t'] if c['p']>=0 and c['p'] not in seen else ''
        if c['p']>=0: seen.add(c['p'])
        if c.get('extra'): g=' '.join([g]+c['extra']).strip()
        out.append({'r':'o','t':c['t'],'g':g,'x0':c['x0'],'x1':c['x1']})
    return out
MAIN={'o','mk','num','ant','sub','epi','rub','rubr','alt','head','hour','title','badge','nav'}
def build_lines(spans):
    mains=[s for s in spans if s['r']!='gl'];gls=[s for s in spans if s['r']=='gl']
    mains.sort(key=lambda s:(s['y'],s['x0']))
    lines=[]
    for s in mains:
        tol=max(2.5,0.35*s['sz'])
        if s.get('geo') and lines and lines[-1].get('geo'):   # hebreo FreeSerif: la kaf final y otras letras vienen desplazadas
            if min(abs(s['y']-x['y']) for x in lines[-1]['s'] if x.get('geo'))<9:
                lines[-1]['s'].append(s);continue
        if lines and lines[-1].get('geo'): tol=max(tol,0.35*lines[-1]['sz'])
        if lines and abs(s['y']-lines[-1]['y'])<tol:
            L=lines[-1];L['s'].append(s)
            if s['sz']>L['sz']+0.5: L['y'],L['sz']=s['y'],s['sz']   # la línea se mide por su texto principal
            if s.get('geo'): L['geo']=1
        else: lines.append({'y':s['y'],'s':[s],'sz':s['sz'],'geo':1 if s.get('geo') else 0})
    for i in range(len(lines)-2,-1,-1):   # número de versículo solo, unos pt por encima de su línea
        L,N=lines[i],lines[i+1]
        if all(x['r']=='num' for x in L['s']) and 0<N['y']-L['y']<8:
            N['s']=L['s']+N['s'];del lines[i]
    for L in lines:   # letra suelta en otra fuente (p. ej. «ǽ») dentro de una palabra: toma el papel de su vecina
        ss=sorted(L['s'],key=lambda x:x['x0'])
        for j,x in enumerate(ss):
            if x['r']=='rubr' and len(x['t'].strip())<=2:
                nb=[y for y in ss[max(0,j-1):j+2] if y is not x and y['r'] in('alt','o','epi','sub','rub') and min(abs(y['x0']-x['x1']),abs(x['x0']-y['x1']))<1.5]
                if nb: x['r']=nb[0]['r']
    for L in lines:
        if any(x['r']=='head' for x in L['s']):   # «Canticum Eph»: abreviatura en otro color dentro de la cabecera
            for x in L['s']:
                if x['r']=='rubr': x['r']='head'
    for L in lines:   # línea hebrea: su altura es la mediana (las letras sueltas vienen desplazadas)
        gy=sorted(x['y'] for x in L['s'] if x.get('geo'))
        if gy: L['y']=gy[len(gy)//2]
    # glosas: a la línea inmediatamente encima, y al grupo con mayor solape
    gls.sort(key=lambda g:(g['y'],g['x0']))
    for g in gls:
        above=[l for l in lines if l['y']<g['y']-2 and g['y']-l['y']<(20 if l.get('geo') else 16) and any(s['r'] in('o','epi','sub','rub','ant','mk','rubr') for s in l['s'])]
        prev=[x for x in gls if x is not g and 0<g['y']-x['y']<10 and min(x['x1'],g['x1'])-max(x['x0'],g['x0'])>0]
        if prev:   # segundo renglón de una glosa larga
            prev[0]['t']=prev[0]['t'].rstrip()+' '+g['t'].strip();continue
        if not above: lines.append({'y':g['y'],'s':[dict(g,r='rub' if len(g['t'].strip())>25 else 'o')]}); continue
        l=max(above,key=lambda l:l['y'])
        def score(s):
            ov=min(s['x1'],g['x1'])-max(s['x0'],g['x0'])
            return ov if ov>0 else -abs((s['x0']+s['x1'])/2-(g['x0']+g['x1'])/2)
        cand=[s for s in l['s'] if s['r'] in('o','epi','sub','rub','rubr')] or l['s']
        best=max(cand,key=score);best.setdefault('g',[]).append(g)
    lines.sort(key=lambda l:l['y'])
    return lines
def chunks_of(line,ctx=''):
    ss=sorted(line['s'],key=lambda s:s['x0'])
    he=any(lang(s['t'])=='he' for s in ss if s['r']=='o')
    if he: ss=sorted(ss,key=lambda s:-s['x1'])
    items=[]
    geo=[s for s in ss if s.get('geo') and s['r']=='o']
    if geo:
        items=heb_geo_items(geo,ctx);ss=[s for s in ss if s not in geo]
    for s in ss:
        t=fixheb(s['t']) if lang(s['t'])=='he' else s['t']
        g=' '.join(x['t'].strip() for x in sorted(s.get('g',[]),key=lambda x:x['x0']))
        items.append({'r':s['r'],'t':t,'g':g,'x0':s['x0'],'x1':s['x1']})
    # une trozos contiguos del mismo grupo (cambios de fuente dentro de una palabra)
    out=[]
    for it in items:
        p=out[-1] if out else None
        gap=(it['x0']-p['x1']) if (p and not he) else ((p['x0']-it['x1']) if p else 99)
        if p and it['r']==p['r'] and gap<1.5 and not (p['g'] and it['g']):
            p['t']+=it['t'];p['g']=p['g'] or it['g'];p['x1']=max(p['x1'],it['x1']);p['x0']=min(p['x0'],it['x0'])
        else: out.append(dict(it))
    for it in out: it['t']=re.sub(r'\s+',' ',it['t']).strip() if lang(it['t'])!='he' else it['t']
    if geo: out.sort(key=lambda it:-it['x1'])
    return out,he
def merge_frag(lines):
    """Une a la línea hebrea más cercana los fragmentos de 1-2 letras que el PDF coloca desplazados."""
    def nlet(l): return sum(len(re.findall(r'[\u05D0-\u05EA]',s['t'])) for s in l['s'] if s.get('geo'))
    out=[l for l in lines]
    for l in list(out):
        if l.get('geo') and nlet(l)<=2 and all(s.get('geo') or s['r']=='mk' for s in l['s']) and not any(s.get('g') for s in l['s']):
            near=[x for x in out if x is not l and x.get('geo') and nlet(x)>2 and abs(x['y']-l['y'])<40]
            if near:
                tgt=min(near,key=lambda x:abs(x['y']-l['y']));tgt['s']+=l['s'];out.remove(l)
    return out
def doc(path):
    d=f.open(path);L=[]
    for pn,p in enumerate(d):
        for l in merge_frag(build_lines(page_spans(p))):
            ht=''.join(s['t'] for s in sorted(l['s'],key=lambda s:s['x0']) if s['r']=='head')
            if ht:
                m=re.search(r'salmus\s*(\d+)\s*(?:[AB]\s*)?(?:\((\d+))?',ht,re.I)
                LOC.set_scope(f"Ps.{m.group(2) or m.group(1)}." if m else None)
            ch,he=chunks_of(l,f'p{pn+1}')
            if ch: L.append((ch,he,min(c['x0'] for c in ch)))
    return L
def blocks(L):
    B=[]
    for ch,he,x0 in L:
        rs=[c['r'] for c in ch]
        if all(r=='nav' for r in rs) or (set(rs)<= {'nav','rub'} and any(r=='nav' for r in rs) and not any(c['t'].startswith('Repetir') for c in ch)):
            continue
        txt=' '.join(c['t'] for c in ch)
        top=next((r for r in rs if r in('title','hour','head','sub','epi','alt','rub','rubr','badge')),None)
        if top in('title','hour','head') and all(r in('title','hour','head','mk','nav') for r in rs):
            B.append({'k':top,'t':re.sub(r'\s+',' ',txt.replace(' ·','').strip())});continue
        if top=='badge' and len(ch)<=3:
            bt=' '.join(c['t'] for c in ch if c['r']=='badge').strip();m=re.search(r'Anno ([ABC])',bt)
            B.append({'k':'year','t':m.group(1)} if m else {'k':'opt','t':bt})
            rest=[c for c in ch if c['r']!='badge']
            if not rest: continue
            if not any(c['g'] for c in rest):
                B.append({'k':'rub','t':' '.join(c['t'] for c in rest)});continue
            # el rótulo de semana comparte línea con la primera línea glosada (p. ej. la oración): se sigue tratando
            ch=rest;rs=[c['r'] for c in ch];txt=' '.join(c['t'] for c in ch)
            top=next((r for r in rs if r in('title','hour','head','sub','epi','alt','rub','rubr','badge')),None)
        if 'alt' in rs and all(r=='alt' or (r=='mk' and c['t'].strip()=='*') for r,c in zip(rs,ch)): B.append({'k':'alt','t':re.sub(r'\s*\*$','',' '.join(c['t'] for c,r in zip(ch,rs) if r=='alt')).strip()+(' *' if rs[-1]=='mk' or rs[0]=='mk' else '')});continue
        if all(r in('rub','rubr','nav') for r in rs) and not any(c['g'] for c in ch):
            B.append({'k':'rub','t':re.sub(r'\s+',' ',' '.join(c['t'] for c in ch if c['r']!='nav' or 'Anno' in c['t']).replace('▸','').strip())});continue
        if all(r=='sub' or (r=='o' and not c['t'].strip()) for r,c in zip(rs,ch)) or (rs[0]=='sub'):
            B.append({'k':'sub','t':txt,'g':' '.join(c['g'] for c in ch if c['g'])});continue
        # línea interlineal
        line={'k':'l','c':[]}
        if he: line['he']=1
        if any(r=='epi' for r in rs): line['k']='epi'
        ind=round(max(0,x0-19)/8)
        if ind and not he: line['i']=min(ind,4)
        for c in ch:
            if c['r']=='num': line['n']=c['t'];continue
            if c['r']=='mk' and c['t'].strip()=='*':
                if line['c']: line['c'][-1]['a']=1
                continue
            if c['r'] in('mk',) and not c['g']:
                # ℟ ℣ R/. V/. y su punto
                if line['c'] and line['c'][-1].get('m') and c['t'].strip()=='.': continue
                if c['t'].strip()=='.' and line['c']: line['c'][-1]['o']+='.';continue
                line['c'].append({'o':c['t'].strip().replace('R/.','℟.').replace('V/.','℣.'),'m':1});continue
            if c['r']=='ant': line['c'].append({'o':c['t'].strip(),'m':1});continue
            e={'o':c['t'].strip()}
            if c['g']: e['g']=c['g']
            line['c'].append(e)
        # "℟" seguido de "." separado: normaliza
        for e in line['c']:
            if e.get('m') and e['o'] in('℟','℣'): e['o']+='.'
        if line['c']: B.append(line)
    return B
def tidy(B):
    out=[]
    for b in B:
        p=out[-1] if out else None
        if p and p['k']=='head' and b['k']=='head' and (p['t'].endswith((',','&','—')) or re.match(r'\d',b['t'])):
            p['t']+=' '+b['t'];continue
        if p and p['k']=='rub' and b['k']=='head' and '—' in p['t'] and re.match(r'\d',b['t']):
            p['k']='head';p['t']+=' '+b['t'];continue
        if p and p['k']=='rub' and b['k']=='rub' and not re.search(r'[.:;!?]$',p['t']):
            p['t']+=' '+b['t'];continue
        if b['k']=='rub' and b['t'].startswith('Repetir Ant'):
            out.append({'k':'rub','t':'Repetir la antífona.'});continue
        if p and p['k']=='alt' and b['k']=='alt':
            p['t']=(p['t']+' '+b['t']).replace('* ,','*,').replace('* :','*:');continue
        if b['k']=='l' and all(not e.get('g') for e in b['c']):
            t=' '.join(e['o'] for e in b['c'])
            if re.search(r'Ir al cántico|→ Preces|Siguiente:',t): continue
            if not b.get('he') and not b.get('n') and not any(e.get('m') for e in b['c']) and len(re.sub(r'\W','',t))<=4 and max(len(w) for w in t.split())<=3: continue   # restos de glifos recortados
            if t.startswith('Repetir Ant'): out.append({'k':'rub','t':'Repetir la antífona.'});continue
        if p and p['k']=='rub' and p['t'].strip()=='Ant.' and b['k']=='l':
            out.pop();b['c'].insert(0,{'o':'Ant.','m':1})
        out.append(b)
    return out
def split_hours(B,title):
    hours=[];cur=None;pre=[]
    for b in B:
        if b['k']=='hour':
            n=b['t'].strip()
            if not n.startswith('AD '): n='AD '+n
            cur={'name':n,'b':[]};hours.append(cur);continue
        if b['k']=='title':
            if cur is not None: cur={'name':b['t'].strip(),'b':[]};hours.append(cur)   # apéndice
            continue
        (cur['b'] if cur else pre).append(b)
    return hours
if __name__=='__main__':
    L=doc(sys.argv[1]);B=tidy(blocks(L))
    tt=[];started=False
    for b in B:
        if b['k']=='title' and 'TEMPUS' not in b['t']: tt.append(b['t'].strip());started=True
        elif started: break
    title=' '.join(tt)
    out={'title':title,'hours':split_hours(B,title)}
    def zw(x):   # espacios de ancho cero que el PDF usa como relleno
        if isinstance(x,str): return re.sub(r'\s+',' ',x.replace('\u200b','')).strip() if '\u200b' in x else x
        if isinstance(x,list): return [zw(y) for y in x]
        if isinstance(x,dict): return {k:zw(v) for k,v in x.items()}
        return x
    out=zw(out)
    json.dump(out,open(sys.argv[2],'w'),ensure_ascii=False,indent=0)
    if GEOLOG: open(sys.argv[2]+'.geo.log','w').write('\n'.join(GEOLOG)+'\n')
    for h in out['hours']: print(h['name'],len(h['b']))
