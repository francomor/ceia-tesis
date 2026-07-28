"""Shared helpers for the PRONOSEQ IS15d model notebooks (R->Python migration).

This module centralizes logic reused across ``01_pronoseq_base``,
``02_pronoseq_v5`` and ``03_pronoseq_v4_1_1``. It mirrors the R functions found in
the client scripts (``HSS()``, ``metricas_binarias()``, ``opt_threshold*()`` and
``split_temporal*()``) so the notebooks stay thin and faithful to the original code.

Code is in English (repo convention); user-facing labels live in the notebooks.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import numpy.typing as npt
import pandas as pd

# --------------------------------------------------------------------------- #
# Domain constants
# --------------------------------------------------------------------------- #

TARGET = "PPT_GE30_T15"
DATE_COL = "date"

# Seasonal windows used by the client (RF trained one model per season).
SEASONS: dict[str, tuple[int, ...]] = {
    "NDJF": (11, 12, 1, 2),
    "MAMJ": (3, 4, 5, 6),
    "JASO": (7, 8, 9, 10),
}

# Columns that are NEVER predictors: identifiers, day-0 precip, every *_T15
# outcome/forecast column (target leakage) and the SMN hindcast columns.
_NON_PREDICTORS = {DATE_COL, "day", "PPT_mm", "month", "season", "year", "c"}


def _predictor_columns(df: pd.DataFrame) -> list[str]:
    """Derive the predictor list by exclusion (mirrors the R predictor set).

    Drops identifiers, ``PPT_mm`` (day-0), every ``*_T15`` outcome and the
    ``fcast_*`` hindcast columns. The remaining ~34 columns are the predictors
    (drought, heat, humidity, ADVEC, ENSO, MJO, SST zones, AAO, blocking and
    area-anomaly features).
    """
    cols = []
    for c in df.columns:
        if c in _NON_PREDICTORS:
            continue
        if c.endswith("_T15") or c.startswith("fcast_"):
            continue
        cols.append(c)
    return cols


# V5 physical interaction terms (built from base columns present in PICO).
# The further V5 vars (T850_T500_*, HR500_*, V850_AVE_Tm5, N_dias_*) do NOT exist
# in PRONOSEQ_dataset_PICO.csv -> documented as missing in the V5 notebook.
def add_v5_interactions(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Add the three V5 interaction features. Returns (df, new_column_names)."""
    out = df.copy()
    out["SEQ_CALOR"] = out["PPT_LE5_Tm20"] * out["N_TMAX_GE35_Tm20"]
    out["SEQ_HUMEDAD"] = out["PPT_LE5_Tm20"] * out["HR_AVE_Tm5"]
    out["CALOR_HUMEDAD"] = out["N_TMAX_GE35_Tm20"] * out["HR_AVE_Tm5"]
    return out, ["SEQ_CALOR", "SEQ_HUMEDAD", "CALOR_HUMEDAD"]


# --------------------------------------------------------------------------- #
# Data loading
# --------------------------------------------------------------------------- #


def load_pico(path: str) -> tuple[pd.DataFrame, list[str]]:
    """Load ``PRONOSEQ_dataset_PICO.csv`` and return ``(df, predictors)``.

    - Parses ``date`` as ``dd/mm/YYYY``.
    - Drops the trailing empty rows and rows without a target.
    - Adds ``month``, ``year`` and ``season`` (NDJF/MAMJ/JASO).
    - Casts the binary target ``PPT_GE30_T15`` to int.
    """
    df = pd.read_csv(path)
    df = df.dropna(subset=[DATE_COL])
    df[DATE_COL] = pd.to_datetime(df[DATE_COL], format="%d/%m/%Y", errors="coerce")
    df = df.dropna(subset=[DATE_COL]).reset_index(drop=True)

    df["month"] = df[DATE_COL].dt.month
    df["year"] = df[DATE_COL].dt.year
    month_to_season = {m: s for s, months in SEASONS.items() for m in months}
    df["season"] = df["month"].map(month_to_season)

    predictors = _predictor_columns(df)
    # Keep rows with a usable target and complete predictors.
    df = df.dropna(subset=[TARGET]).reset_index(drop=True)
    df[TARGET] = df[TARGET].round().astype(int)
    return df, predictors


# --------------------------------------------------------------------------- #
# Metrics (mirror the R HSS() and metricas_binarias())
# --------------------------------------------------------------------------- #


