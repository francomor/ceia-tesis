# Desarrollo — código del sistema PRONOSEQ

Código Python del Trabajo Final CEIA (FIUBA): sistema de pronóstico probabilístico
subestacional de precipitación para el centro de Argentina (índice IS15d). Se gestiona
con `uv` (`uv sync` instala todo).

Componentes principales:

- **Descargadores de datos** (CLIs, documentados abajo): `gfs-download`, `gpm-download`,
  `index-download`, `sst-download`, `tmax-download`, `era5-download`, `era5land-download`.
  `run_today.sh` corre los diarios en batch.
- `dataset_builder/` — arma el dataset de entrenamiento a partir de las descargas.
- `model_pipeline/` — entrenamiento y evaluación de los modelos IS15d.
- `flows/` — DAG diario de Metaflow (descarga → dataset → inferencia).
- `serving/` — API FastAPI para consultar el pronóstico.
- `shared/` — infraestructura común; `tests/` — suite pytest (`uv run pytest`).

Ver `CLAUDE.md` para arquitectura y comandos detallados.

---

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
> no GFS. El z500 histórico (1980-2020) ya tiene su descargador: `era5-download`
> (ver abajo); el resto de las variables ERA5 queda como trabajo futuro (fase 2).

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
| `--config`, `-c` | Configuración a bajar (repetible): `500-tmp-rh`, `500-hgt`, `sfc-rh`, `all` | `all` |
| `--cycle` | Ciclo(s) `00/06/12/18` (repetible) | `00` |
| `--fhour` | Hora(s) de pronóstico `fNNN` para componentes de forecast | `f006` |
| `--concurrency` | Descargas concurrentes | `8` |
| `--out` | Directorio de salida | `data` |
| `--verbose`, `-v` | Log detallado por unidad | off |

## Configuraciones

| clave | contenido |
|---|---|
| `500-tmp-rh` | Temperatura y humedad relativa a 500 hPa (análisis) |
| `500-hgt` | Altura geopotencial a 500 hPa — bloqueos atmosféricos (análisis) |
| `sfc-rh` | Humedad relativa a 1000 mb (análisis) — fuente de `HR_AVE_Tm5` |

**Nota sobre TMAX:** el TMAX de pronóstico de GFS **no se descarga**: el modelo usa el
TMAX **observado** de CPC (`tmax-download`). El viejo config `sfc-rh-tmax` incluía un
componente TMAX de forecast (`2 m above ground`, `.fNNN`) que no se usaba; se quitó
(2026-06-26) y quedó `sfc-rh` (solo RH@1000). El soporte de forecast (`--fhour`,
`source="forecast"`) sigue disponible por si se agrega otro campo de pronóstico.

## Archivos de salida

Un GRIB2 por fecha/ciclo/config/tipo de archivo:

