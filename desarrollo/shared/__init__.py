"""Shared infrastructure for the PRONOSEQ data downloaders.

Common pieces extracted from ``gfs_downloader`` and ``gpm_downloader`` so every
CLI reuses the same date handling, async fetch, atomic write, Rich reporting and
status model. Domain-specific logic (GRIB .idx subsetting, PPS listing crawl, etc.)
stays in each downloader package.
"""

from __future__ import annotations

from .cli import resolve_dates
from .dates import date_range, recent_dates
from .io import atomic_write, exists_nonempty
from .net import fetch, load_proxies, proxy_chain
from .report import print_summary, run_batch
from .status import STATUS_COLORS, STATUS_LABELS, SUMMARY_LABELS, Result

__all__ = [
    "Result",
    "STATUS_LABELS",
    "STATUS_COLORS",
    "SUMMARY_LABELS",
    "date_range",
    "recent_dates",
    "resolve_dates",
    "exists_nonempty",
    "atomic_write",
    "fetch",
    "load_proxies",
    "proxy_chain",
    "run_batch",
    "print_summary",
]
