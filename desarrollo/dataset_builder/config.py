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
TMAX_RUN = 5           # TMAX_5d_GE35_* : run length of hot days
ENSO_LAG = 7           # ENSO1_2_ANOM_Tm7

# --- Thresholds (clean semantics; see DECISIONES.md) ---
TMAX_HOT_C = 35.0      # >= 35 C (clean, not the Excel ">34")
PPT_DRY_MM = 5.0       # prior-drought accumulation threshold
PPT_TARGET_MM = 30.0   # IS15d target threshold
PPT_BINS_MM = {"LE15": 15.0, "GE30": 30.0, "GE60": 60.0, "GE80": 80.0}

# --- Blocking (Tibaldi-Molteni adapted to SH) ---
# Thresholds follow the project PDF (1_PRONOSEQ_Proyecto final V2.0) and the original
# Tibaldi & Molteni (1990) paper, NOT the client's Excel: the Excel used gCS < -1, but
# both the spec and the canonical paper use -10 m/deg lat (the -1 is non-canonical).
TIBALDI_DLAT = 6.5      # deg latitude between N/C/S band centres (phi0-phiS = phiN-phi0)
TIBALDI_GNC_MIN = 0.0   # GHGN = (Z_N - Z_C)/dlat must be > this  (gradient reversal)
TIBALDI_GCS_MAX = -10.0 # GHGS = (Z_C - Z_S)/dlat must be < this  (m/deg lat; canonical TM)
BLOCK_SMOOTH_DAYS = 3   # 3-day moving average of the Z series BEFORE detection (PDF)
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

# --- Climatology reference period (explicit, not auto-shifting) ---
CLIM_REF = (1991, 2020)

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
