"""Tests de shared.inference (lógica pura: región, d0, orden de features, umbrales)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, cast

import numpy as np
import numpy.typing as npt
import pandas as pd
import pytest

from shared.inference import (
    MODEL_CARD,
    MODEL_JOBLIB,
    MODEL_JSON,
    Artifacts,
    latest_valid_date,
    load_artifacts,
    predict_for_date,
    predict_range,
    publish_artifacts,
    validate_coords,
)

# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #


class FirstFeatureModel:
    """Modelo dummy: la proba de la clase 1 es el valor de la PRIMERA feature.

    Sirve para verificar que la inferencia respeta el orden exacto de
    ``arts.features`` (el modelo real consume numpy posicional, sin nombres).
    """

    def predict_proba(self, X: Any) -> npt.NDArray[np.float64]:
        p = np.asarray(X)[:, 0].astype(float)
        return np.column_stack([1 - p, p])


class FakeBooster:
    def save_model(self, path: Any) -> None:
        import pathlib

        pathlib.Path(path).write_text("{}")


class PublishableModel(FirstFeatureModel):
    def get_booster(self) -> FakeBooster:
        return FakeBooster()


def make_arts(features: list[str], thresholds: dict[str, float] | None = None) -> Artifacts:
    return Artifacts(
        model=FirstFeatureModel(),
        features=features,
        thresholds=thresholds or {"NDJF": 0.66, "MAMJ": 0.59, "JASO": 0.56},
        meta={},
        model_dir=Path("."),  # no se usa en estos tests
    )


def make_frame(start: str, periods: int, features: list[str]) -> pd.DataFrame:
    idx = pd.date_range(start, periods=periods, freq="D", name="date")
    data = {c: np.linspace(0.1, 0.9, periods) for c in features}
    return pd.DataFrame(data, index=idx)


# --------------------------------------------------------------------------- #
# validate_coords
# --------------------------------------------------------------------------- #


def test_validate_coords_inside_and_border() -> None:
    validate_coords(-63.7568, -35.6566)  # General Pico
    validate_coords(-65.9, -36.8)  # esquina exacta (borde inclusive)
    validate_coords(-61.9, -34.1)  # esquina opuesta


@pytest.mark.parametrize(
    "lon,lat",
    [
        (-58.4, -34.6),  # Buenos Aires
        (-63.7, -30.0),  # al norte de la caja
        (-70.0, -35.5),  # al oeste
        (-63.7, -40.0),  # al sur
    ],
)
def test_validate_coords_outside_raises(lon: Any, lat: Any) -> None:
    with pytest.raises(ValueError, match="fuera de la región Pico"):
        validate_coords(lon, lat)


# --------------------------------------------------------------------------- #
# latest_valid_date
# --------------------------------------------------------------------------- #


def test_latest_valid_date_skips_nan_tail() -> None:
    features = ["f1", "f2"]
    df = make_frame("2026-01-01", 10, features)
    df.iloc[-3:, cast("int", df.columns.get_loc("f1"))] = np.nan  # cola incompleta de 3 días
    assert latest_valid_date(df, features) == pd.Timestamp("2026-01-07")


def test_latest_valid_date_all_nan_raises() -> None:
    features = ["f1"]
    df = make_frame("2026-01-01", 5, features)
    df["f1"] = np.nan
    with pytest.raises(ValueError, match="features completas"):
        latest_valid_date(df, features)


# --------------------------------------------------------------------------- #
# predict_for_date
# --------------------------------------------------------------------------- #


def test_predict_uses_feature_order() -> None:
    # El modelo devuelve la primera feature según arts.features, no según el df.
    df = make_frame("2026-01-01", 5, ["a", "b"])
    df["a"] = 0.2
    df["b"] = 0.9
    arts = make_arts(["b", "a"])  # orden invertido respecto del df
    pred = predict_for_date(arts, df, "2026-01-03")
    assert pred.proba == pytest.approx(0.9)  # tomó "b" primero


def test_predict_window_season_and_label() -> None:
    df = make_frame("2026-01-01", 20, ["f1"])
    df["f1"] = 0.70
    arts = make_arts(["f1"])
    pred = predict_for_date(arts, df, "2026-01-10")  # enero → NDJF, thr 0.66
    assert pred.season == "NDJF"
    assert pred.threshold == pytest.approx(0.66)
    assert pred.label is True
    assert pred.window_start == pd.Timestamp("2026-01-11").date()
    assert pred.window_end == pd.Timestamp("2026-01-25").date()


def test_predict_default_d0_is_latest_valid() -> None:
    features = ["f1"]
    df = make_frame("2026-03-01", 10, features)
    df.iloc[-2:, 0] = np.nan
    arts = make_arts(features)
    pred = predict_for_date(arts, df)  # d0=None
    assert pred.d0 == pd.Timestamp("2026-03-08").date()
    assert pred.season == "MAMJ"


def test_predict_incomplete_date_raises_with_latest() -> None:
    features = ["f1"]
    df = make_frame("2026-01-01", 10, features)
    df.iloc[-1, 0] = np.nan
    arts = make_arts(features)
    with pytest.raises(ValueError, match="features incompletas"):
        predict_for_date(arts, df, "2026-01-10")


def test_predict_unknown_date_raises() -> None:
    arts = make_arts(["f1"])
    df = make_frame("2026-01-01", 5, ["f1"])
    with pytest.raises(KeyError):
        predict_for_date(arts, df, "2030-01-01")


# --------------------------------------------------------------------------- #
# publish_artifacts + load_artifacts (contrato de serving, ida y vuelta)
# --------------------------------------------------------------------------- #


def test_publish_then_load_roundtrip(tmp_path: Path) -> None:
    import joblib

    model_path = tmp_path / "xgb_global.joblib"
    joblib.dump(PublishableModel(), model_path)
    results = {
        "features": ["f1", "f2"],
        "thresholds": {"NDJF": 0.66, "MAMJ": 0.59, "JASO": 0.56},
        "best_params": {"max_depth": 4},
        "dataset_hash": "abc123",
        "pipeline_version": 3,
        "created": "2026-07-28T00:00:00",
        "cv_auc": 0.6,
        "cv_folds": [{"fold": 1}],  # pesado: no va al card
        "hindcast": [{"season_year": 2020}],  # pesado: no va al card
        "test": {"overall": {"AUC": 0.86}, "per_season": {"NDJF": {"roc": [0.1]}}},
        "importance_gain": {"f1": 1.0, "f2": 0.5},
    }

    serving = publish_artifacts(
        results, model_path, serving_dir=tmp_path / "serving", flow_run_id="run-42"
    )

    assert (serving / MODEL_JOBLIB).exists()
    assert (serving / MODEL_JSON).exists()
    arts = load_artifacts(serving)
    assert arts.features == ["f1", "f2"]
    assert arts.thresholds["MAMJ"] == pytest.approx(0.59)
    # El card es una derivación de results: mismas claves/anidado, sin lo pesado.
    assert arts.meta["flow_run_id"] == "run-42"
    assert arts.meta["test"] == {"overall": {"AUC": 0.86}}
    assert "cv_folds" not in arts.meta and "hindcast" not in arts.meta
    assert (serving / MODEL_CARD).exists()
    # El modelo cargado predice (misma clase dummy serializada por joblib).
    assert arts.model.predict_proba([[0.3, 0.9]])[0, 1] == pytest.approx(0.3)


def test_publish_archives_previous_and_appends_history(tmp_path: Path) -> None:
    import csv

    import joblib

    from shared.inference import HISTORY_CSV, VERSIONS_SUBDIR

    model_path = tmp_path / "xgb_global.joblib"
    joblib.dump(PublishableModel(), model_path)
    base = {
        "features": ["f1", "f2"],
        "thresholds": {"NDJF": 0.5, "MAMJ": 0.4, "JASO": 0.4},
        "best_params": {},
        "pipeline_version": 3,
        "cv_auc": 0.6,
        "test": {"overall": {"AUC": 0.8, "HSS": 0.5, "Brier": 0.15}},
        "importance_gain": {},
    }
    serving = tmp_path / "modelos" / "serving"
    publish_artifacts(
        {**base, "dataset_hash": "aaaa1111", "created": "2026-07-30T10:00:00"},
        model_path,
        serving_dir=serving,
        flow_run_id="r1",
    )
    # Primera publicación: no hay versión previa que archivar, sí una fila de historial.
    assert not (tmp_path / "modelos" / VERSIONS_SUBDIR).exists()
    publish_artifacts(
        {**base, "dataset_hash": "bbbb2222", "created": "2026-07-31T10:00:00"},
        model_path,
        serving_dir=serving,
        flow_run_id="r2",
    )
    archived = tmp_path / "modelos" / VERSIONS_SUBDIR / "2026-07-30T10-00-00_aaaa1111"
    assert {p.name for p in archived.iterdir()} == {MODEL_JOBLIB, MODEL_JSON, MODEL_CARD}
    assert load_artifacts(archived).meta["dataset_hash"] == "aaaa1111"
    assert load_artifacts(serving).meta["dataset_hash"] == "bbbb2222"
    rows = list(csv.DictReader((tmp_path / "modelos" / HISTORY_CSV).open()))
    assert [r["flow_run_id"] for r in rows] == ["r1", "r2"]
    assert rows[1]["test_AUC"] == "0.8" and rows[1]["thr_NDJF"] == "0.5"


# --------------------------------------------------------------------------- #
# predict_range
# --------------------------------------------------------------------------- #


def test_predict_range_batch_and_thresholds() -> None:
    features = ["f1"]
    df = make_frame("2026-06-25", 12, features)  # cruza junio (MAMJ) → julio (JASO)
    df["f1"] = 0.58
    arts = make_arts(features)
    out = predict_range(arts, df, "2026-06-25", "2026-07-06")
    assert len(out) == 12
    assert set(out["season"].unique()) == {"MAMJ", "JASO"}
    # 0.58 < 0.59 (MAMJ) pero >= 0.56 (JASO): el label cambia con la estación.
    assert not out.loc["2026-06-30", "label"]
    assert bool(out.loc["2026-07-01", "label"])
