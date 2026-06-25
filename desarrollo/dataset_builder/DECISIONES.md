# Decisiones de diseño del dataset PRONOSEQ — `dataset_builder`

> Fecha: 2026-06-24. Autor: Franco Morero. Documenta qué cambia respecto del dataset original
> del cliente (`PRONOSEQ_dataset_PICO.csv`, 52 columnas, 1982-01-15 → 2023-02-02) y por qué.

## Contexto

El cliente (Ing. Vázquez) armó el dataset histórico a mano (planillas Excel + GIS). Este pipeline
lo reconstruye de forma **reproducible y desatendida** desde los datos crudos descargados. La verdad
del cálculo se reconstruyó desde las planillas Excel del cliente, los PDFs del proyecto y —desde el
2026-06-24— los **scripts R del modelo** (`Pronoseq_ppt30_t15{,_V5,_V4_1_1_refactor}.R`) y los
correos del cliente, que aparecieron y permiten verificar qué features consume cada modelo (ver la
sección "Verificación contra los scripts R"). Las decisiones se tomaron el 2026-06-24.

## Decisiones tomadas

| # | Decisión | Qué cambia vs original | Por qué |
|---|----------|------------------------|---------|
| 1 | **Cobertura híbrida por feature** | Índices (MJO/ENSO/AAO), SST y tmax/HR se reconstruyen con histórico completo (~40 años). Bloqueos, `V850_T0` y `ADVEC_Tm5` quedan **solo desde 2021** en el MVP. | GFS-S3 (fuente de z500 y viento) arranca en 2021. El histórico de 40 años de esas variables requiere reanálisis ERA5, que se integra en fase 2. El resto de las fuentes ya cubre 40 años, así que no se las penaliza. |
| 2 | **Excluir `GPCC_DI_T0` del MVP** | Se elimina 1 columna del dataset. | El producto público GPCC Drought Index (DWD) es mensual, 1,0° y **solo existe desde 2013**. El tramo 1982-2012 que tiene el dataset original no se puede reproducir con la fuente pública. Se difiere hasta confirmar con el cliente qué fuente usó. |
| 3 | **Excluir el bloque `fcast_*` (SMN) y la columna `c`** | Se eliminan 8 columnas (`fcast_acc_SMN_T15`, `fcast_acc_TMAX_GE35_T15`, `fcast_SMN_{LE15,GT15,GE30,GE60,GE80}_T15`) + `c`. | No son predictores: son **benchmark de verificación** contra el pronóstico del SMN, solo cubren 2017-2023 y provienen de una planilla externa del SMN/INTA (no de los crudos). Además varias columnas están rotas en el Excel (celdas `#REF!`: `LE15` siempre 1, `GE30`/`GE80` siempre 0). `c` es un artefacto de anotación manual (32 filas). Se integran aparte si hace falta comparar contra el SMN. |
| 4 | **Semántica limpia** (no replicar las rarezas del Excel) | Cambian las definiciones de `N_TMAX_GE35_Tm20`, del target `PPT_GE30_T15` y de la métrica espacial de PPT (ver abajo). | El dataset original arrastra decisiones discutibles de la planilla. Se opta por definiciones correctas y explícitas, asumiendo que el modelo deberá **reentrenarse** sobre el dataset nuevo. |
| 5 | **Sacar del MVP `HR_AVE_Tm5`, `V850_T0` y `ADVEC_*`** (con matices según los R) | Se eliminan 4 columnas del MVP. | `ADVEC_*`: **ningún modelo R lo usa** → descarte permanente. `V850_T0`: **ningún modelo lo usa** tal cual (V5 usa `V850_AVE_Tm5`, variable distinta) → se descarta esa columna. `HR_AVE_Tm5`: **es predictor en los 3 modelos R** → NO se descarta conceptualmente; sale del MVP solo porque su fuente reproducible (humedad ERA5, o estación) está pendiente (fase 2). Ver "Verificación contra los scripts R". |

## Cambios de columnas: 52 (original) → 39 (MVP)

**Se quitan 13 columnas:**
- `GPCC_DI_T0` (decisión 2);
- `fcast_acc_SMN_T15`, `fcast_acc_TMAX_GE35_T15`, `fcast_SMN_LE15_T15`, `fcast_SMN_GT15_T15`,
  `fcast_SMN_GE30_T15`, `fcast_SMN_GE60_T15`, `fcast_SMN_GE80_T15`, `c` (decisión 3);
- `HR_AVE_Tm5`, `V850_T0`, `ADVEC_Tm5`, `ADVEC_Tm5xBLOQUEO_CENTRAL_T0` (decisión 5).

Quedan **39 columnas** (mismo orden que el original para las que se conservan). En `schema.py` las
quitadas se marcan como `OPTIONAL` / fase 2, no se borran del contrato conceptual.

