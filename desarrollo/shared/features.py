"""Feature helpers shared by training (``model_pipeline``) and inference.

These functions rebuild, on any dataframe with the builder's 40-column contract,
the exact feature set the global XGBoost was trained with: temporal metadata +
V5 interactions, the cyclic month encoding + season one-hot, and the interior
imputation policy. They were moved here from ``model_pipeline.prepare``/
``model_pipeline.train`` so ``shared.inference`` can apply them to the
unprepared tail (prediction rows) without duplicating logic — a single home for
the policy prevents silent train/serving skew.

Note: unlike the rest of ``shared`` (download infrastructure with zero project
dependencies), this module depends on ``model_pipeline`` (pandas, numpy). It is
NOT re-exported by ``shared/__init__.py`` on purpose: the downloaders keep
importing ``shared`` without pulling the modelling stack.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from model_pipeline import config, folds
from model_pipeline.metrics import DATE_COL, MONTH_TO_SEASON, SEASONS, add_v5_interactions

if TYPE_CHECKING:  # only for type hints
    import pandas as pd


def add_temporal_metadata(df: "pd.DataFrame") -> "pd.DataFrame":
    """Add month/year/season/season_year and the V5 interactions."""
    out = df.copy()
    out["month"] = out[DATE_COL].dt.month
    out["year"] = out[DATE_COL].dt.year
    out["season"] = out["month"].map(MONTH_TO_SEASON)
    out["season_year"] = 0
    for season in SEASONS:
        mask = out["season"] == season
        out.loc[mask, "season_year"] = folds.season_year(out.loc[mask, DATE_COL], season)
    out, _ = add_v5_interactions(out)
    return out


def add_derived_features(df: "pd.DataFrame") -> "pd.DataFrame":
    """Add the global-model features: month sin/cos + season one-hot (fixed order)."""
    out = df.copy()
    out["month_sin"] = np.sin(2 * np.pi * out["month"] / 12)
    out["month_cos"] = np.cos(2 * np.pi * out["month"] / 12)
    for season in SEASONS:
        out[f"season_{season}"] = (out["season"] == season).astype(float)
    return out


def impute_interior(df: "pd.DataFrame", predictors: list[str],
                    *, keep_tail: bool = False) -> "tuple[pd.DataFrame, dict[str, int]]":
    """The single train/serving imputation policy for predictor gaps.

    Continuous predictors: time interpolation, interior only. Binary/categorical
    (blocking flags, MJO phase): persistence (ffill). Both capped at
    ``INTERP_LIMIT_DAYS``.

    ``keep_tail`` is the one train/serving difference, made explicit:
    - ``False`` (training): nothing is invented after the last observed value —
      the ffill of stepwise columns is rolled back on the tail.
    - ``True`` (inference): stepwise columns persist into the tail (up to the
      cap) as an implicit short-range forecast, and so do the slow-cadence
      columns in ``PERSIST_TAIL_PREDICTORS`` (ENSO, weekly publication); the
      remaining continuous columns never extrapolate, so rows whose predictors
      stay NaN never become the prediction date.

    Returns ``(df, report)`` where report maps column -> values imputed.
    """
    out = df.set_index(DATE_COL)
    stepwise = set(config.BINARY_PREDICTORS) | set(config.CATEGORICAL_PREDICTORS)
    if keep_tail:
        stepwise |= set(config.PERSIST_TAIL_PREDICTORS)
    report: dict[str, int] = {}
    for col in predictors:
        if col not in out.columns:
            continue
        n_before = int(out[col].isna().sum())
        if n_before == 0:
            continue
        if col in stepwise:
            filled = out[col].ffill(limit=config.INTERP_LIMIT_DAYS)
            if not keep_tail:
                last_valid = out[col].last_valid_index()
                filled.loc[filled.index > last_valid] = float("nan")
            out[col] = filled
        else:
            out[col] = out[col].interpolate(
                method="time", limit=config.INTERP_LIMIT_DAYS, limit_area="inside"
            )
        n_after = int(out[col].isna().sum())
        if n_before - n_after:
            report[col] = n_before - n_after
    return out.reset_index(), report