def hss(tp: int, tn: int, fp: int, fn: int) -> float:
    """Heidke Skill Score, exact formula from the R scripts."""
    denom = (tp + fn) * (fn + tn) + (tp + fp) * (fp + tn)
    if denom == 0:
        return 0.0
    return 2.0 * (tp * tn - fp * fn) / denom


def binary_metrics(y_true: npt.ArrayLike, y_pred: npt.ArrayLike) -> dict[str, float]:
    """Confusion-matrix metrics for the positive class (event = 1)."""
    y_true = np.asarray(y_true).astype(int)
    y_pred = np.asarray(y_pred).astype(int)
    tp = int(np.sum((y_pred == 1) & (y_true == 1)))
    tn = int(np.sum((y_pred == 0) & (y_true == 0)))
    fp = int(np.sum((y_pred == 1) & (y_true == 0)))
    fn = int(np.sum((y_pred == 0) & (y_true == 1)))
    sens = tp / (tp + fn) if (tp + fn) else 0.0
    spec = tn / (tn + fp) if (tn + fp) else 0.0
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    acc = (tp + tn) / (tp + tn + fp + fn) if (tp + tn + fp + fn) else 0.0
    return {
        "TP": tp,
        "TN": tn,
        "FP": fp,
        "FN": fn,
        "sensitivity": sens,
        "specificity": spec,
        "precision": prec,
        "accuracy": acc,
        "HSS": hss(tp, tn, fp, fn),
    }


# --------------------------------------------------------------------------- #
# Threshold optimization (base = HSS; V5 = weighted)
# --------------------------------------------------------------------------- #


def opt_threshold(
    y_true: npt.ArrayLike,
    proba: npt.ArrayLike,
    metric: str = "hss",
    grid: npt.NDArray[np.float64] = np.arange(0.05, 0.51, 0.01),
) -> tuple[float, float]:
    """Scan thresholds, return ``(best_threshold, best_score)`` for ``metric``.

    ``metric`` in {"hss", "f1"}. Mirrors the base-script ``opt_threshold()``.
    """
    best_t, best_s = 0.5, -np.inf
    for t in grid:
        m = binary_metrics(y_true, np.asarray(proba) >= t)
        if metric == "f1":
            p, r = m["precision"], m["sensitivity"]
            score = 2 * p * r / (p + r) if (p + r) else 0.0
        else:
            score = m["HSS"]
        if score > best_s:
            best_t, best_s = float(t), float(score)
    return best_t, best_s


def opt_threshold_weighted(
    y_true: npt.ArrayLike,
    proba: npt.ArrayLike,
    w: tuple[float, float, float] = (0.45, 0.35, 0.20),
    min_sens: float = 0.20,
    grid: npt.NDArray[np.float64] = np.arange(0.30, 0.76, 0.01),
) -> tuple[float, float]:
    """V5 weighted threshold: ``w0*HSS + w1*Sens + w2*Spec`` with a sensitivity floor."""
    best_t, best_s = 0.5, -np.inf
    for t in grid:
        m = binary_metrics(y_true, np.asarray(proba) >= t)
        if m["sensitivity"] < min_sens:
            continue
        score = w[0] * m["HSS"] + w[1] * m["sensitivity"] + w[2] * m["specificity"]
        if score > best_s:
            best_t, best_s = float(t), float(score)
    if not np.isfinite(best_s):  # floor never met -> fall back to plain HSS
        return opt_threshold(y_true, proba, "hss", grid)
    return best_t, best_s


# --------------------------------------------------------------------------- #
# Temporal split strategies (mirror split_temporal_multi() — 10 methods)
# --------------------------------------------------------------------------- #


@dataclass
class Fold:
    """One train/valid/test partition, as boolean masks over the season frame."""

    fold_id: str
    train: np.ndarray
    valid: np.ndarray
    test: np.ndarray
    meta: dict[str, Any] = field(default_factory=dict)


def _masks_from_years(
    years: pd.Series,
    train_y: Sequence[int],
    valid_y: Sequence[int],
    test_y: Sequence[int],
) -> tuple[npt.NDArray[np.bool_], npt.NDArray[np.bool_], npt.NDArray[np.bool_]]:
    return (
        years.isin(train_y).to_numpy(),
        years.isin(valid_y).to_numpy(),
        years.isin(test_y).to_numpy(),
    )


