"""Constants for the PRONOSEQ model pipeline: paths, split policy, search space."""

from __future__ import annotations

from pathlib import Path
from typing import Any

# --- Paths ---
_PKG = Path(__file__).resolve().parent
DEV_ROOT = _PKG.parent  # desarrollo/
DATA = DEV_ROOT / "data"

DATASET_CSV = DATA / "curado" / "PRONOSEQ_dataset.csv"  # input (dataset_builder output)
SPLITS_DIR = DATA / "curado" / "splits"  # {season}_{train,test}.csv + manifest
MODELS_DIR = DATA / "modelos"  # xgb_*.joblib, results_*.json, optuna.db

SPLITS_MANIFEST = SPLITS_DIR / "manifest.json"

DATE_FMT = "%d/%m/%Y"

# --- Split policy (user-confirmed decisions) ---
TEST_YEARS_N = 3  # most recent season-years held out as the independent test
TARGET_WINDOW_DAYS = 15  # the target looks 15 days ahead -> purge buffer in CV folds
INTERP_LIMIT_DAYS = 10  # max interior gap to impute (real gaps: 5-day runs in 2021)

# Bump when the prepare/train logic changes in a way that invalidates cached artifacts.
# v2: global model (one XGBoost over the 3 seasons, notebook 08 / experiment E4).
# v3: hindcast fits only on the train pool (test years never train anything).
PIPELINE_VERSION = 3

# Derived features of the global model: cyclic month encoding + season one-hot
# (fixed column order; built by shared.features.add_derived_features).
DERIVED_FEATURES = ("month_sin", "month_cos", "season_NDJF", "season_MAMJ", "season_JASO")

# Hindcast rolling (reporting metric, notebook 08 / experiment E2): one test
# season-year at a time, expanding train, starting at this year.
HINDCAST_START_YEAR = 2018

# --- Optuna search ---
SEED = 42
N_TRIALS = 50

# Fixed XGBoost params (binary target; hist for speed, mirrors tp_final pattern).
XGB_FIXED = {
    "objective": "binary:logistic",
    "tree_method": "hist",
    "eval_metric": "logloss",
    "n_jobs": -1,
    "random_state": SEED,
}


# Random Forest de comparación (`train_rf`): receta fija del notebook 03 (V1 del
# cliente, 800 árboles y peso 2:1 al evento), sin búsqueda de hiperparámetros. Solo
# cambia el estimador: el protocolo (folds, umbral, test, hindcast) es el del global.
RF_PARAMS: dict[str, Any] = {
    "n_estimators": 800,
    "class_weight": {0: 1, 1: 2},
    "random_state": SEED,
    "n_jobs": -1,
}


def suggest_params(trial: Any) -> dict[str, Any]:
    """Optuna search space. ``scale_pos_weight`` replaces the client's V5
    ``classwt_pos`` grid {1.5, 2, 3}, tuned continuously instead."""
    return {
        "n_estimators": trial.suggest_int("n_estimators", 200, 1000),
        "max_depth": trial.suggest_int("max_depth", 3, 8),
        "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3, log=True),
        "subsample": trial.suggest_float("subsample", 0.6, 1.0),
        "colsample_bytree": trial.suggest_float("colsample_bytree", 0.6, 1.0),
        "min_child_weight": trial.suggest_int("min_child_weight", 1, 10),
        "reg_alpha": trial.suggest_float("reg_alpha", 1e-3, 10.0, log=True),
        "reg_lambda": trial.suggest_float("reg_lambda", 1e-3, 10.0, log=True),
        "scale_pos_weight": trial.suggest_float("scale_pos_weight", 1.0, 3.0),
    }


# Column classes for imputation (interior gaps only; the tail is never invented).
# Continuous predictors interpolate over time; binary/categorical persist (pad),
# consistent with blocking requiring 3 consecutive days.
BINARY_PREDICTORS = ("BLOQUEO_WEST", "BLOQUEO_CENTRAL", "BLOQUEO_EAST", "BLOQUEO_EE")
CATEGORICAL_PREDICTORS = ("MJO_Fase_T0",)

# Inference-only tail persistence (decisión del usuario, 2026-07-28): ENSO es
# semanal (CPC publica un valor por semana + lag de 6 días del cliente) y sin
# esto clava d0 entre 3 y 9 días atrás. En inferencia su cola se ffillea hasta
# el tope (asume que la anomalía no cambió en la semana); en entrenamiento no
# se persiste nada (keep_tail=False la ignora).
PERSIST_TAIL_PREDICTORS = ("ENSO1_2_ANOM_Tm7",)
