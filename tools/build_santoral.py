"""Genera las solemnidades fijas del santoral y los comunes de santos a partir del PDF del breviario.

- Solemnidades: juan-bautista (24 jun.), pedro-pablo (29 jun.), carmen (16 jul., Chile), asuncion (15 ago.),
  todos-santos (1 nov.). index.html (función solemne()) decide el día.
- Comunes: com-dedicacion, com-maria, com-apostoles, com-martires, com-pastores, com-doctores, com-virgenes,
  com-santos (Invitatorio, Laudes y Vísperas; la salmodia es la del domingo I del salterio). La pestaña del
  santo añade el común al que remite su propio («Cetera de Commune …»).

Uso: python3 tools/build_santoral.py breviario.pdf [carpeta-caché] [clave …]
Solo escribe las claves de tools/units_santoral.py y las añade a data/tiempos.js sin tocar las demás.
Después pasa los mismos arreglos que el resto de los archivos (rehaz, huecos, acentos, ketiv, glosas, latín).
"""
import sys,os,json,re,subprocess,tempfile
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(HERE)
sys.path.insert(0,HERE)
import build_tiempos as T
import build_dic2026 as B
from units_santoral import UNITS

INFO={
 'juan-bautista':('IN NATIVITATE S. IOANNIS BAPTISTÆ','Natividad de san Juan Bautista'),
 'pedro-pablo':('SS. PETRUS ET PAULUS, APOSTOLI','San Pedro y san Pablo, apóstoles'),
 'carmen':('BEATÆ MARIÆ VIRGINIS DE MONTE CARMELO, MATRIS ET REGINÆ CHILIÆ','Nuestra Señora del Carmen'),
 'asuncion':('IN ASSUMPTIONE BEATÆ MARIÆ VIRGINIS','Asunción de la Virgen María'),
 'todos-santos':('OMNIUM SANCTORUM','Todos los Santos'),
 'com-dedicacion':('COMMUNE DEDICATIONIS ECCLESIÆ','Común de la dedicación de una iglesia'),
 'com-maria':('COMMUNE BEATÆ MARIÆ VIRGINIS','Común de santa María Virgen'),
 'com-apostoles':('COMMUNE APOSTOLORUM','Común de apóstoles'),
 'com-martires':('COMMUNE MARTYRUM','Común de mártires'),
 'com-pastores':('COMMUNE PASTORUM','Común de pastores'),
 'com-doctores':('COMMUNE DOCTORUM ECCLESIÆ','Común de doctores de la Iglesia'),
 'com-virgenes':('COMMUNE VIRGINUM','Común de vírgenes'),
 'com-santos':('COMMUNE SANCTORUM ET SANCTARUM','Común de santos y santas'),
}
ORD=['AD I VESPERAS','AD INVITATORIUM','AD LAUDES MATUTINAS','AD HORAM MEDIAM','AD VESPERAS','AD II VESPERAS']
STRIP=re.compile(r'^(▸ Continua officium|▸ Psalmus 94.*|\d+ \w+ · SOLLEMNITAS)$')

def build(U):
    D={}
    for k,(title,es) in INFO.items():
        if k not in U: continue
        best={}
        for h in U[k]['hours']:   # una hora puede salir dos veces (atajo del índice + oficio): vale la más larga
            if h['name'] in ORD and len(h['b'])>len(best.get(h['name'],{'b':[]})['b']): best[h['name']]=h
        hs=[{'name':n,'b':[b for b in best[n]['b'] if not (b['k'] in('head','rub') and STRIP.match(B.txt(b).strip()))]} for n in ORD if n in best]
        D[k]=T.doc(title,es,hs,[k])
    return D

