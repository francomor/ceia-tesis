"""Tests del descargador GFS: lógica pura y download_unit con FakeSession."""

from __future__ import annotations

import asyncio
from pathlib import Path

from conftest import FakeResponse, FakeSession, as_session

from gfs_downloader import gfs

# --- Lógica pura ----------------------------------------------------------------


def test_parse_idx_skips_blank_and_malformed(gfs_idx_text: str) -> None:
    records = gfs.parse_idx(gfs_idx_text)
    assert len(records) == 4  # descarta la línea en blanco y la mal formada
    assert records[0] == gfs.Record(1, 0, "HGT", "500 mb")


def test_select_ranges_end_is_next_offset_minus_one(gfs_idx_text: str) -> None:
    records = gfs.parse_idx(gfs_idx_text)
    ranges = gfs.select_ranges(records, (("TMP", "500 mb"),))
    # TMP offset 1000, siguiente (RH) offset 2500 -> end 2499
    assert ranges == [(1000, 2499)]


def test_select_ranges_last_message_open_ended(gfs_idx_text: str) -> None:
    records = gfs.parse_idx(gfs_idx_text)
    ranges = gfs.select_ranges(records, (("UGRD", "500 mb"),))
    assert ranges == [(4000, None)]


def test_select_ranges_ordered(gfs_idx_text: str) -> None:
    records = gfs.parse_idx(gfs_idx_text)
    ranges = gfs.select_ranges(records, (("RH", "500 mb"), ("HGT", "500 mb")))
    assert ranges == [(0, 999), (2500, 3999)]


def test_layouts_cutoff() -> None:
    assert gfs._layouts("20210323") == (True, False)
    assert gfs._layouts("20210322") == (False, True)


def test_build_units_sfc_rh_anl_only() -> None:
    # sfc-rh is RH@1000 from the analysis only (the GFS forecast TMAX was removed)
    units = gfs.build_units(["20240101"], ("00",), ["sfc-rh"], ("f006",))
    assert len(units) == 1 and units[0].ftype == "anl"
    assert units[0].wanted == (("RH", "1000 mb"),)


def test_build_units_anl_only_config() -> None:
    units = gfs.build_units(["20240101"], ("00",), ["500-hgt"], ("f006",))
    assert len(units) == 1 and units[0].ftype == "anl"


def test_idx_url_atmos_layout() -> None:
    url = gfs.idx_url("20240101", "00", "anl", atmos=True)
    assert url.endswith("/gfs.20240101/00/atmos/gfs.t00z.pgrb2.0p25.anl.idx")


# --- download_unit --------------------------------------------------------------


def _idx_url(
    date: str = "20240101", cycle: str = "00", ftype: str = "anl", atmos: bool = True
) -> str:
    return gfs.idx_url(date, cycle, ftype, atmos)


def _file_url(
    date: str = "20240101", cycle: str = "00", ftype: str = "anl", atmos: bool = True
) -> str:
    return gfs.file_url(date, cycle, ftype, atmos)


async def test_download_unit_happy_path(
    tmp_path: Path, sem: asyncio.Semaphore, gfs_idx_text: str
) -> None:
    unit = gfs.Unit("20240101", "00", "500-hgt", "anl", (("HGT", "500 mb"),))
    sess = FakeSession(
        {
            _idx_url(): FakeResponse(200, text=gfs_idx_text),
            _file_url(): FakeResponse(206, content=b"GRIBDATA"),
        }
    )
    res = await gfs.download_unit(as_session(sess), sem, unit, tmp_path)
    assert res.status == "ok"
    assert res.size == len(b"GRIBDATA")
    assert (tmp_path / unit.out_name).read_bytes() == b"GRIBDATA"


async def test_download_unit_skipped_if_exists(tmp_path: Path, sem: asyncio.Semaphore) -> None:
    unit = gfs.Unit("20240101", "00", "500-hgt", "anl", (("HGT", "500 mb"),))
    (tmp_path / unit.out_name).write_bytes(b"ya")
    sess = FakeSession({})
    res = await gfs.download_unit(as_session(sess), sem, unit, tmp_path)
    assert res.status == "skipped"
    assert sess.calls == []  # no toca la red


async def test_download_unit_unavailable_idx_404(tmp_path: Path, sem: asyncio.Semaphore) -> None:
    unit = gfs.Unit("20240101", "00", "500-hgt", "anl", (("HGT", "500 mb"),))
    sess = FakeSession({})  # todo 404
    res = await gfs.download_unit(as_session(sess), sem, unit, tmp_path)
    assert res.status == "unavailable" and "idx" in res.detail


async def test_download_unit_unavailable_no_ranges(
    tmp_path: Path, sem: asyncio.Semaphore, gfs_idx_text: str
) -> None:
    unit = gfs.Unit("20240101", "00", "x", "anl", (("NOEXISTE", "500 mb"),))
    sess = FakeSession({_idx_url(): FakeResponse(200, text=gfs_idx_text)})
    res = await gfs.download_unit(as_session(sess), sem, unit, tmp_path)
    assert res.status == "unavailable" and "sin mensajes" in res.detail


async def test_download_unit_layout_fallback(
    tmp_path: Path, sem: asyncio.Semaphore, gfs_idx_text: str
) -> None:
    # atmos=True da 404, atmos=False sirve. Verifica el fallback de _layouts.
    unit = gfs.Unit("20240101", "00", "500-hgt", "anl", (("HGT", "500 mb"),))
    sess = FakeSession(
        {
            _idx_url(atmos=False): FakeResponse(200, text=gfs_idx_text),
            _file_url(atmos=False): FakeResponse(206, content=b"GRIB"),
        }
    )
    res = await gfs.download_unit(as_session(sess), sem, unit, tmp_path)
    assert res.status == "ok"


async def test_download_unit_error_on_exception(tmp_path: Path, sem: asyncio.Semaphore) -> None:
    unit = gfs.Unit("20240101", "00", "500-hgt", "anl", (("HGT", "500 mb"),))
    sess = FakeSession({_idx_url(): RuntimeError("boom")})
    res = await gfs.download_unit(as_session(sess), sem, unit, tmp_path)
    assert res.status == "error" and "boom" in res.detail
