"""Tests del descargador ERA5-Land precipitación: request, resolución y download_unit.

Igual que ERA5 z500, no usa ``shared.fetch``: descarga vía ``client.retrieve(...)``
(cdsapi, síncrono) en ``asyncio.to_thread``. El punto fakeado es el cliente
(``FakeCdsClient`` en conftest).
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
import typer
from conftest import FakeCdsClient

from era5land_downloader import cli, config, era5land

# --- Unit ----------------------------------------------------------------------------


def test_unit_out_name() -> None:
    assert era5land.Unit(1995, 3).out_name == "era5land.199503.ppt.nc"


def test_unit_dataset() -> None:
    assert era5land.Unit(2000, 1).dataset == config.DATASET == "reanalysis-era5-land"


def test_unit_request() -> None:
    req = era5land.Unit(1995, 3).request()
    assert req["product_type"] == ["reanalysis"]
    assert req["variable"] == ["total_precipitation"]
    assert req["year"] == ["1995"]
    assert req["month"] == ["03"]
    assert req["day"] == [f"{d:02d}" for d in range(1, 32)]
    assert req["time"] == ["00:00"]
    assert "pressure_level" not in req
    assert req["area"] == [-30, -70, -40, -58]
    assert req["data_format"] == "netcdf"
    assert req["download_format"] == "unarchived"


# --- _resolve_years / _resolve_months ------------------------------------------------


def test_resolve_years_range() -> None:
    assert cli._resolve_years([], 1990, 1992) == [1990, 1991, 1992]


def test_resolve_years_explicit_dedup_sorted() -> None:
    assert cli._resolve_years([2000, 1995, 2000], None, None) == [1995, 2000]


def test_resolve_years_conflict() -> None:
    with pytest.raises(typer.BadParameter):
        cli._resolve_years([1990], 1980, None)


def test_resolve_years_no_args() -> None:
    with pytest.raises(typer.BadParameter):
        cli._resolve_years([], None, None)


def test_resolve_months_default_all() -> None:
    units = cli._resolve_months([1995], [])
    assert [u.month for u in units] == list(range(1, 13))


def test_resolve_months_cross_product_ordered() -> None:
    units = cli._resolve_months([1996, 1995], [2, 1])
    assert [(u.year, u.month) for u in units] == [
        (1995, 1),
        (1995, 2),
        (1996, 1),
        (1996, 2),
    ]


def test_resolve_months_invalid() -> None:
    with pytest.raises(typer.BadParameter):
        cli._resolve_months([1995], [13])


# --- download_unit -------------------------------------------------------------------


async def test_download_unit_happy(tmp_path: Path, sem: asyncio.Semaphore) -> None:
    unit = era5land.Unit(1995, 3)
    client = FakeCdsClient(content=b"NCDATA")
    res = await era5land.download_unit(client, sem, unit, tmp_path)
    assert res.status == "ok" and res.size > 0
    assert (tmp_path / unit.out_name).read_bytes() == b"NCDATA"
    assert not unit_part_exists(tmp_path, unit)
    call = client.calls[0]
    assert call["dataset"] == config.DATASET
    assert call["request"] == unit.request()


def unit_part_exists(tmp_path: Path, unit: era5land.Unit) -> bool:
    return bool((tmp_path / unit.out_name).with_suffix(".nc.part").exists())


async def test_download_unit_error(tmp_path: Path, sem: asyncio.Semaphore) -> None:
    unit = era5land.Unit(1995, 3)
    client = FakeCdsClient(error=RuntimeError("cola del CDS caída"))
    res = await era5land.download_unit(client, sem, unit, tmp_path)
    assert res.status == "error" and "cola del CDS caída" in res.detail
    assert not (tmp_path / unit.out_name).exists()


async def test_download_unit_skipped(tmp_path: Path, sem: asyncio.Semaphore) -> None:
    unit = era5land.Unit(1995, 3)
    (tmp_path / unit.out_name).write_bytes(b"ya")
    client = FakeCdsClient()
    res = await era5land.download_unit(client, sem, unit, tmp_path)
    assert res.status == "skipped" and client.calls == []


async def test_download_unit_force_redownloads(tmp_path: Path, sem: asyncio.Semaphore) -> None:
    unit = era5land.Unit(1995, 3)
    (tmp_path / unit.out_name).write_bytes(b"viejo")
    client = FakeCdsClient(content=b"NUEVO")
    res = await era5land.download_unit(client, sem, unit, tmp_path, force=True)
    assert res.status == "ok"
    assert (tmp_path / unit.out_name).read_bytes() == b"NUEVO"


# --- check_credentials ---------------------------------------------------------------


def test_check_credentials_absent(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(config, "CDSAPIRC", tmp_path / "no-existe.cdsapirc")
    monkeypatch.delenv("CDSAPI_URL", raising=False)
    monkeypatch.delenv("CDSAPI_KEY", raising=False)
    assert era5land.check_credentials() is not None


def test_check_credentials_present_file(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    rc = tmp_path / ".cdsapirc"
    rc.write_text("url: https://cds.climate.copernicus.eu/api\nkey: tok\n")
    monkeypatch.setattr(config, "CDSAPIRC", rc)
    assert era5land.check_credentials() is None
