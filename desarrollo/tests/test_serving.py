"""Tests de la API FastAPI (TestClient, estado inyectado, sin modelo real)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from serving.app import app
from shared.inference import Artifacts

FEATURES = ["f1", "f2"]


class ConstantModel:
    def __init__(self, proba: float) -> None:
        self.proba = proba

    def predict_proba(self, X: Any) -> npt.NDArray[np.float64]:
        p = np.full(len(X), self.proba)
        return np.column_stack([1 - p, p])


def make_state(proba: float = 0.7, periods: int = 10) -> tuple[Artifacts, pd.DataFrame]:
    idx = pd.date_range("2026-07-01", periods=periods, freq="D", name="date")
    df = pd.DataFrame(dict.fromkeys(FEATURES, 0.5), index=idx)
    arts = Artifacts(
        model=ConstantModel(proba),
        features=FEATURES,
        thresholds={"NDJF": 0.66, "MAMJ": 0.59, "JASO": 0.56},
        meta={"dataset_hash": "abcd1234ef", "created": "2026-07-27T00:00:00"},
        model_dir=Path("."),  # no se usa en estos tests
    )
    return arts, df


@pytest.fixture
def client() -> TestClient:
    # Estado inyectado a mano: TestClient sin context manager no corre el lifespan,
    # así que la API nunca toca data/ real en los tests.
    arts, df = make_state()
    app.state.arts = arts
    app.state.df = df
    app.state.d0 = df.index[-1]
    app.state.load_error = None
    return TestClient(app)


@pytest.fixture
def client_not_ready() -> TestClient:
    app.state.arts = None
    app.state.df = None
    app.state.d0 = None
    app.state.load_error = "no hay model_card.json"
    return TestClient(app)


def test_root_serves_frontend(client: Any) -> None:
    r = client.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    assert "PRONOSEQ" in r.text and "x-data" in r.text


def test_info_endpoint(client: Any) -> None:
    r = client.get("/info")
    assert r.status_code == 200
    body = r.json()
    assert body["features"] == 2
    assert body["thresholds"]["JASO"] == pytest.approx(0.56)
    assert body["region"]["lon_min"] == pytest.approx(-65.9)
    assert body["d0"] == "2026-07-10"


def test_health_ok(client: Any) -> None:
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "model_loaded": True, "d0": "2026-07-10"}


def test_predict_ok(client: Any) -> None:
    r = client.post("/predict", json={"lon": -63.7568, "lat": -35.6566})
    assert r.status_code == 200
    body = r.json()
    assert body["proba"] == pytest.approx(0.7)
    assert body["season"] == "JASO"  # julio
    assert body["threshold"] == pytest.approx(0.56)
    assert body["label"] is True
    assert body["d0"] == "2026-07-10"
    assert body["window_start"] == "2026-07-11"
    assert body["window_end"] == "2026-07-25"
    assert body["model_version"].startswith("abcd1234")


def test_predict_with_date(client: Any) -> None:
    r = client.post("/predict", json={"lon": -63.5, "lat": -35.5, "fecha": "2026-07-05"})
    assert r.status_code == 200
    assert r.json()["d0"] == "2026-07-05"


def test_predict_outside_region_422(client: Any) -> None:
    r = client.post("/predict", json={"lon": -58.4, "lat": -34.6})  # Buenos Aires
    assert r.status_code == 422
    assert "fuera de la región Pico" in r.json()["detail"]


def test_predict_unknown_date_404(client: Any) -> None:
    r = client.post("/predict", json={"lon": -63.5, "lat": -35.5, "fecha": "2030-01-01"})
    assert r.status_code == 404


def test_predict_not_ready_503(client_not_ready: Any) -> None:
    r = client_not_ready.post("/predict", json={"lon": -63.5, "lat": -35.5})
    assert r.status_code == 503
    assert "modelo no disponible" in r.json()["detail"]


def test_series_returns_daily_points(client: Any) -> None:
    r = client.get("/series?days=5")
    assert r.status_code == 200
    body = r.json()
    assert body["d0"] == "2026-07-10"
    assert len(body["points"]) == 6  # d0-5 .. d0 inclusive
    p = body["points"][-1]
    assert p["date"] == "2026-07-10"
    assert p["proba"] == pytest.approx(0.7)
    assert p["season"] == "JASO" and p["label"] is True


def test_series_not_ready_503(client_not_ready: Any) -> None:
    assert client_not_ready.get("/series").status_code == 503


def test_frontend_served_injects_maps_key(client: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GOOGLE_MAPS_API_KEY", "clave-de-prueba")
    r = client.get("/app/")
    assert r.status_code == 200
    assert "PRONOSEQ" in r.text and "x-data" in r.text  # Alpine montado
    assert '"clave-de-prueba"' in r.text  # clave inyectada
    assert "__GOOGLE_MAPS_API_KEY__" not in r.text  # placeholder reemplazado


def test_frontend_without_key_keeps_setup_path(
    client: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("GOOGLE_MAPS_API_KEY", raising=False)
    r = client.get("/app/")
    assert r.status_code == 200
    # Sin env ni serving/.env, el placeholder queda vacío y el frontend muestra
    # las instrucciones (o toma ?key= de la URL).
    assert 'const injected = ""' in r.text or "serving/.env" in r.text


def test_health_not_ready(client_not_ready: Any) -> None:
    r = client_not_ready.get("/health")
    assert r.json()["status"] == "not_ready"
