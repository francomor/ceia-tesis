"""Network-free unit tests for the dataset_builder pure feature logic."""

from __future__ import annotations

import datetime
from collections.abc import Sequence
from typing import Any

import numpy as np
import pandas as pd
import pytest

from dataset_builder import blocking, build, indices, local, schema, sst
from dataset_builder import config as db_config


def daily(values: Sequence[float], start: str = "2020-01-01") -> pd.Series:
    idx = pd.date_range(start, periods=len(values), freq="D")
    return pd.Series(values, index=idx, dtype="float64")


# --- schema contract ----------------------------------------------------------------


def test_schema_counts() -> None:
    assert len(schema.PICO_COLUMNS) == 52
    assert len(schema.COLUMNS) == 40  # 52 - 8 fcast/c - GPCC - 3 V850/ADVEC
    # V850/ADVEC stay out; HR_AVE_Tm5 is now produced (GFS RH@1000) and IS in COLUMNS
    assert {"V850_T0", "ADVEC_Tm5"}.isdisjoint(schema.COLUMNS)
    assert "HR_AVE_Tm5" in schema.COLUMNS
    assert not schema.REQUIRED_PENDING
    assert schema.OPTIONAL.isdisjoint(schema.COLUMNS)
    # MVP order is the PICO order with optional columns removed
    assert tuple(c for c in schema.PICO_COLUMNS if c not in schema.OPTIONAL) == schema.COLUMNS


def test_validate_flags_binary_and_columns() -> None:
    idx = pd.date_range("2020-01-01", periods=3, freq="D")
    df = pd.DataFrame(dict.fromkeys(schema.COLUMNS, 0.0), index=idx)
    df["BLOQUEO_WEST"] = [0.0, 1.0, 0.0]
    assert validate_ok(df)
    df.loc[idx[0], "BLOQUEO_WEST"] = 2.0  # out of {0,1}
    assert any("BLOQUEO_WEST" in w for w in schema.validate(df))


def validate_ok(df: Any) -> bool:
    return schema.validate(df) == []


# --- trailing windows ----------------------------------------------------------------


def test_trailing_mean() -> None:
    s = daily([1, 2, 3, 4, 5])
    out = local.trailing_mean(s, 3)
    assert np.isnan(out.iloc[0]) and np.isnan(out.iloc[1])
    assert out.iloc[2] == pytest.approx(2.0)  # mean(1,2,3)
    assert out.iloc[4] == pytest.approx(4.0)  # mean(3,4,5)


def test_trailing_count_ge() -> None:
    s = daily([34, 35, 36, 30, 40])
    out = local.trailing_count_ge(s, 3, 35.0)
    assert out.iloc[2] == 2  # [34,35,36] -> 35,36
    assert out.iloc[3] == 2  # [35,36,30] -> 35,36
    assert out.iloc[4] == 2  # [36,30,40] -> 36,40


def test_trailing_sum() -> None:
    s = daily([1, 2, 3, 4])
    out = local.trailing_sum(s, 2)
    assert out.iloc[1] == 3 and out.iloc[3] == 7


def test_forward_sum_excludes_d0() -> None:
    s = daily([10, 1, 2, 3, 100])
    out = local.forward_sum(s, 2)  # [d0+1 .. d0+2]
    assert out.iloc[0] == pytest.approx(3)  # 1+2
    assert out.iloc[1] == pytest.approx(5)  # 2+3
    assert np.isnan(out.iloc[3]) and np.isnan(out.iloc[4])  # window incomplete at tail


def test_forward_count_ge() -> None:
    # 5 hot days (>=35) at positions 3..7; d0=0 future window [1..15] -> count 5
    vals = [10, 10, 10, 40, 40, 40, 40, 40] + [10] * 32
    s = daily(vals)
    out = local.forward_count_ge(s, 15, 35.0)
    assert out.iloc[0] == 5.0
    # d0=20: future window [21..35] is all cold and fully observed -> 0
    assert out.iloc[20] == 0.0


# --- build_local ---------------------------------------------------------------------


def test_correct_gpm_daily() -> None:
    a, b = db_config.GPM_FIT_A, db_config.GPM_FIT_B
    n = db_config.GPM_DAYS_PER_MONTH
    s = daily([0.0, 1.0, 10.0])
    out = local.correct_gpm_daily(s)
    # dry day -> (0 - a/n)/b is negative -> clipped to 0
    assert out.iloc[0] == 0.0
    assert out.iloc[2] == pytest.approx((10.0 - a / n) / b)
    # the daily intercept reconciles linearly: over M observed days with total GPM_m,
    # the corrected sum is (GPM_m - M*a/n)/b (exact monthly inversion when M == n)
    M = 30
    gpm_m = 90.0
    month = daily([gpm_m / M] * M)
    assert local.correct_gpm_daily(month).sum() == pytest.approx((gpm_m - M * a / n) / b)


def test_build_local_target_and_dry() -> None:
    n = 40
    ppt = daily([0.0] * n)
    ppt.iloc[20:25] = 10.0  # raw GPM; correction keeps it well above the threshold
    tmax = daily([20.0] * n)
    hr = daily([60.0] * n)
    out = local.build_local(ppt, tmax, hr)
    # day 19: future [20..34] corrected sum stays >= 30 mm -> GE30 = 1
    assert out["PPT_GE30_T15"].iloc[19] == 1.0
    # prior-drought: day 19 trailing 20d corrected sum = 0 <= 5 -> 1
    assert out["PPT_LE5_Tm20"].iloc[19] == 1.0
    # warm-up: first 19 days have no 20-day window -> NaN, not a spurious 0
    assert out["PPT_LE5_Tm20"].iloc[:19].isna().all()
    # tail future window incomplete -> NaN target
    assert np.isnan(out["PPT_GE30_T15"].iloc[-1])


