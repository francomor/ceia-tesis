"""FastAPI server for the PRONOSEQ IS15d model.

Loads the published artifacts (``data/modelos/serving/`` by default, override
with env ``PRONOSEQ_MODEL_DIR``) and the feature frame at startup; ``/reload``
refreshes both after a new flow run without restarting the process.

Run (from ``desarrollo/``):

    uv run --group serving uvicorn serving.app:app --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import datetime
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from serving.schemas import HealthResponse, InfoResponse, PredictRequest, PredictResponse
from shared import inference

API_NAME = "PRONOSEQ IS15d"
API_DESCRIPTION = (
    "Probabilidad de que la precipitación acumulada de los próximos 15 días sea >= 30 mm "
    "en la región Pico (centro de Argentina)."
)


def _load_state(app: FastAPI) -> None:
    """(Re)load model artifacts and the feature frame; tolerate absence."""
    try:
        app.state.arts = inference.load_artifacts()
        app.state.df = inference.load_feature_frame()
        app.state.d0 = inference.latest_valid_date(app.state.df, app.state.arts.features)
        app.state.load_error = None
    except (FileNotFoundError, ValueError) as exc:
        app.state.arts = None
        app.state.df = None
        app.state.d0 = None
        app.state.load_error = str(exc)


def _model_version(arts) -> str:
    return f"{arts.meta.get('dataset_hash', '')[:8]}@{arts.meta.get('created', '?')}"


@asynccontextmanager
async def lifespan(app: FastAPI):
    _load_state(app)
    if app.state.load_error:
        # Arranca igual: /health reporta not_ready y /predict devuelve 503.
        print(f"AVISO: modelo no disponible al iniciar: {app.state.load_error}")
    yield


app = FastAPI(title=API_NAME, description=API_DESCRIPTION, version="1.0", lifespan=lifespan)


def _require_ready(app: FastAPI):
    if app.state.arts is None or app.state.df is None:
        raise HTTPException(
            status_code=503,
            detail=f"modelo no disponible: {app.state.load_error}; "
                   "correr el flow (publish) y luego POST /reload",
        )


@app.get("/", response_model=InfoResponse)
def info() -> InfoResponse:
    from dataset_builder import config as db_config

    arts = app.state.arts
    return InfoResponse(
        name=API_NAME,
        description=API_DESCRIPTION,
        model_version=_model_version(arts) if arts else None,
        features=len(arts.features) if arts else None,
        thresholds=arts.thresholds if arts else None,
        d0=app.state.d0.date() if app.state.d0 is not None else None,
        region=db_config.PICO_BOX,
    )


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    ready = app.state.arts is not None and app.state.df is not None
    return HealthResponse(
        status="ok" if ready else "not_ready",
        model_loaded=ready,
        d0=app.state.d0.date() if app.state.d0 is not None else None,
    )


@app.post("/predict", response_model=PredictResponse)
def predict(req: PredictRequest) -> PredictResponse:
    _require_ready(app)

    try:
        inference.validate_coords(req.lon, req.lat)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    try:
        # Sin fecha, usar el d0 cacheado en startup/reload: evita re-escanear el
        # frame completo (16k filas x 38 features) en cada request.
        pred = inference.predict_for_date(app.state.arts, app.state.df,
                                          req.fecha or app.state.d0)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"fecha fuera del dataset: {exc}") from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return PredictResponse(
        proba=pred.proba,
        label=pred.label,
        threshold=pred.threshold,
        season=pred.season,
        d0=pred.d0,
        window_start=pred.window_start,
        window_end=pred.window_end,
        model_version=_model_version(app.state.arts),
    )


@app.post("/reload", response_model=HealthResponse)
def reload() -> HealthResponse:
    """Recarga artefactos y dataset (usar tras una corrida del flow)."""
    _load_state(app)
    return health()


if __name__ == "__main__":
    import os
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
