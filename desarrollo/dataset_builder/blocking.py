"""Atmospheric-blocking features from 500 hPa geopotential height.

Replicates the client's workbook (``Bloqueo subtropical daily_calculo.xlsx``):
per-sub-block area-mean Z500, a Tibaldi-Molteni daily flag adapted to the Southern
Hemisphere, a k=3-day-**persistence** rule (the flag must hold 3 consecutive days), and
a separate anomaly branch (max anomaly and % of pixels over +50 m per cell). Thresholds
are the authoritative Excel values (``config``): Δlat 6.5°, ``gNC>0 AND gCS<-1``,
persistence 3 days. The client confirmed (2026-06-26) the input Z500 is used **raw**, with
no temporal smoothing before detection (``BLOCK_SMOOTH_DAYS=1`` = identity), distinct from
the persistence rule above.

Source: GFS z500 HGT (``gh``, already in metres), so **only 2021+** in the MVP; the
1982-2020 backfill needs ERA5 (phase 2). Pure helpers (``tibaldi_flag``,
``consecutive_block``, ``count_pixels_over``) are unit-tested.
"""

from __future__ import annotations

import os
import re
from concurrent.futures import ProcessPoolExecutor
from typing import Any

import numpy as np
import numpy.typing as npt
import pandas as pd
import xarray as xr

from . import config

# --- pure helpers -------------------------------------------------------------------


def tibaldi_flag(
    z_n: Any,
    z_c: Any,
    z_s: Any,
    dlat: float = config.TIBALDI_DLAT,
    gnc_min: float = config.TIBALDI_GNC_MIN,
    gcs_max: float = config.TIBALDI_GCS_MAX,
) -> Any:
    """Daily blocking flag (Tibaldi-Molteni, SH) from the N/C/S band-mean heights.

    ``gNC=(Z_N-Z_C)/dlat``, ``gCS=(Z_C-Z_S)/dlat``; flag = ``gNC>gnc_min AND gCS<gcs_max``.
    Works element-wise on scalars, arrays or pandas Series.
    """
    gnc = (z_n - z_c) / dlat
    gcs = (z_c - z_s) / dlat
    blocked = (gnc > gnc_min) & (gcs < gcs_max)
    return blocked.astype(float) if hasattr(blocked, "astype") else float(blocked)


def consecutive_block(flag: pd.Series, k: int = config.BLOCK_PERSIST) -> pd.Series:
    """1 where the daily flag is 1 for ``k`` consecutive days ending at d, else 0."""
    return flag.rolling(k, min_periods=k).min()


def count_pixels_over(field2d: npt.ArrayLike, thr: float = config.Z_ANOM_MM) -> float:
    """Percent of finite pixels in ``field2d`` with value > ``thr``."""
    arr = np.asarray(field2d, dtype="float64")
    finite = np.isfinite(arr)
    n = finite.sum()
    if n == 0:
        return float("nan")
    return float((arr[finite] > thr).sum()) / float(n) * 100.0


# --- grid I/O -----------------------------------------------------------------------


def _open_z500_cube(max_workers: int | None = None) -> xr.DataArray:
    """Stack all GFS 500-hgt analysis files into a (time, lat, lon) DataArray (metres).

    Each GRIB is read in a worker process (``ProcessPoolExecutor``) and **cropped to the
    blocking domain at read time** (lon -75..-35, lat -20..-40), so only a small slice —
    not the global 721x1440 grid — is loaded and pickled back. With ~40 years of daily
    files this is the main speed-up; ``max_workers`` defaults to the CPU count (capped by
    the number of files). Set ``max_workers=1`` to force sequential (tests / few files).
    """
    files = [str(f) for f in sorted(config.RAW["gfs"].glob("*500-hgt*.grib2"))]
    if not files:
        return xr.DataArray()

    n_cpu = os.cpu_count() or 1
    workers = max(1, min(max_workers or n_cpu, len(files)))
    results: list[tuple[pd.Timestamp, xr.DataArray] | None] | None = None
    if workers > 1 and len(files) > 1:
        try:
            with ProcessPoolExecutor(max_workers=workers) as ex:
                results = list(ex.map(_read_one_z500, files))
        except (OSError, PermissionError, NotImplementedError):
            # Restricted environments (sandboxes, some notebooks) may forbid the
            # process pool's semaphores -> fall back to sequential, same result.
            results = None
    if results is None:
        results = [_read_one_z500(f) for f in files]

    pairs = sorted((r for r in results if r is not None), key=lambda x: x[0])
    if not pairs:
        return xr.DataArray()
    das = [da.expand_dims(time=[d]) for d, da in pairs]
    return xr.concat(das, dim="time").sortby("time")


def _domain_slices() -> tuple[slice, slice]:
    """(lon, lat) slices covering the whole blocking grid, on the GFS 0..360 / descending
    latitude convention. Used to crop each GRIB to the domain at read time."""
    lons = [v % 360 for pair in config.BLOCK_LON.values() for v in pair]
    lats = [v for pair in config.BLOCK_LAT.values() for v in pair]
    return slice(min(lons), max(lons)), slice(max(lats), min(lats))


def _read_one_z500(path: str) -> tuple[pd.Timestamp, xr.DataArray] | None:
    """Worker: read one GFS 500-hgt GRIB, crop to the blocking domain, load to memory.

    Returns ``(date, DataArray)`` or ``None`` on failure. Module-level so it pickles for
    ``ProcessPoolExecutor``. ``indexpath=""`` disables cfgrib's .idx sidecar (no noisy
    "Ignoring index file" logs, no stale-cache reuse).
    """
    m = re.search(r"(\d{8})", path)
    if not m:
        return None
    date = pd.to_datetime(m.group(1), format="%Y%m%d")
    lon_sl, lat_sl = _domain_slices()
    try:
        with xr.open_dataset(path, engine="cfgrib", backend_kwargs={"indexpath": ""}) as ds:
            return date, ds["gh"].sel(longitude=lon_sl, latitude=lat_sl).load()
    except Exception:  # noqa: BLE001  (a corrupt file must not kill the batch)
        return None


