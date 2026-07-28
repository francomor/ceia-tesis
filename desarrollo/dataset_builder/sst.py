"""SST anomaly by Atlantic-SW zone.

Replicates the client's method (``SST AS daily.xlsx``): area-mean the daily SST over
each zone polygon, build a monthly climatology (12 means), and take the anomaly as
``daily - climatology[month]``. Zone->polygon mapping is fixed in ``config.SST_ZONES``
(see DECISIONES.md). The monthly climatology is cacheable.

Pure functions (``monthly_climatology``, ``monthly_anomaly``) are unit-tested; the grid
area-mean (``read_zone_sst_series``) is I/O over ``data/sst/*.nc``.
"""

from __future__ import annotations

import os
import re
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from typing import Any, cast

import geopandas as gpd
import numpy as np
import pandas as pd
import rioxarray  # noqa: F401
import xarray as xr

from . import cache, config

# --- pure climatology logic ---------------------------------------------------------


def monthly_climatology(
    series: pd.Series, ref: tuple[int, int] | None = config.SST_CLIM_REF
) -> pd.Series:
    """12 monthly means over the reference-year window (index 1..12).

    ``ref=None`` uses the full series (the client's SST criterion); otherwise restricts
    to ``[ref[0]..ref[1]]``. Falls back to the full series for months with no data
    inside the reference window.
    """
    s = series.dropna()
    if ref is None:
        base = s
    else:
        years = cast("pd.DatetimeIndex", s.index).year
        in_ref = s[(years >= ref[0]) & (years <= ref[1])]
        base = in_ref if not in_ref.empty else s
    clim = base.groupby(cast("pd.DatetimeIndex", base.index).month).mean()
    # ensure all 12 months present (fill gaps from the full series)
    full = s.groupby(cast("pd.DatetimeIndex", s.index).month).mean()
    return clim.reindex(range(1, 13)).fillna(full).rename_axis("month")


def monthly_anomaly(series: pd.Series, clim: pd.Series) -> pd.Series:
    """Daily anomaly = value - climatology of its calendar month."""
    months = cast("pd.DatetimeIndex", series.index).month
    return series - months.map(clim.to_dict())


# --- grid I/O -----------------------------------------------------------------------


def zone_geometries() -> dict[str, object]:
    """Map each SST column to its polygon geometry (by Name) from the shapefile."""
    g = gpd.read_file(config.SST_SHP).set_index("Name")
    return {col: g.loc[name, "geometry"] for col, name in config.SST_ZONES.items()}


def _prep(ds: xr.Dataset) -> xr.DataArray:
    """SST field on a -180..180 lon grid with CRS, ready to clip.

    OISST comes on a 0..360 longitude grid, but the zone polygons are in -180..180
    (west negative). ``((lon+180)%360)-180`` converts the grid to that convention
    (e.g. 296 -> -64) and ``sortby('lon')`` re-sorts so the axis is monotonic; only
    then can ``rio.clip`` cut by polygon. This is the inverse of ``sources._to_0360``:
    same longitude-convention problem, solved toward whichever side each source needs.
    """
    da = ds["sst"].squeeze(drop=True)
    da = da.assign_coords(lon=(((da.lon + 180) % 360) - 180)).sortby("lon")
    da = da.rio.write_crs(4326).rio.set_spatial_dims(x_dim="lon", y_dim="lat")
    return cast("xr.DataArray", da)


def _area_mean(da: xr.DataArray, geom: Any) -> float:
    """cos(lat)-weighted mean of the field inside ``geom``."""
    # re-register x/y dims: a prior .sel() drops rio's spatial-dim binding (the CRS
    # lives in the spatial_ref coord and survives, but the x/y dim names do not).
    da = da.rio.set_spatial_dims(x_dim="lon", y_dim="lat", inplace=False)
    clipped = da.rio.clip([geom], crs=4326, drop=True, all_touched=True)
    w = np.cos(np.deg2rad(clipped.lat))
    return float(clipped.weighted(w).mean(skipna=True))


def _read_one_sst(path: str, geoms: dict[str, Any]) -> tuple[pd.Timestamp, dict[str, float]] | None:
    """Worker: area-mean SST per zone for one OISST file.

    Crops to the zones' bounding box (+1° margin) before clipping each polygon, and
    loads only that slice. Returns ``(date, {col: value})`` or ``None`` on failure.
    Module-level + ``geoms`` passed in so it pickles for ``ProcessPoolExecutor``.
    """
    m = re.search(r"(\d{8})", path)
    if not m:
        return None
    date = pd.to_datetime(m.group(1), format="%Y%m%d")
    bounds = [g.bounds for g in geoms.values()]
    minx = min(b[0] for b in bounds) - 1.0
    maxx = max(b[2] for b in bounds) + 1.0
    miny = min(b[1] for b in bounds) - 1.0
    maxy = max(b[3] for b in bounds) + 1.0
    try:
        with xr.open_dataset(path) as ds:
            da = _prep(ds)  # lon -180..180 + CRS
            da = da.sel(lon=slice(minx, maxx), lat=slice(miny, maxy)).load()  # OISST lat asc
            return date, {col: _area_mean(da, g) for col, g in geoms.items()}
    except Exception:  # noqa: BLE001  (a bad file must not kill the batch)
        return None


def read_zone_sst_series(max_workers: int | None = None) -> pd.DataFrame:
    """Daily area-mean SST per zone column, across all ``data/sst/*.nc`` files.

    Reads files in parallel (``ProcessPoolExecutor``, ``max_workers`` default = CPU count),
    cropping each to the zone bounding box at read time. Falls back to sequential where the
    process pool is unavailable (sandboxes/notebooks); the result is identical.
    """
    geoms = zone_geometries()
    files = [str(f) for f in sorted(config.RAW["sst"].glob("*.nc"))]
    if not files:
        return pd.DataFrame(columns=list(config.SST_ZONES))

    work = partial(_read_one_sst, geoms=geoms)
    workers = max(1, min(max_workers or (os.cpu_count() or 1), len(files)))
    results = None
    if workers > 1 and len(files) > 1:
        try:
            with ProcessPoolExecutor(max_workers=workers) as ex:
                results = list(ex.map(work, files))
        except (OSError, PermissionError, NotImplementedError):
            results = None
    if results is None:
        results = [work(f) for f in files]

    rows = {d: vals for r in results if r is not None for d, vals in [r]}
    return pd.DataFrame.from_dict(rows, orient="index").sort_index()


# --- build --------------------------------------------------------------------------


def build_sst(*, use_cache: bool = True, max_workers: int | None = None) -> pd.DataFrame:
    """Daily ``SST_ANOM_Z{1,2,3}_T0`` columns.

    Caches the monthly climatology per zone (``sst_clim`` table). With ``use_cache``,
    reuses the cached climatology if present; otherwise recomputes and stores it.
    ``max_workers`` controls the parallel file read (default = CPU count; 1 = sequential).
    """
    sst = read_zone_sst_series(max_workers=max_workers)
    if sst.empty:
        return pd.DataFrame(columns=list(config.SST_ZONES))

    clim = cache.load_table("sst_clim") if use_cache else None
    if clim is None:
        clim = pd.DataFrame({c: monthly_climatology(sst[c]) for c in sst.columns})
        cache.save_table("sst_clim", clim)

    out = pd.DataFrame(index=sst.index)
    for col in sst.columns:
        out[col] = monthly_anomaly(sst[col], clim[col])
    return out
