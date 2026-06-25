"""ERA5-Land daily precipitation downloader from the Copernicus CDS (CDS API).

Fills the precipitation series for 1982 → 2000-06, the pre-IMERG era (GPM IMERG starts
2000-06-01). Downloads ERA5-Land ``total_precipitation`` (dataset ``reanalysis-era5-land``,
0.1°) over a central-Argentina window, one NetCDF per month. Only the 00:00 UTC step of
each day is requested: ERA5-Land precipitation accumulates from 00 UTC and resets daily,
so the daily total of day D is the value at (D+1) 00:00 — the downstream reader shifts by
one day. Units are metres (x1000 = mm). The CDS retrieve call is blocking, so it runs off
the event loop with ``asyncio.to_thread`` (same pattern as ``era5_downloader``).
"""

__version__ = "0.1.0"
