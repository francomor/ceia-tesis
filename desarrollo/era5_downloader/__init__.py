"""ERA5 z500 historical downloader from the Copernicus Climate Data Store (CDS API).

Fills the homogeneous ~40-year geopotential height series that GFS-S3 cannot cover
(GFS on AWS starts in 2021). Downloads ERA5 reanalysis geopotential at 500 hPa,
00:00 UTC, over a South America window, one GRIB file per month. The CDS retrieve
call is blocking (it manages the server-side queue), so it is wrapped off the event
loop with ``asyncio.to_thread`` instead of ``shared.fetch``.
"""

__version__ = "0.1.0"
