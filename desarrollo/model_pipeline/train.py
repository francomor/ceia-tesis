"""Global XGBoost training: one model over the 3 seasons (~15k rows).

Adopted after notebook ``08`` (experiment E4): a single model with cyclic month
encoding + season one-hot beats the 3 seasonal models on the same test sets
(tripling the data per model dominates seasonal specialization). Optuna searches
over 12 leave-one-month-out folds; the V5 weighted threshold is chosen per season
on out-of-fold predictions; the test (last 3 season-years per season) is evaluated
once, and a hindcast rolling table (test season-year by season-year since 2018,
experiment E2) is reported as the robust skill metric. Cached on the splits
manifest hash.
"""

from __future__ import annotations

import datetime
from collections.abc import Callable
from typing import Any

import numpy as np
import numpy.typing as npt
import optuna
import pandas as pd
from optuna.samplers import TPESampler

from shared.features import add_derived_features

from . import artifacts, config, folds
from .metrics import (
    DATE_COL,
    SEASONS,
    TARGET,
    binary_metrics,
    opt_threshold_weighted,
    predictor_columns,
)

RESULTS_PATH = config.MODELS_DIR / "results_global.json"
MODEL_PATH = config.MODELS_DIR / "xgb_global.joblib"


def _load_pool() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Union of the per-season splits: (train pool, test)."""
    trains: list[pd.DataFrame] = []
    tests: list[pd.DataFrame] = []
    for season in SEASONS:
        for part, dest in (("train", trains), ("test", tests)):
            path = config.SPLITS_DIR / f"{season}_{part}.csv"
            if not path.exists():
                raise FileNotFoundError(
                    f"no existe {path.name}; correr primero `model-pipeline prepare`"
                )
            df = pd.read_csv(path)
            df[DATE_COL] = pd.to_datetime(df[DATE_COL], format=config.DATE_FMT)
            dest.append(df)
    train = pd.concat(trains, ignore_index=True).sort_values(DATE_COL).reset_index(drop=True)
    test = pd.concat(tests, ignore_index=True).sort_values(DATE_COL).reset_index(drop=True)
    return train, test


def _feature_list(df: pd.DataFrame) -> list[str]:
    base = [c for c in predictor_columns(df) if c not in config.DERIVED_FEATURES]
    return base + list(config.DERIVED_FEATURES)


def _make_model(params: dict[str, Any]) -> Any:
    from xgboost import XGBClassifier

    return XGBClassifier(**config.XGB_FIXED, **params)


def _auc(y_true: npt.ArrayLike, proba: npt.ArrayLike) -> float | None:
    from sklearn.metrics import roc_auc_score

    if len(np.unique(y_true)) < 2:
        return None
    return float(roc_auc_score(y_true, proba))


def _run_study(
    dataset_hash: str,
    X: npt.NDArray[np.float64],
    y: npt.NDArray[np.int_],
    cv_folds: list[folds.MonthFold],
    n_trials: int,
) -> optuna.Study:
    """TPE study with sqlite storage: trials resume across runs for the *same*
    data (study name carries the dataset hash; new data starts a fresh study)."""

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    study = optuna.create_study(
        study_name=f"xgb_global_{dataset_hash[:8]}",
        direction="maximize",
        sampler=TPESampler(seed=config.SEED),
        storage=f"sqlite:///{config.MODELS_DIR / 'optuna_global.db'}",
        load_if_exists=True,
    )

    def objective(trial: Any) -> float:
        params = config.suggest_params(trial)
        aucs = []
        for f in cv_folds:
            model = _make_model(params)
            model.fit(X[f.train], y[f.train])
            proba = model.predict_proba(X[f.valid])[:, 1]
            aucs.append(_auc(y[f.valid], proba))
        return float(np.nanmean([a for a in aucs if a is not None]))

    done = len([t for t in study.trials if t.state.is_finished()])
    remaining = max(0, n_trials - done)
    if remaining:
        study.optimize(objective, n_trials=remaining)
    return study


def _oof_predictions(
    train_df: pd.DataFrame,
    features: list[str],
    cv_folds: list[folds.MonthFold],
    params: dict[str, Any],
    make_model: Callable[[dict[str, Any]], Any] = _make_model,
) -> tuple[npt.NDArray[np.bool_], npt.NDArray[np.float64], list[dict[str, Any]]]:
    """Refit best params per fold; return the pooled OOF (mask, proba) plus
    per-fold AUC rows. Each row of the pool lands in exactly one valid fold.

    ``make_model`` is the estimator factory (default: the global XGBoost); the
    comparison Random Forest of ``train_rf`` reuses this function with its own."""
    X = train_df[features].to_numpy()
    y = train_df[TARGET].to_numpy().astype(int)
    oof_mask = np.zeros(len(train_df), dtype=bool)
    oof_proba = np.full(len(train_df), np.nan)
    per_fold: list[dict[str, Any]] = []
    for fold in cv_folds:
        model = make_model(params)
        model.fit(X[fold.train], y[fold.train])
        proba = model.predict_proba(X[fold.valid])[:, 1]
        oof_mask |= fold.valid
        oof_proba[fold.valid] = proba
        per_fold.append(
            {
                "fold": fold.fold_id,
                "valid_month": fold.valid_month,
                "n_train": int(fold.train.sum()),
                "n_valid": int(fold.valid.sum()),
                "AUC": _auc(y[fold.valid], proba),
            }
        )
    return oof_mask, oof_proba, per_fold


def _season_thresholds(
    train_df: pd.DataFrame,
    oof_mask: npt.NDArray[np.bool_],
    oof_proba: npt.NDArray[np.float64],
) -> dict[str, float]:
    """V5 weighted threshold per season over its OOF subset (base rates differ a
    lot between seasons, so one global cutoff would misfire; mirrors the client's
    per-season thresholds)."""
    y = train_df[TARGET].to_numpy().astype(int)
    seasons = train_df["season"].to_numpy()
    out: dict[str, float] = {}
    for season in SEASONS:
        m = oof_mask & (seasons == season)
        thr, _ = opt_threshold_weighted(y[m], oof_proba[m])
        out[season] = thr
    return out


def _test_evaluation(
    model: Any, test_df: pd.DataFrame, features: list[str], thresholds: dict[str, float]
) -> dict[str, Any]:
    """Single test pass: metrics per season (frozen per-season threshold) + overall."""
    from sklearn.metrics import brier_score_loss, roc_curve

    proba = model.predict_proba(test_df[features].to_numpy())[:, 1]
    y = test_df[TARGET].to_numpy().astype(int)
    seasons = test_df["season"].to_numpy()

    per_season: dict[str, dict[str, Any]] = {}
    y_pred = np.zeros(len(y), dtype=int)
    for season in SEASONS:
        m = seasons == season
        thr = thresholds[season]
        y_pred[m] = (proba[m] >= thr).astype(int)
        met: dict[str, float | None] = dict(binary_metrics(y[m], proba[m] >= thr))
        met["AUC"] = _auc(y[m], proba[m])
        met["Brier"] = float(brier_score_loss(y[m], proba[m]))
        fpr, tpr, _ = roc_curve(y[m], proba[m])
        per_season[season] = {
            "metrics": met,
            "threshold": thr,
            "roc": {
                "fpr": [round(v, 5) for v in fpr.tolist()],
                "tpr": [round(v, 5) for v in tpr.tolist()],
            },
        }

    overall: dict[str, float | None] = dict(binary_metrics(y, y_pred))
    overall["AUC"] = _auc(y, proba)
    overall["Brier"] = float(brier_score_loss(y, proba))
    return {"per_season": per_season, "overall": overall}


def _hindcast_rolling(
    train_df: pd.DataFrame,
    test_df: pd.DataFrame,
    features: list[str],
    params: dict[str, Any],
    make_model: Callable[[dict[str, Any]], Any] = _make_model,
) -> list[dict[str, Any]]:
    """Reporting metric (notebook 08, E2): for each season-year >= HINDCAST_START_YEAR,
    train on everything before it and test on that year, per season. Robust to the
    variance of a fixed 3-year test.

    The throwaway models fit ONLY on the train pool: the held-out test years are
    never used to fit anything (they appear exclusively as hindcast *test* years).
    """
    full = pd.concat([train_df, test_df], ignore_index=True)
    years = sorted(full["season_year"].unique())
    rows: list[dict[str, Any]] = []
    for ty in [y for y in years if y >= config.HINDCAST_START_YEAR]:
        tr = train_df[train_df["season_year"] < ty]
        te = full[full["season_year"] == ty]
        model = make_model(params)
        model.fit(tr[features].to_numpy(), tr[TARGET].to_numpy().astype(int))
        proba = model.predict_proba(te[features].to_numpy())[:, 1]
        y_te = te[TARGET].to_numpy().astype(int)
        for season in SEASONS:
            m = (te["season"] == season).to_numpy()
            if not m.any():
                continue
            rows.append(
                {
                    "season_year": int(ty),
                    "season": season,
                    "n_test": int(m.sum()),
                    "event_rate": round(float(y_te[m].mean()), 4),
                    "AUC": _auc(y_te[m], proba[m]),
                }
            )
    return rows


def train_global(
    force: bool = False,
    n_trials: int = config.N_TRIALS,
    hindcast: bool = True,
    reuse_params: bool = False,
) -> dict[str, Any]:
    """Train the global model end to end (or return the cached results).

    ``reuse_params=True`` skips the Optuna study and retrains directly with the
    ``best_params`` of the previous ``results_global.json`` (same pipeline
    version). It is the cheap daily-retrain mode: thresholds, test evaluation
    and hindcast still run in full. Without a compatible previous result it
    falls back to the full study.
    """
    manifest = artifacts.load_json(config.SPLITS_MANIFEST)
    if manifest is None:
        raise FileNotFoundError("no hay manifest de splits; correr `model-pipeline prepare`")
    dataset_hash = manifest["source_hash"]

    cached = artifacts.load_json(RESULTS_PATH)
    if (
        not force
        and cached is not None
        and cached.get("dataset_hash") == dataset_hash
        and cached.get("pipeline_version") == config.PIPELINE_VERSION
        and (
            reuse_params
            or (not cached.get("params_reused") and cached.get("n_trials", 0) >= n_trials)
        )
        and (not hindcast or cached.get("hindcast"))
    ):
        cached["cached"] = True
        return cached

    train_df, test_df = _load_pool()
    train_df = add_derived_features(train_df)
    test_df = add_derived_features(test_df)
    features = _feature_list(train_df)
    X = train_df[features].to_numpy()
    y = train_df[TARGET].to_numpy().astype(int)
    cv_folds = folds.month_folds_global(train_df)

    reused = bool(
        reuse_params
        and cached is not None
        and cached.get("pipeline_version") == config.PIPELINE_VERSION
        and cached.get("best_params")
    )
    if reused:
        assert cached is not None  # `reused` ya lo garantiza
        best_params = cached["best_params"]
        n_trials_done = int(cached.get("n_trials", 0))
    else:
        study = _run_study(dataset_hash, X, y, cv_folds, n_trials)
        best_params = study.best_params
        n_trials_done = len([t for t in study.trials if t.state.is_finished()])

    oof_mask, oof_proba, per_fold = _oof_predictions(train_df, features, cv_folds, best_params)
    thresholds = _season_thresholds(train_df, oof_mask, oof_proba)

    final = _make_model(best_params)
    final.fit(X, y)

    evaluation = _test_evaluation(final, test_df, features, thresholds)
    hindcast_rows = _hindcast_rolling(train_df, test_df, features, best_params) if hindcast else []

    booster = final.get_booster()
    gain = booster.get_score(importance_type="gain")
    importance = {
        feat: float(gain.get(f"f{i}", gain.get(feat, 0.0))) for i, feat in enumerate(features)
    }

    results: dict[str, Any] = {
        "model": "global",
        "dataset_hash": dataset_hash,
        "pipeline_version": config.PIPELINE_VERSION,
        "created": datetime.datetime.now().isoformat(timespec="seconds"),
        "n_trials": n_trials_done,
        "params_reused": reused,
        "n_train": len(train_df),
        "n_test": len(test_df),
        "best_params": best_params,
        # With reused params there is no study for this hash: report the OOF mean.
        "cv_auc": (
            float(np.nanmean([r["AUC"] for r in per_fold if r["AUC"] is not None]))
            if reused
            else float(study.best_value)
        ),
        "cv_folds": per_fold,
        "thresholds": thresholds,
        "test": evaluation,
        "hindcast": hindcast_rows,
        "features": features,
        "importance_gain": importance,
        "test_years": {s: manifest["seasons"][s]["test_years"] for s in SEASONS},
        "cached": False,
    }
    artifacts.save_model(MODEL_PATH, final)
    artifacts.save_json(RESULTS_PATH, results)
    return results
