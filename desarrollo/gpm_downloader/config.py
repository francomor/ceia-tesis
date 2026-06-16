"""Sources, credentials and defaults for the GPM IMERG GeoTIFF downloader.

Two PPS servers, one auth mechanism (registered email used as both username and
password, HTTP Basic). The daily total-accumulation GeoTIFF is selected by crawling
the server's plain-text listing and matching ``file_pattern`` against it, because the
exact filename differs between product versions and the NASA docs are inconsistent
about it. Do not hardcode filenames.

Domain descriptions are kept in Spanish on purpose: they may be surfaced to the user.
"""

# --- Sources exposed by the CLI ---------------------------------------------------
# Each entry:
#   host          base HTTPS host (PPS server)
#   list_path     plain-text listing path template; placeholders {year} {month} {day}
#   file_pattern  regex (str) matching the daily total-accumulation GeoTIFF; {date} = YYYYMMDD
#   desc          user-facing Spanish description
#
# Listing endpoints are the "/text/" variants of the archive (plain-text directory
# listings, one relative path or filename per line).
#
# The calendar-day accumulation product ("3B-DAY") is distributed only as a .zip
# bundle (GeoTIFFs for total/liquid/ice precipitation + ESRI worldfiles). Verified
# live against the jsimpson listing (2026-06): the daily file is
# ``3B-DAY-L.GIS.IMERG.YYYYMMDD.V07C.zip`` (Late). Version suffix (V07B/V07C) is left
# loose. Early does NOT publish a 3B-DAY file (only half-hourly), so daily Early is
# unavailable by design — use Late or Final.
SOURCES: dict[str, dict[str, str]] = {
    # IMERG Final (research, gauge-calibrated) on the production server. One folder
    # per day; the daily GeoTIFF zip lives under the gis/ subdirectory. NOTE: the exact
    # Final filename could not be verified live (arthurhou unreachable from Argentina at
    # build time); the pattern is deliberately tolerant of both the legacy MS.MRG.3IMERG
    # and the newer GIS.IMERG naming.
    "final": {
        "host": "https://arthurhouhttps.pps.eosdis.nasa.gov",
        "list_path": "/text/gpmdata/{year}/{month}/{day}/gis/",
        "file_pattern": r"^3B-DAY(?:-GIS)?\..*IMERG\.{date}(?:[-.].*)?\.zip$",
        "desc": "IMERG Final (gauge-calibrado, histórico ~1998 a hoy-3.5 meses)",
    },
    # IMERG Late near real-time GIS. Late is the default run (no /late/ in the path).
    "nrt-late": {
        "host": "https://jsimpsonhttps.pps.eosdis.nasa.gov",
        "list_path": "/text/imerg/gis/{year}/{month}/",
        "file_pattern": r"^3B-DAY-L\.GIS\.IMERG\.{date}\.V07[A-Z]?\.zip$",
        "desc": "IMERG Late (near real-time, complemento reciente)",
    },
    # IMERG Early near real-time GIS (lower latency, forward propagation only).
    # Early publishes no daily 3B-DAY file; kept for symmetry, will report unavailable.
    "nrt-early": {
        "host": "https://jsimpsonhttps.pps.eosdis.nasa.gov",
        "list_path": "/text/imerg/gis/early/{year}/{month}/",
        "file_pattern": r"^3B-DAY-E\.GIS\.IMERG\.{date}\.V07[A-Z]?\.zip$",
        "desc": "IMERG Early (near real-time, sin producto diario calendario)",
    },
}

# "auto" picks Final for dates it already covers, NRT Late otherwise.
SOURCE_CHOICES: tuple[str, ...] = ("auto", "final", "nrt-late", "nrt-early")

# --- Credentials ---
# PPS registration: the email is both username and password (free service). This
# account was provided by the client (Vázquez, INTA). Override via --email / PPS_EMAIL.
DEFAULT_EMAIL = "vazquez.pablo@inta.gob.ar"

# --- Defaults ---
DEFAULT_SOURCE = "auto"
FINAL_MIN = "20000601"   # IMERG GIS historical start used by this tool
FINAL_LAG_DAYS = 120     # ~3.5 months: Final is not processed more recently than this
DEFAULT_CONCURRENCY = 8
DEFAULT_OUT = "data/gpm"
# The server distributes the daily product only as a .zip bundle of GeoTIFFs, but we
# extract and keep only the liquid-precipitation raster (".liquid.tif"); the rest of
# the bundle is discarded. Pixel values are scaled x10 (units of 0.1 mm): divide by 10
# to get mm.
OUT_EXT = "liquid.tif"
