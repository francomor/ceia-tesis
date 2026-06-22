"""URLs and defaults for the NOAA CPC Global Daily Temperature (tmax) downloader.

The file URL is deterministic from the year, so no directory crawl is needed:
``.../Datasets/cpc_global_temp/tmax.{YYYY}.nc``. There is one file per year; the
current-year file is appended daily, so it must be refreshed with ``--force``.
"""

BASE = "https://downloads.psl.noaa.gov/Datasets/cpc_global_temp"

# Filename template; {year} = YYYY.
FILE = "tmax.{year}.nc"

MIN_YEAR = 1979   # CPC Global Daily Temperature historical start
DEFAULT_CONCURRENCY = 4
DEFAULT_OUT = "data/tmax"
