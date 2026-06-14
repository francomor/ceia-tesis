"""Core downloader: S3 URLs, .idx parsing, byte-range selection and fetching.

The subset is built locally: the .idx index (text, ~27 KB) is downloaded, the GRIB
messages for the requested variables/levels are located, and only those byte ranges
are fetched (HTTP Range -> 206). Concatenated in offset order, the result is
byte-for-byte identical to the NOMADS gribfilter output.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

from curl_cffi import AsyncSession

from . import config


@dataclass(frozen=True)
class Record:
    """One .idx line: a GRIB message with its starting byte offset."""

    n: int
    offset: int
    var: str
    level: str


@dataclass(frozen=True)
class Unit:
    """A download unit: one config for one date/cycle, read from one source file.

    ``ftype`` is "anl" or "fNNN". ``wanted`` are the (var, level) pairs to extract
    from that file for this config.
    """

    date: str
    cycle: str
    config: str
    ftype: str
    wanted: tuple[tuple[str, str], ...]

    @property
    def out_name(self) -> str:
        return f"gfs.{self.date}.t{self.cycle}z.{self.config}.{self.ftype}.grib2"


@dataclass
class Result:
    unit: Unit
    status: str  # "ok" | "skipped" | "unavailable" | "error"
    messages: int = 0
    size: int = 0
    detail: str = ""


# --- Date and URL construction -------------------------------------------------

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


def _file_name(cycle: str, ftype: str) -> str:
    return f"gfs.t{cycle}z.pgrb2.0p25.{ftype}"


def file_url(date: str, cycle: str, ftype: str, atmos: bool = True) -> str:
    name = _file_name(cycle, ftype)
    sub = "atmos/" if atmos else ""
    return f"{config.S3_BASE}/gfs.{date}/{cycle}/{sub}{name}"


def idx_url(date: str, cycle: str, ftype: str, atmos: bool = True) -> str:
    return file_url(date, cycle, ftype, atmos) + ".idx"


def _layouts(date: str) -> tuple[bool, ...]:
    """Order of path layouts to try. The /atmos subdir was introduced on 2021-03-23
    (GFS v16 upgrade); before that files hang directly off gfs.{date}/{HH}/.
    """
    if date >= config.ATMOS_SINCE:
        return (True, False)
    return (False, True)


# --- .idx parsing and range selection ------------------------------------------

def parse_idx(text: str) -> list[Record]:
    records: list[Record] = []
    for line in text.splitlines():
        if not line.strip():
            continue
        fields = line.split(":")
        if len(fields) < 5:
            continue
        try:
            records.append(Record(int(fields[0]), int(fields[1]), fields[3], fields[4]))
        except ValueError:
            continue
    return records


def select_ranges(
    records: list[Record], wanted: tuple[tuple[str, str], ...]
) -> list[tuple[int, int | None]]:
    """Return the byte ranges (start, end) of the requested messages, ordered.

    Each message ends one byte before the next record's offset; the last message in
    the file gets an open-ended range (end=None).
    """
    target = {(v, lvl) for v, lvl in wanted}
    ranges: list[tuple[int, int | None]] = []
    for i, rec in enumerate(records):
        if (rec.var, rec.level) in target:
            end = records[i + 1].offset - 1 if i + 1 < len(records) else None
            ranges.append((rec.offset, end))
    ranges.sort(key=lambda r: r[0])
    return ranges


# --- Download unit planning ----------------------------------------------------

def build_units(
    dates: list[str],
    cycles: tuple[str, ...],
    configs: list[str],
    fhours: tuple[str, ...],
) -> list[Unit]:
    """Expand (date x cycle x config) into units per source file (anl/fNNN)."""
    units: list[Unit] = []
    for d in dates:
        for cycle in cycles:
            for cfg_name in configs:
                comps = config.CONFIGS[cfg_name]
                anl = tuple((c["var"], c["level"]) for c in comps if c["source"] == "anl")
                fcst = tuple(
                    (c["var"], c["level"]) for c in comps if c["source"] == "forecast"
                )
                if anl:
                    units.append(Unit(d, cycle, cfg_name, "anl", anl))
                for fh in fhours if fcst else ():
                    units.append(Unit(d, cycle, cfg_name, fh, fcst))
    return units


# --- Download ------------------------------------------------------------------

async def _fetch(session: AsyncSession, url: str, headers: dict | None = None,
                 retries: int = 3):
    """GET with retries and exponential backoff. Returns the Response, or None on 404."""
    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            r = await session.get(url, headers=headers, timeout=120)
            if r.status_code == 404:
                return None
            if r.status_code in (200, 206):
                return r
            last_error = RuntimeError(f"HTTP {r.status_code}")
        except Exception as exc:  # noqa: BLE001 - retry network errors
            last_error = exc
        await asyncio.sleep(2 ** attempt)
    if last_error:
        raise last_error
    return None


async def download_unit(
    session: AsyncSession, sem: asyncio.Semaphore, unit: Unit, out_dir: Path
) -> Result:
    dest = out_dir / unit.out_name
    if dest.exists() and dest.stat().st_size > 0:
        return Result(unit, "skipped", detail="ya existe")

    async with sem:
        r_idx = None
        atmos = True
        try:
            for atmos in _layouts(unit.date):
                r_idx = await _fetch(session, idx_url(unit.date, unit.cycle, unit.ftype, atmos))
                if r_idx is not None:
                    break
        except Exception as exc:  # noqa: BLE001
            return Result(unit, "error", detail=f"idx: {exc}")
        if r_idx is None:
            return Result(unit, "unavailable", detail="404 (idx)")

        records = parse_idx(r_idx.text)
        ranges = select_ranges(records, unit.wanted)
        if not ranges:
            missing = ", ".join(f"{v}@{lvl}" for v, lvl in unit.wanted)
            return Result(unit, "unavailable", detail=f"sin mensajes: {missing}")

        url = file_url(unit.date, unit.cycle, unit.ftype, atmos)
        parts: list[bytes] = []
        try:
            for start, end in ranges:
                rng = f"bytes={start}-" if end is None else f"bytes={start}-{end}"
                r = await _fetch(session, url, headers={"Range": rng})
                if r is None:
                    return Result(unit, "unavailable", detail="404 (archivo)")
                parts.append(r.content)
        except Exception as exc:  # noqa: BLE001
            return Result(unit, "error", detail=str(exc))

    data = b"".join(parts)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    tmp.write_bytes(data)
    tmp.replace(dest)
    return Result(unit, "ok", messages=len(ranges), size=len(data))
