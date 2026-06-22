"""CLI for the NOAA CPC Global Daily Temperature (tmax) NetCDF downloader."""

from __future__ import annotations

import asyncio
import datetime
from pathlib import Path
from typing import Optional

import typer
from curl_cffi import AsyncSession
from rich.console import Console

import shared

from . import config, tmax

app = typer.Typer(
    add_completion=False,
    help="Descarga temperatura máxima diaria NOAA CPC Global (0.5°, NetCDF) desde PSL; "
    "un archivo por año (URL determinística), histórico desde 1979. Default: año en curso.",
)
console = Console()


def _resolve_years(
    years: list[int], start_year: Optional[int], end_year: Optional[int]
) -> list[str]:
    """Resolve year options: ``--year`` (repeatable) XOR ``--start-year [--end-year]``.

    With nothing given, defaults to the current year (the file refreshed daily).
    """
    if years:
        if start_year or end_year:
            raise typer.BadParameter("usá --year o --start-year/--end-year, no ambos")
        chosen = sorted(set(years))
    elif start_year:
        chosen = list(range(start_year, (end_year or start_year) + 1))
    elif end_year:
        raise typer.BadParameter("indicá --start-year junto con --end-year")
    else:
        chosen = [datetime.date.today().year]
    return [str(y) for y in chosen]


async def _run(
    units: list[tmax.Unit], out_dir: Path, concurrency: int, force: bool, verbose: bool
) -> list[shared.Result]:
    sem = asyncio.Semaphore(concurrency)
    async with AsyncSession(impersonate="chrome", max_clients=concurrency) as session:
        tasks = [tmax.download_unit(session, sem, u, out_dir, force) for u in units]
        return await shared.run_batch(tasks, console, verbose)


@app.command()
def main(
    year: list[int] = typer.Option(
        [], "--year", "-y", help="Año YYYY (repetible). Default: año en curso."
    ),
    start_year: Optional[int] = typer.Option(
        None, "--start-year", help="Año inicio YYYY (backfill histórico)."
    ),
    end_year: Optional[int] = typer.Option(
        None, "--end-year", help="Año fin YYYY (default = start-year)."
    ),
    force: bool = typer.Option(
        False, "--force", "-f",
        help="Re-descargar aunque el archivo ya exista (el año en curso crece a diario).",
    ),
    concurrency: int = typer.Option(
        config.DEFAULT_CONCURRENCY, "--concurrency", help="Descargas concurrentes."
    ),
    out: Path = typer.Option(Path(config.DEFAULT_OUT), "--out", help="Directorio de salida."),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Log detallado por unidad."),
):
    """Descarga el NetCDF anual de tmax para los años indicados (default: año en curso)."""
    years = _resolve_years(year, start_year, end_year)
    units = [tmax.Unit(y) for y in years]

    console.print(
        f"[bold]CPC tmax anual[/]  ·  {len(years)} año(s) "
        f"({years[0]}…{years[-1]})"
        + ("  ·  --force" if force else "")
    )
    if any(int(y) < config.MIN_YEAR for y in years):
        console.print(
            f"[yellow]Aviso:[/] CPC tmax cubre desde {config.MIN_YEAR}; "
            "años previos se marcarán como no disponibles."
        )

    results = asyncio.run(_run(units, out, concurrency, force, verbose))
    shared.print_summary(results, out, console)


if __name__ == "__main__":
    app()
