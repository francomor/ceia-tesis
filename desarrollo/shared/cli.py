"""Typer option helpers shared by the per-date CLIs."""

from __future__ import annotations

import typer

from . import dates as _dates


def resolve_dates(start: str | None, end: str | None, days: int | None) -> list[str]:
    """Validate and expand date options: ``--days`` XOR ``--start [--end]``."""
    if days is not None:
        if start or end:
            raise typer.BadParameter("usá --days o --start/--end, no ambos")
        return list(_dates.recent_dates(days))
    if start:
        return list(_dates.date_range(start, end or start))
    raise typer.BadParameter("indicá --days N o --start YYYYMMDD [--end YYYYMMDD]")