```
data/gfs.20260614.t00z.500-tmp-rh.anl.grib2
data/gfs.20260614.t00z.500-hgt.anl.grib2
data/gfs.20260614.t00z.sfc-rh.anl.grib2          # RH 1000 mb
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
**GeoTIFF GIS**, desde los servidores PPS. Se extrae el raster de lluvia **líquida**
(`.liquid.tif`), que es lo que pide el cliente. La precipitación observada es la
**variable objetivo** del índice IS15d (probabilidad de ≥30 mm acumulados en 15 días);
GFS aporta predictores, IMERG aporta la lluvia de referencia.

> **GeoTIFF GIS, no HDF5.** El GIS diario entrega el raster líquido directo y trae datos
> **hasta hoy** vía `nrt-late` (`/imerg/gis/{Y}/{M}/`). Se descartó migrar a HDF5 (que
> derivaba el líquido como `precipitation × PLP/100`): el cliente confirmó que el GIS de
> jsimpson anda bien y necesita la lluvia líquida directa.

## Fuentes (híbrido Final + NRT)

Una sola autenticación (email registrado en PPS como usuario **y** contraseña) cubre los
dos servidores:

| fuente | servidor | cobertura | calidad |
|---|---|---|---|
| `final` | `arthurhouhttps` | ~1998 → hoy − ~3.5 meses | IMERG Final, calibrado con pluviómetros (recomendado para histórico) |
| `nrt-late` | `jsimpsonhttps` | últimos meses (hasta hoy) | IMERG Late near real-time (complemento reciente) |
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

> **`auto` resuelve la fuente al planificar, sin reintento.** `--source auto` llama a
> `resolve_source`: usa **Final** si la fecha tiene más de `FINAL_LAG_DAYS` (120) días, y
> si no, **NRT Late**. La elección queda fija para esa unidad; si el listado de Final da
> `404` desde Argentina, la descarga falla en vez de caer sola a `nrt-late` — forzar
> `--source nrt-late` a mano en ese caso. NRT Late es near-real-time (sin calibrar con
> pluviómetros): sirve para arrancar; el Final calibrado se obtiene después con VPN US
> (`--source final`) o lo provee el cliente.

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

Un `.liquid.tif` por fecha/fuente (solo el raster de lluvia líquida; se descarta el resto
del bundle `.zip`):

```
data/gpm/imerg.final.20250101.liquid.tif
data/gpm/imerg.nrt-late.20260613.liquid.tif
```

GeoTIFF EPSG:4326, grilla global 3600×1800, 0.1°. **Valores escalados ×10 → dividir por
10 para mm** (relleno = 29999). El `dataset_builder` lo lee con `rioxarray`, enmascara el
relleno y promedia con media aritmética simple (sin ponderar por `cos φ`) sobre la caja
Pico. Descargas **reanudables**
(se saltan los `.liquid.tif` ya existentes).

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
data/indices/wksst9120.for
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

> **TMAX = observado de CPC:** este descargador trae el TMAX **observado** de CPC (la
> fuente correcta del cliente). El TMAX de **pronóstico** de GFS no se usa y se quitó del
> config GFS (2026-06-26): el viejo `sfc-rh-tmax` quedó como `sfc-rh` (solo RH@1000).

---

# era5-download

Descarga **altura geopotencial a 500 hPa (z500)** del reanálisis **ERA5** (Copernicus
CDS), en formato **GRIB**, paso horario `00:00` UTC, área Sudamérica
(`[-15, -80, -45, -30]`, nativo 0.25°). Es el backfill histórico que completa el z500
que GFS solo cubre desde 2021: el período por defecto es **1980-2020**.

A diferencia de los demás descargadores, no usa la infraestructura de red compartida: el
CDS administra una **cola del lado servidor** y la librería `cdsapi` es bloqueante. La
unidad de descarga es el **mes** (un request por mes); pedir día por día satura la cola.

## Credenciales

1. Crear una cuenta gratuita en el [Copernicus CDS](https://cds.climate.copernicus.eu/).
2. **Aceptar los términos de uso** del dataset `reanalysis-era5-pressure-levels` en la
   web (paso obligatorio y aparte del registro).
3. Dejar el token en `~/.cdsapirc` (no se versiona):

   ```
   url: https://cds.climate.copernicus.eu/api
   key: <token>
   ```

   Alternativa: variables de entorno `CDSAPI_URL` y `CDSAPI_KEY`.

## Uso

```bash
uv run era5-download --start-year 1980 --end-year 2020   # backfill histórico completo
uv run era5-download --year 1995                          # un año suelto
uv run era5-download --year 1995 --month 1 --month 2      # meses puntuales
uv run era5-download --start-year 2000 --end-year 2005 --force   # refrescar
```

### Opciones

| Opción | Descripción | Default |
|---|---|---|
| `--year`, `-y` | Año `YYYY` (repetible) | — |
| `--start-year` / `--end-year` | Rango de años (backfill histórico) | — |
| `--month`, `-m` | Mes `1..12` (repetible) | `1..12` |
| `--force`, `-f` | Re-descargar aunque el archivo ya exista | off |
| `--concurrency` | Descargas concurrentes (la cola del CDS las serializa igual) | `2` |
| `--out` | Directorio de salida | `data/era5` |
| `--verbose`, `-v` | Log detallado por unidad | off |

Hay que pasar `--year` **o** `--start-year/--end-year` (no ambos).

## Archivos de salida

Un GRIB por mes. Descargas **reanudables** (se saltan los meses ya existentes; `--force`
los refresca).

```
data/era5/era5.199503.z500.grib2
```

> **No entra en `run_today.sh`:** es un backfill de período fijo (1980-2020), una corrida
> única (potencialmente larga por la cola del CDS), no una descarga diaria.

---

# era5land-download

Descarga **precipitación diaria** del reanálisis **ERA5-Land** (Copernicus CDS), variable
`total_precipitation` (dataset `reanalysis-era5-land`, 0,1°), en **NetCDF**, un archivo por
mes. Misma mecánica que `era5-download` (cola del CDS, unidad = mes, `cdsapi`).

> **No integrado al `dataset_builder`.** El `dataset_builder` no tiene lector de ERA5-Land: la
> precipitación de la reconstrucción propia (2021 en adelante) sale solo de GPM IMERG
> (`sources.read_gpm_pico`), y el tramo previo a 2021 se completa con la planilla histórica
> `PRONOSEQ_dataset_PICO.csv` del INTA (`build._read_pico_history`, expuesto como
> `build.build_full(include_history=True)`). Este descargador queda disponible para un backfill
> homogéneo pre-2021 aún no integrado (fase 2, ver `dataset_builder/DECISIONES.md`).

> **Dataset horario, no "daily statistics".** El derivado `derived-era5-land-daily-statistics`
> **omite** las variables acumuladas (precipitación). Se usa `reanalysis-era5-land` y se pide
> **solo el paso 00:00 UTC**: la precipitación de ERA5-Land se acumula desde 00 UTC y se
> reinicia cada día, así que el valor en `D 00:00` es el total del día `D-1` (correr la serie un
> día hacia atrás al leerla). Unidades **metros → ×1000 = mm**.

## Credenciales

Idénticas a `era5-download` (cuenta CDS + aceptar términos del dataset `reanalysis-era5-land`
+ token en `~/.cdsapirc`).

## Uso

```bash
uv run era5land-download --start-year 1982 --end-year 2000   # backfill pre-IMERG completo
uv run era5land-download --year 1995                          # un año suelto
uv run era5land-download --year 1995 --month 1 --month 2      # meses puntuales
```

### Opciones

Iguales a `era5-download` (`--year`, `--start-year/--end-year`, `--month`, `--force`,
`--concurrency`, `--out` [default `data/era5land`], `--verbose`).

## Archivos de salida

Un NetCDF por mes. Descargas **reanudables**.

```
data/era5land/era5land.199503.ppt.nc
```

> **No entra en `run_today.sh`:** backfill de período fijo (1982-2000), corrida única.

---

# dataset-build (armado del dataset PRONOSEQ)

Arma la **tabla diaria de features del IS15d** a partir de los datos crudos en `data/`
(los que bajan los descargadores de arriba). Junta índices, SST, bloqueos, precipitación
y variables locales en una sola tabla y la escribe en
`data/curado/PRONOSEQ_dataset.csv` (escritura atómica `.part` → rename). Toda la lógica de
cálculo vive en el paquete `dataset_builder/`.

## Uso (CLI)

```bash
cd desarrollo
uv run dataset-build --mode full                 # reconstruye todo desde data/ crudo
uv run dataset-build --mode append               # agrega el último día y cierra targets ya completos
uv run dataset-build --mode reprocess --days 7   # recalcula y mergea los últimos 7 días
```

### Opciones

| Opción | Descripción | Default |
|---|---|---|
| `--mode` | `full`, `append` o `reprocess` | `full` |
| `--days N` | Días a reprocesar (solo con `--mode reprocess`) | — |
| `--history` / `--no-history` | Antepone el histórico pre-2021 de `PRONOSEQ_dataset_PICO.csv` (solo con `--mode full`) | `--no-history` |

## Uso sin `uv` (solo Python)

Con el venv del proyecto (`desarrollo/.venv`), sin `uv`:

```bash
cd desarrollo
.venv/bin/dataset-build --mode full              # entry point instalado
.venv/bin/python -m dataset_builder.cli --mode full   # equivalente como módulo
```

O importando el paquete desde un script/REPL (lo que hacen los notebooks):

```python
from dataset_builder import build

