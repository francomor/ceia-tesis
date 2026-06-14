"""URLs and defaults for the NOAA OISST v2.1 daily NetCDF downloader.

The daily file URL is deterministic from the date, so no directory crawl is needed:
``.../access/avhrr/{YYYYMM}/oisst-avhrr-v02r01.{YYYYMMDD}.nc``. Final files lag a few
days; the most recent day is published as ``*_preliminary.nc`` first, used as a fallback.
"""

BASE = (
    "https://www.ncei.noaa.gov/data/sea-surface-temperature-optimum-interpolation/"
    "v2.1/access/avhrr"
)

# Filename stems; {date} = YYYYMMDD.
FILE_FINAL = "oisst-avhrr-v02r01.{date}.nc"
FILE_PRELIM = "oisst-avhrr-v02r01.{date}_preliminary.nc"

MIN_DATE = "19810901"   # OISST v2.1 historical start
DEFAULT_CONCURRENCY = 8
DEFAULT_OUT = "data/sst"
