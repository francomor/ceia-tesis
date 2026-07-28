"""Tests del descargador GPM: lógica pura, ListingCache y download_unit."""

from __future__ import annotations

import asyncio
import io
import zipfile
from datetime import date
from pathlib import Path

from conftest import FakeResponse, FakeSession, as_session

from gpm_downloader import gpm

# --- Lógica pura ----------------------------------------------------------------


def test_resolve_source_final_for_covered_date() -> None:
    # today fijo: cutoff = today - 120 días.
    assert gpm.resolve_source("20240101", today=date(2024, 12, 31)) == "final"


def test_resolve_source_nrt_late_for_recent() -> None:
    assert gpm.resolve_source("20240601", today=date(2024, 6, 10)) == "nrt-late"


def test_resolve_source_nrt_late_before_final_min() -> None:
    assert gpm.resolve_source("19990101", today=date(2024, 1, 1)) == "nrt-late"


def test_build_units_dedups_and_resolves_auto() -> None:
    units = gpm.build_units(["20240101", "20240101"], ["auto"], today=date(2024, 12, 31))
    assert len(units) == 1
    assert units[0] == gpm.Unit("20240101", "final")


def test_data_path_strips_text_prefix() -> None:
    assert gpm._data_path("nrt-late", "20240101") == "/imerg/gis/2024/01/"


def test_listing_url() -> None:
    url = gpm.listing_url("nrt-late", "20240101")
    assert url.endswith("/text/imerg/gis/2024/01/")


def test_file_url_bare_filename() -> None:
    url = gpm.file_url("nrt-late", "archivo.zip", "20240101")
    assert url.endswith("/imerg/gis/2024/01/archivo.zip")


def test_file_url_absolute_line() -> None:
    url = gpm.file_url("nrt-late", "/abs/path/x.zip", "20240101")
    assert url.endswith("/abs/path/x.zip")


def test_select_line_matches_late(gpm_listing_late: list[str]) -> None:
    line = gpm.select_line(gpm_listing_late, "nrt-late", "20240101")
    assert line == "3B-DAY-L.GIS.IMERG.20240101.V07C.zip"


def test_select_line_no_match(gpm_listing_late: list[str]) -> None:
    assert gpm.select_line(gpm_listing_late, "nrt-late", "20991231") is None


def test_parse_listing_strips_and_filters() -> None:
    assert gpm.parse_listing("a\n\n  b  \n") == ["a", "b"]


# --- ListingCache ---------------------------------------------------------------


async def test_listing_cache_fetches_once(sem: asyncio.Semaphore) -> None:
    url = gpm.listing_url("nrt-late", "20240101")
    sess = FakeSession({url: FakeResponse(200, text="3B-DAY-L.GIS.IMERG.20240101.V07C.zip\n")})
    cache = gpm.ListingCache()
    a = await cache.get(as_session(sess), "nrt-late", "20240101", (None,))
    b = await cache.get(as_session(sess), "nrt-late", "20240101", (None,))
    assert a == b
    assert len(sess.calls) == 1  # segunda llamada sale del cache


# --- download_unit --------------------------------------------------------------


