# Memoria — PRONOSEQ

Memoria del Trabajo Final de la CEIA (FIUBA), materia Taller de Trabajo Final A. Documenta el diseño, la implementación y los resultados del sistema PRONOSEQ (índice IS15d). Usa la [plantilla oficial de la cátedra](https://github.com/TTFA-TTFB/Plantilla-para-memoria). El plan de proyecto previo vive en `../plan_trabajo/` y el código en `../desarrollo/`.

## Contenido

- `memorianueva.tex` — documento maestro (resumen, índices, capítulos, bibliografía).
- `portada.tex` — portada.
- `Chapters/` — un `.tex` por capítulo (Chapter1 a Chapter5).
- `Appendices/` — apéndices.
- `Figures/` — figuras. Las de resultados del capítulo 4 se generan con `../desarrollo/notebooks/figuras_cap4.py`.
- `references.bib` — bibliografía.
- `MastersDoctoralThesis.cls` — clase LaTeX de la cátedra (no modificar).
- `informe_de_avance_notas.txt` — desvíos respecto del plan, insumo del informe de avance.
- `presentaciones/`, `documentos_de_ejemplo/`, `Estructuras_Memoria_Tecnica.xlsx` — material de la cátedra, solo lectura.

## Compilación

```bash
latexmk -pdf memorianueva.tex
latexmk -c   # limpiar auxiliares
```

Compilar siempre `memorianueva.tex`, nunca un capítulo suelto. Los archivos auxiliares no se commitean. Para compilar en Overleaf, ver `Instructivo Overleaf.md`.
