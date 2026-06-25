"""Dataset, request constants and defaults for the ERA5 z500 downloader.

ERA5 = ECMWF reanalysis. Here only the historical geopotential height at 500 hPa
(z500, ``geopotential`` / level 500) is downloaded, pre-2021, in GRIB. NetCDF is
flagged "Experimental" on the CDS, so GRIB is used (``data_format="grib"``,
``download_format="unarchived"``). One file per month over a South America window.
"""

from __future__ import annotations

import os
from pathlib import Path

# CDS dataset and request fields.
DATASET = "reanalysis-era5-pressure-levels"
VARIABLE = "geopotential"
PRESSURE_LEVEL = "500"

# Recorte Sudamérica [N, W, S, E]: cubre el dominio de bloqueos + la estación Pico.
ERA5_AREA = [-15, -80, -45, -30]

ERA5_TIME = "00:00"

DATA_FORMAT = "grib"
DOWNLOAD_FORMAT = "unarchived"

# Tramo histórico recomendado (pre-2021; 2021+ ya lo cubre GFS).
ERA5_MIN_YEAR = 1980
ERA5_MAX_YEAR = 2020

# La cola del CDS penaliza muchos requests simultáneos; default bajo.
DEFAULT_CONCURRENCY = 2
DEFAULT_OUT = "data/era5"

CDSAPIRC = Path.home() / ".cdsapirc"


def credentials_present() -> bool:
    """True if CDS credentials are available (``~/.cdsapirc`` or env vars)."""
    if CDSAPIRC.exists():
        return True
    return bool(os.environ.get("CDSAPI_URL") and os.environ.get("CDSAPI_KEY"))
