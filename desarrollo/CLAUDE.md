# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Subproyecto `desarrollo/` del repo CEIA-tesis (PRONOSEQ). Contiene CLIs de
descarga de datos:
- `era5-download` — ERA5 z500 (altura geopotencial a 500 hPa, 00 UTC, GRIB) desde el
  Copernicus CDS; backfill histórico 1980-2020 que completa el z500 que GFS solo cubre
  desde 2021.
- `era5land-download` — precipitación diaria ERA5-Land (`total_precipitation`, NetCDF)
  desde el Copernicus CDS; relleno 1982 → 2000-06 previo a IMERG.
- `gfs-download` — GFS 0.25° desde AWS S3 (predictores).
- `gpm-download` — precipitación diaria GPM IMERG GeoTIFF GIS desde NASA PPS; extrae el
  raster de lluvia **líquida** `.liquid.tif` (variable objetivo del IS15d).
- `index-download` — series completas de índices climáticos teleconectivos en un solo
  archivo de texto: MJO (BoM), ENSO SST estándar + anomalía (SSTA) semanal —
  `wksst9120.for`, CPC— y AAO diario (CPC).
- `sst-download` — SST diaria NOAA OISST v2.1 (NetCDF) desde NCEI.
- `tmax-download` — temperatura máxima diaria NOAA CPC Global (NetCDF) desde PSL; un
  archivo por año, año en curso refrescado a diario.

Todo el código común vive en `shared/` (ver Arquitectura). El CLAUDE.md del repo padre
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
uv run gfs-download --days 2 --config all     # descarga de prueba GFS
uv run gfs-download --help
uv run gpm-download --days 3 --source nrt-late   # descarga de prueba GPM IMERG
uv run gpm-download --help
uv run index-download --source mjo            # un índice; sin --source baja las 3
uv run index-download --source all --force    # refrescar (la serie se reescribe entera)
uv run sst-download --days 5                   # SST OISST diaria, últimos 5 días
uv run tmax-download                            # CPC tmax, año en curso
uv run tmax-download --force                    # refrescar el año en curso
uv run tmax-download --start-year 1982 --end-year 2023   # backfill histórico
uv run era5-download --start-year 1980 --end-year 2020   # backfill z500, corrida única larga
uv run era5land-download --start-year 1982 --end-year 2000  # backfill PPT pre-IMERG

./run_today.sh                                 # batch: los 5 CLIs diarios, últimos 7 días
DIAS=14 ./run_today.sh                          # batch, otros N días
```

`run_today.sh` corre los cinco descargadores diarios: GFS/GPM/SST por fecha
(`--days $DIAS`, default 7), `index-download --source all --force` y `tmax-download
--force` (series por archivo, se reescriben enteras). Pensado para una corrida
diaria/periódica; los días sin publicar aún se marcan "no disponible" y la corrida sigue.
`era5-download` y `era5land-download` **no** entran en el batch: son backfill histórico
de período fijo (z500 1980-2020; PPT pre-IMERG 1982-2000), corridas únicas, no diarias.

### Suite de tests (pytest, sin red)

`tests/` cubre la lógica pura y los flujos `download_unit` de los descargadores
**sin tocar la red**. Toda salida a red pasa por `shared.fetch(session, url, ...)` →
`session.get(...)`; los tests fakean ese único punto con `FakeSession`/`FakeResponse`
(`tests/conftest.py`), así se ejercita también el retry/proxy/Range real de `fetch`. El
filesystem se usa real contra `tmp_path`. `pytest-asyncio` en modo `auto`.

```bash
uv sync                # instala el grupo dev (pytest, pytest-asyncio)
uv run pytest          # toda la suite, sin red ni dangerouslyDisableSandbox
uv run pytest tests/test_gfs.py
```

Nota sandbox: `uv` necesita su cache (`~/.cache/uv`), bloqueada por el sandbox; si `uv
run pytest` falla con "Failed to initialize cache", correr `.venv/bin/python -m pytest`
(no requiere red, queda dentro del sandbox).

### Lint y formato (ruff)

`ruff` está en el grupo `dev` y se configura en `[tool.ruff]` de `pyproject.toml`:
`line-length = 100`, target `py312`, reglas `E, F, I, UP, B, SIM, C4, BLE, RUF`.
El formateo usa `ruff format` (defaults, con el mismo `line-length = 100`); **todo el
código está formateado**, así que un cambio nuevo debe pasar `ruff format --check .`.

```bash
uv run ruff check .            # lint
uv run ruff check . --fix      # autofix
uv run ruff format .           # formatear
uv run ruff format --check .   # verificar sin escribir (para CI)
.venv/bin/ruff check .         # equivalente dentro del sandbox (uv necesita su cache)
```

Decisiones de configuración:
- **`B008` ignorado**: Typer declara los defaults como `typer.Option(...)` /
  `typer.Argument(...)`, que la regla lee como llamada en el default.
- **`BLE` seleccionado a propósito**: los `except Exception` de los descargadores son
  deliberados (un archivo corrupto o un error de red no debe matar el batch) y quedan
  marcados con `# noqa: BLE001`. Si `BLE` no estuviera seleccionado, `RUF100` borraría
  esos marcadores por considerarlos inútiles.
- **`allowed-confusables`**: `−`, `–`, `σ`, `×`, `°` se usan a propósito en los textos en
  español, así que `RUF001/RUF003` no los reporta.
