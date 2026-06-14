# gfs-downloader

Descarga histórica de **GFS 0.25°** desde el bucket público de AWS S3
`noaa-gfs-bdp-pds`, extrayendo solo las variables/niveles necesarios mediante los
índices `.idx` y peticiones HTTP por rango de bytes (`Range:` → `206 Partial
Content`). El resultado es **idéntico byte por byte** al que entrega el gribfilter
de NOMADS, pero sin sus límites de retención (10 días) ni riesgo de baneo.

Parte del proyecto PRONOSEQ (CEIA-FIUBA) — datos del modelo global de referencia GFS
para el centro de Argentina.

## Por qué S3 y no NOMADS

- **NOMADS** (`filter_gfs_0p25.pl`) solo conserva los últimos ~10 días.
- **S3** (`noaa-gfs-bdp-pds`) publica el mismo producto operativo NCEP con histórico
  desde **2021-01-01**. Verificado: el GRIB2 reconstruido por byte-range coincide
  byte a byte con el de NOMADS (`cmp` = idénticos) en las tres configuraciones.
- S3 es anónimo y sin rate-limits agresivos, por eso **no hace falta** rotación de
  user-agents ni pausa entre pedidos.

> **Serie de 40 años:** S3 (pronósticos operativos) llega a 2021, no a 40 años. Para
> una serie homogénea larga la fuente es **ERA5 / reanálisis** (Copernicus CDS API),
> no GFS. Queda como fuente complementaria / trabajo futuro.

## Instalación

```bash
cd desarrollo
uv sync
```

## Uso

```bash
# Últimos 2 días, todas las configuraciones
uv run gfs-download --days 2 --config all

# Rango de fechas, una configuración
uv run gfs-download --start 20230101 --end 20230131 --config 500-hgt

# Varias configs y ciclos
uv run gfs-download --days 5 -c 500-tmp-rh -c 500-hgt --cycle 00 --cycle 12
```

### Opciones

| Opción | Descripción | Default |
|---|---|---|
| `--start` / `--end` | Rango de fechas `YYYYMMDD` | — |
| `--days N` | Últimos N días hasta hoy (alternativa a `--start/--end`) | — |
| `--config`, `-c` | Configuración a bajar (repetible): `500-tmp-rh`, `500-hgt`, `sfc-rh-tmax`, `all` | `all` |
| `--cycle` | Ciclo(s) `00/06/12/18` (repetible) | `00` |
| `--fhour` | Hora(s) de pronóstico `fNNN` para componentes de forecast (TMAX) | `f006` |
| `--concurrency` | Descargas concurrentes | `8` |
| `--out` | Directorio de salida | `data` |
| `--verbose`, `-v` | Log detallado por unidad | off |

## Configuraciones

| clave | contenido |
|---|---|
| `500-tmp-rh` | Temperatura y humedad relativa a 500 hPa (análisis) |
| `500-hgt` | Altura geopotencial a 500 hPa — bloqueos atmosféricos (análisis) |
| `sfc-rh-tmax` | Humedad relativa a 1000 mb (análisis) + temperatura máxima a 2 m (forecast) |

**Nota sobre TMAX:** la temperatura máxima no existe en el análisis (`.anl`); es un
máximo acumulado por ventana, presente solo en los archivos de pronóstico
(`gfs.tHHz.pgrb2.0p25.fNNN`, desde `f003`) y a nivel `2 m above ground`. Por eso el
componente TMAX de `sfc-rh-tmax` se baja de los forecast indicados por `--fhour`.

## Archivos de salida

Un GRIB2 por fecha/ciclo/config/tipo de archivo:

```
data/gfs.20260614.t00z.500-tmp-rh.anl.grib2
data/gfs.20260614.t00z.500-hgt.anl.grib2
data/gfs.20260614.t00z.sfc-rh-tmax.anl.grib2     # RH 1000 mb
data/gfs.20260614.t00z.sfc-rh-tmax.f006.grib2    # TMAX 2 m
```

Las descargas son **reanudables**: los archivos ya existentes se saltan.

## Estructura

```
gfs_downloader/
  cli.py       # CLI (typer + rich)
  config.py    # VARIABLES (dict completo de referencia) + CONFIGS + defaults
  gfs.py       # núcleo: URLs S3, parseo .idx, selección por byte-range, descarga async
```

`config.VARIABLES` documenta las 93 variables del GFS 0.25° (32 en análisis + 61 solo
en forecast) para extender el CLI con nuevas configuraciones cuando haga falta.

## Detalles técnicos

- HTTP con `curl_cffi` (`AsyncSession`, impersonación TLS de Chrome) y concurrencia
  acotada por semáforo.
- Layout de paths: desde 2021-03-23 los archivos cuelgan de `gfs.{fecha}/{HH}/atmos/`;
  antes, directo de `gfs.{fecha}/{HH}/`. El descargador prueba ambos.
- Reintentos con backoff exponencial; las fechas/ciclos inexistentes (p. ej. < 2021)
  se reportan como *no disponible* sin abortar la corrida.
