"""Downloader for NOAA OISST v2.1 daily sea-surface-temperature NetCDF files.

Optimum Interpolation SST (0.25°, AVHRR) from NOAA NCEI: one ``.nc`` per day with a
fully deterministic URL (no listing crawl, no auth). This tool only downloads the raw
NetCDF (no parsing/preprocessing).
"""

__version__ = "0.1.0"