- **Notebooks excluidos** (`notebooks/*.ipynb`); `pronoseq_ml.py` sí se lintea.
- **`# fmt: off` / `# fmt: on` en las tablas de referencia densas**: `FORECAST_ONLY` y
  `PRESSURE_LEVELS` (`gfs_downloader/config.py`) y `PICO_COLUMNS`, `OPTIONAL`, `BINARY`,
  `TARGET` (`dataset_builder/schema.py`). Son grillas de datos con comentarios de sección
  por grupo; el formateador las explotaría a un ítem por línea (~60 líneas cada una) y se
  perdería la lectura por bloques.
- **Comentarios largos de constantes van arriba, no colgando al costado**: el formateador
  lleva la continuación de un comentario `X = 1  # …` a la columna 0, donde parece
  pertenecer a la línea siguiente. Los casos con varias líneas de justificación
  (`TMAX_RUN`, `ENSO_LAG`, `BLOCK_SMOOTH_DAYS`, `DEFAULT_FHOURS`) se reescribieron como
  bloque de comentario previo a la asignación.

### Tipado estático (mypy)

`mypy` está en el grupo `dev` y se configura en `[tool.mypy]` de `pyproject.toml`, en
modo **`strict = true`** más `warn_unreachable`. Cubre los 12 paquetes, `tests/` y
`notebooks/pronoseq_ml.py` (los `.ipynb` no se chequean). El estado actual es **0
errores**: toda función y todo parámetro está anotado.

```bash
uv run mypy                    # chequeo completo (los paths salen de pyproject)
uv run mypy shared/            # un paquete
.venv/bin/mypy                 # equivalente dentro del sandbox (uv necesita su cache)
```

Decisiones de configuración:
- **Stubs de terceros**: `pandas-stubs` y `types-requests` en el grupo `dev`. Las libs
  sin stubs ni `py.typed` (`curl_cffi` sí lo trae, `geopandas`/`rioxarray`/`cfgrib`/
  `optuna`/`joblib`/`xgboost`/`sklearn` no) van en un `[[tool.mypy.overrides]]` con
  `ignore_missing_imports`.
- **`metaflow` con `implicit_reexport`**: trae `py.typed` pero su `__init__` no
  re-exporta explícitamente `FlowSpec`/`step`/`Parameter`, que en modo estricto se lee
  como atributo inexistente.
- **Los `Parameter` de Metaflow se declaran con `cast`**
  (`dias: int = cast("int", Parameter(...))`): Metaflow reemplaza el descriptor por el
  valor parseado al correr el step, pero no lo expone al type checker. El cast documenta
  ese tipo de runtime y evita un `type: ignore` por cada uso.
- **`shared.net.fetch` recibe `AsyncSession[Response]`**: `curl_cffi.AsyncSession` es
  genérico en el tipo de respuesta.
- **`tests/conftest.as_session()`**: los descargadores solo consumen `session.get`, así
  que `FakeSession` alcanza en runtime; el helper castea el fake al `AsyncSession[Response]`
  real en un solo lugar en vez de repetir el cast en cada test.
- **`Any` acotado a lo genuinamente polimórfico**: helpers element-wise que corren sobre
  escalar/array/Series (`blocking.tibaldi_flag`), modelos consumidos por duck typing
  (`Artifacts.model`, que es `XGBClassifier` o `Booster`) y los objetos de librerías sin
  stubs (`cdsapi.Client`, `optuna.Trial`). En el resto se usan tipos concretos, con
  `npt.ArrayLike` / `npt.NDArray[...]` para numpy.

Aparte, la verificación de fidelidad del subset GFS es de **regresión por igualdad byte
a byte** contra el gribfilter de NOMADS:

```bash
curl -s "https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_0p25.pl?dir=/gfs.YYYYMMDD/00/atmos&file=gfs.t00z.pgrb2.0p25.anl&var_HGT=on&lev_500_mb=on" -o n.grib2
cmp data/gfs.YYYYMMDD.t00z.500-hgt.anl.grib2 n.grib2   # debe dar idénticos
```

