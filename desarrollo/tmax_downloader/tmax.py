"""Core: deterministic CPC tmax yearly URLs and per-year download."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path

from curl_cffi import AsyncSession, Response

import shared

from . import config


@dataclass(frozen=True)
class Unit:
    """A download unit: one yearly NetCDF file for one year."""

    year: str  # YYYY

    @property
    def out_name(self) -> str:
        return config.FILE.format(year=self.year)


def file_url(year: str) -> str:
    """Build the NetCDF URL for a year."""
    return f"{config.BASE}/{config.FILE.format(year=year)}"


async def download_unit(
    session: AsyncSession[Response],
    sem: asyncio.Semaphore,
    unit: Unit,
    out_dir: Path,
    force: bool = False,
) -> shared.Result:
    dest = out_dir / unit.out_name
    if not force and shared.exists_nonempty(dest):
        # The current-year file grows daily; use --force to refresh it.
        return shared.Result(unit.out_name, "skipped", detail="ya existe (--force para refrescar)")

    async with sem:
        try:
            r = await shared.fetch(session, file_url(unit.year))
        except Exception as exc:  # noqa: BLE001
            return shared.Result(unit.out_name, "error", detail=str(exc))
        if r is None:
            return shared.Result(unit.out_name, "unavailable", detail="404")
        data = r.content

    shared.atomic_write(dest, data)
    return shared.Result(unit.out_name, "ok", size=len(data))
