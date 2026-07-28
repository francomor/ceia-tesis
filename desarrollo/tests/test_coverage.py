"""Tests de cobertura por nombre de archivo (sin abrir datos, sin red)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import pytest

from dataset_builder import coverage


def _touch(d: Any, names: Any) -> None:
    d.mkdir(parents=True, exist_ok=True)
    for n in names:
        (d / n).write_bytes(b"")


def test_daily_detects_gap(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    d = tmp_path / "gpm"
    # falta el 2024-01-02 entre el 01 y el 03
    _touch(
        d,
        [
            "imerg.nrt-late.20240101.liquid.tif",
            "imerg.nrt-late.20240103.liquid.tif",
        ],
    )
    monkeypatch.setitem(coverage.SOURCES["gpm"], "dir", d)
    cov = coverage.scan("gpm")
    assert cov.inicio == pd.Timestamp("2024-01-01")
    assert cov.fin == pd.Timestamp("2024-01-03")
    assert len(cov.present) == 2
    assert coverage.missing_dates("gpm") == ["2024-01-02"]


def test_gfs_dedupes_multiple_files_per_date(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    d = tmp_path / "gfs"
    _touch(
        d,
        [
            "gfs.20210101.t00z.500-hgt.anl.grib2",
            "gfs.20210101.t00z.sfc-rh.anl.grib2",
            "gfs.20210101.t00z.500-tmp-rh.anl.grib2",
            "gfs.20210102.t00z.500-hgt.anl.grib2",
        ],
    )
    monkeypatch.setitem(coverage.SOURCES["gfs"], "dir", d)
    cov = coverage.scan("gfs")
    assert len(cov.present) == 2  # dos fechas, no cuatro archivos
    assert cov.missing == []


def test_yearly_tmax_gap(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    d = tmp_path / "tmax"
    _touch(d, ["tmax.2020.nc", "tmax.2022.nc"])  # falta 2021
    monkeypatch.setitem(coverage.SOURCES["tmax"], "dir", d)
    cov = coverage.scan("tmax")
    assert cov.freq == "Y"
    assert coverage.missing_dates("tmax") == ["2021"]


def test_sst_final_names(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # el descargador SST siempre guarda con el nombre final ...{date}.nc (la prelim solo
    # es URL de fallback), así que en disco la fecha queda seguida de un punto.
    d = tmp_path / "sst"
    _touch(
        d,
        [
            "oisst-avhrr-v02r01.20260101.nc",
            "oisst-avhrr-v02r01.20260102.nc",
        ],
    )
    monkeypatch.setitem(coverage.SOURCES["sst"], "dir", d)
    cov = coverage.scan("sst")
    assert len(cov.present) == 2
    assert cov.missing == []


def test_empty_dir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    d = tmp_path / "gpm"
    d.mkdir()
    monkeypatch.setitem(coverage.SOURCES["gpm"], "dir", d)
    cov = coverage.scan("gpm")
    assert cov.present == [] and cov.missing == []
    assert cov.inicio is None and cov.fin is None


def test_missing_ranges_groups_consecutive(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    d = tmp_path / "gpm"
    # presentes: 01, 05, 06, 10  -> faltan 02-03-04 (tramo) y 07-08-09 (tramo)
    _touch(d, [f"imerg.nrt-late.202401{dd:02d}.liquid.tif" for dd in (1, 5, 6, 10)])
    monkeypatch.setitem(coverage.SOURCES["gpm"], "dir", d)
    assert coverage.missing_ranges("gpm") == [
        ("2024-01-02", "2024-01-04", 3),
        ("2024-01-07", "2024-01-09", 3),
    ]


def test_missing_ranges_single_day(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    d = tmp_path / "gfs"
    _touch(
        d, ["gfs.20210101.t00z.500-hgt.anl.grib2", "gfs.20210103.t00z.500-hgt.anl.grib2"]
    )  # falta solo el 02
    monkeypatch.setitem(coverage.SOURCES["gfs"], "dir", d)
    assert coverage.missing_ranges("gfs") == [("2021-01-02", "2021-01-02", 1)]


def test_coverage_table_shape(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    d = tmp_path / "gpm"
    _touch(d, ["imerg.nrt-late.20240101.liquid.tif"])
    monkeypatch.setitem(coverage.SOURCES["gpm"], "dir", d)
    tbl = coverage.coverage_table(["gpm"])
    assert list(tbl.columns) == ["granularidad", "inicio", "fin", "presentes", "faltantes"]
    assert tbl.loc["gpm", "inicio"] == "2024-01-01"
    assert tbl.loc["gpm", "presentes"] == 1
