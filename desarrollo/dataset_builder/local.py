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


def forward_sum_incl(s: pd.Series, n: int) -> pd.Series:
    """Sum over the FUTURE window ``[d0..d0+n-1]`` (INCLUDES d0).

    NaN on the last n-1 rows. The client's Excel computes the PPT bins
    (LE15/GT15/GE60/GE80) over this include-d0 15-day window (``PPT_mmT15``), distinct
    from the exclude-d0 window it uses for the IS15d target (see DECISIONES.md).
    """
    rev = s.iloc[::-1]
    return rev.rolling(n, min_periods=n).sum().iloc[::-1]


def forward_count_ge(s: pd.Series, n: int, thr: float) -> pd.Series:
    """Count of days with ``value >= thr`` in the FUTURE window ``[d0+1..d0+n]``.

    NaN on the last n rows, where the future window is not fully observed. Mirrors
    ``forward_sum`` (shift(-1) before the reversed rolling) so the exclude-d0 ``_T15``
    convention is uniform across targets.
    """
    rev = (s >= thr).astype(float).shift(-1).iloc[::-1]
    return rev.rolling(n, min_periods=n).sum().iloc[::-1]


def forward_count_ge_incl(s: pd.Series, n: int, thr: float) -> pd.Series:
    """Count of days with ``value >= thr`` in the FUTURE window ``[d0..d0+n-1]`` (INCLUDES d0).

    NaN on the last n-1 rows. The client's ``TMAX_5d_GE35_T15`` counts hot days over this
    include-d0 window (``=COUNTIF(B[d]:B[d+14],">34")``), not the exclude-d0 one.
    """
    rev = (s >= thr).astype(float).iloc[::-1]
    return rev.rolling(n, min_periods=n).sum().iloc[::-1]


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

    # Dos ventanas futuras, fieles al Excel del cliente (ver DECISIONES.md):
    #  - target IS15d PPT_GE30_T15: EXCLUDE-d0 [d0+1..d0+15] (reproduce PICO al 99,98%).
    #  - bins LE15/GT15/GE60/GE80 y TMAX_5d_GE35: INCLUDE-d0 [d0..d0+14] (PPT_mmT15 del Excel,
    #    fórmula =COUNTIF(B[d]:B[d+14],...) / bins same-row sobre la acumulación include-d0).
    acc15_tgt = forward_sum(ppt, config.LOOKAHEAD)        # target [d0+1..d0+15]
    acc15_bin = forward_sum_incl(ppt, config.LOOKAHEAD)   # bins   [d0..d0+14]
    dry20 = trailing_sum(ppt, config.PPT_DRY_WINDOW)      # prior 20-day accumulation
    # >= TMAX_RUN días calientes (TMAX>=35) en la ventana futura include-d0 [d0..d0+14]
    # (conteo, como el cliente; NO una racha consecutiva).
    hot_days15 = forward_count_ge_incl(tmax, config.LOOKAHEAD, config.TMAX_HOT_C)
    run5 = (hot_days15 >= config.TMAX_RUN).astype("float")
    run5[hot_days15.isna()] = float("nan")
    dry_now = (dry20 <= config.PPT_DRY_MM).astype("float")
    dry_now[dry20.isna()] = float("nan")  # warm-up: sin 20 días previos no es "0=no seco"

    b = config.PPT_BINS_MM
    out = pd.DataFrame(index=idx)
    out["PPT_mm"] = ppt
    out["PPT_LE15_T15"] = (acc15_bin <= b["LE15"]).astype("float")
    out["PPT_GT15_T15"] = (acc15_bin > b["LE15"]).astype("float")
    out["PPT_GE30_T15"] = (acc15_tgt >= b["GE30"]).astype("float")   # target IS15d (clean)
    out["PPT_GE60_T15"] = (acc15_bin >= b["GE60"]).astype("float")
    out["PPT_GE80_T15"] = (acc15_bin >= b["GE80"]).astype("float")
    out["TMAX_5d_GE35_T15"] = run5
    out["TMAX_5d_GE35_X_PPT_LE5_T15"] = run5 * dry_now
    out["PPT_LE5_Tm20"] = dry_now
    out["N_TMAX_GE35_Tm20"] = trailing_count_ge(tmax, config.TMAX_WINDOW, config.TMAX_HOT_C)
    # where the future window is unobserved, the *_T15 columns must stay NaN, not 0/1
    for col in ("PPT_LE15_T15", "PPT_GT15_T15", "PPT_GE60_T15", "PPT_GE80_T15"):
        out.loc[acc15_bin.isna(), col] = float("nan")
    out.loc[acc15_tgt.isna(), "PPT_GE30_T15"] = float("nan")
    out.loc[run5.isna(), ["TMAX_5d_GE35_T15", "TMAX_5d_GE35_X_PPT_LE5_T15"]] = float("nan")
    return out
