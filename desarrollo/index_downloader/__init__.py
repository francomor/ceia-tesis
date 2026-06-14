"""Downloader for single-file climate-index time series (one GET, whole series).

Teleconnection predictors for the IS15d model: MJO (BoM RMM), ENSO weekly Niño-region
SST (CPC), and the daily CPC northern/southern annular indices AAO/AO/NAO/PNA. Each
source is one plain-text file holding its full history; this tool only downloads the
raw file (no parsing/preprocessing).
"""

__version__ = "0.1.0"
