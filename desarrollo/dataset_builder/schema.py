"""Output schema contract for the PRONOSEQ dataset.

The full reference schema (``PICO_COLUMNS``) mirrors the client's
``PRONOSEQ_dataset_PICO.csv`` column order exactly. The MVP we actually build
(``COLUMNS``) drops the columns that are out of scope for now (see ``DECISIONES.md``):
GPCC drought index, the SMN forecast benchmark block and the stray ``c`` column.

Suffix convention:
- ``_T0``  : value at the forecast day d0.
- ``_TmN`` : aggregate over the past window ``[d0-(N-1) .. d0]`` (trailing, includes d0).
- ``_T15`` : aggregate over the FUTURE window ``[d0+1 .. d0+15]`` (exclude-d0; the next
  15 days, today not counted). Target column -> looks ahead -> never a predictor.
"""

from __future__ import annotations

import pandas as pd

# --- Full reference schema: exact order of PRONOSEQ_dataset_PICO.csv (52 columns) ---
# fmt: off
PICO_COLUMNS: tuple[str, ...] = (
    "date", "day",
    # PPT observed + targets
    "PPT_mm", "PPT_LE15_T15", "PPT_GT15_T15", "PPT_GE30_T15", "PPT_GE60_T15",
    "PPT_GE80_T15", "TMAX_5d_GE35_X_PPT_LE5_T15", "TMAX_5d_GE35_T15",
    # local predictors / prior drought
    "PPT_LE5_Tm20", "N_TMAX_GE35_Tm20", "HR_AVE_Tm5", "V850_T0", "ADVEC_Tm5",
    "ADVEC_Tm5xBLOQUEO_CENTRAL_T0",
    # teleconnection indices
    "ENSO1_2_ANOM_Tm7", "GPCC_DI_T0", "MJO_Fase_T0", "MJO_amp_T0", "AAO_AVE_Tm15",
    # SST anomalies by zone
    "SST_ANOM_Z1_T0", "SST_ANOM_Z2_T0", "SST_ANOM_Z3_T0",
    # blocking
    "BLOQUEO_WEST", "BLOQUEO_CENTRAL", "BLOQUEO_EAST", "BLOQUEO_EE",
    "Z_ANOM_MAX_WEST", "Z_ANOM_MAX_CENTRAL", "Z_ANOM_MAX_EAST", "Z_ANOM_MAX_EE",
    "AREA_PERC_ANOM_WEST_N", "AREA_PERC_ANOM_WEST_C", "AREA_PERC_ANOM_WEST_S",
    "AREA_PERC_ANOM_CENTRAL_N", "AREA_PERC_ANOM_CENTRAL_C", "AREA_PERC_ANOM_CENTRAL_S",
    "AREA_PERC_ANOM_EAST_N", "AREA_PERC_ANOM_EAST_C", "AREA_PERC_ANOM_EAST_S",
    "AREA_PERC_ANOM_EE_N", "AREA_PERC_ANOM_EE_C", "AREA_PERC_ANOM_EE_S",
    # SMN forecast benchmark (out of MVP)
    "fcast_acc_SMN_T15", "fcast_acc_TMAX_GE35_T15", "fcast_SMN_LE15_T15",
    "fcast_SMN_GT15_T15", "fcast_SMN_GE30_T15", "fcast_SMN_GE60_T15",
    "fcast_SMN_GE80_T15", "c",
)
# fmt: on

# Columns excluded from the MVP (see DECISIONES.md, decisions 2, 3 and 5).
# fmt: off
OPTIONAL: frozenset[str] = frozenset({
    "GPCC_DI_T0",  # public GPCC DI is monthly 1.0 deg, only since 2013
    "fcast_acc_SMN_T15", "fcast_acc_TMAX_GE35_T15", "fcast_SMN_LE15_T15",
    "fcast_SMN_GT15_T15", "fcast_SMN_GE30_T15", "fcast_SMN_GE60_T15",
    "fcast_SMN_GE80_T15", "c",  # external SMN benchmark + manual artifact
    # V850 (GFS 850 hPa wind) only exists from 2021 and is not used as-is by any R model
    # (V5 uses V850_AVE_Tm5); ADVEC = V850 x HR is used by no R model. Permanent discards.
    "V850_T0", "ADVEC_Tm5", "ADVEC_Tm5xBLOQUEO_CENTRAL_T0",
    # HR_AVE_Tm5 was here while its source was pending; the client confirmed it comes from
    # GFS RH@1000 hPa (2026-06-26), so it is now produced by the MVP (see DECISIONES.md).
})
# fmt: on

