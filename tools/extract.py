"""Convierte un PDF del breviario interlineal en JSON estructurado.
Uso: python3 extract.py entrada.pdf salida.json"""
import pymupdf as f,json,sys,re,unicodedata as u
FL=f.TEXT_CLIP|f.TEXT_MEDIABOX_CLIP|f.TEXT_ACCURATE_BBOXES|f.TEXT_PRESERVE_WHITESPACE
def isred(c): r,g,b=c>>16,(c>>8)&255,c&255; return r>120 and g<110
def role(s):
    fn,sz,c,it=s['font'],round(s['size'],1),s['color'],bool(s['flags']&2)
    t=s['text']
    if fn.startswith('Times') or 'index' in t or t.strip().startswith('▲'): return 'skip'
    if t.strip() in ('·','▸','▶','→'): return 'nav'
    gray=(c>>16)>70 and not isred(c) and abs((c>>16)-(c&255))<10
    if gray and sz<7.2: return 'gl'          # glosa bajo un grupo
    if isred(c):
        if sz>=12.4: return 'title'
        if sz>=11: return 'hour'
        if fn=='SBLBibLit' and t.strip() in ('R/.','V/.'): return 'mk'
        if fn=='SBLBibLit' or (sz>=8.8 and not it and len(t.strip())>2): return 'head'
        if 'Apple' in fn or t.strip() in ('.','*'): return 'mk'
        if fn.startswith('Lucida') or t.strip() in ('▸','▶','·'): return 'nav'
        if not it and sz<=7.3 and re.fullmatch(r'\s*\d+\s*',t): return 'num'
        if not it and sz<6: return 'badge'
        if not it and sz<=7.4 and re.search(r'Anno [ABC]|cántico|Preces|Psalmodia|Siguiente|Tertia|Sexta|Nona|Ant\. Salmodia|Dom\.|Feria|Sabbato|dec\.',t): return 'nav'
        if it and sz in (7.5,): return 'alt'
        if it and re.match(r'\s*Ant\.?\s*\d*\s*$',t): return 'ant'
        if it: return 'rub'
        return 'rubr'
    if not it and sz in (8.2,7.7): return 'sub'
    if it and sz>=7.2: return 'epi'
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
    hs=[s for s in spans if s['he']]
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
                out.append({'r':r,'t':t,'x0':x0,'x1':x1,'top':y0,'bot':y1,'y':s['origin'][1],'sz':s['size'],'he':bool(re.search(r'[\u0590-\u05FF]',t)),'chars':s['chars']})
    return heb_fix_page(out)
MAIN={'o','mk','num','ant','sub','epi','rub','rubr','alt','head','hour','title','badge','nav'}
def build_lines(spans):
    mains=[s for s in spans if s['r']!='gl'];gls=[s for s in spans if s['r']=='gl']
    mains.sort(key=lambda s:(s['y'],s['x0']))
    lines=[]
    for s in mains:
        tol=max(2.5,0.35*s['sz'])
        if lines and abs(s['y']-lines[-1]['y'])<tol: lines[-1]['s'].append(s)
        else: lines.append({'y':s['y'],'s':[s]})
    # glosas: a la línea inmediatamente encima, y al grupo con mayor solape
    for g in gls:
        above=[l for l in lines if l['y']<g['y']+1 and g['y']-l['y']<16 and any(s['r'] in('o','epi','sub','rub','ant','mk','rubr') for s in l['s'])]
        if not above: lines.append({'y':g['y'],'s':[dict(g,r='o')]}); continue
        l=max(above,key=lambda l:l['y'])
        def score(s):
            ov=min(s['x1'],g['x1'])-max(s['x0'],g['x0'])
            return ov if ov>0 else -abs((s['x0']+s['x1'])/2-(g['x0']+g['x1'])/2)
        cand=[s for s in l['s'] if s['r'] in('o','epi','sub','rub','rubr')] or l['s']
        best=max(cand,key=score);best.setdefault('g',[]).append(g)
    lines.sort(key=lambda l:l['y'])
    return lines
def chunks_of(line):
    ss=sorted(line['s'],key=lambda s:s['x0'])
    he=any(lang(s['t'])=='he' for s in ss if s['r']=='o')
    if he: ss=sorted(ss,key=lambda s:-s['x1'])
    items=[]
    for s in ss:
        t=fixheb(s['t']) if lang(s['t'])=='he' else s['t'].strip()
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
    return out,he
def doc(path):
    d=f.open(path);L=[]
    for p in d:
        for l in build_lines(page_spans(p)):
            ch,he=chunks_of(l)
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
            if rest: B.append({'k':'rub','t':' '.join(c['t'] for c in rest)})
            continue
        if all(r in('alt',) for r in rs): B.append({'k':'alt','t':txt});continue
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
            if t.startswith('Repetir Ant'): out.append({'k':'rub','t':'Repetir la antífona.'});continue
        if p and p['k']=='rub' and p['t'].strip()=='Ant.' and b['k']=='l':
            out.pop();b['c'].insert(0,{'o':'Ant.','m':1})
        out.append(b)
    return out
def split_hours(B,title):
    hours=[];cur=None;pre=[]
    for b in B:
        if b['k']=='hour':
            cur={'name':b['t'],'b':[]};hours.append(cur);continue
        if b['k']=='title': continue
        (cur['b'] if cur else pre).append(b)
    return hours
if __name__=='__main__':
    L=doc(sys.argv[1]);B=tidy(blocks(L))
    title=next((b['t'] for b in B if b['k']=='title' and 'TEMPUS' not in b['t']),'')
    out={'title':title,'hours':split_hours(B,title)}
    json.dump(out,open(sys.argv[2],'w'),ensure_ascii=False,indent=0)
    for h in out['hours']: print(h['name'],len(h['b']))
