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
- `sw.js`, `manifest.webmanifest`, `icon.svg`: instalación y uso sin conexión.

## Añadir un día
```
python3 tools/extract.py dia.pdf /tmp/dia.json
python3 tools/hebcheck.py /tmp/dia.json                   # solo informe
python3 tools/hebcheck.py /tmp/dia.json data/<id>.json   # repara; escribe también <id>.json.log
```
Luego registrar `<id>` en `DOCS` dentro de `index.html` y añadir el archivo a `sw.js`.