df, avisos = build.build_full()  # tabla completa (DataFrame, lista de avisos)
```

Grupos por separado, sin escribir CSV:

```python
from dataset_builder import sources as S, indices, sst, blocking

anom_sst = sst.build_sst(use_cache=False)
bdf = blocking.build_blocking(use_cache=False)
idf = indices.build_indices(S.read_aao(), S.read_enso_nino12(), S.read_mjo())
```

> Correr siempre desde `desarrollo/` (para que `dataset_builder` esté en el path y `data/`
> resuelva). Requiere los datos crudos ya descargados y las deps del grupo `notebooks`
> (`uv sync --group notebooks`; `cfgrib` necesita el binario `eccodes`).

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

# Corrida diaria orquestada (Metaflow)

## Versionado de la publicación

Cada `publish` conserva la versión que estaba sirviendo en `data/modelos/versiones/<created>_<hash8>/`
(joblib, booster JSON y `model_card.json`) antes de sobrescribir `data/modelos/serving/`, y agrega una fila
a `data/modelos/historial.csv` con fecha, hash del dataset, corrida de Metaflow, AUC de validación,
umbrales por estación y métricas globales de prueba. Rollback: copiar la carpeta de la versión deseada
sobre `serving/` y hacer `POST /reload`.

`flows/daily_flow.py`: las 5 descargas corren como ramas paralelas, un *gate* de cobertura decide abortar o avisar en el join, y después el DAG encadena `dataset-build` (append de la cola) → `model-pipeline prepare` → `train` → **publish** (deja el modelo listo para servir en
`data/modelos/serving/`).

```bash
uv run flow run                                  # corrida diaria (reusa best_params)
uv run flow run --dias 14 --reuse-params false   # Optuna completo
uv run flow resume                               # retoma tras una falla
```

Parámetros: `--dias` (ventana de descarga, default 7), `--reuse-params` (default `true`:
reentrena con los `best_params` previos, rápido; `false` corre Optuna completo),
`--n-trials`, `--force-train`, `--rebuild` (+ `--include-history`), `--max-missing`
(días faltantes tolerados por fuente en la ventana; superado el tope el flow aborta).
GPM usa la env `PPS_EMAIL` (con fallback al email del cliente).

El paso *publish* escribe en `data/modelos/serving/`: `xgb_global.joblib` (copia
atómica), `xgb_global.json` (booster portable, sin pickle) y `model_card.json`
(features en orden, umbrales por estación, hash del dataset, métricas). Después de
copiar los artefactos avisa a la API con un `POST <--api-url>/reload` (default
`http://localhost:8000`, timeout 5 s) para que empiece a servir el modelo nuevo sin
recarga manual. El aviso es best-effort: si la API no está levantada el flow igual
termina bien y deja el motivo en el artefacto `reload_status`; `--api-url ""` lo desactiva.

