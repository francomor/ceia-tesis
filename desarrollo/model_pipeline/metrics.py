"""Domain metrics and predictor selection for the PRONOSEQ IS15d model.

Pure functions copied from ``notebooks/pronoseq_ml.py`` (which mirrors the client's
R scripts: ``HSS()``, ``metricas_binarias()``, ``opt_threshold*()``). Copied — not
imported — because ``pronoseq_ml.py`` lives in ``notebooks/`` and is not an
installable package; the sys.path coupling would be more fragile than this ~80-line
stable copy. Keep both in sync if the formulas ever change.
"""

from __future__ import annotations

import numpy as np
import numpy.typing as npt
import pandas as pd

TARGET = "PPT_GE30_T15"
DATE_COL = "date"

# Seasonal windows used by the client (one model per season).
SEASONS: dict[str, tuple[int, ...]] = {
    "NDJF": (11, 12, 1, 2),
    "MAMJ": (3, 4, 5, 6),
    "JASO": (7, 8, 9, 10),
}

# Single source of the month -> season mapping (derived once from SEASONS).
MONTH_TO_SEASON: dict[int, str] = {m: s for s, months in SEASONS.items() for m in months}


def season_of(month: int) -> str:
    """Season (NDJF/MAMJ/JASO) a calendar month belongs to."""
    return MONTH_TO_SEASON[month]


# Columns that are NEVER predictors: identifiers, day-0 precip, split metadata,
# every *_T15 outcome column (target leakage) and the SMN hindcast columns.
_NON_PREDICTORS = {
    DATE_COL,
    "day",
    "PPT_mm",
    "month",
    "season",
    "year",
    "season_year",
    "c",
}


def predictor_columns(df: pd.DataFrame) -> list[str]:
    """Derive the predictor list by exclusion (mirrors the R predictor set)."""
    cols = []
    for c in df.columns:
        if c in _NON_PREDICTORS:
            continue
        if c.endswith("_T15") or c.startswith("fcast_"):
            continue
        cols.append(c)
    return cols


def add_v5_interactions(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Add the three V5 physical interaction features. Returns (df, new_names)."""
    out = df.copy()
    out["SEQ_CALOR"] = out["PPT_LE5_Tm20"] * out["N_TMAX_GE35_Tm20"]
    out["SEQ_HUMEDAD"] = out["PPT_LE5_Tm20"] * out["HR_AVE_Tm5"]
    out["CALOR_HUMEDAD"] = out["N_TMAX_GE35_Tm20"] * out["HR_AVE_Tm5"]
    return out, ["SEQ_CALOR", "SEQ_HUMEDAD", "CALOR_HUMEDAD"]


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


def opt_threshold(
    y_true: npt.ArrayLike,
    proba: npt.ArrayLike,
    metric: str = "hss",
    grid: npt.NDArray[np.float64] = np.arange(0.05, 0.51, 0.01),
) -> tuple[float, float]:
    """Scan thresholds, return ``(best_threshold, best_score)`` for ``metric``."""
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