def test_build_local_hr_trailing_mean() -> None:
    n = 10
    ppt = daily([0.0] * n)
    tmax = daily([20.0] * n)
    hr = daily([float(i) for i in range(n)])  # 0,1,2,...,9
    out = local.build_local(ppt, tmax, hr)
    assert "HR_AVE_Tm5" in out.columns
    # trailing 5-day mean at day 4 = mean(0..4) = 2.0; warm-up before that is NaN
    assert out["HR_AVE_Tm5"].iloc[4] == pytest.approx(2.0)
    assert out["HR_AVE_Tm5"].iloc[:4].isna().all()


# --- indices -------------------------------------------------------------------------


def test_enso_ffill_and_lag() -> None:
    weekly = pd.Series([0.5, 1.5], index=pd.to_datetime(["2020-01-01", "2020-01-08"]))
    out = indices.enso_anom_lag(weekly, lag=7)
    # daily ffill: 2020-01-01..07 = 0.5 ; lag 7 -> value appears a week later
    assert out.loc["2020-01-08"] == pytest.approx(0.5)


def test_build_indices_shapes() -> None:
    idx_w = pd.to_datetime(["2020-01-01", "2020-01-08", "2020-01-15"])
    aao = daily([1.0] * 30)
    nino = pd.Series([0.0, 1.0, 2.0], index=idx_w)
    mjo = pd.DataFrame(
        {"phase": [4.0] * 30, "amplitude": [1.0] * 30},
        index=pd.date_range("2020-01-01", periods=30, freq="D"),
    )
    out = indices.build_indices(aao, nino, mjo)
    assert {"ENSO1_2_ANOM_Tm7", "MJO_Fase_T0", "MJO_amp_T0", "AAO_AVE_Tm15"} <= set(out.columns)
    assert out["AAO_AVE_Tm15"].iloc[14] == pytest.approx(1.0)


# --- SST climatology / anomaly -------------------------------------------------------


def test_monthly_climatology_and_anomaly() -> None:
    # two years; January values 10/20 -> clim Jan = 15; July values 0/4 -> clim Jul = 2
    idx = pd.to_datetime(
        [
            "2000-01-15",
            "2001-01-15",
            "2000-07-15",
            "2001-07-15",
        ]
    )
    s = pd.Series([10.0, 20.0, 0.0, 4.0], index=idx)
    clim = sst.monthly_climatology(s, ref=(2000, 2001))
    assert clim.loc[1] == pytest.approx(15.0)
    assert clim.loc[7] == pytest.approx(2.0)
    anom = sst.monthly_anomaly(s, clim)
    assert anom.loc["2000-01-15"] == pytest.approx(-5.0)  # 10 - 15
    assert anom.loc["2001-07-15"] == pytest.approx(2.0)  # 4 - 2


def test_monthly_climatology_respects_ref_window() -> None:
    idx = pd.to_datetime(["1990-01-15", "2000-01-15"])
    s = pd.Series([100.0, 20.0], index=idx)
    clim = sst.monthly_climatology(s, ref=(2000, 2020))  # 1990 excluded
    assert clim.loc[1] == pytest.approx(20.0)


# --- blocking helpers ----------------------------------------------------------------


def test_tibaldi_flag_sh() -> None:
    # client SH criterion (Excel): GHGN>0 AND GHGS<-1 m/deg lat
    # blocked: gNC=(5890-5880)/6.5=+1.54>0 ; gCS=(5880-5900)/6.5=-3.08<-1
    assert local_flag(5890, 5880, 5900) == 1.0
    # not blocked: gCS=(5880-5885)/6.5=-0.77 -> not < -1
    assert local_flag(5890, 5880, 5885) == 0.0
    # not blocked: gNC negative
    assert local_flag(5870, 5880, 5960) == 0.0


def local_flag(zn: float, zc: float, zs: float) -> float:
    return float(blocking.tibaldi_flag(zn, zc, zs))


def test_consecutive_block() -> None:
    flag = daily([0, 1, 1, 1, 0, 1, 1])
    out = blocking.consecutive_block(flag, 3)
    assert out.iloc[3] == 1.0  # days 1,2,3 all flagged
    assert out.iloc[2] == 0.0  # only 2 consecutive so far
    assert out.iloc[6] == 0.0  # only 2 consecutive (5,6)


def test_count_pixels_over() -> None:
    field = np.array([[10.0, 60.0], [55.0, np.nan]])
    # finite pixels: 10,60,55 -> over 50: 60,55 = 2/3
    assert blocking.count_pixels_over(field, 50.0) == pytest.approx(200.0 / 3)


# --- output row window (cutoff for the final CSV) ------------------------------------


def test_build_min_date_explicit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db_config, "BUILD_MIN_DATE", "2025-01-01")
    assert build._build_min_date() == pd.Timestamp("2025-01-01")


def test_build_min_date_lookback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db_config, "BUILD_MIN_DATE", None)
    monkeypatch.setattr(db_config, "BUILD_LOOKBACK_MONTHS", 6)
    expected = pd.Timestamp(datetime.date.today()) - pd.DateOffset(months=6)
    assert build._build_min_date() == expected


def test_build_min_date_none_keeps_all(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db_config, "BUILD_MIN_DATE", None)
    monkeypatch.setattr(db_config, "BUILD_LOOKBACK_MONTHS", None)
    assert build._build_min_date() is None
