"""Pure split logic: season-year assignment, train/test cut and monthly LOMO folds.

The requested CV is *within-season by month* (leave-one-month-out, all years), a
strategy none of the 10 year-based methods in ``notebooks/pronoseq_ml.make_folds``
implements — hence this module.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import cast

import numpy as np
import pandas as pd

from . import config
from .metrics import SEASONS


def season_year(dates: pd.Series, season: str) -> pd.Series:
    """Season-instance year. NDJF straddles the calendar year: Nov/Dec belong to
    the *following* year (NDJF 2015 = Nov-Dec 2014 + Jan-Feb 2015), so a whole
    season instance is never split between train and test. MAMJ/JASO use the
    calendar year."""
    years = dates.dt.year
    if season == "NDJF":
        return cast("pd.Series[int]", years + dates.dt.month.isin((11, 12)).astype(int))
    return cast("pd.Series[int]", years)


def split_train_test(
    df_season: pd.DataFrame,
    test_years_n: int = config.TEST_YEARS_N,
) -> tuple[pd.DataFrame, pd.DataFrame, list[int]]:
    """Chronological cut by whole season-years: the last ``test_years_n`` go to
    test, the rest is the CV/training pool. No shuffling, no shared rows."""
    uniq = sorted(df_season["season_year"].unique())
    if len(uniq) <= test_years_n:
        raise ValueError(
            f"muy pocos años de temporada ({len(uniq)}) para reservar {test_years_n} de test"
        )
    test_years = [int(y) for y in uniq[-test_years_n:]]
    is_test = df_season["season_year"].isin(test_years)
    return df_season[~is_test].copy(), df_season[is_test].copy(), test_years


@dataclass
class MonthFold:
    """One leave-one-month-out partition, as boolean masks over the train pool."""

    fold_id: str
    valid_month: int
    train: np.ndarray
    valid: np.ndarray


def _lomo(
    df_train: pd.DataFrame, months_iter: Iterable[int], label: str, buffer_days: int
) -> list[MonthFold]:
    """Leave-one-month-out folds pooling all years.

    For each month ``m``: valid = rows of month ``m`` (every year), train = rows
    of the other months. Train rows whose target window ``[d+1, d+buffer_days]``
    reaches into the valid month are purged (the target looks 15 days ahead, so
    the last rows of a train month overlap the label period of the adjacent
    valid month). The 15-day window spans at most two calendar months, so
    checking both endpoints covers every overlap.
    """
    months = df_train["month"].to_numpy()
    dates = pd.to_datetime(df_train["date"])
    m_start = (dates + pd.Timedelta(days=1)).dt.month.to_numpy()
    m_end = (dates + pd.Timedelta(days=buffer_days)).dt.month.to_numpy()

    folds: list[MonthFold] = []
    for m in months_iter:
        valid = months == m
        train = ~valid & (m_start != m) & (m_end != m)
        if not valid.any() or not train.any():
            continue
        folds.append(MonthFold(f"lomo_{label}_m{m:02d}", m, train, valid))
    return folds


def month_folds(
    df_train: pd.DataFrame, season: str, buffer_days: int = config.TARGET_WINDOW_DAYS
) -> list[MonthFold]:
    """LOMO within one season (4 folds), pooling all years."""
    return _lomo(df_train, SEASONS[season], season, buffer_days)


def month_folds_global(
    df_train: pd.DataFrame, buffer_days: int = config.TARGET_WINDOW_DAYS
) -> list[MonthFold]:
    """LOMO over the whole year (12 folds) for the global model."""
    return _lomo(df_train, range(1, 13), "global", buffer_days)
