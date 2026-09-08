"""Production inference for the PRONOSEQ IS15d global model.

The training path (``model_pipeline.prepare``) drops the rows whose target
window is still unobserved — exactly the rows one wants to predict. This module
rebuilds the training feature set on the *full* dataset (tail included), imputes
interior gaps the same way training does (never inventing the tail), and scores
with the published artifacts.

Sources of truth (never re-derived here):
- feature list and order: ``results_global.json["features"]`` (38 columns);
- per-season decision thresholds: ``results_global.json["thresholds"]``.

Note: unlike the download infrastructure in ``shared``, this module depends on
``model_pipeline``/``dataset_builder`` (pandas, xgboost, joblib). It is NOT
re-exported by ``shared/__init__.py`` on purpose: the downloaders keep importing
``shared`` without pulling the modelling stack.
"""

from __future__ import annotations

import csv
import datetime
import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

import joblib
import numpy as np
import numpy.typing as npt
import pandas as pd
import xgboost as xgb

from dataset_builder import config as db_config
from model_pipeline import artifacts as mp_artifacts
from model_pipeline import config, prepare
from model_pipeline.metrics import predictor_columns, season_of
from shared.features import add_derived_features, add_temporal_metadata, impute_interior
from shared.io import atomic_write

MODEL_DIR_ENV = "PRONOSEQ_MODEL_DIR"
SERVING_SUBDIR = "serving"
MODEL_JOBLIB = "xgb_global.joblib"
MODEL_JSON = "xgb_global.json"
MODEL_CARD = "model_card.json"
RESULTS_JSON = "results_global.json"


@dataclass(frozen=True)
class Artifacts:
    """Loaded model + the serving contract that travels with it."""

    model: Any  # XGBClassifier (joblib) or xgboost.Booster (json)
    features: list[str]  # exact training order (38)
    thresholds: dict[str, float]  # per-season decision threshold
    meta: dict[str, Any]  # model card / full results JSON
    model_dir: Path


@dataclass(frozen=True)
class Prediction:
    """One IS15d prediction: P(acum. 15 días >= 30 mm) for the window after d0."""

    d0: datetime.date  # feature date actually used
    window_start: datetime.date  # d0 + 1
    window_end: datetime.date  # d0 + 15
    proba: float
    threshold: float
    season: str  # NDJF / MAMJ / JASO
    label: bool  # proba >= threshold


def default_model_dir() -> Path:
    """Resolve the artifact directory: env override, else published serving dir,
    else the training output dir."""
    env = os.environ.get(MODEL_DIR_ENV)
    if env:
        return Path(env)
    serving = config.MODELS_DIR / SERVING_SUBDIR
    return serving if serving.exists() else config.MODELS_DIR


def load_artifacts(model_dir: Path | None = None) -> Artifacts:
    """Load the model plus its serving contract (features order + thresholds).

    Prefers the joblib pickle (full sklearn wrapper); falls back to the portable
    XGBoost JSON booster exported by the flow's publish step.
    """

    model_dir = Path(model_dir) if model_dir is not None else default_model_dir()

    meta = mp_artifacts.load_json(model_dir / MODEL_CARD) or mp_artifacts.load_json(
        model_dir / RESULTS_JSON
    )
    if meta is None:
        raise FileNotFoundError(
            f"no hay {MODEL_CARD} ni {RESULTS_JSON} en {model_dir}; "
            "correr el flow (publish) o `model-pipeline train`"
        )

    joblib_path = model_dir / MODEL_JOBLIB
    json_path = model_dir / MODEL_JSON
    if joblib_path.exists():
        model = joblib.load(joblib_path)
    elif json_path.exists():
        model = xgb.Booster()
        model.load_model(str(json_path))
    else:
        raise FileNotFoundError(f"no hay {MODEL_JOBLIB} ni {MODEL_JSON} en {model_dir}")

    return Artifacts(
        model=model,
        features=list(meta["features"]),
        thresholds={k: float(v) for k, v in meta["thresholds"].items()},
        meta=meta,
        model_dir=model_dir,
    )


# results_global.json fields too heavy for the serving card; ``test`` keeps only
# its ``overall`` block (per-season ROC curves are the bulk).
_CARD_EXCLUDE = ("cv_folds", "hindcast")


