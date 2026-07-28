"""Tests del descargador ERA5 z500: request, resolución de años/meses y download_unit.

ERA5 no usa ``shared.fetch``: descarga vía ``client.retrieve(dataset, request, target)``
(cdsapi, síncrono, escribe el archivo) corrido en ``asyncio.to_thread``. El punto fakeado
es el cliente (``FakeCdsClient`` en conftest), no la sesión HTTP.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
import typer
from conftest import FakeCdsClient

from era5_downloader import cli, config, era5

# --- Unit ----------------------------------------------------------------------------


def test_unit_out_name() -> None:
    assert era5.Unit(1995, 3).out_name == "era5.199503.z500.grib2"


def test_unit_dataset() -> None:
    assert era5.Unit(2000, 1).dataset == config.DATASET == "reanalysis-era5-pressure-levels"


def test_unit_request() -> None:
    req = era5.Unit(1995, 3).request()
    assert req["product_type"] == ["reanalysis"]
    assert req["variable"] == ["geopotential"]
    assert req["year"] == ["1995"]
    assert req["month"] == ["03"]
    assert req["day"] == [f"{d:02d}" for d in range(1, 32)]
    assert len(req["day"]) == 31
    assert req["time"] == ["00:00"]
    assert req["pressure_level"] == ["500"]
    assert req["area"] == [-15, -80, -45, -30]
    assert req["data_format"] == "grib"
    assert req["download_format"] == "unarchived"


# --- _resolve_years / _resolve_months ------------------------------------------------


def test_resolve_years_range() -> None:
    assert cli._resolve_years([], 1990, 1992) == [1990, 1991, 1992]


def test_resolve_years_start_only() -> None:
    assert cli._resolve_years([], 1990, None) == [1990]


def test_resolve_years_explicit_dedup_sorted() -> None:
    assert cli._resolve_years([2000, 1995, 2000], None, None) == [1995, 2000]


def test_resolve_years_conflict() -> None:
    with pytest.raises(typer.BadParameter):
        cli._resolve_years([1990], 1980, None)


def test_resolve_years_end_without_start() -> None:
    with pytest.raises(typer.BadParameter):
        cli._resolve_years([], None, 2000)


def test_resolve_years_no_args() -> None:
    with pytest.raises(typer.BadParameter):
        cli._resolve_years([], None, None)


def test_resolve_months_default_all() -> None:
    units = cli._resolve_months([1995], [])
    assert len(units) == 12
    assert [u.month for u in units] == list(range(1, 13))
    assert all(u.year == 1995 for u in units)


def test_resolve_months_explicit_dedup_sorted() -> None:
    units = cli._resolve_months([1995], [3, 1, 3])
    assert [u.month for u in units] == [1, 3]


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
    unit = era5.Unit(1995, 3)
    client = FakeCdsClient(content=b"GRIBDATA")
    res = await era5.download_unit(client, sem, unit, tmp_path)
    assert res.status == "ok"
    assert res.size > 0
    dest = tmp_path / unit.out_name
    assert dest.read_bytes() == b"GRIBDATA"
    # el .part fue renombrado y no quedó
    assert not (tmp_path / "era5.199503.z500.part").exists()
    assert not dest.with_suffix(".grib2.part").exists()
    # la llamada al cliente llevó los 3 args correctos
    assert len(client.calls) == 1
    call = client.calls[0]
    assert call["dataset"] == config.DATASET
    assert call["request"] == unit.request()


async def test_download_unit_error(tmp_path: Path, sem: asyncio.Semaphore) -> None:
    unit = era5.Unit(1995, 3)
    client = FakeCdsClient(error=RuntimeError("cola del CDS caída"))
    res = await era5.download_unit(client, sem, unit, tmp_path)
    assert res.status == "error"
    assert "cola del CDS caída" in res.detail
    assert not (tmp_path / unit.out_name).exists()


async def test_download_unit_skipped(tmp_path: Path, sem: asyncio.Semaphore) -> None:
    unit = era5.Unit(1995, 3)
    (tmp_path / unit.out_name).write_bytes(b"ya")
    client = FakeCdsClient()
    res = await era5.download_unit(client, sem, unit, tmp_path)
    assert res.status == "skipped"
    assert client.calls == []  # no se descargó nada


async def test_download_unit_force_redownloads(tmp_path: Path, sem: asyncio.Semaphore) -> None:
    unit = era5.Unit(1995, 3)
    (tmp_path / unit.out_name).write_bytes(b"viejo")
    client = FakeCdsClient(content=b"NUEVO")
    res = await era5.download_unit(client, sem, unit, tmp_path, force=True)
    assert res.status == "ok"
    assert (tmp_path / unit.out_name).read_bytes() == b"NUEVO"
    assert len(client.calls) == 1


# --- check_credentials ---------------------------------------------------------------


def test_check_credentials_absent(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(config, "CDSAPIRC", tmp_path / "no-existe.cdsapirc")
    monkeypatch.delenv("CDSAPI_URL", raising=False)
    monkeypatch.delenv("CDSAPI_KEY", raising=False)
    msg = era5.check_credentials()
    assert msg is not None
    assert "credenciales" in msg.lower()


def test_check_credentials_present_file(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    rc = tmp_path / ".cdsapirc"
    rc.write_text("url: https://cds.climate.copernicus.eu/api\nkey: tok\n")
    monkeypatch.setattr(config, "CDSAPIRC", rc)
    assert era5.check_credentials() is None


def test_check_credentials_present_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(config, "CDSAPIRC", tmp_path / "no-existe.cdsapirc")
    monkeypatch.setenv("CDSAPI_URL", "https://cds.climate.copernicus.eu/api")
    monkeypatch.setenv("CDSAPI_KEY", "tok")
    assert era5.check_credentials() is None
