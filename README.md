# Liturgia Horarum interlineal

PWA de la Liturgia de las Horas en las lenguas originales (hebreo, griego, latín)
con traducción interlineal al español.

## Estructura
- `index.html`: la app (calendario litúrgico, horas, modos interlineal / original).
- `data/*.json`: textos de cada día, extraídos del PDF del breviario.
- `data/*.reparaciones.txt`: palabras hebreas reparadas con el Códice de Leningrado.
- `tools/extract.py`: PDF → JSON (requiere `pymupdf`).
- `tools/hebcheck.py`: verifica y repara el hebreo con el WLC (morphhb). La primera vez descarga
  solo los 39 libros (~30 MB) en `ref/` (no versionado). Otra carpeta: `--ref RUTA` o `HEBCHECK_REF`;
  versión fija de morphhb: `MORPHHB_REV=<commit>`; sin red: `--no-download`.
- `tools/wlc.py`: carga el WLC y localiza una línea hebrea por aproximación. Lo usa `extract.py` cuando el hebreo del PDF viene en FreeSerif sin capa de texto fiable: el texto se reconstruye del WLC y se anota en `<salida>.geo.log`.
- `tools/completar.py`: completa los salmos que el breviario abrevia (hebreo del WLC, glosa añadida, marcado `add`).
- `tools/rehaz.py`: rehace con el WLC los grupos hebreos desordenados o partidos que `hebcheck.py` no reconoce (p. ej. «Jerusalén»).
- `tools/hebcover.py`: comprueba que cada salmo del JSON cubre seguido su pasaje del WLC.
- `tools/acentos.py`: compara cada palabra hebrea con el códice y restaura acentos; con `--exacto`, también dagesh, holam de vav y puntos extraordinarios.
- `tools/ketiv.py`: escribe las *ketiv/qere* como el Códice de Leningrado (consonantes de la ketiv con vocales y acentos de la qere); lo usan `wlc.py` y `hebcheck.py`.
- `tools/glosas.py`: devuelve a su verso hebreo las glosas que la extracción dejó sueltas (como líneas o rúbricas).
- `tools/huecos.py`: repone las medias líneas hebreas que el PDF omite, copiando la glosa de otro día y el texto del WLC.
- `tools/latin_acentos.py`: corrige acentos latinos mal puestos (lista revisada a mano).
- `tools/build.py`: índice de páginas del PDF y generación en bloque del salterio (`ps1-dom` … `ps4-sab`), las Completas (`comp-dom1`, `comp-dom2`, `comp-f2` … `comp-f6`) y el propio de los santos (`santos`): `python3 tools/build.py breviario.pdf [clave …]`.
- `sw.js`, `manifest.webmanifest`, `icon.svg`: instalación y uso sin conexión.

## Añadir un día
```
python3 tools/extract.py dia.pdf /tmp/dia.json
python3 tools/hebcheck.py /tmp/dia.json                   # solo informe
python3 tools/hebcheck.py /tmp/dia.json data/<id>.json   # repara; escribe también <id>.json.log
```
Si el día trae salmos abreviados, añadir los pasajes a `tools/completar.py` y ejecutar `python3 tools/completar.py data/<id>.json`.

Luego registrar `<id>` en `DOCS` dentro de `index.html` (las fiestas de fecha fija llevan `fija:[mes0,día]`) y añadir el archivo a `sw.js`, subiendo la versión de la caché.

## Calendario
`index.html` decide el texto de cada día: primero un archivo por fecha (`data/dias.js`), luego las solemnidades fijas, el Adviento (domingos, ferias y 17-24 de diciembre) y, en el Tiempo ordinario, el día del salterio que toca. El sábado y la víspera de una solemnidad ofrece las I Vísperas del día siguiente, y siempre añade las Completas (tras I Vísperas, las del domingo I; en domingo y solemnidad, las del domingo II). Las memorias y fiestas del santoral salen en una pestaña aparte.

## Diciembre de 2026
```
python3 tools/build_dic2026.py "Liturgia Horarum (...) December MMXXVI.pdf"
```
Genera `data/2026-12-DD.json` (un archivo por día, ya montado: semana de Adviento filtrada,
salmodia de feria en el 17-23, memorias como hora `MEMORIA`, y al final las I Vísperas del día
siguiente cuando tocan) y `data/dias.js` (`const DIAS={'2026-12-01':{f,es,c}}`), y los añade a `sw.js`.
El 8 es `data/inmaculada.json`. Los tramos de páginas de cada día están en `UNITS`.