## Cambios de semántica (decisión 4) — detalle y motivo

| Feature | Original (Excel cliente) | Nuevo (semántica limpia) | Por qué |
|---|---|---|---|
| `N_TMAX_GE35_Tm20` | `COUNTIF(TMAX[d−19..d0] > 34)` | `count(TMAX[d−19..d0] ≥ 35)` | El nombre dice `GE35` (≥35). El `>34` funciona solo si TMAX es entero; sobre datos float (CPC/ERA5) infla el conteo (ej. 2024: 19 vs 13 días-evento). Se usa el umbral que el nombre declara. |
| `PPT_GE30_T15` (target) | Acumulado 15 d futuros ≥30 **acoplado** a la sequía previa (explicaba el 95,6% de coincidencia con `PPT_mm≥30`) | `sum(PPT[d0+1..d0+15]) ≥ 30 → 1/0`, **explícito**; la sequía previa (`PPT_LE5_Tm20`) queda como columna/feature separada | Un target debe ser una etiqueta limpia, no una mezcla de evento + precondición. La definición operativa del IS15d (condicionada a 20 días de sequía) se aplica al **filtrar/evaluar**, no se hornea en el target. |
| PPT (métrica espacial) | Mezcla punto/área según planilla (difieren: 44,3 mm punto vs 35,0 mm área en la ventana validada) | **Media de área** sobre la región Pico (polígono del KMZ `Random Forest Pico`) | Coherente con la nota de diseño: se entrena con los píxeles de la región Pico (alta correlación espacial) y la predicción regional usa el promedio de área. |

## Cambios que NO son cambios (se confirmó la definición correcta)

Estos puntos eran ambiguos pero se resolvieron a favor de lo que ya hacía el cliente; no cambian
el resultado, solo se documentan para evitar reinterpretaciones:

- **Mapeo de zonas SST** (dirimido por gradiente térmico latitudinal, shapefile + Excel mandan
  sobre el PDF): `SST_ANOM_Z1` = polígono **SACZ** (norte), `Z2` = **BRASIL** (centro),
  `Z3` = **ARGENTINA** (sur).
- **Umbrales de bloqueo** (manda el PDF del proyecto + el paper Tibaldi-Molteni 1990, **no**
  el Excel): Δlat = 6,5°; `GHGN=(Z_N−Z_C)/6,5`, `GHGS=(Z_C−Z_S)/6,5`; flag diario =
  `AND(GHGN>0, GHGS<−10 m/°lat)`; `BLOQUEO_*` = flag en **3 días consecutivos**. Además:
  **suavizado de 3 días** de la serie de altura antes de detectar y **media móvil de 5 días**
  en la climatología diaria (1980-2020). La rama de anomalía >50 m alimenta `Z_ANOM_MAX_*` y
  `AREA_PERC_ANOM_*` por separado (no entra en el AND binario).
  ⚠️ **Corrección (2026-06-24):** el Excel del cliente usaba `GHGS<−1`, que es **no canónico**
  (factor 10 respecto del valor estándar). El PDF del proyecto y el paper original coinciden en
  **−10 m/°lat**; se implementa ese. El `−1` infla la detección de bloqueos.
- **Ventanas trailing** validadas exactas contra el original: `AAO_AVE_Tm15` (media de N días
  incluyendo d0). MJO (`fase`, `amplitud`) reproduce 100%.

## Verificación contra los scripts R (recuperados 2026-06-24)

Aparecieron los tres scripts R del cliente y dos correos. Confirman y corrigen lo anterior:

**Sets de predictoras por modelo:**
- **Base (`Pronoseq_ppt30_t15.R`) y refactor (`_V4_1_1`)**: 30 predictoras = exactamente el bloque
  que el MVP produce **+ `HR_AVE_Tm5`**. NO usan `V850_T0`, `ADVEC_*`, ni inestabilidad.
- **V5 (`_V5.R`, el más reciente, 11-may-2026)**: 40 predictoras. Agrega sobre el base:
  - Interacciones (derivadas, triviales): `SEQ_CALOR = PPT_LE5_Tm20·N_TMAX_GE35_Tm20`,
    `SEQ_HUMEDAD = PPT_LE5_Tm20·HR_AVE_Tm5`, `CALOR_HUMEDAD = N_TMAX_GE35_Tm20·HR_AVE_Tm5`.
  - Inestabilidad 850-500 hPa: `T850_T500_AVE_Tm3`, `T850_T500_anom_Tm3`, `N_dias_T850_T500_GE30_Tm5`.
  - Humedad en altura: `HR500_AVE_Tm3`, `N_HR500_LE35_Tm5`.
  - Viento: `V850_AVE_Tm5` (media 5 días, **no** `V850_T0`).

