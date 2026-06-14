"""CLI for the NOAA OISST v2.1 daily SST NetCDF downloader."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Optional

import typer
from curl_cffi import AsyncSession
from rich.console import Console

import shared

from . import config, sst

app = typer.Typer(
    add_completion=False,
    help="Descarga SST diaria NOAA OISST v2.1 (0.25°, NetCDF) desde NCEI; "
    "URL determinística por fecha, histórico desde 1981.",
)
console = Console()


async def _run(
    units: list[sst.Unit], out_dir: Path, concurrency: int, verbose: bool
) -> list[shared.Result]:
    sem = asyncio.Semaphore(concurrency)
    async with AsyncSession(impersonate="chrome", max_clients=concurrency) as session:
        tasks = [sst.download_unit(session, sem, u, out_dir) for u in units]
        return await shared.run_batch(tasks, console, verbose)


@app.command()
def main(
    start: Optional[str] = typer.Option(None, "--start", help="Fecha inicio YYYYMMDD."),
    end: Optional[str] = typer.Option(None, "--end", help="Fecha fin YYYYMMDD (default = start)."),
    days: Optional[int] = typer.Option(None, "--days", help="Últimos N días hasta hoy."),
    concurrency: int = typer.Option(
        config.DEFAULT_CONCURRENCY, "--concurrency", help="Descargas concurrentes."
    ),
    out: Path = typer.Option(Path(config.DEFAULT_OUT), "--out", help="Directorio de salida."),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Log detallado por unidad."),
):
    """Descarga el NetCDF diario de SST para el rango de fechas indicado."""
    dates = shared.resolve_dates(start, end, days)
    units = [sst.Unit(d) for d in dates]

    console.print(
        f"[bold]OISST v2.1 diario[/]  ·  {len(dates)} fecha(s) "
        f"({dates[0]}…{dates[-1]})  ·  {len(units)} unidades"
    )
    if any(d < config.MIN_DATE for d in dates):
        console.print(
            f"[yellow]Aviso:[/] OISST v2.1 cubre desde {config.MIN_DATE}; "
            "fechas previas se marcarán como no disponibles."
        )

    results = asyncio.run(_run(units, out, concurrency, verbose))
    shared.print_summary(results, out, console)


if __name__ == "__main__":
    app()
