"""Pydantic request/response models for the PRONOSEQ prediction API."""

from __future__ import annotations

import datetime

from pydantic import BaseModel, Field


class PredictRequest(BaseModel):
    """Coordenada a consultar (debe caer dentro de la región Pico) y fecha opcional."""

    lon: float = Field(..., ge=-180, le=180, description="Longitud (°E, negativa = O).")
    lat: float = Field(..., ge=-90, le=90, description="Latitud (°N, negativa = S).")
    fecha: datetime.date | None = Field(
        None,
        description="Fecha d0 de las features (opcional). Default: última fecha con "
                    "features completas (los datos llegan con 1-3 días de retraso).",
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {"lon": -63.7568, "lat": -35.6566},
                {"lon": -63.5, "lat": -35.5, "fecha": "2026-07-20"},
            ]
        }
    }


class PredictResponse(BaseModel):
    """Predicción IS15d: P(acumulado de 15 días >= 30 mm) tras la fecha d0."""

    proba: float = Field(..., description="Probabilidad del evento (lluvia >= 30 mm en 15 días).")
    label: bool = Field(..., description="proba >= umbral estacional.")
    threshold: float = Field(..., description="Umbral de decisión de la estación de d0.")
    season: str = Field(..., description="Estación de d0: NDJF / MAMJ / JASO.")
    d0: datetime.date = Field(..., description="Fecha de features usada.")
    window_start: datetime.date = Field(..., description="Inicio de la ventana objetivo (d0+1).")
    window_end: datetime.date = Field(..., description="Fin de la ventana objetivo (d0+15).")
    model_version: str = Field(..., description="Hash corto del dataset + fecha de entrenamiento.")


class SeriesPoint(BaseModel):
    date: datetime.date
    proba: float
    threshold: float
    season: str
    label: bool


class SeriesResponse(BaseModel):
    """Serie diaria de predicciones hasta d0 (contexto; es regional, no depende
    de la coordenada consultada)."""

    d0: datetime.date
    points: list[SeriesPoint]


class HealthResponse(BaseModel):
    status: str = Field(..., description='"ok" o "not_ready".')
    model_loaded: bool
    d0: datetime.date | None = Field(None, description="Última fecha con features completas.")


class InfoResponse(BaseModel):
    name: str
    description: str
    model_version: str | None
    features: int | None = Field(None, description="Cantidad de features del modelo.")
    thresholds: dict[str, float] | None
    d0: datetime.date | None
    region: dict[str, float] = Field(..., description="Región Pico (PICO_BOX, WGS84).")
