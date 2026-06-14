"""Historical GFS 0.25 degree downloader from AWS S3 (noaa-gfs-bdp-pds).

Subsets variables by byte-range using the .idx indexes, without downloading the
full file. The result is byte-for-byte identical to the NOMADS gribfilter output.
"""

__version__ = "0.1.0"