def _sel_cell(da: xr.DataArray, sector: str, band: str) -> xr.DataArray:
    lon0, lon1 = config.BLOCK_LON[sector]
    la_min, la_max = config.BLOCK_LAT[band]
    return da.sel(
        longitude=slice(lon0 % 360, lon1 % 360), latitude=slice(la_max, la_min)
    )  # latitude is descending


def _sel_sector(da: xr.DataArray, sector: str) -> xr.DataArray:
    lon0, lon1 = config.BLOCK_LON[sector]
    lats = [v for pair in config.BLOCK_LAT.values() for v in pair]
    return da.sel(longitude=slice(lon0 % 360, lon1 % 360), latitude=slice(max(lats), min(lats)))


def _wmean(da: xr.DataArray) -> xr.DataArray:
    """cos(lat)-weighted mean over lat/lon, keeping the time axis."""
    w = np.cos(np.deg2rad(da.latitude))
    return da.weighted(w).mean(("latitude", "longitude"))


def pixel_climatology(cube: xr.DataArray, *, use_cache: bool = True) -> xr.DataArray:
    """Per-pixel climatology by day-of-year, over the reference window, smoothed.

    Per the project spec: mean per calendar day over ``config.BLOCK_CLIM_REF``
    (1980-2020), then a ``config.CLIM_SMOOTH_DAYS`` (5-day) moving average along the
    day-of-year axis (circular, to avoid a Dec 31 -> Jan 1 jump). Cached as NetCDF.
    """
    path = config.CACHE / "z500_clim_doy.nc"
    if use_cache and path.exists():
        return xr.open_dataarray(path)
    lo, hi = config.BLOCK_CLIM_REF
    years = cube["time"].dt.year
    ref = cube.sel(time=(years >= lo) & (years <= hi))
    if ref["time"].size == 0:
        ref = cube  # fall back to all data if none in the reference window
    clim = ref.groupby("time.dayofyear").mean("time")
    # circular 5-day moving average along day-of-year
    n = config.CLIM_SMOOTH_DAYS
    clim = (
        clim.pad(dayofyear=n, mode="wrap")
        .rolling(dayofyear=n, center=True, min_periods=1)
        .mean()
        .isel(dayofyear=slice(n, -n))
    )
    config.CACHE.mkdir(parents=True, exist_ok=True)
    clim.to_netcdf(path)
    return clim


def _anomaly_cube(cube: xr.DataArray, clim: xr.DataArray) -> xr.DataArray:
    return cube.groupby("time.dayofyear") - clim


# --- build --------------------------------------------------------------------------


def build_blocking(*, use_cache: bool = True, max_workers: int | None = None) -> pd.DataFrame:
    """Daily blocking columns: ``BLOQUEO_*``, ``Z_ANOM_MAX_*``, ``AREA_PERC_ANOM_*_{N,C,S}``.

    ``max_workers`` controls the parallel GRIB read (default = CPU count; 1 = sequential).
    """
    cube = _open_z500_cube(max_workers=max_workers)
    if cube.size == 0:
        return pd.DataFrame(columns=list(_blocking_columns()))

    # Optional temporal smoothing of the daily series before detection. The client uses
    # raw Z500 (no smoothing): BLOCK_SMOOTH_DAYS=1 makes rolling(1) an identity. Kept as a
    # config knob (an earlier version used 3, attributed to the PDF, but it flattened the
    # gradient tail and killed marginal events; see DECISIONES.md). Trailing window stays
    # causal; assumes a daily-continuous time axis (true in production).
    cube = cube.rolling(time=config.BLOCK_SMOOTH_DAYS, min_periods=1).mean()

    clim = pixel_climatology(cube, use_cache=use_cache)
    anom = _anomaly_cube(cube, clim)
    out = pd.DataFrame(index=pd.to_datetime(cube["time"].values))

    for sector in config.BLOCK_SECTORS:
        # band-mean absolute heights -> Tibaldi flag + persistence
        z = {band: _wmean(_sel_cell(cube, sector, band)).to_series() for band in config.BLOCK_BANDS}
        flag = tibaldi_flag(z["N"], z["C"], z["S"])
        out[f"BLOQUEO_{sector}"] = consecutive_block(flag).values
        # max anomaly over the whole sector
        out[f"Z_ANOM_MAX_{sector}"] = (
            _sel_sector(anom, sector).max(("latitude", "longitude")).to_series().values
        )
        # % pixels over +50 m per cell
        for band in config.BLOCK_BANDS:
            cell = _sel_cell(anom, sector, band)
            pct = (
                (cell > config.Z_ANOM_MM).sum(("latitude", "longitude"))
                / cell.notnull().sum(("latitude", "longitude"))
                * 100.0
            )
            out[f"AREA_PERC_ANOM_{sector}_{band}"] = pct.to_series().values
    return out


def _blocking_columns() -> list[str]:
    cols = [f"BLOQUEO_{s}" for s in config.BLOCK_SECTORS]
    cols += [f"Z_ANOM_MAX_{s}" for s in config.BLOCK_SECTORS]
    cols += [f"AREA_PERC_ANOM_{s}_{b}" for s in config.BLOCK_SECTORS for b in config.BLOCK_BANDS]
    return cols