**Qué cambia respecto de lo que ya hicimos:**
- ✅ `ADVEC_*` y `V850_T0`: ningún modelo los usa → descarte correcto y definitivo.
- ⚠️ `HR_AVE_Tm5`: lo usan los 3 modelos → es **requerida**, no descartable; pendiente solo su
  fuente reproducible (fase 2).
- 🆕 Para apuntar al modelo **V5** (dirección activa del cliente) faltan, además de HR:
  `V850_AVE_Tm5`, la familia de inestabilidad `T850_T500_*` (requiere T@850 y T@500 — el GFS config
  `500-tmp-rh` ya trae T@500 y RH@500; falta agregar T@850) y `HR500_*` (RH@500 ya disponible 2021+).
  Las 3 interacciones se derivan tras el join (cuando HR esté disponible).

**Contexto del cliente (correos):** V5 prioriza sensibilidad/HSS sobre especificidad; el objetivo
de interés es **detectar la transición sequía→húmedo** (eventos raros de alto impacto). Confirma que
HR/TMAX/PPT salen de imágenes que hay que recortar/derivar (= este pipeline), mientras los índices
globales (ENSO/AAO/MJO/SST) se descargan directos.

**Roadmap (fase 2):** sumar fuente de HR (ERA5), `V850_AVE_Tm5`, T@850 (nuevo config GFS/ERA5),
`HR500_*` y las interacciones `SEQ_*` para reproducir el set completo de V5; entonces el dataset
sirve para reentrenar tanto el modelo base como V5.

## Fase 2 de BLOQUEOS (1980-2020): cubierta con ERA5 z500 (2026-06-25)

La decisión 1 difería los bloqueos al tramo 2021+ porque GFS-S3 (fuente de z500) arranca en 2021.
Ese hueco ya tiene fuente reproducible: el descargador **`era5-download`** baja la altura
geopotencial a 500 hPa de ERA5 (1980-2020, mensual, GRIB; ver `era5_downloader/`). Con él, los
bloqueos Tibaldi-Molteni se calculan para los ~40 años completos. Pasos de integración en el
`dataset_builder`:

- **Reader `_read_era5_z500`** (nuevo): abre el GRIB de ERA5 con `cfgrib`. El campo viene como
  geopotencial `z` (m²/s²); se convierte a altura geopotencial en metros dividiendo por
  `GRAVITY` (9,80665) — la misma magnitud que entrega GFS (`HGT`), de modo que ambas fuentes
  quedan homogéneas en metros antes de cualquier cálculo.
- **Concatenación GFS + ERA5 en `_open_z500_cube`**: el cubo de z500 se arma uniendo ERA5
  (1980-2020) y GFS (2021+) sobre el eje temporal. ERA5 (área Sudamérica, 0.25°) y GFS 0.25°
  comparten resolución; alinear la grilla/recorte antes del `concat`.
- **Regenerar el cache `z500_clim_doy.nc`**: la climatología diaria de z500 (media móvil de 5 días,
  1980-2020) está cacheada y se calculó con la cobertura previa. Con ERA5 cubriendo todo el período
  base hay que **recalcularla y reescribir el cache**; las anomalías y los `Z_ANOM_MAX_*` /
  `AREA_PERC_ANOM_*` dependen de ella.
- **Verificación del empalme 2020/2021** (ERA5 → GFS): comparar la **media de área del Z500** de
  diciembre-2020 (ERA5) contra enero-2021 (GFS) y la **tasa de bloqueos** a ambos lados del corte.
  No se espera continuidad exacta (son modelos distintos), pero el escalón de modelo queda mitigado
  porque (a) el índice usa **gradientes meridionales** (`GHGN`/`GHGS`), no el valor absoluto, y
  (b) los `Z_ANOM_*` trabajan sobre **anomalías** respecto de la climatología recalculada. Si la
  tasa de bloqueos difiere de forma marcada en el corte, revisar la alineación de grilla y el cache.

El resto del roadmap V5 (`T850_T500`, `HR500`, `V850_AVE_Tm5`, `HR`) sigue pendiente: requiere
variables ERA5 adicionales (T/RH/V850) que aún no tienen descargador.

## Precipitación: GIS líquido + relleno ERA5-Land pre-IMERG (2026-06-25)

`PPT_mm` se arma con `sources.read_ppt_pico`, que empalma dos fuentes en la frontera
**2000-06-01**:

