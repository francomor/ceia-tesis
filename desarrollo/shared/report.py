"""Rich console reporting shared by every CLI: a progress-tracked batch runner and
the download summary table.

``run_batch`` consumes already-built download coroutines (each must resolve to a
``lib.status.Result``); the AsyncSession is created by the caller because its kwargs
differ per source (e.g. GPM needs HTTP Basic auth).
"""

from __future__ import annotations

import asyncio
from collections.abc import Coroutine
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.table import Table

from .status import STATUS_COLORS, STATUS_LABELS, SUMMARY_LABELS, Result


async def run_batch(
    tasks: list[Coroutine[Any, Any, Result]],
    console: Console,
    verbose: bool = False,
    description: str = "Descargando",
) -> list[Result]:
    """Run download coroutines concurrently with a progress bar and per-unit log."""
    results: list[Result] = []
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        MofNCompleteColumn(),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        task = progress.add_task(description, total=len(tasks))
        for fut in asyncio.as_completed(tasks):
            res = await fut
            results.append(res)
            progress.advance(task)
            if verbose or res.status in ("error", "unavailable"):
                color = STATUS_COLORS.get(res.status, "white")
                label = STATUS_LABELS.get(res.status, res.status)
                progress.console.log(
                    f"[{color}]{label:>13}[/] {res.name}"
                    + (f"  ({res.detail})" if res.detail else "")
                )
    return results


def print_summary(results: list[Result], out_dir: Path, console: Console) -> None:
    """Print a Rich table with per-status counts and total MB downloaded."""
    counts: dict[str, int] = {}
    total_bytes = 0
    for r in results:
        counts[r.status] = counts.get(r.status, 0) + 1
        total_bytes += r.size
    table = Table(title="Resumen de descarga", show_edge=False)
    table.add_column("Estado")
    table.add_column("Cantidad", justify="right")
    for status in ("ok", "skipped", "unavailable", "error"):
        if status in counts:
            table.add_row(SUMMARY_LABELS[status], str(counts[status]))
    console.print()
    console.print(table)
    mb = total_bytes / (1024 * 1024)
    console.print(f"Salida: [cyan]{out_dir}[/]  ·  {mb:.1f} MB descargados")
