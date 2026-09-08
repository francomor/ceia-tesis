"""Random Forest de comparación, con el protocolo exacto del XGBoost global.

Existe para que la memoria pueda comparar dos familias de algoritmos bajo el mismo
protocolo: mismos splits, mismos 38 features, misma CV leave-one-month-out con purga,
mismo umbral ponderado V5 por estación sobre las predicciones out-of-fold, mismo test
y mismo hindcast rolling. La única diferencia es el estimador
(``RandomForestClassifier`` con la receta fija del notebook ``03``, sin Optuna), así
que todo el protocolo se reutiliza de ``train`` pasándole la fábrica del modelo.

Escribe ``results_rf.json`` con el mismo esquema de claves que ``results_global.json``
(``model="rf"``, ``n_trials=0``, ``params_reused=False``). ``importance_gain`` guarda
la importancia por impureza (``feature_importances_``) en vez de la ganancia de
XGBoost: se mantiene el nombre de la clave para no romper a los lectores del JSON.
"""

from __future__ import annotations

import datetime
from typing import Any

import numpy as np

from shared.features import add_derived_features

from . import artifacts, config, folds
from .metrics import SEASONS, TARGET
from .train import (
    _feature_list,
    _hindcast_rolling,
    _load_pool,
    _oof_predictions,
    _season_thresholds,
    _test_evaluation,
)

RESULTS_PATH = config.MODELS_DIR / "results_rf.json"
MODEL_PATH = config.MODELS_DIR / "rf_global.joblib"


def _make_rf(params: dict[str, Any]) -> Any:
    from sklearn.ensemble import RandomForestClassifier

    return RandomForestClassifier(**params)


def train_rf_global(force: bool = False, hindcast: bool = True) -> dict[str, Any]:
    """Entrena el Random Forest de comparación (o devuelve el resultado cacheado)."""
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
    params = dict(config.RF_PARAMS)

    oof_mask, oof_proba, per_fold = _oof_predictions(
        train_df, features, cv_folds, params, make_model=_make_rf
    )
    thresholds = _season_thresholds(train_df, oof_mask, oof_proba)

    final = _make_rf(params)
    final.fit(X, y)

    evaluation = _test_evaluation(final, test_df, features, thresholds)
    hindcast_rows = (
        _hindcast_rolling(train_df, test_df, features, params, make_model=_make_rf)
        if hindcast
        else []
    )

    results: dict[str, Any] = {
        "model": "rf",
        "dataset_hash": dataset_hash,
        "pipeline_version": config.PIPELINE_VERSION,
        "created": datetime.datetime.now().isoformat(timespec="seconds"),
        "n_trials": 0,
        "params_reused": False,
        "n_train": len(train_df),
        "n_test": len(test_df),
        "best_params": params,
        # Sin Optuna: el AUC de CV es la media de los 12 folds out-of-fold.
        "cv_auc": float(np.nanmean([r["AUC"] for r in per_fold if r["AUC"] is not None])),
        "cv_folds": per_fold,
        "thresholds": thresholds,
        "test": evaluation,
        "hindcast": hindcast_rows,
        "features": features,
        "importance_gain": dict(
            zip(features, (float(v) for v in final.feature_importances_), strict=True)
        ),
        "test_years": {s: manifest["seasons"][s]["test_years"] for s in SEASONS},
        "cached": False,
    }
    artifacts.save_model(MODEL_PATH, final)
    artifacts.save_json(RESULTS_PATH, results)
    return results
