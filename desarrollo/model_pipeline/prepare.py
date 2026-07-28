"""Post-builder preparation: tail cut, interior imputation, seasonal train/test split.

Consumes ``data/curado/PRONOSEQ_dataset.csv`` (dataset_builder output) and writes
``data/curado/splits/{season}_{train,test}.csv`` plus ``manifest.json``. Cached on
the sha256 of the source CSV.
"""

from __future__ import annotations

import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from dataset_builder import schema
from shared.features import add_temporal_metadata, impute_interior

from . import artifacts, config, folds
from .metrics import DATE_COL, SEASONS, TARGET, predictor_columns


def load_dataset(csv: Path | None = None) -> pd.DataFrame:
    """Read the builder CSV, parse dates, validate the expected contract."""

    df = pd.read_csv(csv if csv is not None else config.DATASET_CSV)
    missing = [c for c in schema.COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"faltan columnas del contrato del builder: {missing}")
    df[DATE_COL] = pd.to_datetime(df[DATE_COL], format=config.DATE_FMT)
    return df.sort_values(DATE_COL).reset_index(drop=True)


def _cut_tail(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Drop the unobserved tail: rows whose target window is incomplete."""
    keep = df[TARGET].notna()
    dropped = int((~keep).sum())
    out = df[keep].reset_index(drop=True)
    out[TARGET] = out[TARGET].round().astype(int)
    return out, dropped


def _check_no_nan(df: pd.DataFrame, predictors: list[str]) -> pd.DataFrame:
    """Hard postcondition: zero NaN in predictors.

    A trailing contiguous NaN block (recent sources not yet ingested) is dropped
    and reported; any *interior* NaN that survived the capped imputation is an
    error with full detail, never silence.
    """
    bad = df[predictors].isna().any(axis=1).to_numpy()
    if not bad.any():
        return df
    # Length of the trailing all-bad suffix (may be 0).
    suffix_len = 0
    while suffix_len < len(bad) and bad[-1 - suffix_len]:
        suffix_len += 1
    interior = bad[: len(bad) - suffix_len]
    if not interior.any():
        return df.iloc[: len(bad) - suffix_len].reset_index(drop=True)
    core = df.iloc[: len(bad) - suffix_len]
    detail = {
        col: [d.date().isoformat() for d in core.loc[core[col].isna(), DATE_COL]]
        for col in predictors
        if core[col].isna().any()
    }
    raise ValueError(
        f"quedaron NaN interiores tras imputar (ampliar límite o revisar fuente): {detail}"
    )


def prepare_all(force: bool = False) -> dict[str, Any]:
    """Run the full preparation; skip when the cached manifest is current."""
    source_hash = artifacts.sha256_file(config.DATASET_CSV)
    manifest = artifacts.load_json(config.SPLITS_MANIFEST)
    if (
        not force
        and manifest is not None
        and manifest.get("source_hash") == source_hash
        and manifest.get("pipeline_version") == config.PIPELINE_VERSION
    ):
        manifest["cached"] = True
        return manifest

    df = load_dataset()
    predictors = predictor_columns(df)

    df, tail_dropped = _cut_tail(df)
    # Interior gaps only: the training side never invents the tail (keep_tail=False).
    df, imputation = impute_interior(df, predictors, keep_tail=False)
    n_before = len(df)
    df = _check_no_nan(df, predictors)
    predictor_tail_dropped = n_before - len(df)
    df = add_temporal_metadata(df)

    seasons_info: dict[str, dict[str, Any]] = {}
    for season in SEASONS:
        sub = df[df["season"] == season]
        train, test, test_years = folds.split_train_test(sub)
        out_cols = list(df.columns)
        for name, part in (("train", train), ("test", test)):
            part = part[out_cols].copy()
            part[DATE_COL] = part[DATE_COL].dt.strftime(config.DATE_FMT)
            artifacts.save_csv(config.SPLITS_DIR / f"{season}_{name}.csv", part)
        seasons_info[season] = {
            "train_rows": len(train),
            "test_rows": len(test),
            "test_years": test_years,
            "train_range": [
                train[DATE_COL].min().date().isoformat(),
                train[DATE_COL].max().date().isoformat(),
            ],
            "test_range": [
                test[DATE_COL].min().date().isoformat(),
                test[DATE_COL].max().date().isoformat(),
            ],
            "train_event_rate": round(float(train[TARGET].mean()), 4),
            "test_event_rate": round(float(test[TARGET].mean()), 4),
        }

    manifest = {
        "source_hash": source_hash,
        "pipeline_version": config.PIPELINE_VERSION,
        "created": datetime.datetime.now().isoformat(timespec="seconds"),
        "rows_total": len(df),
        "tail_dropped_target": tail_dropped,
        "tail_dropped_predictors": predictor_tail_dropped,
        "imputation": imputation,
        "predictors": predictors,
        "seasons": seasons_info,
        "cached": False,
    }
    artifacts.save_json(config.SPLITS_MANIFEST, manifest)
    return manifest
