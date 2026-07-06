"""Seasonal XGBoost training: Optuna search over LOMO folds, weighted threshold,
final fit and single test evaluation. Cached per season on the splits manifest hash.
"""

from __future__ import annotations

import datetime

import numpy as np
import pandas as pd

from . import artifacts, config, folds
from .metrics import (
    DATE_COL,
    SEASONS,
    TARGET,
    binary_metrics,
    opt_threshold_weighted,
    predictor_columns,
)


def _results_path(season: str):
    return config.MODELS_DIR / f"results_{season}.json"


def _model_path(season: str):
    return config.MODELS_DIR / f"xgb_{season}.joblib"


def _load_split(season: str, part: str) -> pd.DataFrame:
    path = config.SPLITS_DIR / f"{season}_{part}.csv"
    if not path.exists():
        raise FileNotFoundError(
            f"no existe {path.name}; correr primero `model-pipeline prepare`"
        )
    df = pd.read_csv(path)
    df[DATE_COL] = pd.to_datetime(df[DATE_COL], format=config.DATE_FMT)
    return df


def _make_model(params: dict):
    from xgboost import XGBClassifier

    return XGBClassifier(**config.XGB_FIXED, **params)


def _fold_auc(X: np.ndarray, y: np.ndarray, fold: folds.MonthFold, params: dict) -> float:
    from sklearn.metrics import roc_auc_score

    model = _make_model(params)
    model.fit(X[fold.train], y[fold.train])
    proba = model.predict_proba(X[fold.valid])[:, 1]
    if len(np.unique(y[fold.valid])) < 2:
        return np.nan
    return float(roc_auc_score(y[fold.valid], proba))


def _run_study(season: str, dataset_hash: str, X: np.ndarray, y: np.ndarray,
               cv_folds: list[folds.MonthFold], n_trials: int):
    """TPE study with sqlite storage: trials resume across runs for the *same*
    data (study name carries the dataset hash; new data starts a fresh study)."""
    import optuna
    from optuna.samplers import TPESampler

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    study = optuna.create_study(
        study_name=f"xgb_{season}_{dataset_hash[:8]}",
        direction="maximize",
        sampler=TPESampler(seed=config.SEED),
        storage=f"sqlite:///{config.MODELS_DIR / f'optuna_{season}.db'}",
        load_if_exists=True,
    )

    def objective(trial):
        params = config.suggest_params(trial)
        aucs = [_fold_auc(X, y, f, params) for f in cv_folds]
        return float(np.nanmean(aucs))

    done = len([t for t in study.trials if t.state.is_finished()])
    remaining = max(0, n_trials - done)
    if remaining:
        study.optimize(objective, n_trials=remaining)
    return study


def _oof_threshold(X: np.ndarray, y: np.ndarray,
                   cv_folds: list[folds.MonthFold], params: dict,
                   ) -> tuple[float, list[dict]]:
    """Refit the best params per fold, pool the out-of-fold probabilities and pick
    the V5 weighted threshold on data never used to fit the model that scored it."""
    oof_y, oof_p, per_fold = [], [], []
    for fold in cv_folds:
        model = _make_model(params)
        model.fit(X[fold.train], y[fold.train])
        proba = model.predict_proba(X[fold.valid])[:, 1]
        oof_y.append(y[fold.valid])
        oof_p.append(proba)
        from sklearn.metrics import roc_auc_score

        fold_auc = (
            float(roc_auc_score(y[fold.valid], proba))
            if len(np.unique(y[fold.valid])) > 1 else None
        )
        per_fold.append({
            "fold": fold.fold_id,
            "valid_month": fold.valid_month,
            "n_train": int(fold.train.sum()),
            "n_valid": int(fold.valid.sum()),
            "AUC": fold_auc,
        })
    thr, score = opt_threshold_weighted(np.concatenate(oof_y), np.concatenate(oof_p))
    return thr, per_fold


def train_season(season: str, force: bool = False, n_trials: int = config.N_TRIALS) -> dict:
    """Train one seasonal model end to end (or return the cached results)."""
    manifest = artifacts.load_json(config.SPLITS_MANIFEST)
    if manifest is None:
        raise FileNotFoundError("no hay manifest de splits; correr `model-pipeline prepare`")
    dataset_hash = manifest["source_hash"]

    cached = artifacts.load_json(_results_path(season))
    if (
        not force
        and cached is not None
        and cached.get("dataset_hash") == dataset_hash
        and cached.get("pipeline_version") == config.PIPELINE_VERSION
        and cached.get("n_trials", 0) >= n_trials
    ):
        cached["cached"] = True
        return cached

    train_df = _load_split(season, "train")
    test_df = _load_split(season, "test")
    features = predictor_columns(train_df)
    X = train_df[features].to_numpy()
    y = train_df[TARGET].to_numpy().astype(int)
    cv_folds = folds.month_folds(train_df, season)

    study = _run_study(season, dataset_hash, X, y, cv_folds, n_trials)
    best_params = study.best_params

    threshold, per_fold = _oof_threshold(X, y, cv_folds, best_params)

    final = _make_model(best_params)
    final.fit(X, y)

    # Single test evaluation with the frozen threshold.
    from sklearn.metrics import brier_score_loss, roc_auc_score, roc_curve

    X_test = test_df[features].to_numpy()
    y_test = test_df[TARGET].to_numpy().astype(int)
    proba_test = final.predict_proba(X_test)[:, 1]
    test_metrics = binary_metrics(y_test, proba_test >= threshold)
    test_metrics["AUC"] = (
        float(roc_auc_score(y_test, proba_test)) if len(np.unique(y_test)) > 1 else None
    )
    test_metrics["Brier"] = float(brier_score_loss(y_test, proba_test))
    fpr, tpr, _ = roc_curve(y_test, proba_test)

    # Gain-based importance from the booster, mapped to feature names.
    booster = final.get_booster()
    gain = booster.get_score(importance_type="gain")
    importance = {
        feat: float(gain.get(f"f{i}", gain.get(feat, 0.0)))
        for i, feat in enumerate(features)
    }

    results = {
        "season": season,
        "dataset_hash": dataset_hash,
        "pipeline_version": config.PIPELINE_VERSION,
        "created": datetime.datetime.now().isoformat(timespec="seconds"),
        "n_trials": len([t for t in study.trials if t.state.is_finished()]),
        "best_params": best_params,
        "cv_auc": float(study.best_value),
        "cv_folds": per_fold,
        "threshold": threshold,
        "test_metrics": test_metrics,
        "roc": {"fpr": [round(v, 5) for v in fpr.tolist()],
                "tpr": [round(v, 5) for v in tpr.tolist()]},
        "features": features,
        "importance_gain": importance,
        "test_years": manifest["seasons"][season]["test_years"],
        "cached": False,
    }
    artifacts.save_model(_model_path(season), final)
    artifacts.save_json(_results_path(season), results)
    return results


def train_all(force: bool = False, n_trials: int = config.N_TRIALS) -> dict[str, dict]:
    """Train (or load from cache) the three seasonal models."""
    return {s: train_season(s, force=force, n_trials=n_trials) for s in SEASONS}
