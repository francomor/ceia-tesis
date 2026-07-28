"""Core downloader: S3 URLs, .idx parsing, byte-range selection and fetching.

The subset is built locally: the .idx index (text, ~27 KB) is downloaded, the GRIB
messages for the requested variables/levels are located, and only those byte ranges
are fetched (HTTP Range -> 206). Concatenated in offset order, the result is
byte-for-byte identical to the NOMADS gribfilter output.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path

from curl_cffi import AsyncSession, Response

import shared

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


# --- URL construction ----------------------------------------------------------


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
                fcst = tuple((c["var"], c["level"]) for c in comps if c["source"] == "forecast")
                if anl:
                    units.append(Unit(d, cycle, cfg_name, "anl", anl))
                for fh in fhours if fcst else ():
                    units.append(Unit(d, cycle, cfg_name, fh, fcst))
    return units


# --- Download ------------------------------------------------------------------


async def download_unit(
    session: AsyncSession[Response], sem: asyncio.Semaphore, unit: Unit, out_dir: Path
) -> shared.Result:
    dest = out_dir / unit.out_name
    if shared.exists_nonempty(dest):
        return shared.Result(unit.out_name, "skipped", detail="ya existe")

    async with sem:
        r_idx = None
        atmos = True
        try:
            for atmos in _layouts(unit.date):
                r_idx = await shared.fetch(
                    session, idx_url(unit.date, unit.cycle, unit.ftype, atmos)
                )
                if r_idx is not None:
                    break
        except Exception as exc:  # noqa: BLE001
            return shared.Result(unit.out_name, "error", detail=f"idx: {exc}")
        if r_idx is None:
            return shared.Result(unit.out_name, "unavailable", detail="404 (idx)")

        records = parse_idx(r_idx.text)
        ranges = select_ranges(records, unit.wanted)
        if not ranges:
            missing = ", ".join(f"{v}@{lvl}" for v, lvl in unit.wanted)
            return shared.Result(unit.out_name, "unavailable", detail=f"sin mensajes: {missing}")

        url = file_url(unit.date, unit.cycle, unit.ftype, atmos)
        parts: list[bytes] = []
        try:
            for start, end in ranges:
                rng = f"bytes={start}-" if end is None else f"bytes={start}-{end}"
                r = await shared.fetch(session, url, headers={"Range": rng})
                if r is None:
                    return shared.Result(unit.out_name, "unavailable", detail="404 (archivo)")
                parts.append(r.content)
        except Exception as exc:  # noqa: BLE001
            return shared.Result(unit.out_name, "error", detail=str(exc))

    data = b"".join(parts)
    shared.atomic_write(dest, data)
    return shared.Result(unit.out_name, "ok", size=len(data))
