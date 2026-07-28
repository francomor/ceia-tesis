"""Tests de shared.dates (lógica pura de fechas)."""

from __future__ import annotations

from datetime import date

from shared import dates


def test_date_range_inclusive() -> None:
    out = list(dates.date_range("20240101", "20240103"))
    assert out == ["20240101", "20240102", "20240103"]


def test_date_range_single_day() -> None:
    assert list(dates.date_range("20240101", "20240101")) == ["20240101"]


def test_date_range_reversed() -> None:
    out = list(dates.date_range("20240103", "20240101"))
    assert out == ["20240103", "20240102", "20240101"]


def test_recent_dates_descending_fixed_today() -> None:
    out = dates.recent_dates(3, today=date(2024, 1, 10))
    assert out == ["20240110", "20240109", "20240108"]


def test_recent_dates_length() -> None:
    assert len(dates.recent_dates(7, today=date(2024, 6, 1))) == 7
