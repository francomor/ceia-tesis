"""Constants for the PRONOSEQ dataset builder: paths, zones, windows, thresholds.

Geographic constants come from the client's vector files (``docs/Areas ...``) and the
``Random Forest Pico.kmz`` region; numeric windows/thresholds come from the client's
Excel workbooks (authoritative, see ``DECISIONES.md``).
"""

from __future__ import annotations

from pathlib import Path

# --- Paths ---
_PKG = Path(__file__).resolve().parent
DEV_ROOT = _PKG.parent                 # desarrollo/
DATA = DEV_ROOT / "data"               # raw downloads + curated output
ZONES = _PKG / "zones"                 # vector zone files vendored into the package

RAW = {
    "gfs": DATA / "gfs",
    "gpm": DATA / "gpm",
    "sst": DATA / "sst",
    "tmax": DATA / "tmax",
    "indices": DATA / "indices",
}
CACHE = DATA / "cache"
OUT_CSV = DATA / "curado" / "PRONOSEQ_dataset.csv"   # new name, does not clobber PICO
PICO_CSV = DATA / "curado" / "PRONOSEQ_dataset_PICO.csv"  # relleno histórico pre-2021

# Vector zone files (WGS84), copied from docs/ into the package so the builder is
# self-contained (see DECISIONES.md): SST zones (SACZ/BRASIL/ARGENTINA) and the
# 4x3 blocking grid.
SST_SHP = ZONES / "sst_zones.shp"
BLOCK_SHP = ZONES / "blocking_zones.shp"

# --- Study region (target / local features) ---
# "Random Forest Pico" polygon from the KMZ (lon/lat, WGS84).
PICO_BOX = {"lon_min": -65.9, "lon_max": -61.9, "lat_min": -36.8, "lat_max": -34.1}
# General Pico point (fallback / station reference).
PICO_POINT = {"lon": -63.7568, "lat": -35.6566}

# --- SST zones: column -> polygon Name in SST_SHP (mapping fixed in DECISIONES.md) ---
SST_ZONES: dict[str, str] = {
    "SST_ANOM_Z1_T0": "SACZ",       # north  (lon -40/-30, lat -20/-10)
    "SST_ANOM_Z2_T0": "BRASIL",     # centre (lon -45/-30, lat -35/-20)
    "SST_ANOM_Z3_T0": "ARGENTINA",  # south  (lon -61/-45, lat -40/-30)
}

# --- Blocking grid: 4 longitude sectors x 3 latitude bands (12 sub-blocks) ---
# Longitude sector edges (deg E, negative = W).
BLOCK_LON: dict[str, tuple[float, float]] = {
    "WEST": (-75.0, -65.0),
    "CENTRAL": (-65.0, -55.0),
    "EAST": (-55.0, -45.0),
    "EE": (-45.0, -35.0),
}
# Latitude band edges (deg N, negative = S); contiguous N/C/S.
BLOCK_LAT: dict[str, tuple[float, float]] = {
    "N": (-26.667, -20.0),
    "C": (-33.333, -26.667),
    "S": (-40.0, -33.333),
}
BLOCK_SECTORS: tuple[str, ...] = ("WEST", "CENTRAL", "EAST", "EE")
BLOCK_BANDS: tuple[str, ...] = ("N", "C", "S")

# --- Temporal windows (days) ---
LOOKBACK = 20          # longest trailing window (PPT_LE5_Tm20, N_TMAX_GE35_Tm20)
LOOKAHEAD = 15         # target accumulation window
HR_WINDOW = 5          # HR_AVE_Tm5
AAO_WINDOW = 15        # AAO_AVE_Tm15
TMAX_WINDOW = 20       # N_TMAX_GE35_Tm20
PPT_DRY_WINDOW = 20    # PPT_LE5_Tm20
TMAX_RUN = 5           # TMAX_5d_GE35_* : >= 5 días calientes (TMAX>=35) en la ventana
                       # futura de 15 días (conteo, def. del cliente; no racha consecutiva)
ENSO_LAG = 6           # ENSO1_2_ANOM_Tm7 (lag real del cliente = 6 días; "Tm7" es un
                       # misnomer suyo. Con lag 6 + base climatológica del cliente la
                       # columna reproduce PICO.csv al 100%; con lag 7 baja a 87,7%.)

# --- Thresholds (clean semantics; see DECISIONES.md) ---
TMAX_HOT_C = 35.0      # >= 35 C (clean, not the Excel ">34")
PPT_DRY_MM = 5.0       # prior-drought accumulation threshold
PPT_TARGET_MM = 30.0   # IS15d target threshold
PPT_BINS_MM = {"LE15": 15.0, "GE30": 30.0, "GE60": 60.0, "GE80": 80.0}

