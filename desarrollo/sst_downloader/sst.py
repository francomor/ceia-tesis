"""Core: deterministic OISST daily URLs and per-date download."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path

from curl_cffi import AsyncSession, Response

import shared

from . import config


@dataclass(frozen=True)
class Unit:
    """A download unit: one daily NetCDF file for one date."""

    date: str  # YYYYMMDD

    @property
    def out_name(self) -> str:
        return config.FILE_FINAL.format(date=self.date)


def file_url(date: str, name: str) -> str:
    """Build the NetCDF URL for a date and a filename stem."""
    return f"{config.BASE}/{date[:6]}/{name}"


async def download_unit(
    session: AsyncSession[Response], sem: asyncio.Semaphore, unit: Unit, out_dir: Path
) -> shared.Result:
    dest = out_dir / unit.out_name
    if shared.exists_nonempty(dest):
        return shared.Result(unit.out_name, "skipped", detail="ya existe")

    # Try the final file; fall back to the preliminary name for the most recent days.
    candidates = (
        config.FILE_FINAL.format(date=unit.date),
        config.FILE_PRELIM.format(date=unit.date),
    )
    async with sem:
        r = None
        try:
            for name in candidates:
                r = await shared.fetch(session, file_url(unit.date, name))
                if r is not None:
                    break
        except Exception as exc:  # noqa: BLE001
            return shared.Result(unit.out_name, "error", detail=str(exc))
        if r is None:
            return shared.Result(unit.out_name, "unavailable", detail="404")
        data = r.content

    shared.atomic_write(dest, data)
    return shared.Result(unit.out_name, "ok", size=len(data))
