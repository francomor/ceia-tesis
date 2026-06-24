"""Local meteorological features and targets (pure, testable).

All functions take pandas Series indexed by a *continuous* daily DatetimeIndex (no
gaps) so that rolling/shift windows count calendar days, not row positions. Trailing
windows include d0 (``_TmN`` = ``[d0-(N-1)..d0]``); the target windows look ahead
(``_T15`` = ``[d0+1..d0+15]``) and are therefore never predictors.
"""

from __future__ import annotations

import pandas as pd

from . import config


def trailing_mean(s: pd.Series, n: int) -> pd.Series:
    """Mean over the trailing window ``[d0-(n-1)..d0]`` (NaN until n values exist)."""
    return s.rolling(n, min_periods=n).mean()


def trailing_count_ge(s: pd.Series, n: int, thr: float) -> pd.Series:
    """Count of days with ``value >= thr`` in the trailing window of n days."""
    return (s >= thr).rolling(n, min_periods=n).sum()


def trailing_sum(s: pd.Series, n: int) -> pd.Series:
    """Sum over the trailing window of n days."""
    return s.rolling(n, min_periods=n).sum()


def forward_sum(s: pd.Series, n: int) -> pd.Series:
    """Sum over the FUTURE window ``[d0+1..d0+n]`` (excludes d0).

    NaN on the last n rows, where the future window is not fully observed.
    """
    rev = s.shift(-1).iloc[::-1]
    return rev.rolling(n, min_periods=n).sum().iloc[::-1]


def has_forward_run_ge(s: pd.Series, run: int, thr: float, window: int) -> pd.Series:
    """1 if a run of ``run`` consecutive days with ``value >= thr`` ends within the
    future window ``[d0+1..d0+window]``, else 0 (NaN where the window is incomplete).
    """
    hot = (s >= thr).astype(float)
    run_end = hot.rolling(run, min_periods=run).sum().eq(run).astype(float)  # run ends at d
    # any run-end in [d0+1 .. d0+window]
    rev = run_end.shift(-1).iloc[::-1]
    fwd = rev.rolling(window, min_periods=window).max().iloc[::-1]
    return fwd


def build_local(ppt: pd.Series, tmax: pd.Series) -> pd.DataFrame:
    """Assemble the local-feature columns from daily PPT (mm) and TMAX (C).

    Inputs are reindexed onto their common continuous daily span before windowing.
    HR (and the ADVEC derivative) are out of the MVP — no reproducible source; see
    DECISIONES.md, decision 5.
    """
    idx = pd.date_range(
        min(ppt.index.min(), tmax.index.min()),
        max(ppt.index.max(), tmax.index.max()),
        freq="D",
    )
    ppt = ppt.reindex(idx)
    tmax = tmax.reindex(idx)

    acc15 = forward_sum(ppt, config.LOOKAHEAD)          # target accumulation [d0+1..d0+15]
    dry20 = trailing_sum(ppt, config.PPT_DRY_WINDOW)    # prior 20-day accumulation
    run5 = has_forward_run_ge(tmax, config.TMAX_RUN, config.TMAX_HOT_C, config.LOOKAHEAD)
    dry_now = (dry20 <= config.PPT_DRY_MM).astype("float")
    dry_now[dry20.isna()] = float("nan")  # warm-up: sin 20 días previos no es "0=no seco"

    b = config.PPT_BINS_MM
    out = pd.DataFrame(index=idx)
    out["PPT_mm"] = ppt
    out["PPT_LE15_T15"] = (acc15 <= b["LE15"]).astype("float")
    out["PPT_GT15_T15"] = (acc15 > b["LE15"]).astype("float")
    out["PPT_GE30_T15"] = (acc15 >= b["GE30"]).astype("float")   # target IS15d (clean)
    out["PPT_GE60_T15"] = (acc15 >= b["GE60"]).astype("float")
    out["PPT_GE80_T15"] = (acc15 >= b["GE80"]).astype("float")
    out["TMAX_5d_GE35_T15"] = run5
    out["TMAX_5d_GE35_X_PPT_LE5_T15"] = run5 * dry_now
    out["PPT_LE5_Tm20"] = dry_now
    out["N_TMAX_GE35_Tm20"] = trailing_count_ge(tmax, config.TMAX_WINDOW, config.TMAX_HOT_C)
    # where the future window is unobserved, the *_T15 columns must stay NaN, not 0/1
    mask_future = acc15.isna()
    for col in ("PPT_LE15_T15", "PPT_GT15_T15", "PPT_GE30_T15", "PPT_GE60_T15",
                "PPT_GE80_T15"):
        out.loc[mask_future, col] = float("nan")
    out.loc[run5.isna(), ["TMAX_5d_GE35_T15", "TMAX_5d_GE35_X_PPT_LE5_T15"]] = float("nan")
    return out
