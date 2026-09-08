"""Pure helpers for the daily flow (importable and testable without Metaflow).

The download CLIs always exit 0: data failures live in the ``Result`` statuses,
and interior holes only surface via ``dataset_builder.coverage``. These helpers
turn both signals into an explicit abort/warn decision for the flow's join step.
"""

from __future__ import annotations

import asyncio
import datetime
from collections import Counter
from collections.abc import Callable, Coroutine
from typing import Any

from curl_cffi import AsyncSession, Response
from rich.console import Console

import shared

# Daily-granularity sources gated on coverage. ``hr`` is the GFS RH@1000 subset
# (feeds HR_AVE_Tm5); ``tmax``/``indices`` are whole-file downloads covered by
# the Result statuses instead.
GATED_SOURCES = ("gfs", "hr", "gpm", "sst")


def results_to_dicts(source: str, results: list[shared.Result]) -> list[dict[str, str]]:
    """Serialize ``shared.status.Result`` objects into Metaflow-friendly dicts."""
    return [
        {"source": source, "name": r.name, "status": r.status, "detail": r.detail} for r in results
    ]


def summarize_results(results: list[dict[str, Any]]) -> dict[str, int]:
    """Per-status counts over the consolidated download results."""
    return dict(Counter(r["status"] for r in results))


def resolve_build_days(
    last_csv_date: datetime.date, today: datetime.date, lookahead: int
) -> int | None:
    """Days to ``reprocess`` when the daily cadence was broken, else ``None``.

    ``append_last`` writes only the last ``lookahead + 1`` rows, so if the flow
    skipped more days than that, appending would leave a silent hole between the
    old CSV tail and the new one. In that case reprocess enough days to cover
    the gap plus the target-reclosing window.
    """
    gap = (today - last_csv_date).days
    if gap <= lookahead + 1:
        return None
    return gap + lookahead + 1


def run_download(
    source: str,
    concurrency: int,
    make_tasks: Callable[
        [AsyncSession[Response], asyncio.Semaphore],
        list[Coroutine[Any, Any, shared.Result]],
    ],
    session_kwargs: dict[str, Any] | None = None,
) -> list[dict[str, str]]:
    """Run one download branch: session + semaphore + batch, results as dicts.

    ``make_tasks(session, sem)`` returns the ``download_unit`` coroutines; the
    per-source session differences (e.g. GPM's HTTP Basic auth) go in
    ``session_kwargs``. Imports are lazy: this also runs inside Metaflow step
    subprocesses.
    """

    async def _run() -> list[shared.Result]:
        sem = asyncio.Semaphore(concurrency)
        async with AsyncSession(
            impersonate="chrome", max_clients=concurrency, **(session_kwargs or {})
        ) as session:
            return await shared.run_batch(make_tasks(session, sem), Console())

    return results_to_dicts(source, asyncio.run(_run()))


def evaluate_coverage(
    missing_by_source: dict[str, list[str]],
    window_start: datetime.date,
    max_missing: int,
) -> tuple[list[str], list[str]]:
    """Decide abort vs warn from per-source missing dates (ISO ``YYYY-MM-DD``).

    Only holes inside the download window (``>= window_start``) count against
    ``max_missing`` — recent sources lag 1-3 days and the model pipeline already
    imputes small interior gaps. Older holes are pre-existing and only warned.

    Returns ``(errors, warnings)``: any error should abort the flow.
    """
    errors: list[str] = []
    warnings: list[str] = []
    start_iso = window_start.isoformat()
    for source, missing in missing_by_source.items():
        recent = [d for d in missing if d >= start_iso]
        old = len(missing) - len(recent)
        if old:
            warnings.append(f"{source}: {old} faltante(s) histórico(s) (fuera de la ventana)")
        if not recent:
            continue
        msg = (
            f"{source}: {len(recent)} faltante(s) en la ventana desde {start_iso} "
            f"({', '.join(recent[:5])}{'…' if len(recent) > 5 else ''})"
        )
        if len(recent) > max_missing:
            errors.append(msg + f" — supera el tope max_missing={max_missing}")
        else:
            warnings.append(msg)
    return errors, warnings


def notify_reload(url: str, post: Callable[[str], int]) -> str:
    """Avisa a la API que hay un modelo nuevo. Best-effort: nunca lanza.

    ``post(url)`` hace el POST y devuelve el código HTTP; el flow inyecta un
    cliente de ``urllib.request``. Un ``url`` vacío desactiva el aviso.
    """
    if not url:
        return "recarga de la API desactivada"
    try:
        code = post(url)
    except Exception as exc:  # noqa: BLE001 - aviso best-effort, el flow no debe fallar
        return f"API no disponible: {type(exc).__name__}: {exc}"
    return "API recargada (200)" if code == 200 else f"API respondió {code}"