def publish_artifacts(
    results: dict[str, Any],
    model_path: Path,
    serving_dir: Path | None = None,
    flow_run_id: str | None = None,
) -> Path:
    """Publish the trained model for serving (the write side of ``load_artifacts``).

    Copies the joblib atomically into the serving dir, exports the portable
    XGBoost JSON booster (no pickle), and writes ``model_card.json`` as a
    *derivation* of ``results_global.json``: same keys and nesting, minus the
    heavy report fields — so ``Artifacts.meta`` has one shape regardless of
    which file it came from.
    """

    serving = Path(serving_dir) if serving_dir is not None else config.MODELS_DIR / SERVING_SUBDIR
    serving.mkdir(parents=True, exist_ok=True)
    _archive_previous(serving)

    atomic_write(serving / MODEL_JOBLIB, model_path.read_bytes())

    model = joblib.load(serving / MODEL_JOBLIB)
    tmp = serving / (MODEL_JSON + ".part")
    model.get_booster().save_model(str(tmp))
    tmp.replace(serving / MODEL_JSON)

    card = {k: v for k, v in results.items() if k not in _CARD_EXCLUDE}
    card["test"] = {"overall": results["test"]["overall"]}
    if flow_run_id is not None:
        card["flow_run_id"] = flow_run_id
    mp_artifacts.save_json(serving / MODEL_CARD, card)
    _append_history(serving, card)
    return serving


# --------------------------------------------------------------------------- #
# Versionado de la publicación: la versión anterior se conserva y cada corrida
# deja una fila de desempeño en un CSV legible. Rollback = copiar la carpeta de
# ``versiones/`` sobre ``serving/`` y ``POST /reload``.
# --------------------------------------------------------------------------- #
VERSIONS_SUBDIR = "versiones"
HISTORY_CSV = "historial.csv"
_HISTORY_COLS = (
    "published_at", "created", "dataset_hash", "flow_run_id", "model", "pipeline_version",
    "n_train", "n_test", "cv_auc", "thr_NDJF", "thr_MAMJ", "thr_JASO",
    "test_AUC", "test_HSS", "test_Brier", "test_sensitivity", "test_specificity",
)  # fmt: skip


def _archive_previous(serving: Path) -> Path | None:
    """Copy the currently served artifacts to ``versiones/<created>_<hash8>/``.

    No-op if nothing is published yet or that version is already archived.
    """
    card = mp_artifacts.load_json(serving / MODEL_CARD)
    if card is None:
        return None
    stamp = str(card.get("created", "sin-fecha")).replace(":", "-")
    dest = serving.parent / VERSIONS_SUBDIR / f"{stamp}_{str(card.get('dataset_hash', ''))[:8]}"
    if dest.exists():
        return dest
    dest.mkdir(parents=True)
    for name in (MODEL_JOBLIB, MODEL_JSON, MODEL_CARD):
        if (serving / name).exists():
            shutil.copy2(serving / name, dest / name)
    return dest


def _append_history(serving: Path, card: dict[str, Any]) -> Path:
    """Append one row per publish to ``historial.csv`` (header on first write)."""
    path = serving.parent / HISTORY_CSV
    overall = card.get("test", {}).get("overall", {})
    thr = card.get("thresholds", {})
    row = {
        "published_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "created": card.get("created"),
        "dataset_hash": str(card.get("dataset_hash", ""))[:8],
        "flow_run_id": card.get("flow_run_id", ""),
        "model": card.get("model", ""),
        "pipeline_version": card.get("pipeline_version", ""),
        "n_train": card.get("n_train", ""),
        "n_test": card.get("n_test", ""),
        "cv_auc": card.get("cv_auc", ""),
        "thr_NDJF": thr.get("NDJF", ""),
        "thr_MAMJ": thr.get("MAMJ", ""),
        "thr_JASO": thr.get("JASO", ""),
        "test_AUC": overall.get("AUC", ""),
        "test_HSS": overall.get("HSS", ""),
        "test_Brier": overall.get("Brier", ""),
        "test_sensitivity": overall.get("sensitivity", ""),
        "test_specificity": overall.get("specificity", ""),
    }
    new_file = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=_HISTORY_COLS)
        if new_file:
            writer.writeheader()
        writer.writerow(row)
    return path


def load_feature_frame(dataset_csv: Path | None = None) -> pd.DataFrame:
    """Build the full daily feature frame (tail included), indexed by date.

    Same loader, imputation policy and feature helpers as training
    (``model_pipeline.prepare`` / ``shared.features``); the only difference is
    ``keep_tail=True``: the tail is kept so the prediction rows exist, and
    stepwise columns (blocking flags, MJO phase) persist into it up to the cap.
    """
    csv = Path(dataset_csv) if dataset_csv is not None else config.DATASET_CSV
    if not csv.exists():
        raise FileNotFoundError(f"no existe {csv}; correr `dataset-build` primero")

    df = prepare.load_dataset(csv)
    predictors = predictor_columns(df)
    df, _ = impute_interior(df, predictors, keep_tail=True)
    df = add_temporal_metadata(df)
    df = add_derived_features(df)
    return df.set_index("date")


