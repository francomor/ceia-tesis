"""Typer option helpers shared by the per-date CLIs."""

from __future__ import annotations

from typing import Optional

import typer

from . import dates as _dates


def resolve_dates(start: Optional[str], end: Optional[str], days: Optional[int]) -> list[str]:
    """Validate and expand date options: ``--days`` XOR ``--start [--end]``."""
    if days is not None:
        if start or end:
            raise typer.BadParameter("usá --days o --start/--end, no ambos")
        return _dates.recent_dates(days)
    if start:
        return list(_dates.date_range(start, end or start))
    raise typer.BadParameter("indicá --days N o --start YYYYMMDD [--end YYYYMMDD]")
