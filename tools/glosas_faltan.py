"""Pone la glosa española donde la extracción la dejó vacía.

Uso: python3 tools/glosas_faltan.py [--corrige] data/*.json

1. Padre nuestro (griego de Mt 6,9-13 y latín, línea a línea): el PDF no trae glosa; se añade la
   traducción litúrgica española, la misma para la línea griega y la latina.
2. Glosas sueltas: una línea latina sin glosa seguida de una línea que solo tiene su glosa
   («allelúia.» / «aleluya», «Orémus.» / «oremos»): se unen.
3. Glosas corridas una posición («et{por los siglos…}|in sǽcula sæculórum.{amén}|Amen.{aleluya}|Allelúia.{}»).
4. Casos sueltos revisados a mano (FIX): palabras de himnos sin glosa, medios versos hebreos cuya glosa
   quedó pegada a la línea siguiente, etc.
5. Rúbricas latinas «Cetera de Commune …» del santoral: glosa «Lo demás, del común de …».
Sin --corrige solo informa. Se puede ejecutar varias veces.
"""
import sys,os,json,re

PATER=[('Πάτερ ἡμῶν ὁ ἐν τοῖς οὐρανοῖς·','Pater noster, qui es in cælis,','Padre nuestro, que estás en el cielo,'),
 ('ἁγιασθήτω τὸ ὄνομά σου·','sanctificétur nomen tuum,','santificado sea tu nombre;'),
 ('ἐλθέτω ἡ βασιλεία σου·','advéniat regnum tuum,','venga a nosotros tu reino;'),
 ('γενηθήτω τὸ θέλημά σου,','fiat volúntas tua,','hágase tu voluntad'),
 ('ὡς ἐν οὐρανῷ καὶ ἐπὶ γῆς·','sicut in cælo et in terra.','en la tierra como en el cielo.'),
 ('τὸν ἄρτον ἡμῶν τὸν ἐπιούσιον δὸς ἡμῖν σήμερον·','Panem nostrum cotidiánum da nobis hódie,','Danos hoy nuestro pan de cada día;'),
 ('καὶ ἄφες ἡμῖν τὰ ὀφειλήματα ἡμῶν,','et dimítte nobis débita nostra,','perdona nuestras ofensas,'),
 ('ὡς καὶ ἡμεῖς ἀφήκαμεν τοῖς ὀφειλέταις ἡμῶν·','sicut et nos dimíttimus debitóribus nostris,','como también nosotros perdonamos a los que nos ofenden;'),
 ('καὶ μὴ εἰσενέγκῃς ἡμᾶς εἰς πειρασμόν,','et ne nos indúcas in tentatiónem,','no nos dejes caer en la tentación,'),
 ('ἀλλὰ ῥῦσαι ἡμᾶς ἀπὸ τοῦ πονηροῦ.','sed líbera nos a malo.','y líbranos del mal.')]
PG={}
for gr,la,es in PATER: PG[gr]=es;PG[la]=es

# (texto original del grupo, texto del grupo siguiente o None) → glosas nuevas {texto: glosa}
FIX=[
 # hebreo: la glosa de la media línea quedó junto a la de la línea siguiente
 ({'בְּאֹֽרַח־ז֥וּ אֲהַלֵּ֑ךְ':'en el camino por donde voy','טָמְנ֖וּ פַ֣ח לִֽי׃':'me han escondido una trampa'},'טָמְנ֖וּ פַ֣ח לִֽי׃'),
 ({'מֵעַ֣ל שִׁכְמֶ֔ךָ':'de sobre tu hombro','וְעֻלּ֖וֹ':'y su yugo'},'וְעֻלּ֖וֹ'),
 ({'כִּי־ה֥וּא אֲ֝דֹנַ֗יִךְ':'pues él es tu señor','וְהִשְׁתַּֽחֲוִי־לֽוֹ׃':'póstrate ante él'},'וְהִשְׁתַּֽחֲוִי־לֽוֹ׃'),
 ({'עַל־כֵּ֥ן עַמִּ֥ים יְ֝הוֹדֻ֗ךָ':'por eso los pueblos te alabarán','לְעֹלָ֥ם וָעֶֽד׃':'por los siglos de los siglos'},'לְעֹלָ֥ם וָעֶֽד׃'),
 # griego
 ({'ἡμᾶς,':'nos'},None),
 ({'ἂν':'(-quiera)'},None),
 ({'ὅτι ἐβλήθη ὁ κατήγωρ τῶν ἀδελφῶν ἡμῶν,':'porque fue precipitado el acusador de nuestros hermanos'},None),
 ({'οὐκ ἂν τὸν κύριον τῆς δόξης':'no habrían … al Señor de la gloria','ἐσταύρωσαν.':'crucificado'},None),
 # latín: palabras de himnos sin glosa (y la vecina que se llevó la suya)
 ({'mitis':'benigna','véniam':'perdón'},None),
 ({'flentes,':'a los que lloran'},None),
 ({'flósculum,':'una florecilla'},None),
 ({'flébiles,':'los que lloran'},None),
 ({'flúido':'que corre'},None),
 ({'éfficis,':'haces'},None),
 ({'flétibus':'con los llantos'},None),
 ({'flágitant.':'piden'},None),
 ({'et':'y','mundátus est.':'quedó limpio'},None),
 ({'et':'y','ille consolátur.':'él es consolado'},None),
]
COMMUNE={'Doctorum Ecclesiæ':'doctores de la Iglesia','Martyrum':'mártires','Pastorum':'pastores','Sanctorum et Sanctarum':'santos y santas',
 'Apostolorum':'apóstoles','Virginum':'vírgenes','Beatæ Mariæ Virginis':'santa María Virgen','Dedicationis Ecclesiæ':'la dedicación de una iglesia'}
