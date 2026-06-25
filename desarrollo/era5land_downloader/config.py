"""Dataset, request constants and defaults for the ERA5-Land precipitation downloader.

Downloads ERA5-Land ``total_precipitation`` (``reanalysis-era5-land``, 0.1°) over a
central-Argentina window, one NetCDF per month, only the 00:00 UTC step of each day.
ERA5-Land precipitation accumulates from 00 UTC and resets each day, so the value at a
day's 00:00 step is the accumulated total of the *previous* day; the downstream reader
assigns it accordingly (shift by one day). Units are metres (x1000 = mm).

The hourly ``reanalysis-era5-land`` dataset is used on purpose: the "daily statistics"
derived product omits the accumulated variables (precipitation, runoff).
"""

from __future__ import annotations

import os
from pathlib import Path

# CDS dataset and request fields.
DATASET = "reanalysis-era5-land"
VARIABLE = "total_precipitation"

# Recorte centro de Argentina [N, W, S, E]: ventana generosa alrededor de la caja Pico
# (lon -65.9..-61.9 / lat -36.8..-34.1) usada por el dataset_builder.
ERA5LAND_AREA = [-30, -70, -40, -58]

# Solo el paso 00:00 UTC: el total diario del día D es el valor en (D+1) 00:00 (la
# precipitación de ERA5-Land se acumula desde 00 UTC y se reinicia cada día). El lector
# del dataset_builder corre la serie un día hacia atrás.
ERA5LAND_TIME = "00:00"

# NetCDF (recomendado para ERA5-Land; el .nc se lee con xarray aguas abajo).
DATA_FORMAT = "netcdf"
DOWNLOAD_FORMAT = "unarchived"

# Tramo histórico que cubre el hueco previo a IMERG (que arranca 2000-06).
ERA5LAND_MIN_YEAR = 1982
ERA5LAND_MAX_YEAR = 2000

# La cola del CDS penaliza muchos requests simultáneos; default bajo.
DEFAULT_CONCURRENCY = 2
DEFAULT_OUT = "data/era5land"

CDSAPIRC = Path.home() / ".cdsapirc"


def credentials_present() -> bool:
    """True if CDS credentials are available (``~/.cdsapirc`` or env vars)."""
    if CDSAPIRC.exists():
        return True
    return bool(os.environ.get("CDSAPI_URL") and os.environ.get("CDSAPI_KEY"))