def _zip_with_liquid(liquid: bytes = b"LIQ", date_str: str = "20240101") -> bytes:
    """Bundle .zip en memoria con varios .tif; el descargador debe quedarse solo con
    el ".liquid.tif" (no el total ni el ".liquidPercent.tif")."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(f"3B-DAY-L.GIS.IMERG.{date_str}.V07C.tif", b"TOTAL")
        zf.writestr(f"3B-DAY-L.GIS.IMERG.{date_str}.V07C.liquidPercent.tif", b"PCT")
        zf.writestr(f"3B-DAY-L.GIS.IMERG.{date_str}.V07C.liquid.tif", liquid)
    return buf.getvalue()


def _routes_happy(
    date_str: str = "20240101", content: bytes | None = None
) -> tuple[str, str, dict[str, FakeResponse]]:
    listing = gpm.listing_url("nrt-late", date_str)
    fname = "3B-DAY-L.GIS.IMERG.20240101.V07C.zip"
    furl = gpm.file_url("nrt-late", fname, date_str)
    return (
        listing,
        furl,
        {
            listing: FakeResponse(200, text=fname + "\n"),
            furl: FakeResponse(200, content=content if content is not None else _zip_with_liquid()),
        },
    )


async def test_download_unit_happy(tmp_path: Path, sem: asyncio.Semaphore) -> None:
    unit = gpm.Unit("20240101", "nrt-late")
    _, _, routes = _routes_happy()
    sess = FakeSession(routes)
    res = await gpm.download_unit(as_session(sess), sem, unit, tmp_path, gpm.ListingCache(), [], 0)
    assert res.status == "ok"
    assert unit.out_name.endswith(".tif")
    # Solo el raster líquido, no el total ni el liquidPercent.
    assert (tmp_path / unit.out_name).read_bytes() == b"LIQ"


async def test_download_unit_unavailable_no_liquid(tmp_path: Path, sem: asyncio.Semaphore) -> None:
    unit = gpm.Unit("20240101", "nrt-late")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("3B-DAY-L.GIS.IMERG.20240101.V07C.tif", b"TOTAL")
    _, _, routes = _routes_happy(content=buf.getvalue())
    sess = FakeSession(routes)
    res = await gpm.download_unit(as_session(sess), sem, unit, tmp_path, gpm.ListingCache(), [], 0)
    assert res.status == "unavailable" and "liquid" in res.detail


async def test_download_unit_error_bad_zip(tmp_path: Path, sem: asyncio.Semaphore) -> None:
    unit = gpm.Unit("20240101", "nrt-late")
    _, _, routes = _routes_happy(content=b"noesunzip")
    sess = FakeSession(routes)
    res = await gpm.download_unit(as_session(sess), sem, unit, tmp_path, gpm.ListingCache(), [], 0)
    assert res.status == "error" and "zip" in res.detail


async def test_download_unit_skipped(tmp_path: Path, sem: asyncio.Semaphore) -> None:
    unit = gpm.Unit("20240101", "nrt-late")
    (tmp_path / unit.out_name).write_bytes(b"ya")
    sess = FakeSession({})
    res = await gpm.download_unit(as_session(sess), sem, unit, tmp_path, gpm.ListingCache(), [], 0)
    assert res.status == "skipped"


async def test_download_unit_unavailable_empty_listing(
    tmp_path: Path, sem: asyncio.Semaphore
) -> None:
    unit = gpm.Unit("20240101", "nrt-late")
    sess = FakeSession({})  # listing 404 -> lines vacío
    res = await gpm.download_unit(as_session(sess), sem, unit, tmp_path, gpm.ListingCache(), [], 0)
    assert res.status == "unavailable" and "listado" in res.detail


async def test_download_unit_unavailable_no_match(tmp_path: Path, sem: asyncio.Semaphore) -> None:
    unit = gpm.Unit("20240101", "nrt-late")
    listing = gpm.listing_url("nrt-late", "20240101")
    sess = FakeSession({listing: FakeResponse(200, text="otra-cosa.zip\n")})
    res = await gpm.download_unit(as_session(sess), sem, unit, tmp_path, gpm.ListingCache(), [], 0)
    assert res.status == "unavailable" and "diario" in res.detail


async def test_download_unit_unavailable_file_404(tmp_path: Path, sem: asyncio.Semaphore) -> None:
    unit = gpm.Unit("20240101", "nrt-late")
    listing = gpm.listing_url("nrt-late", "20240101")
    fname = "3B-DAY-L.GIS.IMERG.20240101.V07C.zip"
    sess = FakeSession({listing: FakeResponse(200, text=fname + "\n")})  # archivo -> 404
    res = await gpm.download_unit(as_session(sess), sem, unit, tmp_path, gpm.ListingCache(), [], 0)
    assert res.status == "unavailable" and "archivo" in res.detail


async def test_download_unit_error(tmp_path: Path, sem: asyncio.Semaphore) -> None:
    unit = gpm.Unit("20240101", "nrt-late")
    listing = gpm.listing_url("nrt-late", "20240101")
    sess = FakeSession({listing: RuntimeError("boom")})
    res = await gpm.download_unit(as_session(sess), sem, unit, tmp_path, gpm.ListingCache(), [], 0)
    assert res.status == "error" and "boom" in res.detail
