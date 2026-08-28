# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Repo del Trabajo Final de la **CEIA (FIUBA)**: sistema **PRONOSEQ**, pronóstico probabilístico subestacional de precipitación para el centro de Argentina. Idioma de trabajo: **español argentino** (prosa, commits, docs); código Python en inglés. Este archivo es solo un mapa: **cada subproyecto tiene su propio `CLAUDE.md` con las reglas detalladas — leerlo antes de trabajar allí.**

## Mapa del repositorio

| Carpeta | Qué es | Guía |
|---|---|---|
| `desarrollo/` | Código Python (uv): CLIs de descarga (`gfs`, `gpm`, `era5`, `era5land`, `sst`, `tmax`, `index`), `model_pipeline`, `flows/` (Metaflow diario), `serving/` (FastAPI), `notebooks/` | `desarrollo/CLAUDE.md` |
| `memoria/` | Memoria del Trabajo Final en LaTeX (TTFA). Archivo raíz: `memorianueva.tex` | `memoria/CLAUDE.md` |
| `plan_trabajo/` | Plan de proyecto LaTeX ya entregado (Gestión de Proyectos). Archivo raíz: `charter.tex`. Referencia histórica, cambios mínimos | `plan_trabajo/CLAUDE.md` |
| `docs/` | Material fuente: paper ArgenCon, PDF del cliente, scripts R originales, datasets xlsx, convenio, notas. Solo lectura | — |

Los tres subproyectos se referencian entre sí con rutas relativas (`../desarrollo/`, `../docs/`, etc.).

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
```

Los auxiliares LaTeX ya están en el `.gitignore` de la raíz; no crear otros.

## Notas operativas

- `import metaflow` falla dentro del sandbox de Bash (deny sobre `/**/secrets`); correr los flows de `desarrollo/flows/` con el sandbox desactivado.
- Compilar siempre el archivo raíz LaTeX, nunca un capítulo suelto.
