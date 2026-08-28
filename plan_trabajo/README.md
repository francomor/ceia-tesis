# Plan de proyecto — PRONOSEQ

Plan de proyecto del Trabajo Final de la CEIA (FIUBA), entregado en la materia Gestión de Proyectos. Define objetivos, alcance, requerimientos, riesgos y cronograma del sistema PRONOSEQ. La memoria posterior vive en `../memoria/`.

## Contenido

- `charter.tex` — documento principal (plantilla `charter.cls` de la cátedra).
- `charter.pdf` — versión compilada.
- `Figuras/` — figuras del documento.
- `presentaciones/`, `pptx-final/` — presentaciones del plan.
- `documentos-de-ejemplo/` — material de referencia de la cátedra.

## Compilación

```bash
latexmk -pdf charter.tex
latexmk -c   # limpiar auxiliares
```

Los archivos auxiliares (`.aux`, `.log`, `.toc`, etc.) no se commitean.