**Red**: el sandbox bloquea S3, NOMADS, los servidores PPS (`jsimpsonhttps`,
`arthurhouhttps`) y PSL (`downloads.psl.noaa.gov`, fuente del tmax) — no whitelisted. Cualquier `curl`/`uv run` que toque la red necesita
`dangerouslyDisableSandbox: true` (síntoma: "SSL validation failed ... Operation not
permitted"). Aparte: `arthurhouhttps` (IMERG Final) puede no resolver/conectar desde
redes argentinas (timeout en port 443) — limitación de acceso geográfico, no del código;
ver `gpm-downloader` abajo.

Para ERA5 / ERA5-Land: `cds.climate.copernicus.eu` sí está whitelisted, pero la descarga
real igual necesita `dangerouslyDisableSandbox: true` (la `cdsapi` requiere credenciales)
y además el sandbox de lectura bloquea `~/.cdsapirc`, donde vive el token. Una corrida real
de `era5-download` / `era5land-download` no puede ejecutarse dentro del sandbox.

## Arquitectura

### `shared/` (infraestructura común)

Código reutilizado por todos los descargadores (se extrajo de gfs/gpm; antes estaba
duplicado). Se importa como `import shared` (nombre `shared`, no `lib`, para no chocar
con convenciones de Python). Módulos:
- `status.py` — `Result(name, status, size, detail)` genérico; `STATUS_LABELS` /
  `STATUS_COLORS` / `SUMMARY_LABELS` (estados → etiquetas español).
- `dates.py` — `date_range`, `recent_dates`.
- `io.py` — `exists_nonempty` (resume) y `atomic_write` (temp `.part` + rename).
- `net.py` — `fetch(session, url, headers=, proxy_chain=, retries=)` unificado (Range
  byte-range y/o cadena de proxies con fallback directo); `load_proxies`, `proxy_chain`.
- `report.py` — `run_batch(tasks, console, verbose)` (barra Rich + log por unidad) y
  `print_summary`. La `AsyncSession` la crea cada CLI (kwargs distintos, p. ej. auth).
- `cli.py` — `resolve_dates` (valida `--days` XOR `--start/--end`).
- `features.py` — helpers de features compartidos por entrenamiento e inferencia:
  `add_temporal_metadata` (month/year/season/season_year + interacciones V5),
  `add_derived_features` (mes sin/cos + estación one-hot) e `impute_interior`
  (la política única de imputación; `keep_tail=False` en train, `True` en
  inferencia — es la única diferencia train/serving y queda explícita como
  parámetro). Con `keep_tail=True` también persiste la cola de
  `config.PERSIST_TAIL_PREDICTORS` (`ENSO1_2_ANOM_Tm7`, serie semanal que sin
  esto clavaba `d0` entre 3 y 9 días atrás; decisión del usuario 2026-07-28). **Excepción a la regla**: depende de `model_pipeline` (pandas/numpy);
  por eso ni este módulo ni `inference.py` se re-exportan en `shared/__init__.py` —
  los descargadores importan `shared` sin arrastrar el stack de modelado.
- `inference.py` — inferencia de producción del IS15d (misma excepción):
  `load_artifacts` (modelo + contrato de serving desde `model_card.json`/
  `results_global.json`: features en orden exacto y umbrales por estación),
  `load_feature_frame` (dataset completo con cola, imputación interior equivalente a
  `prepare` sin cortar la cola), `latest_valid_date` (d0 real: las fuentes atrasan 1-3
  días), `validate_coords` (región Pico), `predict_for_date` / `predict_range` /
  `predict_at`. Consumido por `serving/` y los notebooks 09/10. La ruta de artefactos
  se resuelve: env `PRONOSEQ_MODEL_DIR` → `data/modelos/serving/` → `data/modelos/`.

Cada descargador conserva solo su lógica de dominio. Para un descargador nuevo: crear
`config.py` (fuentes), un núcleo `*.py` con `Unit`/`download_unit` que use `shared`, y
un `cli.py` Typer que arme las tareas y llame `shared.run_batch` + `shared.print_summary`.
Registrar el entry point en `pyproject.toml` (`[project.scripts]` y `packages`).

### `index_downloader/` (CLI `index-download`)

Índices climáticos de archivo único (un GET, serie completa, **solo descarga, sin
parseo**). `config.SOURCES` mapea cada índice (`mjo`, `enso`, `aao`) a su URL y nombre
de salida; URLs verificadas live (2026-06). `core.download_source`
baja el archivo crudo. Resume = salta si existe; `--force` re-descarga (las series se
reescriben enteras upstream). Salida: `data/indices/`.

### `sst_downloader/` (CLI `sst-download`)

NOAA OISST v2.1 diario (NetCDF, 0.25°). URL determinística por fecha (sin crawl, sin
auth): `.../access/avhrr/{YYYYMM}/oisst-avhrr-v02r01.{YYYYMMDD}.nc`. `sst.download_unit`
prueba el nombre final y cae al `*_preliminary.nc` para los días más recientes. Cobertura
desde 1981-09. Solo descarga el `.nc` crudo. Salida: `data/sst/`.

### `tmax_downloader/` (CLI `tmax-download`)

NOAA CPC Global Daily Temperature, tmax (NetCDF, 0.5°). Espejo de `sst_downloader` pero
**unidad = año**, no fecha. URL determinística por año (sin crawl, sin auth):
`.../Datasets/cpc_global_temp/tmax.{YYYY}.nc`. Un archivo por año, cobertura desde 1979
(`MIN_YEAR`). El archivo del **año en curso crece a diario** (se le agrega el último día),
así que se refresca con `--force` igual que las series de índices; los años pasados son
fijos y se saltan si existen. `cli._resolve_years` resuelve `--year` (repetible) XOR
`--start-year/--end-year`, default = año actual (`datetime.date.today().year`); no usa
`shared.resolve_dates` (trabaja con años, no fechas). Solo descarga el `.nc` crudo.
Salida: `data/tmax/`. Fuente confirmada por el cliente: este es el TMAX **observado**, la
fuente correcta. El TMAX de pronóstico de GFS no se usa y **se quitó** del config GFS
(2026-06-26): el viejo `sfc-rh-tmax` ahora es `sfc-rh` (solo RH@1000).

### `era5_downloader/` (CLI `era5-download`)

ERA5 z500 (**altura geopotencial a 500 hPa**, paso horario `00:00` UTC, formato GRIB)
desde el Copernicus Climate Data Store (CDS). Dataset
`reanalysis-era5-pressure-levels`, área Sudamérica `[-15, -80, -45, -30]` (N, W, S, E),
nativo 0.25°. **Unidad = mes** (un request por mes; se baja un GRIB por mes). Período de
backfill histórico **1980-2020** (GFS toma el z500 desde 2021 en adelante). Salida:
`data/era5/era5.{YYYY}{MM}.z500.grib2`. Tres módulos (`config.py`, `era5.py`, `cli.py`)
con la misma convención de idioma y estados.

Decisiones no obvias:

1. **Cliente = `cdsapi`, no `shared.fetch`.** El CDS maneja una **cola del lado
   servidor**; `client.retrieve(dataset, request, target)` es **bloqueante** (espera la
   cola y escribe a `target`) y no soporta byte-range. Por eso no se usa la infra de
   `shared.net`: la llamada se envuelve en `asyncio.to_thread` y la escritura es atómica
   vía un temporal `.part` que se renombra al terminar.

2. **GRIB, no NetCDF.** En el CDS el NetCDF4 figura como **experimental** para este
   producto, así que se baja en GRIB (`data_format="grib"`,
   `download_format="unarchived"`). La lectura aguas abajo usa `cfgrib`; el campo viene
   como geopotencial `z` (m²/s²) y se convierte a altura geopotencial en metros
   dividiendo por `GRAVITY` (9,80665).

3. **Unidad mensual, no diaria.** Pedir día por día satura la cola del CDS. Un request
   por mes (con los 31 días en `day`; el CDS ignora los inexistentes) es el balance entre
   tamaño de archivo y presión sobre la cola.

4. **No se incluye `grid`** en el request: ERA5 pressure-levels ya es nativo 0.25°.

**Prerrequisito — credenciales CDS:** cuenta gratuita en el CDS, **aceptar los términos
de uso del dataset** en la web (paso obligatorio y aparte del registro) y dejar el token
en `~/.cdsapirc` con el formato:

```
url: https://cds.climate.copernicus.eu/api
key: <token>
```

El token **no se versiona**. Alternativamente, las variables de entorno `CDSAPI_URL` y
`CDSAPI_KEY`. `era5.check_credentials()` valida esto antes de bajar y, si falta, devuelve
un mensaje accionable.

### `era5land_downloader/` (CLI `era5land-download`)

Precipitación diaria de **ERA5-Land** (`total_precipitation`, dataset
`reanalysis-era5-land`, 0.1°) desde el CDS, **un NetCDF por mes**, para el tramo
**1982 → 2000-06** previo a IMERG (GPM arranca 2000-06). Espejo de `era5_downloader`
(`config.py`, `era5land.py`, `cli.py`; cliente `cdsapi` en `asyncio.to_thread`, escritura
atómica `.part`, misma validación de credenciales). Salida:
`data/era5land/era5land.{YYYYMM}.ppt.nc`.

Decisiones no obvias:

1. **Dataset horario, no "daily statistics".** El derivado `derived-era5-land-daily-statistics`
   **omite** las variables acumuladas (precipitación). Se usa `reanalysis-era5-land` y se
   pide **solo el paso 00:00 UTC** de cada día.
2. **Total diario = (D+1) 00:00.** La precipitación de ERA5-Land se acumula desde 00 UTC y
   se reinicia cada día, así que el valor en `D 00:00` es el acumulado del día `D-1`. El
   lector del dataset_builder corre la serie un día hacia atrás. Unidades **metros → ×1000 = mm**.
3. **No entra en el batch** (`run_today.sh`): backfill de período fijo, corrida única.

### `gfs_downloader/`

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

4. **TMAX (forecast) ya no se baja.** El TMAX de GFS solo existe en forecast (`.fNNN`,
   `2 m above ground`), pero el TMAX que usa el modelo es el **observado de CPC**
   (`tmax-download`). Por eso se quitó (2026-06-26) y el config quedó como `sfc-rh` (solo
   RH@1000 del `anl`). El mecanismo de forecast (`--fhour`, `source="forecast"`) sigue
   disponible por si se agrega otro campo de pronóstico.

5. **Unidad de descarga = (fecha, ciclo, config, ftype).** `build_units` expande cada
   config en una unidad por archivo fuente: una `anl` y/o una por cada `fNNN`. Un GRIB2
   de salida por unidad → con los configs actuales (todos `anl`) cada uno produce un solo
   archivo. Las descargas son reanudables (se saltan archivos ya existentes).

Para agregar variables/niveles: extender `CONFIGS` (y `CONFIG_DESC`) usando los códigos
de `VARIABLES`; respetar `source="forecast"` para campos de `FORECAST_ONLY`.

### Límite (GFS)

S3 = pronósticos operativos desde 2021. Para serie homogénea de ~40 años la fuente es
**ERA5 / reanálisis** (CDS API), no GFS. El **z500 histórico ya está cubierto** por
`era5-download` (backfill 1980-2020, ver `era5_downloader/`); las demás variables ERA5
para el modelo V5 (T@850/T@500, RH@500, viento V850) siguen pendientes para una fase 2
posterior.

La **humedad relativa `HR_AVE_Tm5`** del MVP sale de GFS RH@1000 hPa (config
`sfc-rh`, archivo `.anl`), consumida por `dataset_builder/sources.read_hr_pico`
(área-media sobre la caja Pico). Cubre 2021+ como el resto de GFS; el backfill de 40 años
con RH de ERA5 es fase 2.

## `notebooks/` (investigación de modelos IS15d)

Migración R→Python del desarrollo del cliente (Ing. Vázquez). Los 3 scripts R en
`~/Downloads/Material Franco/` (`Pronoseq_ppt30_t15{,_V5,_V4_1_1_refactor}.R`) son
versiones evolutivas del **mismo** modelo (Random Forest por estación NDJF/MAMJ/JASO) y
entrenan sobre el dataset **ya curado** `PRONOSEQ_dataset_PICO.csv` (16 k filas, 52
columnas, 1982→2023). Target binario `PPT_GE30_T15` (≥30 mm acumulados en 15 días tras
20 días de sequía).

- `pronoseq_ml.py` — helpers compartidos (módulo, no notebook): `load_pico`, `hss`,
  `binary_metrics`, `opt_threshold`, `opt_threshold_weighted`, `make_folds` (10
  estrategias de split temporal), `add_v5_interactions`, `SEASONS`. Importado por los
  notebooks vía `sys.path.insert(0, ".")` (correr con cwd = `notebooks/`).
- `00_armado_dataset.ipynb` — prototipo del pipeline de features desde `data/` crudo
  (índices→pandas listo; SST/GPM/GFS+bloqueos Tibaldi-Molteni documentados; parcial
  porque GFS-S3 arranca en 2021 → falta ERA5 para los 40 años).
- `01_pronoseq_base.ipynb` — RF base (split 70/30 estratificado, umbral HSS).
- `02_pronoseq_v5.ipynb` — interacciones `SEQ_*`, `class_weight`, split temporal por
  años, grid de hiperparámetros, umbral ponderado (0.45·HSS+0.35·Sens+0.20·Spec).
- `03_pronoseq_v4_1_1.ipynb` — refactor: mismo RF bajo varios métodos de split temporal,
  métricas consolidadas por método/estación.
- `06_entrenamiento_xgboost.ipynb` — XGBoost **global** sobre el dataset nuevo
  (`PRONOSEQ_dataset.csv`); driver del paquete `model_pipeline` (ver su sección).
  Reporta test fijo por estación + hindcast rolling.
- `07_xgboost_split_aleatorio.ipynb` — experimento de control: mismo XGBoost/datos/
  hiperparámetros que `06` pero con el split aleatorio 70/30 del notebook `01`.
  Cuantifica la fuga por autocorrelación temporal (AUC 0.81-0.91 aleatorio vs
  0.49-0.73 temporal): el AUC≈0.95 del RF base era optimismo del split, no habilidad.
  Los resultados operativos de referencia son los del `06`.
- `09_prediccion_modelo.ipynb` — carga el XGBoost global publicado vía
  `shared.inference` y predice: d0 real (lag de fuentes), predicción puntual, serie de
  90 días vs umbral estacional, importancia por ganancia y sanity check manual.
- `10_prediccion_coordenada.ipynb` — predicción para una coordenada (X, Y) como en
  producción: valida pertenencia a la región Pico (`validate_coords`, con
  contraejemplo), verifica cobertura de crudos, desglosa las 38 features por grupo
  (bloqueos/SST/índices/locales/interacciones/derivadas) y predice con `predict_at`.
- `08_experimentos_mejora.ipynb` — 4 experimentos con los hiperparámetros del `06`
  fijos (aísla el efecto de cada condición de datos): E1 costura 2021 (descartada como
  causa: AUC no mejora en era PICO pura), E2 hindcast rolling 2018+ (test fijo de 3
  años es muy ruidoso, σ≈0.12-0.25; adoptar hindcast como métrica), E3 condicionar a
  sequía (no concluyente, n chico; NDJF sin días de sequía en test), E4 **modelo
  global** (1 XGBoost, 15 k filas, mes sin/cos + estación one-hot: MAMJ 0.90/JASO 0.81
  vs 0.73/0.49 estacional — el hallazgo; próximo paso migrar model_pipeline a global).

Decisiones no obvias:
- **Modelan sobre PICO.csv directo** (copiado a `data/curado/`, gitignored como todo
  `data/`), no sobre los descargadores: replica fielmente el modelado R. Reconstruir las
  52 columnas desde crudo es la línea-1 de tesis (notebook `00`).
- **Predictoras por exclusión** (~34): se descartan `date`, `day`, `PPT_mm`, toda columna
  `*_T15` (target/leakage) y `fcast_*` (hindcast SMN). Las extra de V5 (`T850_T500_*`,
  `HR500_*`) **no están** en PICO → pendientes.
- **Hindcast SMN**: el flag `fcast_SMN_GE30_T15` viene vacío (todo 0); el evento SMN se
  deriva del acumulado `fcast_acc_SMN_T15 >= 30`. El modelo (HSS≈0.66–0.77, AUC≈0.95)
  supera ampliamente al SMN (HSS≈0.19), replicando el hallazgo del cliente.

Deps en grupo `notebooks` de `pyproject.toml`: `uv sync --group notebooks`. `cfgrib`
(lectura GFS GRIB2) requiere el binario `eccodes` (`brew install eccodes`). Ejecutar
headless: `.venv/bin/jupyter nbconvert --to notebook --execute --inplace <nb>` (necesita
`dangerouslyDisableSandbox`: el kernel Jupyter abre un socket TCP local que el sandbox
bloquea).

## `model_pipeline/` (CLI `model-pipeline`)

Etapa de modelado que corre **después** de `dataset-build`: consume
`data/curado/PRONOSEQ_dataset.csv` y entrena el **XGBoost global** del IS15d (las 3
estaciones juntas). Tres subcomandos: `model-pipeline prepare` (corte estacional +
imputación + splits), `model-pipeline train` (Optuna + CV mensual + test + hindcast) y
`model-pipeline train-rf` (Random Forest de comparación, mismo protocolo).
El notebook `06_entrenamiento_xgboost.ipynb` es el driver interactivo (solo llama al
paquete y grafica desde el JSON). Módulos: `config.py` (paths, política de splits,
espacio Optuna), `metrics.py` (copia documentada de las funciones puras de
`pronoseq_ml.py`: HSS, umbrales, predictoras por exclusión), `folds.py` (lógica pura
de splits), `prepare.py`, `train.py`, `train_rf.py`, `artifacts.py` (escritura atómica + cache),
`cli.py`.

Decisiones no obvias:

1. **Modelo global, no 3 estacionales (v2).** El diseño original (un XGBoost por
   estación, espejo del RF del cliente) se reemplazó tras el notebook `08`/E4: con los
   mismos tests, el global (15 k filas + `month_sin/cos` + estación one-hot, 38
   features) dio MAMJ 0.90/JASO 0.81 vs 0.73/0.49 — más datos por modelo domina a la
   especialización. `train.train_global()` es la única API de entrenamiento.
2. **Año de temporada, no calendario.** NDJF cruza el año: nov/dic se asignan al año
   siguiente (`folds.season_year`) para que una temporada nunca quede partida entre
   train y test. Test = últimos 3 años de temporada por estación (`TEST_YEARS_N`).
3. **CV = leave-one-month-out (12 folds) con buffer anti-fuga.** Ninguna de las 10
   estrategias de `pronoseq_ml.make_folds` (todas por año) sirve: cada mes del año
   rota como validación (todos los años juntos) y del train se purgan las filas cuya
   ventana del target `[d+1, d+15]` pisa el mes de validación.
4. **Imputación solo interior; la cola no se inventa.** Continuas → interpolación
   temporal; binarias/MJO_Fase → persistencia (ffill), ambas con tope
   `INTERP_LIMIT_DAYS=10` (los huecos reales de 2021 son corridas de ≤5 días). Filas
   con target NaN (ventana T15 incompleta) se descartan. Postcondición dura: 0 NaN en
   predictoras o error con detalle.
5. **Umbral fuera del test, por estación.** Optuna maximiza AUC medio de los folds
   (desacopla hiperparámetros de umbral); el umbral ponderado V5
   (0.45·HSS+0.35·Sens+0.20·Spec) se elige **por estación** sobre su subset de
   predicciones out-of-fold (las tasas base difieren: NDJF 0.64 vs MAMJ/JASO 0.30,
   espejo de los umbrales por estación del cliente); el test se evalúa una sola vez
   con los umbrales congelados.
6. **Hindcast rolling como métrica de reporte.** Además del test fijo, `train`
   incluye la tabla hindcast (test año de temporada por año desde
   `HINDCAST_START_YEAR=2018`, train expansivo): el `08`/E2 mostró que el test fijo
   de 3 años (~360 filas) tiene varianza enorme (σ≈0.12-0.25). `--no-hindcast` lo
   salta.
7. **Cache por hash + Optuna reanudable.** `prepare` cachea con sha256 del CSV fuente
   (`splits/manifest.json`); `train` cachea `results_global.json` contra ese hash y
   `PIPELINE_VERSION`. El storage sqlite de Optuna lleva el hash en el nombre del
   estudio: mismos datos → retoma trials; datos nuevos → estudio fresco. `--force`
   rehace; `--n-trials` amplía.
8. **Random Forest de comparación (`train_rf.py`, CLI `model-pipeline train-rf`).** Segunda
   familia de algoritmos bajo el **mismo** protocolo que el global: mismos splits, mismos 38
   features, misma CV LOMO con purga, mismo umbral V5 por estación sobre las OOF, mismo test
   y mismo hindcast. Solo cambia el estimador: `RandomForestClassifier` con la receta fija
   del notebook `03` (`config.RF_PARAMS`: 800 árboles, `class_weight={0:1,1:2}`), sin Optuna
   (`cv_auc` = media de AUC de los 12 folds OOF). Todo el protocolo se reutiliza de `train.py`
   pasándole la fábrica del modelo (`_oof_predictions`/`_hindcast_rolling` aceptan `make_model`).
   Escribe `results_rf.json` con el mismo esquema de claves que `results_global.json`
   (`model="rf"`, `n_trials=0`; `importance_gain` guarda la importancia por impureza) y
   `rf_global.joblib`. No entra al flow diario.

Salidas: `data/curado/splits/` ({estación}_{train,test}.csv + manifest) y
`data/modelos/` (`xgb_global.joblib`, `results_global.json`, `optuna_global.db`,
`rf_global.joblib`, `results_rf.json`).
Los `results_{estación}.json` / `xgb_{estación}.joblib` viejos (v1, modelos
estacionales) quedan en disco como referencia histórica: los notebooks `07`/`08` los
leen. Tests puros en `tests/test_model_pipeline.py`.

`train_global(..., reuse_params=True)` (CLI `model-pipeline train --reuse-params`)
salta Optuna y reentrena con los `best_params` del `results_global.json` previo
(misma `PIPELINE_VERSION`); umbrales OOF, test y hindcast corren igual. Es el modo
barato del reentrenamiento diario del flow; el resultado queda marcado con
`params_reused: true` y **no** satisface el cache de un pedido con Optuna completo.

## `flows/` (DAG diario de Metaflow)

`flows/daily_flow.py` (`PronoseqDailyFlow`) orquesta la corrida diaria completa:

```
start → (download_gfs ∥ download_gpm ∥ download_sst ∥ download_tmax ∥ download_index)
      → join_downloads (gate de cobertura) → build_dataset → prepare → train → publish → end
```

```bash
uv run flow run                                  # diario (reusa best_params)
uv run flow run --reuse-params false             # Optuna completo
uv run flow resume                               # retoma tras una falla
```

Decisiones no obvias:

1. **Funciones, no subprocesos.** Los CLIs de descarga siempre salen con exit 0 (los
   fallos de datos viven en los `Result`); cada rama llama `build_units`/`download_unit`
   del paquete vía `shared.run_batch` y serializa los `Result` como dicts. El join
   decide con señales reales.
2. **Gate de cobertura en el join.** `flows/gates.py` (`evaluate_coverage`, puro y
   testeado sin Metaflow) cuenta los faltantes de `dataset_builder.coverage` **dentro
   de la ventana** de descarga: ≤ `--max-missing` (default 3) → aviso; más → aborta con
   la tabla de cobertura. Huecos históricos fuera de la ventana solo avisan.
3. **Parámetros**: `--dias` (default 7), `--reuse-params` (default true), `--n-trials`,
   `--force-train`, `--rebuild` + `--include-history` (rebuild completo vs
   `append_last()`), `--max-missing`, `--api-url` (default `http://localhost:8000`,
   vacío desactiva). GPM: env `PPS_EMAIL`.
   **Recarga automática de la API**: tras `publish_artifacts` el step hace un POST vacío
   a `<api-url>/reload` con `urllib.request` (timeout 5 s, sin dependencias nuevas) a
   través de `gates.notify_reload` (pura, con el cliente HTTP inyectado). Es best-effort:
   nunca lanza y el mensaje queda en el artefacto `reload_status` (`API recargada (200)`,
   `API no disponible: ...`); sin ella la API sigue sirviendo el modelo viejo.
4. **publish = contrato de serving, definido junto al lector.** El step delega en
   `shared.inference.publish_artifacts` (testeable sin Metaflow): copia atómica de
   `xgb_global.joblib` a `data/modelos/serving/`, export portable `xgb_global.json`
   (`booster.save_model`, sin pickle) y `model_card.json` como **derivación** de
   `results_global.json` (mismas claves/anidado, menos `cv_folds`/`hindcast` y las ROC
   por estación, más `flow_run_id`). La API lee de ese dir estable, que un train a
   mitad de corrida nunca pisa.
5. **Paths absolutos** desde `dataset_builder.config` / `model_pipeline.config`
   (los steps de Metaflow corren en subprocesos, el cwd no es confiable); imports
   pesados adentro de cada step.
6. **Sandbox de Claude Code**: el import de Metaflow falla dentro del sandbox porque
   este bloquea la lectura de rutas `**/secrets` y Metaflow trae
   `metaflow/plugins/secrets/`. Correr el flow requiere `dangerouslyDisableSandbox`
   (además de la red para las descargas).
7. **Disparo automático**: el flow lleva `@schedule(daily=True)` (solo actúa al desplegar en Argo/Step Functions; local inerte). Para una máquina propia está `flows/com.pronoseq.daily.plist` (launchd, 06:30), no instalado por defecto; ver README "Disparo automático".
8. **Versionado de la publicación**: `publish_artifacts` archiva la versión anterior en `data/modelos/versiones/<created>_<hash8>/` y agrega una fila a `data/modelos/historial.csv` (`_archive_previous`, `_append_history` en `shared/inference.py`). Rollback manual = copiar la carpeta sobre `serving/` + `POST /reload`.

## `serving/` (API FastAPI)

`serving/app.py` + `serving/schemas.py`:
`GET /` (frontend, alias `/app`), `GET /info` (metadatos del modelo), `GET /health`,
`GET /series` (serie de 90 días para el gráfico), `POST /predict` (`lon`/`lat`/`fecha`
opcional; coordenada fuera de la región Pico → 422 con los límites; fecha sin features
completas → 404; sin modelo publicado → 503), `POST /reload` (recarga artefactos tras el
flow). Carga los
artefactos y el feature frame en el `lifespan`; si faltan, arranca igual en
`not_ready`. Env: `PRONOSEQ_MODEL_DIR`, `PORT`.

```bash
uv run api    # entry point de [project.scripts]; PORT=8080 uv run api para otro puerto
```

`serving/Dockerfile`: python-slim + uvicorn; el modelo y `data/` se montan como volumen.
Tests con `TestClient` y estado inyectado (sin modelo real) en `tests/test_serving.py`.

Frontend en `GET /` (alias `/app`; `serving/frontend/index.html`, archivo único: Alpine.js +
Tailwind por CDN + Google Maps JS): dibuja `PICO_BOX` (la lee de `GET /`), click en el
mapa → marker + `POST /predict` → probabilidad/umbral/ventana en el panel, más gráfico
SVG de la serie de 90 días (`GET /series`). La clave de Maps se lee en
cada request de la env `GOOGLE_MAPS_API_KEY` o de `serving/.env` (plantilla en
`serving/.env.example`; el `.env` real no se versiona) y el handler la inyecta en el
HTML reemplazando el placeholder `__GOOGLE_MAPS_API_KEY__`; `?key=...` en la URL la pisa
(comodidad de desarrollo). Mismo origen que la API, así que no hay CORS en el uso
normal; hay `CORSMiddleware` permisivo solo como comodidad de desarrollo.

Nota sandbox: el sandbox de Claude Code bloquea la lectura de `/**/.env*`, así que
`serving/.env` no puede leerse ni escribirse desde acá; el server corriendo fuera del
sandbox lo lee sin problema.

## gpm-downloader (precipitación diaria GPM IMERG)

Tres módulos en `gpm_downloader/`, espejo de `gfs_downloader/` (misma convención de
idioma; estados `ok`/`skipped`/`unavailable`/`error` → etiquetas español):
- `config.py` — `SOURCES` (final / nrt-late / nrt-early), credenciales default, defaults.
- `gpm.py` — núcleo async: crawl del listado, match por regex, descarga, cache de listados.
- `cli.py` — Typer + Rich; entry point `gpm-download`.

Decisiones no obvias (validadas empíricamente contra los servidores, 2026-06):

1. **GeoTIFF, no HDF5.** GeoTIFF da acumulación diaria lista, sin `h5py`, georreferenciada
   (EPSG:4326, 3600×1800, 0.1°). El producto diario se distribuye **solo como `.zip`** que
   empaqueta varios `.tif` (total/líquida/hielo + worldfiles). El descargador **extrae y
   guarda solo el `.liquid.tif`** (precipitación líquida acumulada; `extract_liquid` matchea
   `\.liquid\.tif$`, evitando `.liquidPercent.tif`) y descarta el resto del bundle, incluido
   el `.zip`. **Valores ×10 → ÷10 = mm** (relleno 29999). El cliente necesita la lluvia
   **líquida** directa; confirmó que el GIS de jsimpson anda bien y trae datos **hasta hoy**
   vía `nrt-late`, así que se descartó la migración a HDF5.

2. **Híbrido Final + NRT, una sola auth.** Email registrado en PPS = usuario **y**
   contraseña (HTTP Basic, sin token Earthdata). `AsyncSession(auth=(email, email))`.
   - `final` (arthurhouhttps, `/gpmdata/{Y}/{M}/{D}/gis/`): IMERG Final calibrado con
     pluviómetros, ~1998 → hoy−~3.5 meses → serie histórica homogénea.
   - `nrt-late` (jsimpsonhttps, `/imerg/gis/{Y}/{M}/`): IMERG Late near real-time → llena
     el tramo reciente que Final aún no procesó.
   - `--source auto` (default) resuelve la fuente **al planificar la unidad**, una sola vez:
     Final si `FINAL_MIN ≤ fecha ≤ hoy−FINAL_LAG_DAYS`, si no `nrt-late` (`resolve_source`).
     La `Unit` solo lleva `date`/`source`, sin lista de fallbacks; si el listado de Final da
     `404` desde Argentina (p. ej. arthurhou), `download_unit` **no reintenta con otra
     fuente**: el resultado queda `unavailable` y hay que forzar `--source nrt-late` a mano.
     Con VPN US Final responde y se usa directo → near-real-time se reemplaza luego por el
     calibrado.
   - GES DISC descartado: requiere token Earthdata (`.netrc`/OAuth), más complejo.

3. **No hardcodear nombres: crawl + regex.** El nombre exacto varía por versión y servidor.
   Se baja el listado de texto (`/text/...`), se matchea `file_pattern` contra los nombres
   (`select_line`) y se baja el `.zip` matcheado. Nombres reales verificados:
   - nrt-late: `3B-DAY-L.GIS.IMERG.{date}.V07C.zip` (verificado live).
   - final: `3B-DAY-GIS.MS.MRG.3IMERG.{date}-S000000-E235959.{seq}.V07B.zip` (verificado
     live, `imerg.final.20250601.zip`; `{seq}` varía, p. ej. `4530`). El `.zip` trae
     `.total.accum.tif` (acumulación, mm×10) y `.total.rate.tif` (tasa). `file_pattern` de
     `final` es tolerante a la variación de `{seq}`/versión.
   - **Early no publica producto diario calendario** (solo half-hourly) → `nrt-early` da
     `no disponible` por diseño.

4. **Listados cacheados.** `ListingCache` (dict + `asyncio.Lock`) evita re-pedir el mismo
   directorio cuando varias unidades concurrentes caen en el mismo mes/día.

5. **Proxies rotativos opcionales.** `--proxy-file` (txt `scheme://ip:port`). 
   `_proxy_chain` rota por índice de unidad y cae a conexión directa si todos fallan.
   Workaround del bloqueo geográfico **intermitente** de arthurhou desde AR. Orden recomendado: **VPN US**
   (p. ej. Mullvad) > proxies US (`--proxy-file`) > red INTA / FTPS. **`proxysite.com` NO
   sirve**: es proxy web (reescribe páginas), no forward HTTP/SOCKS; no se puede pasar a
   curl_cffi. La auth viaja por TLS extremo a extremo (proxy solo `CONNECT`), pero los
   proxies públicos no son confiables → preferir VPN o directo.

Salida: `data/gpm/imerg.{source}.{date}.liquid.tif` (≈2,7 MB, solo el raster líquido),
reanudable (se saltan los ya existentes). `data/` ya está en `.gitignore`.
