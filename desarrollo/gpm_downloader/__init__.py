"""Daily GPM IMERG precipitation downloader (GeoTIFF, NASA PPS).

Downloads the daily total-accumulation GeoTIFF from two PPS servers with the same
email-as-credentials auth: IMERG Final (gauge-calibrated, ~1998 to present minus
~3.5 months) from arthurhouhttps for the homogeneous historical series, and IMERG
Late (near real-time) from jsimpsonhttps to fill the recent gap Final has not yet
processed. Precipitation is the target variable of the IS15d index.
"""

__version__ = "0.1.0"
