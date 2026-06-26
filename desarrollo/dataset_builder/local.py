"""Local meteorological features and targets (pure, testable).

All functions take pandas Series indexed by a *continuous* daily DatetimeIndex (no
gaps) so that rolling/shift windows count calendar days, not row positions. Trailing
windows include d0 (``_TmN`` = ``[d0-(N-1)..d0]``); the target windows look ahead
(``_T15`` = ``[d0+1..d0+15]``) and are therefore never predictors.
"""

from __future__ import annotations

import pandas as pd

from . import config


def correct_gpm_daily(ppt: pd.Series) -> pd.Series:
    """GPM IMERG bias correction (Echevarria et al.), daily.

    The paper fits a monthly satellite-vs-gauge regression ``GPM_m = a + b*obs_m``;
    inverting gives ``obs_m = (GPM_m - a)/b``. Because the intercept is monthly, the
    daily equivalent scales it by the days-per-month: ``obs_d = (GPM_d - a/N)/b`` (see
    ``config`` derivation). Clipped at 0 (no negative rainfall). The sum of corrected
    daily values reproduces the monthly fit, so 15-/20-day accumulations inherit it.
    """
    alpha = config.GPM_FIT_A / config.GPM_DAYS_PER_MONTH
    return ((ppt - alpha) / config.GPM_FIT_B).clip(lower=0)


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


def forward_count_ge(s: pd.Series, n: int, thr: float) -> pd.Series:
    """Count of days with ``value >= thr`` in the FUTURE window ``[d0+1..d0+n]``.

    NaN on the last n rows, where the future window is not fully observed. Mirrors
    ``forward_sum`` (shift(-1) before the reversed rolling) so the exclude-d0 ``_T15``
    convention is uniform across targets.
    """
    rev = (s >= thr).astype(float).shift(-1).iloc[::-1]
    return rev.rolling(n, min_periods=n).sum().iloc[::-1]


def build_local(ppt: pd.Series, tmax: pd.Series, hr: pd.Series) -> pd.DataFrame:
    """Assemble the local-feature columns from daily PPT (mm), TMAX (C) and HR (%).

    Inputs are reindexed onto their common continuous daily span before windowing.
    ``ppt`` is raw GPM and is bias-corrected (``correct_gpm_daily``) before any window,
    so ``PPT_mm``, the bins, the target and ``PPT_LE5_Tm20`` all derive from the
    corrected series. ``hr`` is GFS RH@1000 over the Pico box (2021+); the ADVEC
    derivative is still out of the MVP (no V850 source; see DECISIONES.md, decision 5).
    """
    idx = pd.date_range(
        min(ppt.index.min(), tmax.index.min(), hr.index.min()),
        max(ppt.index.max(), tmax.index.max(), hr.index.max()),
        freq="D",
    )
    ppt = correct_gpm_daily(ppt.reindex(idx))  # GPM crudo -> corregido (Echevarria)
    tmax = tmax.reindex(idx)
    hr = hr.reindex(idx)

    # Una sola convención futura, fiel al nombre del campo `_T15` = próximos 15 días:
    # EXCLUDE-d0 [d0+1..d0+15] para TODAS las columnas _T15 (target, bins y TMAX_5d). El
    # día d0 nunca entra en la ventana futura -> el campo describe el futuro, sin leakage
    # (ver DECISIONES.md). No se replica el include-d0 que el Excel del cliente arrastra en
    # PPT_mmT15: prima la semántica del nombre, no que los bins coincidan 1:1 con el INTA.
    acc15 = forward_sum(ppt, config.LOOKAHEAD)            # PPT 15 d futuros [d0+1..d0+15]
    dry20 = trailing_sum(ppt, config.PPT_DRY_WINDOW)      # prior 20-day accumulation
    # >= TMAX_RUN días calientes (TMAX>=35) en la ventana futura [d0+1..d0+15]
    # (conteo, como el cliente; NO una racha consecutiva).
    hot_days15 = forward_count_ge(tmax, config.LOOKAHEAD, config.TMAX_HOT_C)
    run5 = (hot_days15 >= config.TMAX_RUN).astype("float")
    run5[hot_days15.isna()] = float("nan")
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
    out["HR_AVE_Tm5"] = trailing_mean(hr, config.HR_WINDOW)  # GFS RH@1000, trailing 5 d
    # where the future window is unobserved, the *_T15 columns must stay NaN, not 0/1
    for col in ("PPT_LE15_T15", "PPT_GT15_T15", "PPT_GE30_T15", "PPT_GE60_T15", "PPT_GE80_T15"):
        out.loc[acc15.isna(), col] = float("nan")
    out.loc[run5.isna(), ["TMAX_5d_GE35_T15", "TMAX_5d_GE35_X_PPT_LE5_T15"]] = float("nan")
    return out