# Out of the MVP but REQUIRED by the model: must be reincorporated in phase 2 (with a
# reproducible source). Empty now that HR_AVE_Tm5 is sourced (GFS RH@1000, 2021+); only
# its 40-year backfill (ERA5 humidity) remains a phase-2 item, not a missing column.
REQUIRED_PENDING: frozenset[str] = frozenset()

# Columns actually produced by the MVP (40 = 52 PICO - 12 OPTIONAL), preserving PICO order.
COLUMNS: tuple[str, ...] = tuple(c for c in PICO_COLUMNS if c not in OPTIONAL)

# --- Column groupings used by validation and the merge step ---

# Binary 0/1 columns.
# fmt: off
BINARY: frozenset[str] = frozenset({
    "PPT_LE15_T15", "PPT_GT15_T15", "PPT_GE30_T15", "PPT_GE60_T15", "PPT_GE80_T15",
    "TMAX_5d_GE35_X_PPT_LE5_T15", "TMAX_5d_GE35_T15", "PPT_LE5_Tm20",
    "BLOQUEO_WEST", "BLOQUEO_CENTRAL", "BLOQUEO_EAST", "BLOQUEO_EE",
})
# fmt: on

# Future-looking target columns: valid only once d0+15 is observed; never predictors.
# fmt: off
TARGET: frozenset[str] = frozenset({
    "PPT_LE15_T15", "PPT_GT15_T15", "PPT_GE30_T15", "PPT_GE60_T15", "PPT_GE80_T15",
    "TMAX_5d_GE35_X_PPT_LE5_T15", "TMAX_5d_GE35_T15",
})
# fmt: on

# Derived after the join from other columns (not read from any source).
# (ADVEC = V850 x HR is deferred to phase 2 with HR; see OPTIONAL.)
DERIVED: frozenset[str] = frozenset({"day"})

# Which producer fills each column (used to assemble the daily frame).
SOURCE_OF: dict[str, str] = {
    **dict.fromkeys(
        (
            "PPT_mm",
            "PPT_LE15_T15",
            "PPT_GT15_T15",
            "PPT_GE30_T15",
            "PPT_GE60_T15",
            "PPT_GE80_T15",
            "TMAX_5d_GE35_X_PPT_LE5_T15",
            "TMAX_5d_GE35_T15",
            "PPT_LE5_Tm20",
            "N_TMAX_GE35_Tm20",
            "HR_AVE_Tm5",
        ),
        "local",
    ),
    **dict.fromkeys(("ENSO1_2_ANOM_Tm7", "MJO_Fase_T0", "MJO_amp_T0", "AAO_AVE_Tm15"), "indices"),
    **dict.fromkeys(("SST_ANOM_Z1_T0", "SST_ANOM_Z2_T0", "SST_ANOM_Z3_T0"), "sst"),
    **{
        c: "blocking"
        for c in COLUMNS
        if c.startswith(("BLOQUEO_", "Z_ANOM_MAX_", "AREA_PERC_ANOM_"))
    },
}


class SchemaError(ValueError):
    """Raised when a built dataset violates the schema contract."""


def validate(df: pd.DataFrame, *, strict: bool = False) -> list[str]:
    """Check a built dataset against the contract.

    Returns a list of human-readable warnings. With ``strict=True`` any problem
    raises ``SchemaError`` instead of being collected as a warning. ``strict=False``
    is meant for the partial historical build (e.g. no ERA5 yet -> blocking NaN
    before 2021); ``strict=True`` once the full reanalysis is incorporated.
    """
    problems: list[str] = []

    def fail(msg: str) -> None:
        problems.append(msg)

    if tuple(df.columns) != COLUMNS:
        fail(
            f"columnas != contrato: faltan {set(COLUMNS) - set(df.columns)}, "
            f"sobran {set(df.columns) - set(COLUMNS)}"
        )

    idx = df.index
    if idx.has_duplicates:
        fail("el índice de fechas tiene duplicados")
    if not idx.is_monotonic_increasing:
        fail("el índice de fechas no es monótono creciente")

    for col in BINARY:
        if col in df.columns:
            vals = set(df[col].dropna().unique().tolist())
            if not vals <= {0, 1, 0.0, 1.0}:  # noqa: B033
                fail(f"{col}: valores fuera de {{0,1}}: {vals - {0, 1, 0.0, 1.0}}")  # noqa: B033

    if strict and problems:
        raise SchemaError("; ".join(problems))
    return problems