def make_folds(
    df_season: pd.DataFrame,
    method: str = "holdout_temporal",
    train_frac: float = 0.60,
    valid_frac: float = 0.20,
    year_col: str = "year",
) -> list[Fold]:
    """Return a list of :class:`Fold` for ``method``.

    Implements the 10 strategies of the refactored R script. Splits operate on
    whole years (no leakage / no shuffling).
    """
    years = df_season[year_col]
    uniq = sorted(years.unique())
    n = len(uniq)
    folds: list[Fold] = []

    if method == "holdout_temporal":
        n_tr = int(n * train_frac)
        n_va = int(n * valid_frac)
        tr, va, te = uniq[:n_tr], uniq[n_tr : n_tr + n_va], uniq[n_tr + n_va :]
        m = _masks_from_years(years, tr, va, te)
        folds.append(Fold("holdout", *m, {"test_years": te}))

    elif method == "rolling_origin":
        win = 8
        for i in range(win, n - 1):
            tr = uniq[i - win : i - 1]
            va = [uniq[i - 1]]
            te = [uniq[i]]
            folds.append(
                Fold(f"roll_{uniq[i]}", *_masks_from_years(years, tr, va, te), {"test_years": te})
            )

    elif method in ("expanding_window", "nested_temporal_cv"):
        start = 5
        for i in range(start, n - 2):
            tr = uniq[:i]
            va = uniq[i : i + 2]
            te = [uniq[i + 2]]
            folds.append(
                Fold(
                    f"exp_{uniq[i + 2]}", *_masks_from_years(years, tr, va, te), {"test_years": te}
                )
            )

    elif method == "blocked_cv":
        blocks = [uniq[i : i + 2] for i in range(0, n, 2)]
        for bi, blk in enumerate(blocks):
            tr = [y for y in uniq if y not in blk]
            # carve a small validation tail out of train
            va, tr = tr[-2:], tr[:-2]
            folds.append(
                Fold(f"block_{bi}", *_masks_from_years(years, tr, va, blk), {"test_years": blk})
            )

    elif method in ("loyo", "buffered_loyo"):
        buffer = 1 if method == "buffered_loyo" else 0
        for ty in uniq:
            excl = (
                {ty}
                | {ty - d for d in range(1, buffer + 1)}
                | {ty + d for d in range(1, buffer + 1)}
            )
            prior = [y for y in uniq if y < ty and y not in excl]
            if len(prior) < 3:
                continue
            n_tr = int(len(prior) * 0.75)
            tr, va = prior[:n_tr], prior[n_tr:]
            folds.append(
                Fold(f"loyo_{ty}", *_masks_from_years(years, tr, va, [ty]), {"test_years": [ty]})
            )

    elif method == "climate_regime":
        # ENSO 1+2 anomaly sign as a crude regime proxy: test on the negative
        # (Niña-like) tail, train on the rest.
        anom = df_season.get("ENSO1_2_ANOM_Tm7")
        if anom is None:
            return make_folds(df_season, "holdout_temporal", train_frac, valid_frac, year_col)
        nina = years[anom < anom.quantile(0.33)].unique()
        rest = [y for y in uniq if y not in set(nina)]
        va, tr = rest[-2:], rest[:-2]
        folds.append(
            Fold(
                "regime_nina",
                *_masks_from_years(years, tr, va, list(nina)),
                {"test_years": list(nina)},
            )
        )

    elif method == "decade_split":
        decades = sorted({(y // 10) * 10 for y in uniq})
        for dec in decades:
            te = [y for y in uniq if (y // 10) * 10 == dec]
            prior = [y for y in uniq if y not in te]
            if not prior:
                continue
            va, tr = prior[-2:], prior[:-2]
            folds.append(
                Fold(f"decade_{dec}", *_masks_from_years(years, tr, va, te), {"test_years": te})
            )

    elif method == "hindcast_rolling":
        # Expanding test, one year at a time, over the operational hindcast window.
        for ty in [y for y in uniq if y >= 2018]:
            prior = [y for y in uniq if y < ty]
            if len(prior) < 5:
                continue
            n_tr = int(len(prior) * 0.8)
            tr, va = prior[:n_tr], prior[n_tr:]
            folds.append(
                Fold(f"hind_{ty}", *_masks_from_years(years, tr, va, [ty]), {"test_years": [ty]})
            )

    else:
        raise ValueError(f"método de split desconocido: {method}")

    return [f for f in folds if f.train.any() and f.test.any()]


SPLIT_METHODS = [
    "holdout_temporal",
    "rolling_origin",
    "expanding_window",
    "nested_temporal_cv",
    "blocked_cv",
    "loyo",
    "buffered_loyo",
    "climate_regime",
    "decade_split",
    "hindcast_rolling",
]
