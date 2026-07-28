"""Assemble the PRONOSEQ dataset and orchestrate the full / append / reprocess modes.

``_assemble`` always computes every feature over the full available span (rolling/shift
windows handle their own warm-up); the modes differ only in which rows they *write* and
how they merge with an existing CSV. Because ``_assemble`` is global, ``reprocess --days N``
produces exactly the same N rows as a full rebuild (idempotency).
"""

from __future__ import annotations

import datetime
import os

import pandas as pd

from . import config, schema
from .blocking import build_blocking
from .indices import build_indices
from .local import build_local
from .sources import (
    read_aao,
    read_enso_nino12,
    read_gpm_pico,
    read_hr_pico,
    read_mjo,
    read_tmax_pico,
)
from .sst import build_sst

_DATE_FMT = "%d/%m/%Y"


def _build_min_date() -> pd.Timestamp | None:
    """Cutoff for the rows written to the CSV (None = keep everything).

    Explicit ``config.BUILD_MIN_DATE`` wins; otherwise ``today - BUILD_LOOKBACK_MONTHS``.
    """
    if config.BUILD_MIN_DATE:
        return pd.Timestamp(config.BUILD_MIN_DATE)
    if config.BUILD_LOOKBACK_MONTHS:
        today = pd.Timestamp(datetime.date.today())
        return today - pd.DateOffset(months=config.BUILD_LOOKBACK_MONTHS)
    return None


def _assemble() -> pd.DataFrame:
    """Build all 40 MVP columns over the full available daily span (DatetimeIndex)."""
    loc = build_local(read_gpm_pico(), read_tmax_pico(), read_hr_pico())
    idf = build_indices(read_aao(), read_enso_nino12(), read_mjo())
    sdf = build_sst()
    bdf = build_blocking()

    blocks = [b for b in (loc, idf, sdf, bdf) if not b.empty]
    if not blocks:
        return pd.DataFrame(columns=schema.COLUMNS)
    idx = pd.date_range(
        min(b.index.min() for b in blocks), max(b.index.max() for b in blocks), freq="D"
    )

    df = pd.DataFrame(index=idx)
    for block in blocks:
        for col in block.columns:
            if col in schema.COLUMNS:
                df[col] = block[col].reindex(idx)

    # derived (after the join). HR/V850-dependent ADVEC is phase 2 (see DECISIONES.md).
    df["day"] = idx.dayofyear.astype("float")
    df["date"] = idx.strftime(_DATE_FMT)

    # any contractual column with no producer yet (e.g. blocking before 2021) -> NaN
    for col in schema.COLUMNS:
        if col not in df.columns:
            df[col] = float("nan")
    df = df.reindex(columns=schema.COLUMNS)

    # Drop rows older than the cutoff AFTER computing features (rolling windows already
    # warmed up over the full span). Keeps only the recent window in the final CSV.
    cutoff = _build_min_date()
    if cutoff is not None:
        df = df[pd.to_datetime(df["date"], format=_DATE_FMT) >= cutoff]
    return df


# --- persistence / merge ------------------------------------------------------------


def _read_existing() -> pd.DataFrame | None:
    if not config.OUT_CSV.exists():
        return None
    old = pd.read_csv(config.OUT_CSV)
    old.index = pd.to_datetime(old["date"], format=_DATE_FMT)
    return old


def _read_pico_history() -> pd.DataFrame:
    """Read the client's PICO dataset as pre-cutoff historical fill.

    Returns the rows of ``config.PICO_CSV`` older than the build cutoff, reindexed to the
    40-column contract (``schema.COLUMNS``, a subset of PICO's 52). Fills the pre-2021 gap
    that GFS-based features (blocking, HR) cannot reconstruct. See DECISIONES.md for the
    accepted inconsistencies (PPT calibration, ``_T15`` convention) at the cutoff seam.
    """
    if not config.PICO_CSV.exists():
        raise FileNotFoundError(
            f"No se encontró el dataset PICO para el relleno histórico: {config.PICO_CSV}. "
            "Copiar PRONOSEQ_dataset_PICO.csv a data/curado/ o correr sin --history."
        )
    pico = pd.read_csv(config.PICO_CSV)
    pico.index = pd.to_datetime(pico["date"], format=_DATE_FMT, errors="coerce")
    pico = pico[pico.index.notna()]  # descarta las filas vacías del final del archivo
    cutoff = _build_min_date()
    if cutoff is not None:
        pico = pico[pico.index < cutoff]
    return pico.reindex(columns=schema.COLUMNS)


def _persist(df_new: pd.DataFrame, *, replace_all: bool, apply_cutoff: bool = True) -> int:
    """Write ``df_new`` to the output CSV, merging with the existing file unless
    ``replace_all``. New rows override old rows on the same date. Returns rows written.

    ``apply_cutoff`` recorta las filas anteriores al cutoff antes de escribir. Se pasa
    ``False`` cuando el CSV incorpora el relleno histórico PICO (pre-2021), para que el
    merge no borre esas filas viejas (ver DECISIONES.md / plan de relleno histórico).
    """
    config.OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    if replace_all or (old := _read_existing()) is None:
        merged = df_new
    else:
        keep = old[~old.index.isin(df_new.index)]
        merged = pd.concat([keep, df_new]).sort_index()
    merged = merged.reindex(columns=schema.COLUMNS)
    cutoff = _build_min_date()  # never let a merge resurrect rows older than the cutoff
    if apply_cutoff and cutoff is not None:
        merged = merged[pd.to_datetime(merged["date"], format=_DATE_FMT) >= cutoff]
    tmp = config.OUT_CSV.with_suffix(".part")
    merged.to_csv(tmp, index=False)
    os.replace(tmp, config.OUT_CSV)
    return len(merged)


# --- public modes -------------------------------------------------------------------


def build_full(include_history: bool = False) -> tuple[pd.DataFrame, list[str]]:
    """Rebuild the whole dataset from scratch.

    ``include_history=True`` antepone las filas de ``PRONOSEQ_dataset_PICO.csv`` anteriores
    al cutoff (pre-2021) como relleno histórico, y desactiva el recorte por cutoff al
    escribir (para no borrar esas filas). Ver DECISIONES.md.
    """
    df = _assemble()
    if include_history:
        df = pd.concat([_read_pico_history(), df]).sort_index()
    warnings = schema.validate(df, strict=False)
    _persist(df, replace_all=True, apply_cutoff=not include_history)
    return df, warnings


def reprocess(days: int) -> tuple[pd.DataFrame, list[str]]:
    """Recompute and merge the most recent ``days`` rows (with full lookback context).

    No aplica el recorte por cutoff: preserva el histórico PICO ya escrito (pre-2021).
    """
    df = _assemble().tail(days)
    _persist(df, replace_all=False, apply_cutoff=False)
    return df, []


def append_last() -> tuple[pd.DataFrame, list[str]]:
    """Append the latest day and re-close any target whose 15-day window just completed.

    No aplica el recorte por cutoff: preserva el histórico PICO ya escrito (pre-2021).
    """
    full = _assemble()
    if full.empty:
        return full, []
    tail = full.tail(config.LOOKAHEAD + 1)
    _persist(tail, replace_all=False, apply_cutoff=False)
    return tail, []