---

# Servir predicciones (FastAPI)

`serving/app.py` carga el modelo publicado y expone la predicción IS15d:

```bash
uv run api                      # sirve en 0.0.0.0:8000 (PORT=8080 uv run api para otro puerto)
# equivalente explícito, con autoreload para desarrollo:
uv run uvicorn serving.app:app --reload --port 8000
```

Endpoints: `GET /` (frontend web; `/app` es alias), `GET /info` (info del modelo y
región), `GET /series?days=90` (serie diaria de probabilidades hasta d0), `GET /health`,
`POST /predict`
(`{"lon": -63.5, "lat": -35.5, "fecha": null}`; la coordenada debe caer dentro de la
región Pico o responde 422), `POST /reload` (recarga artefactos tras una corrida del
flow). Env: `PRONOSEQ_MODEL_DIR` (default `data/modelos/serving`). Docker:
`serving/Dockerfile` (el modelo y `data/` se montan como volumen).

Frontend web en `GET /` (`serving/frontend/index.html`, Alpine.js + Tailwind + Google Maps):
muestra el rectángulo de la región Pico sobre el mapa; un click adentro consulta
`POST /predict` y muestra probabilidad, umbral estacional y ventana de pronóstico.
La clave de la API de Google Maps JavaScript se lee de `serving/.env` (copiar
`serving/.env.example`, no se versiona) o de la variable de entorno
`GOOGLE_MAPS_API_KEY`, y el server la inyecta en el HTML al servirlo:

```bash
cp serving/.env.example serving/.env   # completar GOOGLE_MAPS_API_KEY=...
uv run --group serving uvicorn serving.app:app --port 8000
# abrir http://localhost:8000/app/
```

Para una prueba rápida sin `.env`, `?key=TU_CLAVE` en la URL la pisa.

La lógica de inferencia (carga de artefactos, armado del vector de features sobre la
cola del dataset, validación de región, umbral estacional) vive en
`shared/inference.py` y la comparten la API y los notebooks `09` (predicción con el
modelo) y `10` (predicción por coordenada X,Y).

---

# Código compartido (`shared/`)

Infraestructura común a todos los CLIs (fechas, fetch async con `curl_cffi`, escritura
atómica, barra/resumen Rich, modelo de estados `ok`/`skipped`/`unavailable`/`error`).
Cada descargador conserva solo su lógica de dominio. Ver `desarrollo/CLAUDE.md` para el
detalle de módulos y cómo agregar un descargador nuevo.

Además de la infra de descarga, `shared/` aloja el código común de modelado:
`shared/features.py` (metadata temporal + interacciones V5 + features derivadas,
compartido por entrenamiento e inferencia) y `shared/inference.py` (inferencia de
producción). A diferencia del resto de `shared`, estos dos módulos dependen de
`model_pipeline`/`dataset_builder`; los imports son lazy para no encarecer los CLIs.