def latest_valid_date(df: pd.DataFrame, features: list[str]) -> pd.Timestamp:
    """Last date whose feature row is complete (real d0: sources lag 1-3 days)."""
    complete = df[features].notna().all(axis=1)
    if not complete.any():
        raise ValueError("ninguna fila tiene las features completas")
    return cast("pd.Timestamp", df.index[complete][-1])


def validate_coords(lon: float, lat: float) -> None:
    """Raise ``ValueError`` unless (lon, lat) falls inside the Pico study region.

    The model is regional: its features are area/point statistics over the Pico
    box, so a prediction is only meaningful for coordinates inside it.
    """
    box = db_config.PICO_BOX
    if not (box["lon_min"] <= lon <= box["lon_max"] and box["lat_min"] <= lat <= box["lat_max"]):
        raise ValueError(
            f"coordenada fuera de la región Pico: se recibió (lon={lon}, lat={lat}) "
            f"y la región es lon ∈ [{box['lon_min']}, {box['lon_max']}], "
            f"lat ∈ [{box['lat_min']}, {box['lat_max']}]"
        )


def _predict_proba(model: Any, X: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
    """Positive-class probability for either model flavour (sklearn or Booster)."""
    if hasattr(model, "predict_proba"):
        return np.asarray(model.predict_proba(X)[:, 1], dtype=np.float64)

    # Raw Booster with binary:logistic: predict() already returns probability.
    return np.asarray(model.predict(xgb.DMatrix(X)), dtype=np.float64)


def _season_of(month: int) -> str:
    return season_of(month)


def predict_for_date(
    arts: Artifacts, df: pd.DataFrame, d0: pd.Timestamp | datetime.date | str | None = None
) -> Prediction:
    """Score one day. ``d0=None`` uses the last date with complete features."""

    if d0 is None:
        d0 = latest_valid_date(df, arts.features)
    else:
        d0 = pd.Timestamp(d0)
        if d0 not in df.index:
            raise KeyError(f"fecha {d0.date()} fuera del dataset")

    row = df.loc[[d0]].loc[:, arts.features]
    if row.isna().any(axis=None):
        missing = [c for c in arts.features if pd.isna(row.iloc[0][c])]
        raise ValueError(
            f"features incompletas para {d0.date()}: faltan {missing}; "
            f"la última fecha completa es {latest_valid_date(df, arts.features).date()}"
        )

    proba = float(_predict_proba(arts.model, row.to_numpy())[0])
    season = _season_of(d0.month)
    threshold = arts.thresholds[season]
    return Prediction(
        d0=d0.date(),
        window_start=(d0 + pd.Timedelta(days=1)).date(),
        window_end=(d0 + pd.Timedelta(days=config.TARGET_WINDOW_DAYS)).date(),
        proba=proba,
        threshold=threshold,
        season=season,
        label=proba >= threshold,
    )


def predict_range(
    arts: Artifacts,
    df: pd.DataFrame,
    start: datetime.date | str,
    end: datetime.date | str,
) -> pd.DataFrame:
    """Batch scoring over [start, end]: one row per date with complete features."""
    sub = df.loc[pd.Timestamp(start) : pd.Timestamp(end)]
    sub = sub[sub[arts.features].notna().all(axis=1)]
    if sub.empty:
        raise ValueError(f"sin filas con features completas entre {start} y {end}")

    proba = _predict_proba(arts.model, sub[arts.features].to_numpy())
    out = pd.DataFrame(index=sub.index)
    out["proba"] = proba
    months = cast("pd.DatetimeIndex", out.index).month
    out["season"] = [_season_of(m) for m in months]
    out["threshold"] = out["season"].map(arts.thresholds)
    out["label"] = out["proba"] >= out["threshold"]
    return out


def predict_at(
    lon: float,
    lat: float,
    when: datetime.date | str | None = None,
    arts: Artifacts | None = None,
    df: pd.DataFrame | None = None,
) -> Prediction:
    """End-to-end convenience: validate the coordinate, load artifacts and the
    feature frame if not provided, and score ``when`` (default: latest valid)."""
    validate_coords(lon, lat)
    if arts is None:
        arts = load_artifacts()
    if df is None:
        df = load_feature_frame()
    return predict_for_date(arts, df, when)
