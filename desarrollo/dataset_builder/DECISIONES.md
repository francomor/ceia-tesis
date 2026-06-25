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
- **Umbrales de bloqueo**: Δlat = 6,5°; `GHGN=(Z_N−Z_C)/6,5`, `GHGS=(Z_C−Z_S)/6,5`; flag
  diario = `AND(GHGN>0, GHGS<−1 m/°lat)`; `BLOQUEO_*` = flag en **3 días consecutivos**.
  **Sin suavizado** de la serie de altura antes de detectar (el Excel opera sobre Z500 diario
  crudo; ver corrección 2026-06-25 abajo) y **media móvil de 5 días** en la climatología diaria
  (1980-2020). La rama de anomalía >50 m alimenta `Z_ANOM_MAX_*` y `AREA_PERC_ANOM_*` por
  separado (no entra en el AND binario).
  ⚠️ **Corrección (2026-06-25, auditoría de bloqueos): se saca el suavizado de 3 días
  (`BLOCK_SMOOTH_DAYS` 3→1).** El Excel del cliente NO suaviza: las columnas de Z500 por bloque
  son valores diarios crudos pegados (no fórmulas de media móvil). El MA-3d previo aplanaba la
  cola del gradiente y apagaba los eventos marginales (WEST: p1 de `GHGS` −2,24 crudo → +0,01
  suavizado; días `GHGS<−1` 36→12; `BLOQUEO_WEST` 1→0). `BLOQUEO_*` son eventos raros (WEST
  ~0,36/año): los conteos del builder (5,5 años GFS, 2021+) NO son comparables con los totales
  del Excel/PICO (44 años); recortar el Excel a 2021-2023 da 2/3/7/4, mismo orden que el builder.
  ⚠️ **Corrección (2026-06-25): manda el Excel del cliente (`GHGS<−1`), no `−10`.** Una
  versión previa cambió el umbral a `−10 m/°lat` creyendo que el `−1` era "no canónico
  (factor 10)" y que el PDF y el paper Tibaldi-Molteni coincidían en `−10`. **Ambas premisas
  eran falsas:** (1) el PDF del proyecto fija `Gth = 0 m/°lat`, no `−10`; (2) el `−10` del
  paper TM (1990) aplica al gradiente de **alta latitud del HN** (span 20°, bandas 40/60/80N),
  no a un gradiente subtropical de span 6,5°. En el subtrópico del HS la altura cae hacia el
  polo, así que `GHGS` es climatológicamente **positivo** (media ~+13, mín −12/−16, p1 ~−1,5/−3
  m/°lat); exigir `<−10` **degenera las 4 columnas `BLOQUEO_*` a 0** en todo el dataset. El `−1`
  del cliente es su calibración regional, no un error de unidades: reproduce `PRONOSEQ_dataset_PICO.csv`
  (WEST/CENTRAL/EAST/EE = 16/11/35/24 vs 15/11/35/22). Se revierte a `−1`. (`Gth=0` daría ~2× la
  tasa de PICO; se prefiere `−1` por fidelidad al histórico contra el que entrenan los 3 modelos R.)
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

## Precipitación: GIS líquido GPM IMERG (2026-06-25)

`PPT_mm` se arma con `sources.read_gpm_pico`: **GPM IMERG GeoTIFF GIS** (≥ 2000-06).
`gpm-download` baja el producto GIS diario y extrae el raster de lluvia **líquida**
`.liquid.tif` directo, que es lo que pide el cliente. El cliente confirmó que el GIS de
jsimpson anda bien y trae datos **hasta hoy** vía `nrt-late`
(`https://jsimpsonhttps.pps.eosdis.nasa.gov/imerg/gis/{YYYY}/{MM}/`), así que se descartó la
migración a HDF5 (que derivaba el líquido como `precipitation × PLP/100`). El raster crudo es
uint16 en décimas de mm (sentinel `GPM_FILL=29999`, escala `GPM_SCALE=10`); la métrica espacial
es **media de área** sobre la caja Pico (decisión 4). En el centro de Argentina líquido ≈ total.

Para arrancar alcanza con el último mes o dos de GPM (`config.BUILD_LOOKBACK_MONTHS`, ver más
abajo). El histórico previo (para indicadores y valores medios) lo provee el cliente; el relleno
de precipitación pre-IMERG con reanálisis queda como opción de fase 2, **no implementado** en el
`dataset_builder`.

## Ventana de salida del CSV: `BUILD_LOOKBACK_MONTHS` (2026-06-25)

