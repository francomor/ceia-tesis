"""FastAPI server for the PRONOSEQ IS15d model.

Loads the published artifacts (``data/modelos/serving/`` by default, override
with env ``PRONOSEQ_MODEL_DIR``) and the feature frame at startup; ``/reload``
refreshes both after a new flow run without restarting the process.

Run (from ``desarrollo/``):

    uv run api            # (o: uv run uvicorn serving.app:app --reload --port 8000)
"""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import cast

import pandas as pd
from dotenv import dotenv_values
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

from dataset_builder import config as db_config
from serving.schemas import (
    HealthResponse,
    InfoResponse,
    PredictRequest,
    PredictResponse,
    SeriesPoint,
    SeriesResponse,
)
from shared import inference

GOOGLE_MAPS_KEY_ENV = "GOOGLE_MAPS_API_KEY"
_FRONTEND_HTML = Path(__file__).parent / "frontend" / "index.html"
_ENV_FILE = Path(__file__).parent / ".env"

API_NAME = "PRONOSEQ IS15d"
API_DESCRIPTION = (
    "Probabilidad de que la precipitación acumulada de los próximos 15 días sea >= 30 mm "
    "en la región Pico (centro de Argentina)."
)


def _google_maps_key() -> str:
    """Google Maps key: env var, else ``serving/.env`` (dotenv, no se versiona).

    Se lee por request (cambiar el .env no requiere reiniciar), sin tocar
    ``os.environ``.
    """
    key = os.environ.get(GOOGLE_MAPS_KEY_ENV)
    if key:
        return key
    try:
        return dotenv_values(_ENV_FILE).get(GOOGLE_MAPS_KEY_ENV) or ""
    except OSError:
        # .env ilegible (p. ej. el sandbox de Claude Code bloquea /**/.env*):
        # el frontend cae al modo ?key= / instrucciones.
        return ""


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


def _model_version(arts: inference.Artifacts) -> str:
    return f"{arts.meta.get('dataset_hash', '')[:8]}@{arts.meta.get('created', '?')}"


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    _load_state(app)
    if app.state.load_error:
        # Arranca igual: /health reporta not_ready y /predict devuelve 503.
        print(f"AVISO: modelo no disponible al iniciar: {app.state.load_error}")
    yield


app = FastAPI(title=API_NAME, description=API_DESCRIPTION, version="1.0", lifespan=lifespan)

# Frontend (serving/frontend/index.html) en /app: mapa Google + Alpine que
# consulta /predict. Mismo origen, así que no hay CORS en el uso normal; el
# middleware permisivo cubre el caso de servir el HTML desde otro lado en dev.
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.get("/", include_in_schema=False)
@app.get("/app", include_in_schema=False)
@app.get("/app/", include_in_schema=False)
def frontend() -> HTMLResponse:
    """Frontend en la raíz (y /app como alias), con la clave de Maps inyectada al
    momento del request (cambiar serving/.env no requiere reiniciar)."""
    html = _FRONTEND_HTML.read_text()
    return HTMLResponse(html.replace("__GOOGLE_MAPS_API_KEY__", _google_maps_key()))


def _require_ready(app: FastAPI) -> None:
    if app.state.arts is None or app.state.df is None:
        raise HTTPException(
            status_code=503,
            detail=f"modelo no disponible: {app.state.load_error}; "
            "correr el flow (publish) y luego POST /reload",
        )


@app.get("/info", response_model=InfoResponse)
def info() -> InfoResponse:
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
        pred = inference.predict_for_date(app.state.arts, app.state.df, req.fecha or app.state.d0)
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


@app.get("/series", response_model=SeriesResponse)
def series(days: int = 90) -> SeriesResponse:
    """Serie diaria de probabilidades de los últimos ``days`` días hasta d0."""
    _require_ready(app)
    d0 = app.state.d0
    out = inference.predict_range(app.state.arts, app.state.df, d0 - pd.Timedelta(days=days), d0)
    return SeriesResponse(
        d0=d0.date(),
        points=[
            SeriesPoint(
                date=cast("pd.Timestamp", d).date(),
                proba=float(r.proba),
                threshold=float(r.threshold),
                season=r.season,
                label=bool(r.label),
            )
            for d, r in out.iterrows()
        ],
    )


@app.post("/reload", response_model=HealthResponse)
def reload() -> HealthResponse:
    """Recarga artefactos y dataset (usar tras una corrida del flow)."""
    _load_state(app)
    return health()


def main() -> None:
    """Entry point del script ``api`` (``uv run api``). Puerto por env ``PORT``."""
    # uvicorn solo acá: no hace falta para importar el módulo desde los tests.
    import uvicorn

    uvicorn.run("serving.app:app", host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))


if __name__ == "__main__":
    main()
