"""Readers for the raw sources consumed as point/area series: climate indices, CPC tmax
point, GPM precipitation and GFS RH@1000 over the Pico region.

The other grid-heavy sources (OISST, GFS z500) have their own modules (``sst``,
``blocking``). Each reader returns a pandas object on a daily (or weekly, for ENSO)
DatetimeIndex. The index parsers mirror ``notebooks/04_lectura_datos_crudos.ipynb``.
"""

from __future__ import annotations

import os
import re
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, cast

import numpy as np
import pandas as pd
import rioxarray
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


# Fixed-width layout of wksst9120.for (verified live 2026-06): a 4-line header, then
# rows ` 02SEP1981     20.6-0.1     24.8-0.1 ...` where each region carries SST and SSTA
# in one field, GLUED when the SSTA is negative ("20.6-0.1") and space-separated when
# positive ("26.1 2.7"). Plain whitespace splitting therefore fails -> read_fwf with
# explicit column spans. Only the week date and the Niño 1+2 SSTA are needed downstream.
_ENSO_COLSPECS = [
    (1, 10),
    (14, 19),
    (19, 23),
    (27, 32),
    (32, 36),
    (40, 45),
    (45, 49),
    (53, 58),
    (58, 62),
]
_ENSO_NAMES = [
    "week",
    "n12_sst",
    "n12_ssta",
    "n3_sst",
    "n3_ssta",
    "n34_sst",
    "n34_ssta",
    "n4_sst",
    "n4_ssta",
]


def read_enso_nino12() -> pd.Series:
    """Weekly Niño 1+2 SSTA. Fixed-width ``wksst*.for`` (standard product, SSTA column).

    The client uses the standard ``wksst9120.for`` (SSTA), not the relative
    ``rel_wksst9120.txt``. SST and SSTA are glued in each field when the anomaly is
    negative, so the file is parsed by fixed column spans (``_ENSO_COLSPECS``) rather
    than by whitespace; the Niño 1+2 SSTA is the second field.
    """
    f = next(config.RAW["indices"].glob("wksst*.for"))
    d = pd.read_fwf(f, skiprows=4, header=None, colspecs=_ENSO_COLSPECS, names=_ENSO_NAMES)
    d["date"] = pd.to_datetime(d["week"], format="%d%b%Y", errors="coerce")
    return d.dropna(subset=["date"]).set_index("date")["n12_ssta"].sort_index()


def read_mjo() -> pd.DataFrame:
    """Daily MJO RMM (BoM). Whitespace, 2 header rows, NA ``1.E36``/``999``."""
    f = next(config.RAW["indices"].glob("rmm.*.txt"))
    d = pd.read_csv(
        f,
        sep=r"\s+",
        skiprows=2,
        names=["year", "month", "day", "RMM1", "RMM2", "phase", "amplitude", "src"],
        na_values=["1.E36", "999"],
    )
    d["date"] = pd.to_datetime(d[["year", "month", "day"]], errors="coerce")
    return (
        d.dropna(subset=["date"])
        .set_index("date")[["RMM1", "RMM2", "phase", "amplitude"]]
        .sort_index()
    )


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
            warnings.warn(
                f"tmax: salteando archivo ilegible {f.name}: {type(e).__name__}",
                DataSkipWarning,
                stacklevel=2,
            )
    if not parts:
        return pd.Series(dtype="float64")
    return cast("pd.Series[Any]", pd.concat(parts).sort_index().dropna())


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
            r = cast("xr.DataArray", rioxarray.open_rasterio(f)).squeeze()
            r = r.where(r != config.GPM_FILL) / config.GPM_SCALE  # mask sentinel, scale to mm
            sub = r.sel(
                x=slice(box["lon_min"], box["lon_max"]), y=slice(box["lat_max"], box["lat_min"])
            )  # y descending
            rows[date] = float(sub.mean())
        except (OSError, ValueError, RuntimeError) as e:  # truncated/corrupt or mid-download
            warnings.warn(
                f"gpm: salteando raster ilegible {f.name}: {type(e).__name__}",
                DataSkipWarning,
                stacklevel=2,
            )
    return pd.Series(rows).sort_index()


def _date_from_name(path: Path) -> pd.Timestamp | None:
    m = re.search(r"(\d{8})", path.name)
    return pd.to_datetime(m.group(1), format="%Y%m%d") if m else None


# --- GFS RH@1000 hPa (data/gfs/*sfc-rh*.anl.grib2), Pico-box area mean ---------------


def _read_one_hr(path: str) -> tuple[pd.Timestamp, float] | None:
    """Worker: cos(lat)-weighted area-mean RH@1000 over the Pico box for one GFS file.

    Returns ``(date, value)`` or ``None`` on failure. Module-level so it pickles for
    ``ProcessPoolExecutor``. GFS is on a 0..360 / descending-latitude grid (var ``r``),
    so the box longitudes go through ``% 360`` and the latitude slice is max->min.
    """
    m = re.search(r"(\d{8})", path)
    if m is None:
        return None
    date = pd.to_datetime(m.group(1), format="%Y%m%d")
    box = config.PICO_BOX
    try:
        with xr.open_dataset(path, engine="cfgrib", backend_kwargs={"indexpath": ""}) as ds:
            da = (
                ds["r"]
                .sel(
                    longitude=slice(box["lon_min"] % 360, box["lon_max"] % 360),
                    latitude=slice(box["lat_max"], box["lat_min"]),
                )
                .load()
            )
        w = np.cos(np.deg2rad(da.latitude))
        return date, float(da.weighted(w).mean())
    except Exception as e:  # noqa: BLE001  (truncated/corrupt mid-download must not crash)
        warnings.warn(
            f"hr: salteando grib ilegible {Path(path).name}: {type(e).__name__}",
            DataSkipWarning,
            stacklevel=2,
        )
        return None


def read_hr_pico(max_workers: int | None = None) -> pd.Series:
    """Daily RH (%) at 1000 hPa as the Pico-box area mean, from the GFS analysis files.

    Source = GFS ``sfc-rh`` analysis (RH@1000 mb), so **only 2021+** in the MVP (same
    limit as blocking; the 40-year backfill needs ERA5, phase 2). Reads files in parallel
    (``ProcessPoolExecutor``; default workers = CPU count), falling back to sequential
    where the pool is unavailable (sandboxes/notebooks) — identical result. The glob is
    ``*sfc-rh*.anl.grib2`` so it also matches files from the old ``sfc-rh-tmax`` config
    name (same RH@1000 data).
    """
    files = [str(f) for f in sorted(config.RAW["gfs"].glob("*sfc-rh*.anl.grib2"))]
    if not files:
        return pd.Series(dtype="float64")

    workers = max(1, min(max_workers or (os.cpu_count() or 1), len(files)))
    results = None
    if workers > 1 and len(files) > 1:
        try:
            with ProcessPoolExecutor(max_workers=workers) as ex:
                results = list(ex.map(_read_one_hr, files))
        except (OSError, PermissionError, NotImplementedError):
            results = None
    if results is None:
        results = [_read_one_hr(f) for f in files]

    rows = {d: v for r in results if r is not None for d, v in [r]}
    return pd.Series(rows).sort_index()