## Ferias de Adviento (cualquier año)
```
python3 tools/build_adviento.py "Liturgia Horarum (...) December MMXXVI.pdf" [carpeta-caché] [clave …]
```
Genera `adv-w{1-3}-{f2…sab}` (ferias hasta el 16 de diciembre; el sábado de la III semana cae siempre después),
`adv-d17` … `adv-d24` (propio de cada fecha), `adv-ps1723` (salmodia de Laudes y Vísperas del 17 al 23, semanas III y IV,
horas `III|f5|LAUDES`…), `adv-dom4` (de los archivos de 2026) y `data/adviento.js`. En `adv-dNN` la salmodia es un hueco
que la app llena según el año: `{"k":"ps","adv":"LAUDES"}` con `adv-ps1723`, y en la Hora intermedia `{"k":"ps","propria":1}`
con los salmos del salterio de la feria sin sus antífonas (el propio da la de cada Hora). Las Laudes del 24 vienen completas
en el PDF. Tras extraer, cada hora se alinea con la misma hora ya revisada (el día de 2026 o, si no lo hay, el salterio) y toma
su hebreo y los versos añadidos; luego pasan `completar`, `rehaz`, `acentos --exacto`, `huecos`, `glosas` y `latin_acentos`.
`index.html` usa estas claves en cualquier año; en 2026 siguen mandando los archivos por fecha (`data/dias.js`).

## Santoral (cualquier año)
```
python3 tools/build_santoral.py "Liturgia Horarum (...) December MMXXVI.pdf" [carpeta-caché]
```
Genera, con los tramos de `tools/units_santoral.py`, las solemnidades de fecha fija que el breviario trae completas
(`juan-bautista` 24 jun., `pedro-pablo` 29 jun., `carmen` 16 jul., `asuncion` 15 ago., `todos-santos` 1 nov.) y los
ocho comunes (`com-dedicacion`, `com-maria`, `com-apostoles`, `com-martires`, `com-pastores`, `com-doctores`,
`com-virgenes`, `com-santos`: Invitatorio, Laudes y Vísperas). Añade las claves a `data/tiempos.js` sin tocar las demás
y les pasa `rehaz`, `huecos`, `acentos`, `glosas`, `latin_acentos` y `glosas_faltan`; como el resto, Padre nuestro y
cánticos evangélicos quedan solo en griego.

`index.html`: `solemne()` pone las solemnidades (calendario de España: `CHILE=false`; con `true`, el Carmen es solemnidad y salen las memorias propias de Chile);
la pestaña Memoria/Fiesta arma Invitatorio, Laudes y Vísperas sobre la hora del día: salmodia de la feria (en las fiestas,
Laudes con la del domingo I), y del propio o, si no, del común al que remite («Cetera de Commune …») el himno, la lectura
breve, la antífona del Benedictus/Magníficat, las preces y la oración. «Solo el propio» muestra lo que trae el santoral.

Lo que el PDF no trae (no se inventa): memorias obligatorias de san Juan Bautista de la Salle (7 abr.), María Madre de la
Iglesia (lunes después de Pentecostés) e Inmaculado Corazón de María (sábado después del Sagrado Corazón); Guadalupe
(12 dic.); las memorias libres; el Oficio de lectura; la salmodia propia de las II Vísperas de las fiestas (se usa la de la
feria, como indica el breviario) y el responsorio breve de los comunes.

## Glosas que faltaban
`python3 tools/glosas_faltan.py [--corrige] data/*.json`: Padre nuestro en la forma antigua griego+latín (si queda alguno,
con la traducción litúrgica española; el texto actual es solo griego con interlineal), glosas que quedaron en una línea aparte («allelúia.» / «aleluya»), glosas corridas una
posición y una lista de casos revisados a mano. Lo que queda sin glosa son rótulos («Ad Tertiam», «Vel Ant.»),
citas y palabras cuya glosa va en la del grupo vecino.

