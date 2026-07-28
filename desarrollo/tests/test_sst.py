"""Tests del descargador SST (OISST): URL pura y download_unit con fallback."""

from __future__ import annotations

from conftest import FakeResponse, FakeSession

from sst_downloader import config, sst


def test_file_url_uses_yyyymm():
    url = sst.file_url("20240115", "oisst.nc")
    assert url.endswith("/202401/oisst.nc")


def test_unit_out_name():
    assert sst.Unit("20240101").out_name == "oisst-avhrr-v02r01.20240101.nc"


def _final_url(d="20240101"):
    return sst.file_url(d, config.FILE_FINAL.format(date=d))


def _prelim_url(d="20240101"):
    return sst.file_url(d, config.FILE_PRELIM.format(date=d))


async def test_download_unit_happy_final(tmp_path, sem):
    unit = sst.Unit("20240101")
    sess = FakeSession({_final_url(): FakeResponse(200, content=b"NCDATA")})
    res = await sst.download_unit(sess, sem, unit, tmp_path)
    assert res.status == "ok"
    assert (tmp_path / unit.out_name).read_bytes() == b"NCDATA"


async def test_download_unit_fallback_preliminary(tmp_path, sem):
    unit = sst.Unit("20240101")
    sess = FakeSession({_prelim_url(): FakeResponse(200, content=b"PRELIM")})  # final 404
    res = await sst.download_unit(sess, sem, unit, tmp_path)
    assert res.status == "ok"
    assert (tmp_path / unit.out_name).read_bytes() == b"PRELIM"


async def test_download_unit_unavailable_both_404(tmp_path, sem):
    unit = sst.Unit("20240101")
    sess = FakeSession({})  # ambos 404
    res = await sst.download_unit(sess, sem, unit, tmp_path)
    assert res.status == "unavailable"


async def test_download_unit_skipped(tmp_path, sem):
    unit = sst.Unit("20240101")
    (tmp_path / unit.out_name).write_bytes(b"ya")
    sess = FakeSession({})
    res = await sst.download_unit(sess, sem, unit, tmp_path)
    assert res.status == "skipped"
