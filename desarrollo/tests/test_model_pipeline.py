"""Tests de model_pipeline (lógica pura de splits, folds e imputación)."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import pytest

from model_pipeline import artifacts, config, folds, prepare, train_rf
from model_pipeline.metrics import MONTH_TO_SEASON, SEASONS, TARGET, predictor_columns
from shared.features import add_temporal_metadata, impute_interior

# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #


def make_frame(start: str, periods: int) -> pd.DataFrame:
    """Frame diario mínimo con date/month y columnas de dominio de juguete."""
    dates = pd.date_range(start, periods=periods, freq="D")
    return pd.DataFrame(
        {
            "date": dates,
            "month": dates.month,
            "year": dates.year,
        }
    )


def season_frame(season: str, years: list[int]) -> pd.DataFrame:
    """Todas las fechas de una estación para los años (de temporada) pedidos."""
    rows = []
    for sy in years:
        for m in SEASONS[season]:
            # NDJF: nov/dic pertenecen al año de temporada siguiente.
            y = sy - 1 if (season == "NDJF" and m in (11, 12)) else sy
            days = pd.date_range(f"{y}-{m:02d}-01", periods=28, freq="D")
            rows.append(pd.DataFrame({"date": days}))
    df = pd.concat(rows, ignore_index=True)
    df["month"] = df["date"].dt.month
    df["season_year"] = folds.season_year(df["date"], season)
    return df


# --------------------------------------------------------------------------- #
# season_year
# --------------------------------------------------------------------------- #


def test_season_year_ndjf_straddles_calendar_year() -> None:
    dates = pd.Series(pd.to_datetime(["2014-11-15", "2014-12-31", "2015-01-01", "2015-02-15"]))
    assert folds.season_year(dates, "NDJF").tolist() == [2015, 2015, 2015, 2015]


def test_season_year_mamj_jaso_calendar_year() -> None:
    dates = pd.Series(pd.to_datetime(["2015-03-01", "2015-06-30"]))
    assert folds.season_year(dates, "MAMJ").tolist() == [2015, 2015]
    dates = pd.Series(pd.to_datetime(["2015-07-01", "2015-10-31"]))
    assert folds.season_year(dates, "JASO").tolist() == [2015, 2015]


# --------------------------------------------------------------------------- #
# split_train_test
# --------------------------------------------------------------------------- #


def test_split_train_test_last_years_to_test() -> None:
    df = season_frame("MAMJ", list(range(2000, 2010)))
    train, test, test_years = folds.split_train_test(df, test_years_n=3)
    assert test_years == [2007, 2008, 2009]
    assert set(train["season_year"]) == set(range(2000, 2007))
    assert set(test["season_year"]) == {2007, 2008, 2009}
    assert len(train) + len(test) == len(df)


def test_split_train_test_too_few_years() -> None:
    df = season_frame("JASO", [2020, 2021])
    with pytest.raises(ValueError):
        folds.split_train_test(df, test_years_n=3)


# --------------------------------------------------------------------------- #
# month_folds (LOMO + buffer de 15 días)
# --------------------------------------------------------------------------- #


def test_month_folds_one_per_month_disjoint() -> None:
    df = season_frame("MAMJ", [2000, 2001, 2002])
    cv = folds.month_folds(df, "MAMJ")
    assert [f.valid_month for f in cv] == list(SEASONS["MAMJ"])
    for f in cv:
        assert not (f.train & f.valid).any()  # máscaras disjuntas
        assert set(df.loc[f.valid, "month"]) == {f.valid_month}
        assert f.valid_month not in set(df.loc[f.train, "month"])


def test_month_folds_buffer_purges_window_overlap() -> None:
    df = season_frame("MAMJ", [2000])
    cv = {f.valid_month: f for f in folds.month_folds(df, "MAMJ")}
    fold = cv[4]  # validación = abril
    train_dates = df.loc[fold.train, "date"]
    # Ningún día de train puede tener ventana [d+1, d+15] pisando abril.
    for d in train_dates:
        window = pd.date_range(d + pd.Timedelta(days=1), d + pd.Timedelta(days=15))
        assert not (window.month == 4).any(), f"fuga de ventana desde {d.date()}"
    # Marzo pierde exactamente sus últimos 15 días (17-31/03 con frame de 28 días: 14-28/03).
    march_train = train_dates[train_dates.dt.month == 3]
    assert march_train.max() <= pd.Timestamp("2000-03-31") - pd.Timedelta(days=15)


def test_month_folds_ndjf_all_four_months() -> None:
    df = season_frame("NDJF", [2010, 2011])
    cv = folds.month_folds(df, "NDJF")
    assert [f.valid_month for f in cv] == [11, 12, 1, 2]


def test_month_folds_global_twelve_months() -> None:
    partes = [season_frame(s, [2010, 2011]) for s in SEASONS]
    df = pd.concat(partes, ignore_index=True).sort_values("date").reset_index(drop=True)
    cv = folds.month_folds_global(df)
    assert [f.valid_month for f in cv] == list(range(1, 13))
    for f in cv:
        assert not (f.train & f.valid).any()
        assert f.valid_month not in set(df.loc[f.train, "month"])


# --------------------------------------------------------------------------- #
# imputación
# --------------------------------------------------------------------------- #


def _pred_frame(values: dict[str, list[Any]]) -> pd.DataFrame:
    n = len(next(iter(values.values())))
    df = make_frame("2021-01-01", n)
    for col, vals in values.items():
        df[col] = pd.Series(vals, dtype="float64")
    return df


def test_impute_interior_interpolates_continuous() -> None:
    df = _pred_frame({"HR_AVE_Tm5": [10.0, np.nan, np.nan, 40.0, 50.0]})
    out, report = impute_interior(df, ["HR_AVE_Tm5"], keep_tail=False)
    assert out["HR_AVE_Tm5"].tolist() == pytest.approx([10.0, 20.0, 30.0, 40.0, 50.0])
    assert report == {"HR_AVE_Tm5": 2}


def test_impute_interior_pads_binary_and_keeps_01() -> None:
    df = _pred_frame({"BLOQUEO_WEST": [0.0, 1.0, np.nan, np.nan, 0.0]})
    out, _ = impute_interior(df, ["BLOQUEO_WEST"], keep_tail=False)
    assert out["BLOQUEO_WEST"].tolist() == [0.0, 1.0, 1.0, 1.0, 0.0]
    assert set(out["BLOQUEO_WEST"].unique()) <= {0.0, 1.0}


def test_impute_interior_never_invents_tail() -> None:
    df = _pred_frame({"HR_AVE_Tm5": [10.0, 20.0, 30.0, np.nan, np.nan]})
    out, report = impute_interior(df, ["HR_AVE_Tm5"], keep_tail=False)
    assert out["HR_AVE_Tm5"].isna().sum() == 2  # la cola no se inventa
    assert report == {}


def test_impute_interior_persists_enso_tail_only_in_inference() -> None:
    # ENSO es semanal: en inferencia (keep_tail=True) su cola se ffillea hasta
    # el tope; en entrenamiento (keep_tail=False) la cola queda NaN.
    df = _pred_frame({"ENSO1_2_ANOM_Tm7": [0.5, 0.7, np.nan, np.nan, np.nan]})
    out_inf, _ = impute_interior(df, ["ENSO1_2_ANOM_Tm7"], keep_tail=True)
    assert out_inf["ENSO1_2_ANOM_Tm7"].tolist() == [0.5, 0.7, 0.7, 0.7, 0.7]
    out_train, _ = impute_interior(df, ["ENSO1_2_ANOM_Tm7"], keep_tail=False)
    assert out_train["ENSO1_2_ANOM_Tm7"].isna().sum() == 3


def test_impute_interior_respects_limit() -> None:
    vals = [1.0] + [np.nan] * (config.INTERP_LIMIT_DAYS + 5) + [1.0]
    df = _pred_frame({"HR_AVE_Tm5": vals})
    out, _ = impute_interior(df, ["HR_AVE_Tm5"], keep_tail=False)
    assert out["HR_AVE_Tm5"].isna().any()  # hueco mayor al límite queda NaN


# --------------------------------------------------------------------------- #
# _check_no_nan
# --------------------------------------------------------------------------- #


def test_check_no_nan_drops_trailing_block() -> None:
    df = _pred_frame({"HR_AVE_Tm5": [1.0, 2.0, 3.0, np.nan, np.nan]})
    out = prepare._check_no_nan(df, ["HR_AVE_Tm5"])
    assert len(out) == 3
    assert not out["HR_AVE_Tm5"].isna().any()


def test_check_no_nan_raises_on_interior() -> None:
    df = _pred_frame({"HR_AVE_Tm5": [1.0, np.nan, 3.0, 4.0, 5.0]})
    with pytest.raises(ValueError, match="NaN interiores"):
        prepare._check_no_nan(df, ["HR_AVE_Tm5"])


def test_check_no_nan_clean_passthrough() -> None:
    df = _pred_frame({"HR_AVE_Tm5": [1.0, 2.0, 3.0]})
    out = prepare._check_no_nan(df, ["HR_AVE_Tm5"])
    assert len(out) == 3


# --------------------------------------------------------------------------- #
# predictoras y metadata
# --------------------------------------------------------------------------- #


def test_predictor_columns_excludes_leakage_and_metadata() -> None:
    df = pd.DataFrame(
        columns=[
            "date",
            "day",
            "PPT_mm",
            "month",
            "season",
            "year",
            "season_year",
            TARGET,
            "PPT_GE60_T15",
            "fcast_acc_SMN_T15",
            "HR_AVE_Tm5",
            "BLOQUEO_WEST",
            "SEQ_CALOR",
        ]
    )
    assert predictor_columns(df) == ["HR_AVE_Tm5", "BLOQUEO_WEST", "SEQ_CALOR"]


def test_add_metadata_seasons_and_interactions() -> None:
    df = make_frame("2015-11-01", 120)  # nov 2015 → feb 2016
    for col in ("PPT_LE5_Tm20", "N_TMAX_GE35_Tm20", "HR_AVE_Tm5"):
        df[col] = 1.0
    out = add_temporal_metadata(df.drop(columns=["month", "year"]))
    assert set(out["season"].unique()) == {"NDJF"}
    assert set(out["season_year"].unique()) == {2016}
    assert "SEQ_CALOR" in out.columns and "CALOR_HUMEDAD" in out.columns


# --------------------------------------------------------------------------- #
# train_rf (protocolo completo sobre datos sintéticos)
# --------------------------------------------------------------------------- #


def test_train_rf_global_schema_and_thresholds(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Corrida completa del RF de comparación sobre splits sintéticos chicos."""
    rng = np.random.default_rng(0)
    dates = pd.date_range("2015-01-01", "2022-12-31", freq="D")
    df = pd.DataFrame({"date": dates, "month": dates.month, "year": dates.year})
    df["season"] = df["month"].map(MONTH_TO_SEASON)
    df["season_year"] = 0
    for season in SEASONS:
        mask = df["season"] == season
        df.loc[mask, "season_year"] = folds.season_year(df.loc[mask, "date"], season)
    df["HR_AVE_Tm5"] = rng.normal(60.0, 10.0, len(df))
    df["PPT_LE5_Tm20"] = rng.integers(0, 2, len(df)).astype(float)
    df["N_TMAX_GE35_Tm20"] = rng.integers(0, 5, len(df)).astype(float)
    df[TARGET] = (rng.random(len(df)) < 0.4).astype(int)

    splits = tmp_path / "splits"
    splits.mkdir()
    seasons_manifest = {}
    for season in SEASONS:
        sub = df[df["season"] == season]
        parts = {"train": sub[sub["season_year"] <= 2019], "test": sub[sub["season_year"] >= 2020]}
        for part, sub_df in parts.items():
            out = sub_df.copy()
            out["date"] = out["date"].dt.strftime(config.DATE_FMT)
            out.to_csv(splits / f"{season}_{part}.csv", index=False)
        seasons_manifest[season] = {
            "test_years": sorted(int(y) for y in parts["test"]["season_year"].unique())
        }
    manifest_path = splits / "manifest.json"
    artifacts.save_json(
        manifest_path,
        {
            "source_hash": "deadbeef",
            "pipeline_version": config.PIPELINE_VERSION,
            "seasons": seasons_manifest,
        },
    )

    monkeypatch.setattr(config, "SPLITS_DIR", splits)
    monkeypatch.setattr(config, "SPLITS_MANIFEST", manifest_path)
    monkeypatch.setattr(config, "RF_PARAMS", {"n_estimators": 5, "random_state": 42})
    monkeypatch.setattr(train_rf, "RESULTS_PATH", tmp_path / "results_rf.json")
    monkeypatch.setattr(train_rf, "MODEL_PATH", tmp_path / "rf_global.joblib")

    res = train_rf.train_rf_global()

    expected = {
        "model",
        "dataset_hash",
        "pipeline_version",
        "created",
        "n_trials",
        "params_reused",
        "n_train",
        "n_test",
        "best_params",
        "cv_auc",
        "cv_folds",
        "thresholds",
        "test",
        "hindcast",
        "features",
        "importance_gain",
        "test_years",
        "cached",
    }
    assert expected <= set(res)
    assert res["model"] == "rf" and res["n_trials"] == 0 and res["params_reused"] is False
    assert len(res["cv_folds"]) == 12
    assert set(res["thresholds"]) == set(SEASONS)
    assert all(0.0 < t < 1.0 for t in res["thresholds"].values())
    assert set(res["test"]["per_season"]) == set(SEASONS)
    assert set(res["importance_gain"]) == set(res["features"])
    assert res["hindcast"] and (tmp_path / "rf_global.joblib").exists()
    # segunda llamada: cache por dataset_hash + pipeline_version
    assert train_rf.train_rf_global()["cached"] is True