## Propio del tiempo (cualquier año)
```
python3 tools/build_tiempos.py "Liturgia Horarum (...) December MMXXVI.pdf" [carpeta-caché]
```
Genera un archivo por oficio con claves que valen para cualquier año, y `data/tiempos.js`
(`TIEMPOS`: claves disponibles; `TIEMPOS_V1`: las que tienen I Vísperas). `index.html` (función `propio()`)
decide la clave de cada fecha a partir de la Pascua, el Adviento y el Bautismo:

- Navidad: `navidad`, `nav-1226` … `nav-1231`, `sagrada-familia`, `nav-0101`, `nav-dom2`, `nav-0102` … `nav-0112`, `epifania`, `bautismo`.
  En las ferias de enero la salmodia es la del salterio: el JSON deja un hueco `{"k":"ps"}` y la app pone la de la feria
  (semana I desde la Sagrada Familia, II desde el domingo siguiente).
- Cuaresma: `cua-ceniza`, `cua-0f5`/`0f6`/`0sab`, `cua-dom1` … `cua-dom5`, `cua-w{1-5}-{f2…sab}` (el PDF da cada feria
  para las cinco semanas a la vez; el script deja solo la semana que toca), `san-jose`, `anunciacion` (con su traslado).
- Semana Santa y Triduo: `ramos`, `ss-f2` … `ss-f5` (Jueves Santo con las Vísperas de la Cena), `viernes-santo`, `sabado-santo`.
- Pascua: `pascua`, `pas-oct-{f2…sab}`, `pas-dom2` … `pas-dom7`, `pas-w{2-6}-{f2…sab}`, `ascension`, `pas-6f6`, `pas-6sab`,
  `pas-7{f2…sab}`, `pentecostes`.
- Tiempo ordinario: `to-dom2` … `to-dom33` (domingo del salterio con las antífonas del Benedictus y del Magníficat de los
  años A, B y C y la oración propia), `trinidad`, `corpus`, `sagrado-corazon`, `cristo-rey`.

Ascensión y Corpus van en domingo, como en España; con `ASC_DOMINGO` y `CORPUS_DOMINGO` a `false` en `index.html` vuelven al jueves (calendario general y breviario).
Los tramos de páginas están en `tools/units_tiempos.py`.

Hebreo: tras extraer, `hebcheck.py` repara palabra a palabra con el WLC y `rehaz.py` rehace los grupos desordenados;
lo poco que no resuelven se corrige en `A_MANO` (`tools/build_tiempos.py`). El PDF se salta a menudo medias líneas
(p. ej. Sal 110,4 «אַתָּה כֹהֵן לְעוֹלָם»); `huecos.py` las repone desde el WLC con la glosa de otro día que sí las trae
(≈610 líneas). Los cortes de versículos enteros y de las lecturas breves son litúrgicos y se respetan.
Comprobado: ≈147.700 palabras hebreas, todas idénticas al Códice de Leningrado en consonantes, vocales y acentos
(`acentos.py --corrige --exacto`, `ketiv.py`).

Griego: cotejado palabra a palabra con el SBLGNT (Nuevo Testamento) y con la Septuaginta de Rahlfs (Daniel 3, Tobías,
Judit, Eclesiástico, Sabiduría…). No hay errores de extracción; las diferencias son variantes de edición del breviario
(p. ej. Nestle-Aland frente a SBLGNT en Ap 5,10 βασιλεύσουσιν, Ap 19,7 δώσωμεν) y se dejan como en el PDF.

Latín: cotejado con la Nova Vulgata y revisada la coherencia de los acentos en todo el año (`latin_acentos.py`).

Lagunas del PDF: al domingo I de Cuaresma le faltan las páginas del Invitatorio y del comienzo de Laudes (se avisa en la app
y se toma la salmodia del domingo I del salterio).
La salmodia complementaria (Sal 119-127, series I-III para Tercia, Sexta y Nona) está en `data/psal-compl.json`
(tramo `psal-compl`, págs. 1452-1466). `index.html` la pone en toda Hora intermedia que remite a ella: como su salmodia
si el día no trae salmos (Santa María Madre de Dios, San José, Anunciación, Sagrado Corazón…) o, si los trae, como
salmodia para las otras Horas; se ve la serie de la Hora elegida.
