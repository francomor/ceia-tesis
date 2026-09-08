"""Tests de flows.gates (helpers puros del DAG, sin Metaflow)."""

from __future__ import annotations

import datetime

from flows.gates import (
    evaluate_coverage,
    notify_reload,
    resolve_build_days,
    results_to_dicts,
    summarize_results,
)
from shared.status import Result

WINDOW_START = datetime.date(2026, 7, 20)


def test_results_to_dicts_serializable() -> None:
    results = [
        Result(name="gfs.20260726.t00z.500-hgt.anl.grib2", status="ok", size=100),
        Result(
            name="gfs.20260727.t00z.500-hgt.anl.grib2", status="unavailable", detail="404 (idx)"
        ),
    ]
    out = results_to_dicts("gfs", results)
    assert out == [
        {
            "source": "gfs",
            "name": "gfs.20260726.t00z.500-hgt.anl.grib2",
            "status": "ok",
            "detail": "",
        },
        {
            "source": "gfs",
            "name": "gfs.20260727.t00z.500-hgt.anl.grib2",
            "status": "unavailable",
            "detail": "404 (idx)",
        },
    ]


def test_summarize_results_counts() -> None:
    rows = [{"status": "ok"}, {"status": "ok"}, {"status": "skipped"}, {"status": "error"}]
    assert summarize_results(rows) == {"ok": 2, "skipped": 1, "error": 1}


def test_evaluate_coverage_clean() -> None:
    errors, warnings = evaluate_coverage(
        {"gfs": [], "gpm": [], "sst": [], "hr": []}, WINDOW_START, max_missing=3
    )
    assert errors == [] and warnings == []


def test_evaluate_coverage_within_tolerance_warns() -> None:
    missing = {"gpm": ["2026-07-25", "2026-07-26"]}
    errors, warnings = evaluate_coverage(missing, WINDOW_START, max_missing=3)
    assert errors == []
    assert len(warnings) == 1 and "gpm: 2 faltante(s)" in warnings[0]


def test_evaluate_coverage_over_tolerance_aborts() -> None:
    missing = {"gfs": ["2026-07-21", "2026-07-22", "2026-07-23", "2026-07-24"]}
    errors, warnings = evaluate_coverage(missing, WINDOW_START, max_missing=3)
    assert len(errors) == 1 and "max_missing=3" in errors[0]
    assert warnings == []


def test_resolve_build_days_daily_cadence_appends() -> None:
    # Corrida diaria (o hueco cubierto por la cola de 16): append alcanza.
    today = datetime.date(2026, 7, 28)
    assert resolve_build_days(datetime.date(2026, 7, 27), today, lookahead=15) is None
    assert resolve_build_days(datetime.date(2026, 7, 12), today, lookahead=15) is None


def test_resolve_build_days_broken_cadence_reprocesses() -> None:
    # 22 días sin correr (el caso real del 06/07 -> 28/07): reprocesar hueco + cola.
    today = datetime.date(2026, 7, 28)
    days = resolve_build_days(datetime.date(2026, 7, 6), today, lookahead=15)
    assert days == 22 + 16


def test_evaluate_coverage_old_holes_only_warn() -> None:
    # Huecos históricos previos a la ventana: nunca abortan, solo avisan.
    missing = {"gpm": [f"2023-01-{d:02d}" for d in range(1, 20)]}
    errors, warnings = evaluate_coverage(missing, WINDOW_START, max_missing=3)
    assert errors == []
    assert len(warnings) == 1 and "histórico" in warnings[0]


def test_notify_reload_ok() -> None:
    assert notify_reload("http://localhost:8000/reload", lambda _url: 200) == "API recargada (200)"


def test_notify_reload_no_propaga_excepcion() -> None:
    def _post(_url: str) -> int:
        raise OSError("Connection refused")

    msg = notify_reload("http://localhost:8000/reload", _post)
    assert msg == "API no disponible: OSError: Connection refused"
