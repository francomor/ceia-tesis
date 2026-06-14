# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Subproyecto `desarrollo/` del repo CEIA-tesis (PRONOSEQ). Contiene `gfs-downloader`:
CLI para descargar históricos de GFS 0.25° desde AWS S3. El CLAUDE.md del repo padre
(`../CLAUDE.md`) cubre el plan de proyecto LaTeX; este archivo cubre solo el código.

## Convención de idioma

- **Código Python en inglés**: identificadores, comentarios y docstrings.
- **Textos al usuario en español**: help de Typer, mensajes de consola, etiquetas de
  tablas y las descripciones de dominio en `config.VARIABLES` / `config.CONFIG_DESC`.
  Los estados internos (`ok`/`skipped`/`unavailable`/`error`) se mapean a etiquetas en
  español al imprimir.

## Comandos

```bash
uv sync                                       # instalar deps (curl_cffi, rich, typer)
uv run gfs-download --days 2 --config all     # descarga de prueba
uv run gfs-download --help
```

No hay suite de tests. La verificación es de **regresión por igualdad byte a byte**
contra el gribfilter de NOMADS:

```bash
curl -s "https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_0p25.pl?dir=/gfs.YYYYMMDD/00/atmos&file=gfs.t00z.pgrb2.0p25.anl&var_HGT=on&lev_500_mb=on" -o n.grib2
cmp data/gfs.YYYYMMDD.t00z.500-hgt.anl.grib2 n.grib2   # debe dar idénticos
```

**Red**: el sandbox bloquea S3 y NOMADS (no whitelisted). Cualquier `curl`/`uv run`
que toque la red necesita `dangerouslyDisableSandbox: true` (síntoma: "SSL validation
failed ... Operation not permitted").

## Arquitectura

Tres módulos en `gfs_downloader/`:
- `config.py` — datos: `VARIABLES` (93 códigos de referencia), `CONFIGS` (las 3 que
  expone el CLI), defaults.
- `gfs.py` — núcleo async: URLs, parseo `.idx`, selección por byte-range, descarga.
- `cli.py` — Typer + Rich; orquesta y reporta.

Decisiones no obvias (validadas empíricamente, ver `.claude/plans/`):

1. **Backend = AWS S3, no NOMADS.** `noaa-gfs-bdp-pds` publica el mismo producto NCEP
   **byte por byte** que NOMADS, pero con histórico desde **2021** (NOMADS retiene
   solo 10 días) y sin rate-limits. Por eso no hay rotación de user-agents ni `--delay`
   (`desktop.json` quedó sin uso).

2. **Subset por `.idx` + byte-range.** No se baja el archivo completo (~440 MB). Se baja
   el índice `.idx` (texto), se ubican los mensajes pedidos y se piden solo esos rangos
   (HTTP `Range:` → 206). `select_ranges` calcula el fin de cada mensaje como
   `offset(siguiente registro en el .idx completo) − 1`; el último mensaje del archivo
   usa rango abierto. Concatenar por offset reproduce la salida de NOMADS.

3. **Layout de paths con fallback.** Desde **2021-03-23** (GFS v16) los archivos cuelgan
   de `gfs.{fecha}/{HH}/atmos/`; antes, directo de `gfs.{fecha}/{HH}/`. `_layouts`
   ordena los intentos por fecha y `download_unit` prueba ambos.

4. **TMAX no está en el análisis.** Es máximo acumulado por ventana: solo existe en
   forecast (`.fNNN`, desde f003) y a nivel `2 m above ground` (no presión). Por eso la
   config `sfc-rh-tmax` baja RH del `anl` y TMAX de los forecast indicados por `--fhour`.

5. **Unidad de descarga = (fecha, ciclo, config, ftype).** `build_units` expande cada
   config en una unidad por archivo fuente: una `anl` y/o una por cada `fNNN`. Un GRIB2
   de salida por unidad → `sfc-rh-tmax` produce dos archivos (`.anl` con RH, `.fNNN` con
   TMAX). Las descargas son reanudables (se saltan archivos ya existentes).

Para agregar variables/niveles: extender `CONFIGS` (y `CONFIG_DESC`) usando los códigos
de `VARIABLES`; respetar `source="forecast"` para campos de `FORECAST_ONLY`.

## Límite

S3 = pronósticos operativos desde 2021. Para serie homogénea de ~40 años la fuente es
**ERA5 / reanálisis** (CDS API), no GFS — pendiente como fuente complementaria.
