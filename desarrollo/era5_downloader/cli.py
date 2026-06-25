"""CLI for the ERA5 z500 monthly GRIB downloader (Copernicus CDS API)."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

import shared

from . import config, era5

app = typer.Typer(
    add_completion=False,
    help="Descarga geopotencial a 500 hPa (z500) de ERA5 desde el CDS de Copernicus, "
    "en GRIB; un archivo por mes, histórico (pre-2021). Requiere credenciales del CDS "
    "(~/.cdsapirc). Indicá el rango con --start-year/--end-year o --year.",
)
console = Console()


def _resolve_years(
    years: list[int], start_year: Optional[int], end_year: Optional[int]
) -> list[int]:
    """Resolve year options: ``--year`` (repeatable) XOR ``--start-year [--end-year]``.

    There is no default range: ERA5 spans 40+ years, so the user must pick one.
    """
    if years:
        if start_year or end_year:
            raise typer.BadParameter("usá --year o --start-year/--end-year, no ambos")
        return sorted(set(years))
    if start_year:
        return list(range(start_year, (end_year or start_year) + 1))
    if end_year:
        raise typer.BadParameter("indicá --start-year junto con --end-year")
    raise typer.BadParameter(
        "indicá un rango con --start-year/--end-year o años con --year "
        "(ERA5 abarca décadas; no hay default)."
    )


def _resolve_months(years: list[int], months: list[int]) -> list[era5.Unit]:
    """Expand years x months into download units (months default to 1..12)."""
    chosen = sorted(set(months)) if months else list(range(1, 13))
    for m in chosen:
        if not 1 <= m <= 12:
            raise typer.BadParameter(f"mes inválido: {m} (usá 1..12)")
    return [era5.Unit(y, m) for y in sorted(set(years)) for m in chosen]


async def _run(
    client, units: list[era5.Unit], out_dir: Path, concurrency: int, force: bool, verbose: bool
) -> list[shared.Result]:
    sem = asyncio.Semaphore(concurrency)
    tasks = [era5.download_unit(client, sem, u, out_dir, force) for u in units]
    return await shared.run_batch(tasks, console, verbose)


@app.command()
def main(
    year: list[int] = typer.Option(
        [], "--year", "-y", help="Año YYYY (repetible). Alternativa a --start/--end-year."
    ),
    start_year: Optional[int] = typer.Option(
        None, "--start-year", help="Año inicio YYYY del rango."
    ),
    end_year: Optional[int] = typer.Option(
        None, "--end-year", help="Año fin YYYY (default = start-year)."
    ),
    month: list[int] = typer.Option(
        [], "--month", "-m", help="Mes 1..12 (repetible). Default: todos los meses."
    ),
    concurrency: int = typer.Option(
        config.DEFAULT_CONCURRENCY, "--concurrency",
        help="Descargas concurrentes (la cola del CDS penaliza muchas a la vez).",
    ),
    out: Path = typer.Option(Path(config.DEFAULT_OUT), "--out", help="Directorio de salida."),
    force: bool = typer.Option(
        False, "--force", "-f", help="Re-descargar aunque el archivo ya exista."
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Log detallado por unidad."),
):
    """Descarga el GRIB mensual de z500 de ERA5 para los años/meses indicados."""
    msg = era5.check_credentials()
    if msg:
        console.print(msg)
        raise typer.Exit(1)

    years = _resolve_years(year, start_year, end_year)
    units = _resolve_months(years, month)

    console.print(
        f"[bold]ERA5 z500 mensual[/]  ·  {len(units)} archivo(s) "
        f"({years[0]}…{years[-1]})"
        + ("  ·  --force" if force else "")
    )
    if any(y < config.ERA5_MIN_YEAR or y > config.ERA5_MAX_YEAR for y in years):
        console.print(
            f"[yellow]Aviso:[/] el tramo recomendado es {config.ERA5_MIN_YEAR}–"
            f"{config.ERA5_MAX_YEAR}. ERA5 cubre 1940+; los años 2021+ ya los tiene GFS, "
            "así que pedirlos a ERA5 es redundante."
        )

    import cdsapi

    client = cdsapi.Client()
    results = asyncio.run(_run(client, units, out, concurrency, force, verbose))
    shared.print_summary(results, out, console)


if __name__ == "__main__":
    app()