LOOSE=re.compile(r'^[a-záéíóúñ¡¿][a-záéíóúñ ,;.!?¡¿()]*$')
SPANISH={'aleluya','oremos','aleluya.'}

def run(path,write):
    d=json.load(open(path));out=[]
    for h in d['hours']:
        bs=h['b'];keep=[]
        i=0
        while i<len(bs):
            b=bs[i];c=b.get('c') or []
            if b['k']=='l' and len(c)==1 and not c[0].get('g'):
                o=c[0]['o'].strip()
                if o in PG: c[0]['g']=PG[o];out.append(f'{h["name"]}: Padre nuestro «{o}»')
                elif i+1<len(bs) and bs[i+1]['k']=='l' and len(bs[i+1].get('c') or [])==1 and not bs[i+1]['c'][0].get('g') \
                     and bs[i+1]['c'][0]['o'].strip().lower() in SPANISH:
                    c[0]['g']=bs[i+1]['c'][0]['o'].strip();out.append(f'{h["name"]}: glosa suelta «{o}» ← «{c[0]["g"]}»')
                    keep.append(b);i+=2;continue
            # glosas corridas: et{por los siglos…}|in sǽcula sæculórum.{amén}|Amen.{aleluya}|Allelúia.{}
            if b['k']=='l' and len(c)>=3 and not c[-1].get('g') and c[-1]['o'].strip().lower().startswith('allelúia') \
               and c[-2]['o'].strip()=='Amen.' and c[-2].get('g','').lower()=='aleluya':
                # desplaza las glosas una posición a la derecha desde el primer grupo con la de su vecino
                j=next(j for j,e in enumerate(c) if e['o'].strip()=='et' and e.get('g','').startswith('por los siglos'))
                new=[e.get('g') for e in c];new[j+1:]=[e.get('g') for e in c[j:-1]];new[j]='y'
                for e,g in zip(c,new): e['g']=g
                out.append(f'{h["name"]}: glosas corridas en «{" ".join(e["o"] for e in c)}»')
            if b['k'] in('l','epi'):
                for fx,nxt in FIX:
                    if not any(e['o'] in fx and not e.get('g') for e in c): continue
                    if nxt and not (i+1<len(bs) and any(e['o']==nxt for e in bs[i+1].get('c') or [])): continue
                    # la otra palabra del arreglo debe estar en este grupo o en el siguiente
                    near=c+(bs[i+1].get('c') or [] if i+1<len(bs) else [])
                    if not all(any(e['o']==k for e in near) for k in fx): continue
                    for e in near:
                        if e['o'] in fx and e.get('g')!=fx[e['o']]:
                            out.append(f'{h["name"]}: «{e["o"]}» {e.get("g","")!r} → {fx[e["o"]]!r}');e['g']=fx[e['o']]
            if b['k']=='epi' and len(c)==1 and not c[0].get('g'):
                m=re.match(r'^(Cetera|Omnia) de Commune (.+?)(, præter.*)?\.$',c[0]['o'].strip())
                if m and m.group(2) in COMMUNE:
                    c[0]['g']=('Lo demás' if m.group(1)=='Cetera' else 'Todo')+', del común de '+COMMUNE[m.group(2)]+(', excepto lo que sigue' if m.group(3) else '')+'.'
                    out.append(f'{h["name"]}: rúbrica «{c[0]["o"]}»')
            keep.append(b);i+=1
        h['b']=keep
    if write and out: json.dump(d,open(path,'w'),ensure_ascii=False,separators=(',',':'))
    return out

if __name__=='__main__':
    w='--corrige' in sys.argv;tot=0
    for p in [a for a in sys.argv[1:] if not a.startswith('--')]:
        r=run(p,w);tot+=len(r)
        for l in r:
            if 'Padre nuestro' not in l: print(os.path.basename(p)+'\t'+l)
    print(tot,'arreglos','hechos' if w else 'por hacer')
