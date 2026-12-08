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
`index.html` decide el texto de cada día: primero un archivo por fecha (`data/dias.js`), luego las solemnidades fijas, los domingos de Adviento y, en el Tiempo ordinario, el día del salterio que toca. El sábado y la víspera de una solemnidad ofrece las I Vísperas del día siguiente, y siempre añade las Completas (tras I Vísperas, las del domingo I; en domingo y solemnidad, las del domingo II). Las memorias y fiestas del santoral salen en una pestaña aparte.

## Diciembre de 2026
```
python3 tools/build_dic2026.py "Liturgia Horarum (...) December MMXXVI.pdf"
```
Genera `data/2026-12-DD.json` (un archivo por día, ya montado: semana de Adviento filtrada,
salmodia de feria en el 17-23, memorias como hora `MEMORIA`, y al final las I Vísperas del día
siguiente cuando tocan) y `data/dias.js` (`const DIAS={'2026-12-01':{f,es,c}}`), y los añade a `sw.js`.
El 8 es `data/inmaculada.json`. Los tramos de páginas de cada día están en `UNITS`.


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
lo poco que no resuelven se corrige en `A_MANO` (`tools/build_tiempos.py`). Comprobado: ≈97.000 palabras hebreas, todas con
las consonantes y vocales del Códice de Leningrado (quedan avisos de acentos, que el PDF a veces omite).

Lagunas del PDF: al domingo I de Cuaresma le faltan las páginas del Invitatorio y del comienzo de Laudes (se avisa en la app
y se toma la salmodia del domingo I del salterio). Las Horas intermedias de algunas solemnidades remiten a la salmodia
complementaria, que aún no está cargada.