Las features se calculan siempre sobre el span completo disponible (las ventanas móviles necesitan
calentar), pero las filas **anteriores al cutoff** se descartan antes de escribir el CSV, así la
salida queda acotada a la ventana reciente y no se llena de filas viejas vacías mientras falta el
histórico. Config en `config.py`: `BUILD_MIN_DATE` (cutoff explícito `YYYY-MM-DD`, tiene
prioridad) o `BUILD_LOOKBACK_MONTHS` (rolling = hoy − N meses, default **6**); ambos `None` =
conservar todo. El recorte vive en `build._assemble` (después de calcular) y en `build._persist`
(para que un merge no resucite filas viejas).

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
- **Target y bins `_T15`**: ⚠️ **Corrección (2026-06-25, auditoría de variables): se replican las DOS
  ventanas del cliente, no se unifican.** El target `PPT_GE30_T15` usa exclude-d0 **`[d0+1..d0+15]`**
  (`forward_sum`); los bins `PPT_LE15/GT15/GE60/GE80_T15` y `TMAX_5d_GE35_T15` usan include-d0
  **`[d0..d0+14]`** (`forward_sum_incl`/`forward_count_ge_incl`), tal como el Excel (`PPT_mmT15` y
  `=COUNTIF(B[d]:B[d+14],...)`). La versión previa unificaba todo a exclude-d0 "asumiendo
  reentrenamiento", pero eso corría los 4 bins 1 día (374-614 filas/bin cambiaban de clase, 96-97 %
  de coincidencia) sin ser inocuo. Con las dos ventanas: target 99,98 % y bins ~100 % vs el Excel.
  ⚠️ **Corrección (2026-06-25):** la cifra "~99,98 %" se atribuía erróneamente a una comparación
  contra `PRONOSEQ_dataset_PICO.csv`. La columna `PPT_mm` de PICO **no es lluvia diaria** sino la
  **acumulación forward de 15 días** (media 33,8 mm, valores repetidos en días sucesivos), así que el
  target del Excel se reproduce *same-row* (`PPT_GE30 = PPT_mm≥30` al 95,58 %; los bins LE15/GT15/GE60/GE80
  al 100 %), **no** vía `forward_sum` sobre el `PPT_mm` de PICO. El target del builder sí es 100 %
  consistente con su propia definición (`forward_sum(PPT_diaria,15)≥30`, n=2352). La cifra 99,98 %, si
  proviene del `.xlsx` crudo del cliente (con PPT diaria), queda pendiente de adjuntar como evidencia.
- **`TMAX_5d_GE35_T15`**: ⚠️ **Corrección (2026-06-25):** se redefine como **conteo de días con
  `TMAX≥35` en la ventana futura `[d0+1..d0+15]` ≥ 5** (def. del cliente), no como una **racha de 5
  días consecutivos**. La versión previa (`has_forward_run_ge`) exigía corrida consecutiva y casi nunca
  se activaba → `TMAX_5d_GE35_T15` y la interacción `TMAX_5d_GE35_X_PPT_LE5_T15` salían ~todo 0. Ahora
  `forward_count_ge_incl(tmax,15,35)≥TMAX_RUN` (helper en `local.py`, **include-d0** `[d0..d0+14]` como
  el Excel, `=COUNTIF(B[d]:B[d+14],">34")`; reproduce la columna del cliente al 100 %).
- **`ENSO1_2_ANOM_Tm7`**: ⚠️ **Corrección (2026-06-25):** el lag real del cliente es **6 días**, no 7
  (`Tm7` es un misnomer suyo); se fija `ENSO_LAG=6`. Con lag 6 + la base climatológica del cliente la
  columna reproduce PICO al 100 % (lag 7 → 87,7 %). La nota previa afirmaba "MAE ~0,22 sea con lag 6 o 7":
  **es falsa** — la fidelidad numérica depende del lag. La discrepancia residual (12,1 % de filas iguales
  con la fuente pública CPC) está dominada por la **base climatológica** del Niño 1+2 (CPC 1991-2020 vs la
  base más antigua del cliente: deriva +0,29 en los 1980 → −0,34 en los 2020); confirmar la base con el
  cliente (pendiente, ver abajo). La zona es Niño 1+2 (no 3.4), correcta.
- **`SST_ANOM_Z*`**: ⚠️ **Corrección (2026-06-25):** la climatología mensual usa **toda la serie
  disponible** (criterio del cliente en `SST AS daily.xlsx`), **no** la ventana `1991-2020`. Forzar
  1991-2020 introducía un sesgo no documentado (MAE 0,34 °C en Z3). Config nuevo `SST_CLIM_REF=None` en
  `config.py` (separado de `CLIM_REF`, que sigue en 1991-2020 para otros usos).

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
