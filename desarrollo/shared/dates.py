"""Date helpers shared by the per-date downloaders (YYYYMMDD strings)."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date, datetime, timedelta


def date_range(start: str, end: str) -> Iterator[str]:
    """Yield YYYYMMDD dates between start and end (inclusive)."""
    d0 = datetime.strptime(start, "%Y%m%d").date()
    d1 = datetime.strptime(end, "%Y%m%d").date()
    step = 1 if d1 >= d0 else -1
    d = d0
    while (d <= d1) if step > 0 else (d >= d1):
        yield d.strftime("%Y%m%d")
        d += timedelta(days=step)


def recent_dates(days: int, today: date | None = None) -> list[str]:
    """The ``days`` most recent dates up to today (descending)."""
    base = today or date.today()
    return [(base - timedelta(days=i)).strftime("%Y%m%d") for i in range(days)]
