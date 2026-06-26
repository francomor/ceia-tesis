"""Sources and defaults for the climate-index downloader.

Each source is a single text file with its full time series; URLs verified live
(2026-06). ``out_name`` keeps the upstream filename so the artifact is self-describing.
Descriptions are in Spanish on purpose (surfaced to the user).
"""

# Each entry:
#   url       full HTTPS URL of the single time-series file
#   out_name  output filename (upstream name preserved)
#   desc      user-facing Spanish description
SOURCES: dict[str, dict[str, str]] = {
    # Madden-Julian Oscillation: RMM1/RMM2 + phase + amplitude, daily since 1974
    # (Bureau of Meteorology, Australia).
    "mjo": {
        "url": "https://www.bom.gov.au/clim_data/IDCKGEM000/rmm.74toRealtime.txt",
        "out_name": "rmm.74toRealtime.txt",
        "desc": "MJO RMM (BoM Australia, diario 1974→hoy)",
    },
    # ENSO: weekly standard SST + SST anomaly (SSTA) for the 4 Niño regions (1+2, 3,
    # 3.4, 4), climatology base 1991-2020 (NOAA CPC). The client (2026-06-26) uses the
    # standard product (wksst9120.for, column SSTA), not the relative one
    # (rel_wksst9120.txt). Fixed-width Fortran file (SST and SSTA glued when SSTA is
    # negative); see dataset_builder/sources.read_enso_nino12.
    "enso": {
        "url": "https://www.cpc.ncep.noaa.gov/data/indices/wksst9120.for",
        "out_name": "wksst9120.for",
        "desc": "ENSO SST estándar + anomalía (SSTA) semanal, 4 regiones Niño",
    },
    # Antarctic Oscillation, daily standardized index since 1979 (NOAA CPC, CDAS
    # z700 CSV).
    "aao": {
        "url": "https://ftp.cpc.ncep.noaa.gov/cwlinks/norm.daily.aao.cdas.z700.19790101_current.csv",
        "out_name": "norm.daily.aao.cdas.z700.19790101_current.csv",
        "desc": "AAO Oscilación Antártica, diario (CPC, desde 1979)",
    },
}

# "all" expands to every source above.
SOURCE_CHOICES: tuple[str, ...] = ("all", *SOURCES.keys())

DEFAULT_CONCURRENCY = 6
DEFAULT_OUT = "data/indices"