- **GPM IMERG GeoTIFF GIS** (≥ 2000-06): `gpm-download` baja el producto GIS diario y
  extrae el raster de lluvia **líquida** `.liquid.tif` directo, que es lo que pide el
  cliente. El cliente confirmó que el GIS de jsimpson anda bien y trae datos **hasta hoy**
  vía `nrt-late` (`https://jsimpsonhttps.pps.eosdis.nasa.gov/imerg/gis/{YYYY}/{MM}/`), así que
  se descartó la migración a HDF5 (que derivaba el líquido como `precipitation × PLP/100`).
  El raster crudo es uint16 en décimas de mm (sentinel `GPM_FILL=29999`, escala
  `GPM_SCALE=10`). La métrica espacial es **media de área** (decisión 4), ponderada por
  `cos φ` sobre la caja Pico. En el centro de Argentina líquido ≈ total.
- **ERA5-Land** (1982 → 2000-06): IMERG arranca recién en 2000-06, así que el tramo previo
  se rellena con `era5land-download` (`total_precipitation`, 0.1°, vía CDS). Total diario en
  mm (m × 1000), con el corrimiento de un día por la acumulación 00 UTC (ver `era5land_downloader`).
  Para arrancar alcanza con el último mes o dos de GPM; el cliente provee los datos antiguos
  para indicadores y valores medios.

**Empalme y caveats.** Las dos fuentes tienen origen distinto (satélite+gauge vs reanálisis),
así que hay una **discontinuidad de sesgo** en 2000-06. No hay solape directo, por lo que la
corrección de sesgo correcta (mapeo de cuantiles del acumulado 15-d, entrenado en un período
posterior común) queda **pendiente** como paso posterior; por ahora se concatena crudo. La
**procedencia es derivable de la fecha** (`< 2000-06-01` → ERA5-Land), así que **no se agrega
una columna de origen**: meter un flag string rompería el contrato de 52→39 columnas y el
entrenamiento por exclusión de los notebooks. Anotado para validar contra estaciones INTA.

## Aclaraciones de la auditoría de correctitud (2026-06-24)

Una auditoría (12 features, código vs Excel/PDF/R) confirmó la sustancia metodológica. Notas que
cierran las divergencias intencionales detectadas:

- **`Z_ANOM_MAX_*` es por sector (4 columnas), no por celda.** El PDF describe "valor máximo por
  caja" (12 celdas), pero el **dataset PICO tiene solo 4 columnas** `Z_ANOM_MAX_{WEST,CENTRAL,EAST,EE}`
  (mientras `AREA_PERC_ANOM_*` sí tiene 12). Por eso se toma el **máximo sobre todo el sector**
  (las 3 bandas) → 4 valores, fiel al contrato de 52 columnas. No es un error: ampliar a 12 rompería
  el esquema.
- **`AREA_PERC_ANOM_*`**: el % se calcula sobre los **píxeles finitos del día** con anomalía > 50 m,
  a granularidad **celda** (12 celdas). Difiere del Excel (que normaliza por el máximo histórico de
  píxeles), pero sigue el criterio del PDF y produce un % comparable en el tiempo.
- **Target y bins `_T15`**: todos usan ventana futura **`[d0+1..d0+15]`** (exclude-d0). El Excel
  original usaba exclude-d0 para el target `PPT_GE30` e include-d0 para los otros bins; se unificó a
  exclude-d0 (coherente, asumiendo reentrenamiento). `forward_sum` reproduce la columna del Excel al
  ~99,98 %.
- **`ENSO1_2_ANOM_Tm7`**: lag nominal de 7 días sobre la serie semanal (fecha centrada en miércoles).
  El borde difiere ~1 día respecto del Excel del cliente (que cambia de valor el martes); el impacto
  es marginal (MAE ~0,22 sea con lag 6 o 7) y queda dominado por el sesgo de base climatológica del
  ENSO. Se mantiene `ENSO_LAG=7` por fidelidad al nombre `Tm7`.

Correcciones aplicadas tras la auditoría: `PPT_LE5_Tm20` queda **NaN** en el warm-up (primeros 19
días) en vez de `0`; `schema.py` separa `REQUIRED_PENDING = {HR_AVE_Tm5}` (requerida, fase 2) de los
descartes permanentes (V850/ADVEC/GPCC/fcast/c).

## Implicancia principal

El dataset resultante **diverge del `PRONOSEQ_dataset_PICO.csv` original** (menos columnas + target
y umbrales redefinidos). En consecuencia, **el modelo IS15d debe reentrenarse** sobre el dataset
nuevo; no se reutilizan los `.joblib` existentes. La salida se nombra `PRONOSEQ_dataset.csv` (sin
`_PICO`) para no pisar la referencia histórica.

## Pendiente de confirmar con el cliente Vázquez (no bloquea el MVP)

1. Fuente GPCC usada para 1982-2012 y período de acumulación del "SPI-15d" (para reincorporar
   `GPCC_DI_T0` en fase 2).
2. Base climatológica del ENSO Niño 1+2 (el archivo público base 1991-2020 da un sesgo de ±0,4
   respecto del original).
3. Aceptación explícita de la divergencia por "semántica limpia" (implica reentrenar).
