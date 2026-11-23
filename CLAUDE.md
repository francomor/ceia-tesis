# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Repo del Trabajo Final de la **CEIA (FIUBA)**: sistema **PRONOSEQ**, pronóstico probabilístico subestacional de precipitación para el centro de Argentina. Idioma de trabajo: **español argentino** (prosa, commits, docs); código Python en inglés. Este archivo es solo un mapa: **cada subproyecto tiene su propio `CLAUDE.md` con las reglas detalladas — leerlo antes de trabajar allí.**

## Mapa del repositorio

| Carpeta | Qué es | Guía |
|---|---|---|
| `desarrollo/` | Código Python (uv): CLIs de descarga (`gfs`, `gpm`, `era5`, `era5land`, `sst`, `tmax`, `index`), `model_pipeline`, `flows/` (Metaflow diario), `serving/` (FastAPI), `notebooks/` | `desarrollo/CLAUDE.md` |
| `memoria/` | Memoria del Trabajo Final en LaTeX (TTFA). Archivo raíz: `memorianueva.tex` | `memoria/CLAUDE.md` |
| `plan_trabajo/` | Plan de proyecto LaTeX ya entregado (Gestión de Proyectos). Archivo raíz: `charter.tex`. Referencia histórica, cambios mínimos | `plan_trabajo/CLAUDE.md` |
| `informe_avance/` | Informe de avance TTFA (entrega 21/09/2026). Plantilla Word de la cátedra editada directamente: `Informe de avance.docx`. La memoria manda en contenido y estilo; los desvíos salen de `memoria/informe_de_avance_notas.txt` | `informe_avance/CLAUDE.md` |
| `presentacion_final/` | Presentación de la defensa (diciembre de 2026): mazo de 25 diapositivas como Artifact Slides, con la fuente en `deck/project/`, script de figuras y assets. El guion hablado vive en un Doc de Claude. La memoria manda en contenido | `presentacion_final/CLAUDE.md` |
| `docs/` | Material fuente: paper ArgenCon, PDF del cliente, scripts R originales, datasets xlsx, convenio, notas. Solo lectura | — |
| `README.md` | Descripción pública del repo. Cada subcarpeta tiene además su propio `README.md` corto | — |

Los subproyectos se referencian entre sí con rutas relativas (`../desarrollo/`, `../docs/`, etc.).

## Comandos rápidos (correr desde cada subcarpeta)

```bash
# desarrollo/
uv sync                          # deps
uv run pytest                    # tests (sin red)
uv run ruff check . && uv run ruff format --check .
uv run mypy
./run_today.sh                   # batch diario de descargas

# memoria/  y  plan_trabajo/
latexmk -pdf memorianueva.tex    # memoria
latexmk -pdf charter.tex         # plan
latexmk -c                       # limpiar auxiliares

# informe_avance/  (docx; python-docx está en el .venv de la raíz, no en desarrollo/)
pandoc -f docx -t markdown --wrap=none "Informe de avance.docx"   # leer
../.venv/bin/python script.py                                      # editar con python-docx
open -a Pages "Informe de avance.docx"                             # ver con colores / exportar PDF

# presentacion_final/  (correr desde la raíz; usa el .venv de desarrollo/)
desarrollo/.venv/bin/python presentacion_final/figuras_presentacion.py   # regenerar gráficos del mazo
```

Los auxiliares LaTeX ya están en el `.gitignore` de la raíz; no crear otros.

## Notas operativas

- `import metaflow` falla dentro del sandbox de Bash (deny sobre `/**/secrets`); correr los flows de `desarrollo/flows/` con el sandbox desactivado.
- Compilar siempre el archivo raíz LaTeX, nunca un capítulo suelto.
- La presentación no se compila: se editan los archivos de `presentacion_final/deck/project/` y se publican al Artifact Slides con `root = presentacion_final/deck`. Las imágenes son assets subidos (`/_blob/<id>`). `figuras_presentacion.py` no pisa `memoria/Figures/`. Detalle en `presentacion_final/CLAUDE.md`.
- El informe de avance no se compila: se edita con python-docx desde `.venv/bin/python` de la raíz y se verifica en Pages. Detalle en `informe_avance/CLAUDE.md`.
