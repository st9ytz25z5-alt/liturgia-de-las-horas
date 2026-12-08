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

