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
    # ENSO: weekly SST and anomalies for the 4 Niño regions (1+2, 3, 3.4, 4),
    # climatology base 1981-2010 (NOAA CPC).
    "enso": {
        "url": "https://www.cpc.ncep.noaa.gov/data/indices/wksst8110.for",
        "out_name": "wksst8110.for",
        "desc": "ENSO SST semanal 4 regiones Niño (CPC, base 1981-2010)",
    },
    # Antarctic Oscillation, daily standardized index since 1979 (NOAA CPC).
    "aao": {
        "url": "https://ftp.cpc.ncep.noaa.gov/cwlinks/norm.daily.aao.index.b790101.current.ascii",
        "out_name": "norm.daily.aao.index.b790101.current.ascii",
        "desc": "AAO Oscilación Antártica, diario (CPC, desde 1979)",
    },
    # Arctic Oscillation, daily since 1950 (NOAA CPC).
    "ao": {
        "url": "https://ftp.cpc.ncep.noaa.gov/cwlinks/norm.daily.ao.index.b500101.current.ascii",
        "out_name": "norm.daily.ao.index.b500101.current.ascii",
        "desc": "AO Oscilación Ártica, diario (CPC, desde 1950)",
    },
    # North Atlantic Oscillation, daily since 1950 (NOAA CPC).
    "nao": {
        "url": "https://ftp.cpc.ncep.noaa.gov/cwlinks/norm.daily.nao.index.b500101.current.ascii",
        "out_name": "norm.daily.nao.index.b500101.current.ascii",
        "desc": "NAO Oscilación del Atlántico Norte, diario (CPC, desde 1950)",
    },
    # Pacific/North American pattern, daily since 1950 (NOAA CPC).
    "pna": {
        "url": "https://ftp.cpc.ncep.noaa.gov/cwlinks/norm.daily.pna.index.b500101.current.ascii",
        "out_name": "norm.daily.pna.index.b500101.current.ascii",
        "desc": "PNA patrón Pacífico/Norteamérica, diario (CPC, desde 1950)",
    },
}

# "all" expands to every source above.
SOURCE_CHOICES: tuple[str, ...] = ("all", *SOURCES.keys())

DEFAULT_CONCURRENCY = 6
DEFAULT_OUT = "data/indices"
