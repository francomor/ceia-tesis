# Informe de avance — PRONOSEQ

Informe de avance del Trabajo Final de la CEIA (FIUBA), materia Taller de Trabajo Final A. Resume lo hecho hasta la fecha y declara el estado de las tareas, los requerimientos y los riesgos del plan de proyecto (`../plan_trabajo/charter.tex`), con los desvíos explicitados para los jurados. Entrega: 21 de septiembre de 2026.

## Contenido

- `Informe de avance.docx` — plantilla oficial de la cátedra, editada directamente (no es LaTeX).
- `documentos_de_ejemplo/` — tres informes de avance CEIA 2025 usados como referencia de formato. Solo lectura.

## Fuentes

- La memoria (`../memoria/`) es la guía de contenido y de estilo: el informe usa la misma redacción de objetivos, logros y desvíos.
- `../memoria/informe_de_avance_notas.txt` registra los desvíos respecto del plan y los resultados parciales vigentes.
- Las tablas de tareas, requerimientos y riesgos salen del charter.

## Edición

No hace falta Word: el docx se lee con `pandoc -f docx -t markdown` y se edita con python-docx, instalado en el `.venv` de la raíz del repo (`../.venv/bin/python`). Para ver el resultado con colores, abrir con Pages y exportar a PDF. Ver `CLAUDE.md` para las reglas de redacción y el detalle del formato.
