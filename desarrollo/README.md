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

---

# gpm-download

Descarga de **precipitación diaria** del producto **GPM IMERG** (NASA) en formato
**GeoTIFF**, desde los servidores PPS. La precipitación observada es la **variable
objetivo** del índice IS15d (probabilidad de ≥30 mm acumulados en 15 días); GFS aporta
predictores, IMERG aporta la lluvia de referencia.

## Fuentes (híbrido Final + NRT)

Una sola autenticación (email registrado en PPS como usuario **y** contraseña) cubre los
dos servidores:

| fuente | servidor | cobertura | calidad |
|---|---|---|---|
| `final` | `arthurhouhttps` | ~1998 → hoy − ~3.5 meses | IMERG Final, calibrado con pluviómetros (recomendado para histórico) |
| `nrt-late` | `jsimpsonhttps` | últimos meses | IMERG Late near real-time (complemento reciente) |
| `nrt-early` | `jsimpsonhttps` | — | Early no publica producto diario calendario |

`--source auto` (default) elige **Final** para fechas que ya cubre y **NRT Late** para el
tramo reciente que Final aún no procesó.

> **Acceso desde Argentina:** el servidor `arthurhouhttps` (Final) suele bloquearse /
> dar timeout de forma **intermitente** desde redes argentinas (a veces conecta en
> ~1.5 s, a veces no resuelve el port 443). Soluciones, en orden de preferencia:
> 1. **VPN con salida en EE. UU.** (p. ej. [Mullvad](https://mullvad.net/es)) — la más
>    confiable; resuelve el bloqueo de ambos servidores PPS.
> 2. **Proxies US** vía `--proxy-file`.
> 3. Red del **INTA** o acceso por **FTPS**.
>
> `nrt-late` (jsimpson) suele responder directo sin VPN.

## Credenciales

Registro gratuito en <https://registration.pps.eosdis.nasa.gov/registration/> (tildar
"Near-Realtime Products" para jsimpson). El email es usuario y contraseña a la vez.
Orden de resolución: `--email` > variable de entorno `PPS_EMAIL` > default del cliente.

## Uso

```bash
# Últimos 3 días (NRT Late)
uv run gpm-download --days 3 --source nrt-late

# Rango histórico (Final) — requiere arthurhou accesible
uv run gpm-download --start 20250101 --end 20250131 --source final

# Automático: Final para lo viejo, NRT Late para lo reciente
uv run gpm-download --start 20250101 --end 20260613

# Con proxies rotativos (workaround de bloqueo geográfico)
uv run gpm-download --days 3 --proxy-file proxies.txt -v
```

### Opciones

| Opción | Descripción | Default |
|---|---|---|
| `--start` / `--end` | Rango de fechas `YYYYMMDD` | — |
| `--days N` | Últimos N días hasta hoy | — |
| `--source`, `-s` | `auto`, `final`, `nrt-late`, `nrt-early` (repetible) | `auto` |
| `--email` | Email registrado en PPS (usuario y contraseña) | env `PPS_EMAIL` / cliente |
| `--proxy-file` | Archivo txt con un proxy por línea (`scheme://ip:port`), rotativo con fallback directo | — |
| `--concurrency` | Descargas concurrentes | `8` |
| `--out` | Directorio de salida | `data/gpm` |
| `--verbose`, `-v` | Log detallado por unidad | off |

## Archivos de salida

Un `.zip` por fecha/fuente:

```
data/gpm/imerg.nrt-late.20260613.zip
data/gpm/imerg.final.20250101.zip
```

Cada `.zip` (≈9 MB) trae los GeoTIFFs de acumulación (`.tif` total/líquida/hielo +
`liquidPercent`, `numValidHalfHour`, `numPrecipHalfHour`) y sus worldfiles `.tfw`. El
raster de precipitación total es el `....V07?.tif` (sin sufijo de variable). Grilla
global 3600×1800, 0.1°, EPSG:4326. **Valores escalados ×10 → dividir por 10 para mm**
(relleno = 29999). Descargas **reanudables** (se saltan los `.zip` ya existentes).

---

# index-download

Descarga **series completas de índices climáticos teleconectivos** (predictores de gran
escala para el IS15d). Cada índice es un único archivo de texto con toda su historia; el
CLI baja el archivo **crudo, sin parseo**.

| fuente | índice | origen | cadencia |
|---|---|---|---|
| `mjo` | Madden-Julian Oscillation (RMM1/RMM2, fase, amplitud) | BoM Australia | diario, desde 1974 |
| `enso` | Anomalías SST semanal de las 4 regiones Niño (1+2, 3, 3.4, 4), base 1991-2020 | NOAA CPC | semanal |
| `aao` | Antarctic Oscillation (CDAS z700) | NOAA CPC | diario, desde 1979 |

## Uso

```bash
uv run index-download                       # todas las fuentes
uv run index-download --source mjo --source enso
uv run index-download --source all --force  # refrescar (la serie se reescribe entera)
```

### Opciones

| Opción | Descripción | Default |
|---|---|---|
| `--source`, `-s` | `all`, `mjo`, `enso`, `aao` (repetible) | `all` |
| `--force`, `-f` | Re-descargar aunque el archivo ya exista | off |
| `--concurrency` | Descargas concurrentes | `6` |
| `--out` | Directorio de salida | `data/indices` |
| `--verbose`, `-v` | Log detallado por fuente | off |

## Archivos de salida

Se conserva el nombre original de cada archivo, p. ej.:

```
data/indices/rmm.74toRealtime.txt
data/indices/rel_wksst9120.txt
data/indices/norm.daily.aao.cdas.z700.19790101_current.csv
```

Como cada archivo es la serie completa, el resume (saltar si existe) **no trae datos
nuevos**: para actualizar usar `--force`.

---

# sst-download

Descarga **temperatura superficial del mar diaria** del producto **NOAA OISST v2.1**
(0.25°, AVHRR) en formato **NetCDF**, desde NCEI. URL determinística por fecha (sin
crawl, sin auth). Cobertura desde 1981-09-01. Baja el `.nc` **crudo, sin parseo**.

## Uso

```bash
uv run sst-download --days 5                       # últimos 5 días
uv run sst-download --start 20240101 --end 20240131
```

### Opciones

| Opción | Descripción | Default |
|---|---|---|
| `--start` / `--end` | Rango de fechas `YYYYMMDD` | — |
| `--days N` | Últimos N días hasta hoy | — |
| `--concurrency` | Descargas concurrentes | `8` |
| `--out` | Directorio de salida | `data/sst` |
| `--verbose`, `-v` | Log detallado por unidad | off |

## Archivos de salida

Un `.nc` por fecha (≈1.6 MB). Para los días más recientes (que aún no tienen archivo
final) se cae al nombre `*_preliminary.nc`. Descargas **reanudables**.

```
data/sst/oisst-avhrr-v02r01.20240115.nc
```

---

# tmax-download

Descarga **temperatura máxima diaria** del producto **NOAA CPC Global Daily Temperature**
(0.5°) en formato **NetCDF**, desde NOAA PSL. Temperatura observada (predictor del IS15d),
fuente confirmada por el cliente. URL determinística por año (sin crawl, sin auth): un
archivo `tmax.{YYYY}.nc` por año. Cobertura desde 1979. Baja el `.nc` **crudo, sin parseo**.

El archivo del **año en curso crece a diario** (se le agrega el último día publicado); por
eso, igual que las series de índices, se refresca con `--force` en vez de acumularse por
fecha.

## Uso

```bash
uv run tmax-download                          # año en curso
uv run tmax-download --force                  # refrescar el año en curso
uv run tmax-download --start-year 1982 --end-year 2023   # backfill histórico
uv run tmax-download --year 2020 --year 2021             # años sueltos
```

### Opciones

| Opción | Descripción | Default |
|---|---|---|
| `--year`, `-y` | Año `YYYY` (repetible) | año en curso |
| `--start-year` / `--end-year` | Rango de años (backfill histórico) | — |
| `--force`, `-f` | Re-descargar aunque el archivo ya exista | off |
| `--concurrency` | Descargas concurrentes | `4` |
| `--out` | Directorio de salida | `data/tmax` |
| `--verbose`, `-v` | Log detallado por unidad | off |

## Archivos de salida

Un `.nc` por año. Descargas **reanudables** (años pasados se saltan si existen; el año en
curso se refresca con `--force`).

```
data/tmax/tmax.2026.nc
```

> **Relación con la config GFS `sfc-rh-tmax`:** este descargador trae el TMAX **observado**
> de CPC (la fuente correcta del cliente). El TMAX de GFS (`sfc-rh-tmax`) es un máximo de
> **pronóstico** y se mantiene como predictor; no se elimina.

---

# Descarga batch (todos los CLIs)

`run_today.sh` corre los descargadores para los **últimos N días** (default 7):

```bash
./run_today.sh           # últimos 7 días
DIAS=14 ./run_today.sh   # otros N días
```

GFS/GPM/SST se piden por fecha (`--days N`); los índices climáticos y el tmax de CPC son
series por archivo y se refrescan enteros (`--force`). Los días más recientes pueden no
estar publicados aún por latencia: el CLI los marca *no disponible* (SST cae a
`_preliminary`) y sigue.

---

# Código compartido (`shared/`)

Infraestructura común a todos los CLIs (fechas, fetch async con `curl_cffi`, escritura
atómica, barra/resumen Rich, modelo de estados `ok`/`skipped`/`unavailable`/`error`).
Cada descargador conserva solo su lógica de dominio. Ver `desarrollo/CLAUDE.md` para el
detalle de módulos y cómo agregar un descargador nuevo.
