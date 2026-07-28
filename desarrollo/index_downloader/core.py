"""Core: fetch one climate-index file whole and write it raw."""

from __future__ import annotations

import asyncio
from pathlib import Path

from curl_cffi import AsyncSession, Response

import shared

from . import config


async def download_source(
    session: AsyncSession[Response],
    sem: asyncio.Semaphore,
    name: str,
    out_dir: Path,
    force: bool = False,
) -> shared.Result:
    """Download the single time-series file for ``name`` (one GET, raw bytes)."""
    src = config.SOURCES[name]
    dest = out_dir / src["out_name"]
    if not force and shared.exists_nonempty(dest):
        return shared.Result(
            src["out_name"], "skipped", detail="ya existe (--force para refrescar)"
        )

    async with sem:
        try:
            r = await shared.fetch(session, src["url"])
        except Exception as exc:  # noqa: BLE001
            return shared.Result(src["out_name"], "error", detail=str(exc))
        if r is None:
            return shared.Result(src["out_name"], "unavailable", detail="404")
        data = r.content

    shared.atomic_write(dest, data)
    return shared.Result(src["out_name"], "ok", size=len(data))
