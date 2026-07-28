"""Precomputed-cache helpers for cheap incremental runs.

Two cache roles with opposite invalidation policies (see DECISIONES.md / the plan):
- **climatologies** (fixed reference period): small Parquet tables, recomputed only when
  the reference period or the historical span changes.
- **per-pixel maxima** (monotone accumulator): NetCDF on the native grid, extended in
  O(1) without re-reading history.

A ``MANIFEST.json`` records coverage so callers can tell "extend" from "reprocess".
"""

from __future__ import annotations

import json
from typing import Any

import pandas as pd

from . import config

_DIR = config.CACHE
_MANIFEST = _DIR / "MANIFEST.json"


def _ensure() -> None:
    _DIR.mkdir(parents=True, exist_ok=True)


# --- climatology tables (Parquet) ---------------------------------------------------


def save_table(name: str, df: pd.DataFrame) -> None:
    _ensure()
    df.to_parquet(_DIR / f"{name}.parquet")


def load_table(name: str) -> pd.DataFrame | None:
    p = _DIR / f"{name}.parquet"
    return pd.read_parquet(p) if p.exists() else None


def has_table(name: str) -> bool:
    return (_DIR / f"{name}.parquet").exists()


# --- manifest -----------------------------------------------------------------------


def read_manifest() -> dict[str, Any]:
    if _MANIFEST.exists():
        data: dict[str, Any] = json.loads(_MANIFEST.read_text())
        return data
    return {}


def write_manifest(data: dict[str, Any]) -> None:
    _ensure()
    _MANIFEST.write_text(json.dumps(data, indent=2, default=str))
