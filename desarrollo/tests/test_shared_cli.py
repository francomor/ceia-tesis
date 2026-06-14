"""Tests de shared.cli.resolve_dates (validación XOR de opciones de fecha)."""

from __future__ import annotations

import pytest
import typer

from shared import cli


def test_resolve_dates_days_only():
    from datetime import date

    # recent_dates usa date.today(); solo verificamos longitud y orden descendente.
    out = cli.resolve_dates(start=None, end=None, days=3)
    assert len(out) == 3
    assert out == sorted(out, reverse=True)
    del date  # noqa: F821 — import local solo para claridad


def test_resolve_dates_start_only():
    assert cli.resolve_dates(start="20240101", end=None, days=None) == ["20240101"]


def test_resolve_dates_start_end_range():
    out = cli.resolve_dates(start="20240101", end="20240102", days=None)
    assert out == ["20240101", "20240102"]


def test_resolve_dates_days_and_start_conflict():
    with pytest.raises(typer.BadParameter):
        cli.resolve_dates(start="20240101", end=None, days=3)


def test_resolve_dates_nothing():
    with pytest.raises(typer.BadParameter):
        cli.resolve_dates(start=None, end=None, days=None)
