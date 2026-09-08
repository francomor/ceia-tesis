"""Teleconnection-index features (pure, testable).

ENSO is weekly and is propagated to daily by forward-fill (a weekly value stays in
force until the next observation), then lagged; AAO uses a trailing mean; MJO is taken
at d0. Inputs are daily Series/DataFrame on a continuous DatetimeIndex.
"""

from __future__ import annotations

import pandas as pd

from . import config
from .local import trailing_mean


def enso_anom_lag(nino12_weekly: pd.Series, lag: int = config.ENSO_LAG) -> pd.Series:
    """Niño 1+2 SSTA as a lagged daily series (column ``ENSO1_2_ANOM_Tm7``).

    The official ENSO product is *weekly*, so each weekly value is held in force until
    the next observation (forward-fill) to get a daily series. Then ``shift(lag)`` moves
    every value ``lag`` rows forward, so each day carries the anomaly from ``lag`` days
    earlier (the ENSO effect on regional rainfall arrives with a delay). With the default
    ``lag=6`` (``config.ENSO_LAG``), today's row holds the anomaly from 6 days ago; the
    column is still named ``Tm7`` for historical reasons (client's own misnomer). The
    first ``lag`` rows are NaN because no value exists that far back.
    """
    daily = nino12_weekly.resample("D").ffill()  # weekly -> daily (hold each value)
    return daily.shift(lag)  # each day = anomaly from `lag` days ago


def build_indices(aao: pd.Series, nino12_weekly: pd.Series, mjo: pd.DataFrame) -> pd.DataFrame:
    """Assemble index columns from daily AAO, weekly Niño 1+2 SSTA and daily MJO RMM.

    ``mjo`` must carry ``phase`` and ``amplitude`` columns (as parsed from the BoM RMM
    file). Reindexed onto the common daily span before windowing.
    """
    idx = pd.date_range(
        min(aao.index.min(), nino12_weekly.index.min(), mjo.index.min()),
        max(aao.index.max(), nino12_weekly.index.max(), mjo.index.max()),
        freq="D",
    )
    out = pd.DataFrame(index=idx)
    out["ENSO1_2_ANOM_Tm7"] = enso_anom_lag(nino12_weekly).reindex(idx)
    out["MJO_Fase_T0"] = mjo["phase"].reindex(idx)
    out["MJO_amp_T0"] = mjo["amplitude"].reindex(idx)
    out["AAO_AVE_Tm15"] = trailing_mean(aao.reindex(idx), config.AAO_WINDOW)
    return out
