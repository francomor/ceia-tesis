"""Readers for the non-grid raw sources: climate indices, CPC tmax point and GPM
precipitation over the Pico region.

Grid-heavy sources (OISST, GFS z500) have their own modules (``sst``, ``blocking``).
Each reader returns a pandas object on a daily (or weekly, for ENSO) DatetimeIndex.
The index parsers mirror ``notebooks/04_lectura_datos_crudos.ipynb``.
"""

from __future__ import annotations

import re
import warnings
from pathlib import Path

import pandas as pd
import rioxarray  # noqa: F401  (registers the rasterio engine)
import xarray as xr

from . import config


class DataSkipWarning(UserWarning):
    """A raw file was skipped because it could not be read (truncated / mid-download).

    Its own category so callers can surface it even while silencing other warnings:
    ``warnings.filterwarnings("always", category=DataSkipWarning)``.
    """


# --- Climate indices (data/indices) -------------------------------------------------

def read_aao() -> pd.Series:
    """Daily AAO (CDAS). CSV with ``year,month,day,aao_index_cdas``."""
    f = next(config.RAW["indices"].glob("norm.daily.aao*.csv"))
    d = pd.read_csv(f)
    d["date"] = pd.to_datetime(d[["year", "month", "day"]], errors="coerce")
    return d.dropna(subset=["date"]).set_index("date")["aao_index_cdas"].sort_index()


def read_enso_nino12() -> pd.Series:
    """Weekly Niño 1+2 SSTA. Fixed-width ``rel_wksst*.txt`` (week-centred date)."""
    f = next(config.RAW["indices"].glob("rel_wksst*.txt"))
    d = pd.read_csv(f, sep=r"\s+", skiprows=4,
                    names=["week", "nino12", "nino3", "nino34", "nino4"])
    d["date"] = pd.to_datetime(d["week"], format="%d%b%Y", errors="coerce")
    return d.dropna(subset=["date"]).set_index("date")["nino12"].sort_index()


def read_mjo() -> pd.DataFrame:
    """Daily MJO RMM (BoM). Whitespace, 2 header rows, NA ``1.E36``/``999``."""
    f = next(config.RAW["indices"].glob("rmm.*.txt"))
    d = pd.read_csv(f, sep=r"\s+", skiprows=2,
                    names=["year", "month", "day", "RMM1", "RMM2", "phase",
                           "amplitude", "src"],
                    na_values=["1.E36", "999"])
    d["date"] = pd.to_datetime(d[["year", "month", "day"]], errors="coerce")
    return d.dropna(subset=["date"]).set_index("date")[["RMM1", "RMM2", "phase",
                                                         "amplitude"]].sort_index()


# --- CPC tmax (data/tmax/tmax.YYYY.nc), point at General Pico ------------------------

def _to_0360(lon: float) -> float:
    """Convert a longitude from the -180..180 convention to 0..360.

    Longitude has two conventions: -180..180 (west negative, e.g. Pico = -63.76) and
    0..360 (all positive, Pico = 296.24). The CPC tmax NetCDF is on a 0..360 grid, so a
    -180..180 value would not match any coordinate. ``lon % 360`` maps -63.76 -> 296.24
    and leaves an already-0..360 value unchanged. (SST/wind do the inverse,
    ``((lon+180)%360)-180``, because polygon clipping is done in -180..180.)
    """
    return lon % 360


def read_tmax_pico() -> pd.Series:
    """Daily TMAX (degC) at the General Pico grid point across all CPC year files.

    Sequential on purpose: there are only ~46 year-files and the netCDF point read holds
    the GIL, so neither a process pool (spawn/import overhead) nor threads gave any
    speed-up (measured slower / equal) — unlike the SST/GFS readers with thousands of
    files. Files that fail to open (a download in progress leaves a truncated/corrupt
    NetCDF -> "HDF error") are skipped with a ``DataSkipWarning`` instead of crashing.
    """
    lon = _to_0360(config.PICO_POINT["lon"])
    lat = config.PICO_POINT["lat"]
    parts: list[pd.Series] = []
    for f in sorted(config.RAW["tmax"].glob("tmax.*.nc")):
        try:
            with xr.open_dataset(f) as ds:
                s = ds["tmax"].sel(lat=lat, lon=lon, method="nearest").to_series()
            s.index = pd.to_datetime(s.index)
            parts.append(s)
        except (OSError, ValueError, KeyError) as e:  # truncated/corrupt or mid-download
            warnings.warn(f"tmax: salteando archivo ilegible {f.name}: {type(e).__name__}",
                          DataSkipWarning, stacklevel=2)
    if not parts:
        return pd.Series(dtype="float64")
    return pd.concat(parts).sort_index().dropna()


# --- GPM IMERG precipitation (data/gpm/*.liquid.tif), Pico-box area mean -------------

def read_gpm_pico() -> pd.Series:
    """Daily PPT (mm) as the area mean over the Pico KMZ box, from the liquid rasters.

    A raster still being downloaded can be truncated; such files are skipped with a
    ``DataSkipWarning`` instead of crashing the read.
    """
    box = config.PICO_BOX
    rows: dict[pd.Timestamp, float] = {}
    for f in sorted(config.RAW["gpm"].glob("*.liquid.tif")):
        date = _date_from_name(f)
        if date is None:
            continue
        try:
            r = rioxarray.open_rasterio(f).squeeze()
            r = r.where(r != config.GPM_FILL) / config.GPM_SCALE  # mask sentinel, scale to mm
            sub = r.sel(x=slice(box["lon_min"], box["lon_max"]),
                        y=slice(box["lat_max"], box["lat_min"]))  # y descending
            rows[date] = float(sub.mean())
        except (OSError, ValueError, RuntimeError) as e:  # truncated/corrupt or mid-download
            warnings.warn(f"gpm: salteando raster ilegible {f.name}: {type(e).__name__}",
                          DataSkipWarning, stacklevel=2)
    return pd.Series(rows).sort_index()


def _date_from_name(path: Path) -> pd.Timestamp | None:
    m = re.search(r"(\d{8})", path.name)
    return pd.to_datetime(m.group(1), format="%Y%m%d") if m else None
