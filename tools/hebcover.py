"""Comprueba que cada pasaje hebreo del JSON contenga exactamente las palabras del WLC, sin huecos ni repeticiones."""
import json,sys,re,os,unicodedata as u
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import wlc
L=re.compile(r'[א-ת]')
def cons(w): return ''.join(L.findall(u.normalize('NFD',w)))
d=json.load(open(sys.argv[1]));B=wlc.books();bad=0
for h in d['hours']:
    seg=[];title=''
    def flush():
        global bad
        if not seg: return
        got=[cons(w) for w in seg if cons(w)]
        s=''.join(got)
        loc=wlc.Locator();r=wlc.locate(loc,s)
        if not r: print('  ??',h['name'],title,'sin localizar');bad+=1;return
        bk,mp,a,b=r;bb=B[bk]
        ref=[cons(t) for t,k,_ in bb['toks'][bb['cmap'][a]:bb['cmap'][b-1]+1] if k=='w']
        r0=bb['toks'][bb['cmap'][a]][2];r1=bb['toks'][bb['cmap'][b-1]][2]
        ok=got==ref
        if not ok: bad+=1
        import difflib
        print(('  OK ' if ok else '  !! ')+h['name'],'|',title,'|',r0,'→',r1,'|',len(got),'palabras')
        if not ok:
            for op in difflib.SequenceMatcher(None,ref,got,autojunk=False).get_opcodes():
                if op[0]!='equal': print('      ',op[0],'WLC:',' '.join(ref[op[1]:op[2]]),'| JSON:',' '.join(got[op[3]:op[4]]))
    for b in h['b']:
        if b['k']=='head': flush();seg=[];title=b['t']
        elif b['k']=='l' and b.get('he'):
            for e in b['c']: seg+=re.split(r'[\s־׀׃]+',e['o'])
    flush()
print('pasajes con diferencias:',bad)
