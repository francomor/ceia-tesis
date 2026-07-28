"""Tests de la API FastAPI (TestClient, estado inyectado, sin modelo real)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from serving.app import app
from shared.inference import Artifacts

FEATURES = ["f1", "f2"]


class ConstantModel:
    def __init__(self, proba: float):
        self.proba = proba

    def predict_proba(self, X):
        p = np.full(len(X), self.proba)
        return np.column_stack([1 - p, p])


def make_state(proba: float = 0.7, periods: int = 10):
    idx = pd.date_range("2026-07-01", periods=periods, freq="D", name="date")
    df = pd.DataFrame({c: 0.5 for c in FEATURES}, index=idx)
    arts = Artifacts(
        model=ConstantModel(proba),
        features=FEATURES,
        thresholds={"NDJF": 0.66, "MAMJ": 0.59, "JASO": 0.56},
        meta={"dataset_hash": "abcd1234ef", "created": "2026-07-27T00:00:00"},
        model_dir=None,
    )
    return arts, df


@pytest.fixture
def client():
    # Estado inyectado a mano: TestClient sin context manager no corre el lifespan,
    # así que la API nunca toca data/ real en los tests.
    arts, df = make_state()
    app.state.arts = arts
    app.state.df = df
    app.state.d0 = df.index[-1]
    app.state.load_error = None
    return TestClient(app)


@pytest.fixture
def client_not_ready():
    app.state.arts = None
    app.state.df = None
    app.state.d0 = None
    app.state.load_error = "no hay model_card.json"
    return TestClient(app)


def test_info_root(client):
    r = client.get("/")
    assert r.status_code == 200
    body = r.json()
    assert body["features"] == 2
    assert body["thresholds"]["JASO"] == pytest.approx(0.56)
    assert body["region"]["lon_min"] == pytest.approx(-65.9)
    assert body["d0"] == "2026-07-10"


def test_health_ok(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "model_loaded": True, "d0": "2026-07-10"}


def test_predict_ok(client):
    r = client.post("/predict", json={"lon": -63.7568, "lat": -35.6566})
    assert r.status_code == 200
    body = r.json()
    assert body["proba"] == pytest.approx(0.7)
    assert body["season"] == "JASO"          # julio
    assert body["threshold"] == pytest.approx(0.56)
    assert body["label"] is True
    assert body["d0"] == "2026-07-10"
    assert body["window_start"] == "2026-07-11"
    assert body["window_end"] == "2026-07-25"
    assert body["model_version"].startswith("abcd1234")


def test_predict_with_date(client):
    r = client.post("/predict", json={"lon": -63.5, "lat": -35.5, "fecha": "2026-07-05"})
    assert r.status_code == 200
    assert r.json()["d0"] == "2026-07-05"


def test_predict_outside_region_422(client):
    r = client.post("/predict", json={"lon": -58.4, "lat": -34.6})   # Buenos Aires
    assert r.status_code == 422
    assert "fuera de la región Pico" in r.json()["detail"]


def test_predict_unknown_date_404(client):
    r = client.post("/predict", json={"lon": -63.5, "lat": -35.5, "fecha": "2030-01-01"})
    assert r.status_code == 404


def test_predict_not_ready_503(client_not_ready):
    r = client_not_ready.post("/predict", json={"lon": -63.5, "lat": -35.5})
    assert r.status_code == 503
    assert "modelo no disponible" in r.json()["detail"]


def test_health_not_ready(client_not_ready):
    r = client_not_ready.get("/health")
    assert r.json()["status"] == "not_ready"
