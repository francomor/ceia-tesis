"""Core downloader: PPS listing crawl, daily-file matching and fetching.

The daily total-accumulation GeoTIFF is found by requesting the server's plain-text
directory listing ("/text/" endpoint), matching the source's ``file_pattern`` against
the filenames, then downloading the matched file whole (a few MB). Output filenames
are deterministic so resumability works without hitting the network.
"""

from __future__ import annotations

import asyncio
import io
import re
import zipfile
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from curl_cffi import AsyncSession, Response

import shared

from . import config


@dataclass(frozen=True)
class Unit:
    """A download unit: one daily file for one date from one (resolved) source."""

    date: str  # YYYYMMDD
    source: str  # concrete key in config.SOURCES (never "auto")

    @property
    def out_name(self) -> str:
        return f"imerg.{self.source}.{self.date}.{config.OUT_EXT}"


# --- Source resolution ---------------------------------------------------------


def resolve_source(d: str, today: date | None = None) -> str:
    """Pick Final for dates it already covers, NRT Late for the recent gap."""
    base = today or date.today()
    cutoff = (base - timedelta(days=config.FINAL_LAG_DAYS)).strftime("%Y%m%d")
    if config.FINAL_MIN <= d <= cutoff:
        return "final"
    return "nrt-late"


def build_units(dates: list[str], sources: list[str], today: date | None = None) -> list[Unit]:
    """Expand (date x source) into units, resolving "auto" per date and de-duplicating."""
    units: list[Unit] = []
    seen: set[tuple[str, str]] = set()
    for d in dates:
        for s in sources:
            src = resolve_source(d, today) if s == "auto" else s
            key = (d, src)
            if key in seen:
                continue
            seen.add(key)
            units.append(Unit(d, src))
    return units


# --- URLs and listing parsing ---------------------------------------------------


def _data_path(source: str, d: str) -> str:
    """Archive path (without the /text listing prefix) for a date's directory."""
    path = config.SOURCES[source]["list_path"]
    if path.startswith("/text"):
        path = path[len("/text") :]
    return path.format(year=d[:4], month=d[4:6], day=d[6:8])


def listing_url(source: str, d: str) -> str:
    src = config.SOURCES[source]
    path = src["list_path"].format(year=d[:4], month=d[4:6], day=d[6:8])
    return src["host"] + path


def file_url(source: str, line: str, d: str) -> str:
    """Build the download URL for a matched listing line (path or bare filename)."""
    host = config.SOURCES[source]["host"]
    if line.startswith("/"):
        return host + line
    return host + _data_path(source, d) + line


def select_line(lines: list[str], source: str, d: str) -> str | None:
    """Return the listing line whose filename matches the daily-file pattern."""
    pattern = re.compile(config.SOURCES[source]["file_pattern"].format(date=d))
    for line in lines:
        name = line.rstrip("/").rsplit("/", 1)[-1]
        if pattern.search(name):
            return line
    return None


def parse_listing(text: str) -> list[str]:
    """Split a plain-text directory listing into non-empty lines."""
    return [ln.strip() for ln in text.splitlines() if ln.strip()]


# El .liquid.tif es la precipitación líquida acumulada; el ancla final ".liquid.tif"
# evita matchear ".liquidPercent.tif".
LIQUID_MEMBER = re.compile(r"\.liquid\.tif$", re.IGNORECASE)


def extract_liquid(zip_bytes: bytes) -> bytes | None:
    """Devolver los bytes del GeoTIFF de precipitación líquida dentro del bundle."""
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        for name in zf.namelist():
            if LIQUID_MEMBER.search(name):
                return zf.read(name)
    return None


# --- Download -------------------------------------------------------------------


class ListingCache:
    """Caches directory listings so concurrent units do not re-request the same dir."""

    def __init__(self) -> None:
        self._cache: dict[str, list[str]] = {}
        self._lock = asyncio.Lock()

    async def get(
        self,
        session: AsyncSession[Response],
        source: str,
        d: str,
        proxy_chain: tuple[str | None, ...],
    ) -> list[str]:
        url = listing_url(source, d)
        async with self._lock:
            if url in self._cache:
                return self._cache[url]
        # Fetch outside the lock so concurrent units fetching *different* directories
        # are not serialized; the lock only guards the dict.
        r = await shared.fetch(session, url, proxy_chain=proxy_chain)
        lines = parse_listing(r.text) if r is not None else []
        async with self._lock:
            return self._cache.setdefault(url, lines)


async def download_unit(
    session: AsyncSession[Response],
    sem: asyncio.Semaphore,
    unit: Unit,
    out_dir: Path,
    cache: ListingCache,
    proxies: list[str],
    index: int,
) -> shared.Result:
    dest = out_dir / unit.out_name
    if shared.exists_nonempty(dest):
        return shared.Result(unit.out_name, "skipped", detail="ya existe")

    chain = shared.proxy_chain(proxies, index)
    async with sem:
        try:
            lines = await cache.get(session, unit.source, unit.date, chain)
        except Exception as exc:  # noqa: BLE001
            return shared.Result(unit.out_name, "error", detail=f"listado: {exc}")
        if not lines:
            return shared.Result(unit.out_name, "unavailable", detail="404 (listado)")

        line = select_line(lines, unit.source, unit.date)
        if line is None:
            return shared.Result(unit.out_name, "unavailable", detail="sin archivo diario")

        try:
            r = await shared.fetch(
                session, file_url(unit.source, line, unit.date), proxy_chain=chain
            )
        except Exception as exc:  # noqa: BLE001
            return shared.Result(unit.out_name, "error", detail=str(exc))
        if r is None:
            return shared.Result(unit.out_name, "unavailable", detail="404 (archivo)")
        data = r.content

    try:
        tif = extract_liquid(data)
    except zipfile.BadZipFile:
        return shared.Result(unit.out_name, "error", detail="zip inválido")
    if tif is None:
        return shared.Result(unit.out_name, "unavailable", detail="sin imagen liquid")

    shared.atomic_write(dest, tif)
    return shared.Result(unit.out_name, "ok", size=len(tif))