def griego_solo(files):
    """Como el resto de data/ (desde el PR 7): Padre nuestro solo en griego con su interlineal (el de ps1-f2)
    y cánticos evangélicos sin la línea latina."""
    ps=json.load(open(os.path.join(ROOT,'data','ps1-f2.json')))
    h=[h for h in ps['hours'] if h['name']=='AD LAUDES MATUTINAS'][0]['b']
    i=[k for k,b in enumerate(h) if b['k']=='rub' and 'Pater noster' in b['t']][0];PN=h[i:i+11]
    for fn in files:
        d=json.load(open(fn))
        for hh in d['hours']:
            out=[];sec='';bs=hh['b'];x=0
            while x<len(bs):
                b=bs[x]
                if b['k']=='head': sec=b['t'].upper()
                if b['k']=='rub' and b['t'].startswith('Pater noster, qui es in cælis'): out+=json.loads(json.dumps(PN));x+=1;continue
                if b['k']=='l' and b.get('c') and b['c'][0]['o'].strip()=='Πάτερ ἡμῶν ὁ ἐν τοῖς οὐρανοῖς·':
                    y=x
                    while y<len(bs) and y-x<20 and bs[y]['k']=='l' and len(bs[y]['c'])==1: y+=1
                    out+=json.loads(json.dumps(PN[1:]));x=y;continue
                if b['k']=='alt' and (sec.startswith('CANTICUM EVANGELICUM') or 'BENEDICTUS' in sec or 'MAGNIFICAT' in sec): x+=1;continue
                out.append(b);x+=1
            hh['b']=out
        json.dump(d,open(fn,'w'),ensure_ascii=False,separators=(',',':'))

def post(files):
    """Los mismos arreglos que llevan los demás archivos de data/."""
    py=sys.executable;t=lambda n:os.path.join(HERE,n)
    subprocess.run([py,t('rehaz.py')]+files,check=True)
    # huecos.py busca las medias líneas omitidas en todos los archivos, pero solo corrige los nuevos
    subprocess.run([py,t('huecos.py'),'--corrige']+files,check=True)
    subprocess.run([py,t('acentos.py'),'--corrige','--exacto']+files,check=True,stdout=subprocess.DEVNULL)
    subprocess.run([py,t('glosas.py'),'--corrige']+files,check=True)
    subprocess.run([py,t('latin_acentos.py'),'--corrige']+files,check=True)
    subprocess.run([py,t('glosas_faltan.py'),'--corrige']+files,check=True)
    griego_solo(files)

if __name__=='__main__':
    pdf=sys.argv[1];cache=sys.argv[2] if len(sys.argv)>2 else os.path.join(tempfile.gettempdir(),'santoral')
    only=set(sys.argv[3:])
    B.UNITS.clear();B.UNITS.update({k:v for k,v in UNITS.items() if not only or k in only})
    U=B.extract_all(pdf,cache)
    D=build(U);files=[]
    for k in sorted(D):
        d=D[k];src=d.pop('src',[])
        d['hours']=[h for h in d['hours'] if h['b']]
        fn=os.path.join(ROOT,'data',k+'.json');files.append(fn)
        json.dump(d,open(fn,'w'),ensure_ascii=False,separators=(',',':'))
        log='\n'.join(f'## {s}\n'+U[s]['log'] for s in src if U.get(s,{}).get('log','').strip())
        rp=os.path.join(ROOT,'data',k+'.reparaciones.txt')
        if log: open(rp,'w').write(log+'\n')
        elif os.path.exists(rp): os.remove(rp)
        print(k,d['es'],[(h['name'].replace('AD ',''),len(h['b'])) for h in d['hours']])
    post(files)
    # data/tiempos.js: añade las claves nuevas sin quitar las del propio del tiempo
    js=os.path.join(ROOT,'data','tiempos.js');src=open(js).read()
    keys=json.loads(re.search(r'const TIEMPOS=(\[.*?\]);',src).group(1))
    v1=json.loads(re.search(r'const TIEMPOS_V1=(\[.*?\]);',src).group(1))
    for k in sorted(D):
        if k not in keys: keys.append(k)
        if any(h['name']=='AD I VESPERAS' for h in json.load(open(os.path.join(ROOT,'data',k+'.json')))['hours']) and k not in v1: v1.append(k)
    open(js,'w').write(src.split('\nconst TIEMPOS=')[0]+'\nconst TIEMPOS='+json.dumps(keys)+';\nconst TIEMPOS_V1='+json.dumps(v1)+';\n')
