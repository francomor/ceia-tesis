"""Core downloader: PPS listing crawl, daily-file matching and fetching.

The daily total-accumulation GeoTIFF is found by requesting the server's plain-text
directory listing ("/text/" endpoint), matching the source's ``file_pattern`` against
the filenames, then downloading the matched file whole (a few MB). Output filenames
are deterministic so resumability works without hitting the network.
"""

from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

from curl_cffi import AsyncSession

from . import config


@dataclass(frozen=True)
class Unit:
    """A download unit: one daily file for one date from one (resolved) source."""

    date: str    # YYYYMMDD
    source: str  # concrete key in config.SOURCES (never "auto")

    @property
    def out_name(self) -> str:
        return f"imerg.{self.source}.{self.date}.{config.OUT_EXT}"


@dataclass
class Result:
    unit: Unit
    status: str  # "ok" | "skipped" | "unavailable" | "error"
    size: int = 0
    detail: str = ""


# --- Dates and source resolution -----------------------------------------------

def date_range(start: str, end: str):
    """Yield YYYYMMDD dates between start and end (inclusive)."""
    d0 = datetime.strptime(start, "%Y%m%d").date()
    d1 = datetime.strptime(end, "%Y%m%d").date()
    step = 1 if d1 >= d0 else -1
    d = d0
    while (d <= d1) if step > 0 else (d >= d1):
        yield d.strftime("%Y%m%d")
        d += timedelta(days=step)


def recent_dates(days: int, today: date | None = None):
    """The ``days`` most recent dates up to today (descending)."""
    base = today or date.today()
    return [(base - timedelta(days=i)).strftime("%Y%m%d") for i in range(days)]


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
        path = path[len("/text"):]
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


def load_proxies(path: Path) -> list[str]:
    """Read a proxy file: one ``scheme://ip:port`` per line; ignore blanks and # comments."""
    proxies: list[str] = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            proxies.append(line)
    return proxies


def _proxy_chain(proxies: list[str], index: int) -> tuple[str | None, ...]:
    """Proxies to try for a unit: rotate by index, then fall back to a direct connection."""
    if not proxies:
        return (None,)
    n = len(proxies)
    chain: list[str | None] = [proxies[(index + i) % n] for i in range(n)]
    chain.append(None)  # direct connection as last resort
    return tuple(chain)


# --- Download -------------------------------------------------------------------

async def _fetch(
    session: AsyncSession,
    url: str,
    proxy_chain: tuple[str | None, ...] = (None,),
    retries: int = 3,
):
    """GET failing over across the proxy chain. Returns the Response, or None on 404.

    Each proxy gets a single fast attempt (a dead proxy must not block the slot);
    only the final entry (a direct connection) is retried with exponential backoff.
    """
    last_error: Exception | None = None
    last = len(proxy_chain) - 1
    for i, proxy in enumerate(proxy_chain):
        kwargs: dict = {"timeout": 120}
        if proxy:
            kwargs["proxies"] = {"http": proxy, "https": proxy}
        attempts = retries if i == last else 1
        for attempt in range(attempts):
            try:
                r = await session.get(url, **kwargs)
                if r.status_code == 404:
                    return None
                if r.status_code in (200, 206):
                    return r
                last_error = RuntimeError(f"HTTP {r.status_code}")
            except Exception as exc:  # noqa: BLE001 - retry network/proxy errors
                last_error = exc
            if attempt < attempts - 1:
                await asyncio.sleep(2 ** attempt)
    if last_error:
        raise last_error
    return None


class ListingCache:
    """Caches directory listings so concurrent units do not re-request the same dir."""

    def __init__(self) -> None:
        self._cache: dict[str, list[str]] = {}
        self._lock = asyncio.Lock()

    async def get(
        self, session: AsyncSession, source: str, d: str, proxy_chain: tuple[str | None, ...]
    ) -> list[str]:
        url = listing_url(source, d)
        async with self._lock:
            if url in self._cache:
                return self._cache[url]
        # Fetch outside the lock so concurrent units fetching *different* directories
        # are not serialized; the lock only guards the dict.
        r = await _fetch(session, url, proxy_chain)
        lines = parse_listing(r.text) if r is not None else []
        async with self._lock:
            return self._cache.setdefault(url, lines)


async def download_unit(
    session: AsyncSession,
    sem: asyncio.Semaphore,
    unit: Unit,
    out_dir: Path,
    cache: ListingCache,
    proxies: list[str],
    index: int,
) -> Result:
    dest = out_dir / unit.out_name
    if dest.exists() and dest.stat().st_size > 0:
        return Result(unit, "skipped", detail="ya existe")

    chain = _proxy_chain(proxies, index)
    async with sem:
        try:
            lines = await cache.get(session, unit.source, unit.date, chain)
        except Exception as exc:  # noqa: BLE001
            return Result(unit, "error", detail=f"listado: {exc}")
        if not lines:
            return Result(unit, "unavailable", detail="404 (listado)")

        line = select_line(lines, unit.source, unit.date)
        if line is None:
            return Result(unit, "unavailable", detail="sin archivo diario")

        try:
            r = await _fetch(session, file_url(unit.source, line, unit.date), chain)
        except Exception as exc:  # noqa: BLE001
            return Result(unit, "error", detail=str(exc))
        if r is None:
            return Result(unit, "unavailable", detail="404 (archivo)")
        data = r.content

    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    tmp.write_bytes(data)
    tmp.replace(dest)
    return Result(unit, "ok", size=len(data))
