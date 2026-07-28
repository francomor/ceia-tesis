"""Tests del descargador CPC tmax: URL pura, resolución de años y download_unit."""

from __future__ import annotations

import pytest
import typer
from conftest import FakeResponse, FakeSession

from tmax_downloader import cli, config, tmax


def test_file_url():
    assert tmax.file_url("2024") == f"{config.BASE}/tmax.2024.nc"


def test_unit_out_name():
    assert tmax.Unit("2024").out_name == "tmax.2024.nc"


def test_resolve_years_default_current(monkeypatch):
    import datetime as _dt

    class _FixedDate(_dt.date):
        @classmethod
        def today(cls):
            return cls(2026, 6, 22)

    monkeypatch.setattr(cli.datetime, "date", _FixedDate)
    assert cli._resolve_years([], None, None) == ["2026"]


def test_resolve_years_range():
    assert cli._resolve_years([], 2020, 2022) == ["2020", "2021", "2022"]


def test_resolve_years_explicit_dedup_sorted():
    assert cli._resolve_years([2022, 2020, 2022], None, None) == ["2020", "2022"]


def test_resolve_years_conflict():
    with pytest.raises(typer.BadParameter):
        cli._resolve_years([2024], 2020, None)


async def test_download_unit_happy(tmp_path, sem):
    unit = tmax.Unit("2024")
    sess = FakeSession({tmax.file_url("2024"): FakeResponse(200, content=b"NCDATA")})
    res = await tmax.download_unit(sess, sem, unit, tmp_path)
    assert res.status == "ok"
    assert (tmp_path / unit.out_name).read_bytes() == b"NCDATA"


async def test_download_unit_unavailable_404(tmp_path, sem):
    unit = tmax.Unit("2024")
    sess = FakeSession({})  # 404
    res = await tmax.download_unit(sess, sem, unit, tmp_path)
    assert res.status == "unavailable"


async def test_download_unit_skipped(tmp_path, sem):
    unit = tmax.Unit("2024")
    (tmp_path / unit.out_name).write_bytes(b"ya")
    sess = FakeSession({})
    res = await tmax.download_unit(sess, sem, unit, tmp_path)
    assert res.status == "skipped"


async def test_download_unit_force_redownloads(tmp_path, sem):
    unit = tmax.Unit("2024")
    (tmp_path / unit.out_name).write_bytes(b"viejo")
    sess = FakeSession({tmax.file_url("2024"): FakeResponse(200, content=b"NUEVO")})
    res = await tmax.download_unit(sess, sem, unit, tmp_path, force=True)
    assert res.status == "ok"
    assert (tmp_path / unit.out_name).read_bytes() == b"NUEVO"
