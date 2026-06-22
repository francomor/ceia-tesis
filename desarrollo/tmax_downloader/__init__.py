"""Downloader for NOAA CPC Global Daily Temperature (tmax) NetCDF files.

CPC Global Daily Temperature (0.5°) from NOAA PSL: one ``tmax.{year}.nc`` per year
with a fully deterministic URL (no listing crawl, no auth). The current-year file
grows daily, so it is refreshed with ``--force``. This tool only downloads the raw
NetCDF (no parsing/preprocessing).
"""

__version__ = "0.1.0"