# --- Blocking (Tibaldi-Molteni adapted to SH) ---
# Threshold GHGS < -1 m/deg lat: the client's regional calibration (Excel
# "Bloqueo subtropical daily_calculo.xlsx", celda BLx =IF(AND((Z_N-Z_C)/6.5>0,
# (Z_C-Z_S)/6.5<-1),1,0)), which reproduces PRONOSEQ_dataset_PICO.csv (WEST/CENTRAL/
# EAST/EE = 16/11/35/24 vs 15/11/35/22). It is NOT a non-canonical "factor 10" error:
# in the SH subtropics (20-40S, dlat 6.5) the geopotential height drops poleward, so
# GHGS=(Z_C-Z_S)/6.5 is climatologically POSITIVE (mean ~+13, min -12/-16, p1 ~-1.5/-3
# m/deg lat). The project PDF is self-contradictory: its condition-2 FORMULA reads
# GHGS < -10 m/deg lat (the TM-1990 value, calibrated for HN high latitudes, bands
# 40/60/80N span 20 deg), while its "Variables/derivadas" bullet gives Gth=0 (GHGS<0,
# ~2x the PICO rate). The -10 is unreachable in the SH subtropics -> it degenerates every
# BLOQUEO_* to 0. -1 (client Excel) is preferred for fidelity to the historical dataset
# the 3 R models train on.
TIBALDI_DLAT = 6.5      # deg latitude between N/C/S band centres (phi0-phiS = phiN-phi0)
TIBALDI_GNC_MIN = 0.0   # GHGN = (Z_N - Z_C)/dlat must be > this  (gradient reversal)
TIBALDI_GCS_MAX = -1.0  # GHGS = (Z_C - Z_S)/dlat must be < this  (m/deg lat; client Excel)
BLOCK_SMOOTH_DAYS = 1   # sin suavizado previo a la detección: el Excel del cliente
                        # ("Bloqueo subtropical daily_calculo.xlsx") opera sobre Z500 diario
                        # CRUDO (columnas pegadas, sin fórmula de MA). Una versión previa usaba
                        # 3 (atribuido al PDF), pero el suavizado aplanaba la cola del gradiente y
                        # apagaba justo los eventos marginales: WEST p1 de GHGS −2,24 (crudo) →
                        # +0,01 (suavizado), días GHGS<−1 36→12, BLOQUEO_WEST 1→0. 1 = identidad
                        # (rolling(1) no toca la serie) → replica el cálculo autoritativo del cliente.
BLOCK_PERSIST = 3       # consecutive days with the daily flag -> BLOQUEO_*
CLIM_SMOOTH_DAYS = 5    # 5-day moving average of the daily climatology (PDF, avoid jumps)
BLOCK_CLIM_REF = (1980, 2020)  # reference window for the Z500 daily climatology (PDF)
Z_ANOM_MM = 50.0        # geopotential-height anomaly threshold (m) for area/max branch
GRAVITY = 9.80665       # m/s^2 (geopotential -> geopotential metres, if ever needed)

# --- GPM raster (data/gpm/*.liquid.tif) ---
# GPM IMERG GIS liquid GeoTIFF: liquid precipitation, raw uint16 in tenths of a mm.
# Mask the sentinel, divide by the scale to get mm.
GPM_FILL = 29999       # no-data sentinel in the raw uint16 raster (mm x 10)
GPM_SCALE = 10.0       # raw / 10 = mm

# --- GPM bias correction (Echevarria et al. 2025, docs/VOL50__Echevarria_et_al.pdf) ---
# El cliente pide GPM corregido, no crudo. El paper ajusta una regresión MENSUAL
# satélite-vs-estación GPM_m = a + b*obs_m (validación 2020-2025, Tabla I / Fig 3C,
# provincial: pendiente 0.80, intercepto 13.26, R2=0.69). Se invierte para estimar el
# observado: obs_m = (GPM_m - a)/b. Se elige el coeficiente provincial sobre el regional
# Este (0.85/14, R2=0.74) porque el target del proyecto ("centro de Argentina") abarca
# más que la subregión Este y el RMSE está empatado (27.5 vs 28.2).
# Reconciliación mensual->diario: si GPM_d = alpha + b*obs_d, sumando N días del mes
# a = N*alpha => intercepto diario alpha = a/N, pendiente igual. La corrección diaria es
# entonces PPT_corr_d = max(0, (GPM_d - a/N)/b) con N = días/mes promedio; la suma de los
# diarios reproduce el ajuste mensual y sirve para los acumulados de 15 d / 20 d.
GPM_FIT_A = 13.26          # intercepto mensual (mm) — Echevarria provincial val
GPM_FIT_B = 0.80           # pendiente — Echevarria provincial val
GPM_DAYS_PER_MONTH = 30.44  # 365.25/12, para escalar el intercepto mensual a diario

# --- Climatology reference period (explicit, not auto-shifting) ---
CLIM_REF = (1991, 2020)
# SST usa climatología mensual sobre TODA la serie disponible (criterio del cliente en
# "SST AS daily.xlsx"), NO la ventana 1991-2020. Forzar 1991-2020 introduce un sesgo no
# documentado (MAE 0,34 °C en Z3). None = todos los años.
SST_CLIM_REF: tuple[int, int] | None = None

# --- Coverage limits ---
GFS_MIN_YEAR = 2021    # GFS-S3 historical limit; blocking/V850 start here in the MVP
DATA_MIN_DATE = "1982-01-15"  # first day of the reference dataset

# --- Output row window (which rows reach the final CSV) ---
# Features are always computed over the full available span (rolling windows warm up),
# but rows older than the cutoff are dropped before writing so the CSV keeps only the
# recent window. While the older history is not loaded yet (the client provides it later),
# this avoids a CSV padded with empty old rows.
#   BUILD_MIN_DATE   explicit cutoff "YYYY-MM-DD"; takes precedence when set.
#   BUILD_LOOKBACK_MONTHS  rolling cutoff = today - N months when BUILD_MIN_DATE is None.
#   Set both to None to keep every row.
# Cutoff fijo en 2021-01-01: es donde arranca GFS (z500/bloqueos), o sea la primera fecha
# con el set de features completo. Antes de 2021 los bloqueos quedan NaN.
BUILD_MIN_DATE: str | None = "2021-01-01"
BUILD_LOOKBACK_MONTHS: int | None = None
