"""CLI for the ERA5-Land precipitation monthly NetCDF downloader (Copernicus CDS API)."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

import shared

from . import config, era5land

app = typer.Typer(
    add_completion=False,
    help="Descarga precipitación diaria de ERA5-Land desde el CDS de Copernicus, en "
    "NetCDF; un archivo por mes, tramo previo a IMERG (1982 → 2000-06). Requiere "
    "credenciales del CDS (~/.cdsapirc). Indicá el rango con --start-year/--end-year "
    "o --year.",
)
console = Console()


def _resolve_years(
    years: list[int], start_year: Optional[int], end_year: Optional[int]
) -> list[int]:
    """Resolve year options: ``--year`` (repeatable) XOR ``--start-year [--end-year]``.

    There is no default range: the user must pick one.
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
        "(no hay default)."
    )


def _resolve_months(years: list[int], months: list[int]) -> list[era5land.Unit]:
    """Expand years x months into download units (months default to 1..12)."""
    chosen = sorted(set(months)) if months else list(range(1, 13))
    for m in chosen:
        if not 1 <= m <= 12:
            raise typer.BadParameter(f"mes inválido: {m} (usá 1..12)")
    return [era5land.Unit(y, m) for y in sorted(set(years)) for m in chosen]


async def _run(
    client, units: list[era5land.Unit], out_dir: Path, concurrency: int, force: bool, verbose: bool
) -> list[shared.Result]:
    sem = asyncio.Semaphore(concurrency)
    tasks = [era5land.download_unit(client, sem, u, out_dir, force) for u in units]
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
    """Descarga el NetCDF mensual de precipitación de ERA5-Land para los años/meses indicados."""
    msg = era5land.check_credentials()
    if msg:
        console.print(msg)
        raise typer.Exit(1)

    years = _resolve_years(year, start_year, end_year)
    units = _resolve_months(years, month)

    console.print(
        f"[bold]ERA5-Land precipitación mensual[/]  ·  {len(units)} archivo(s) "
        f"({years[0]}…{years[-1]})"
        + ("  ·  --force" if force else "")
    )
    if any(y < config.ERA5LAND_MIN_YEAR or y > config.ERA5LAND_MAX_YEAR for y in years):
        console.print(
            f"[yellow]Aviso:[/] el tramo recomendado es {config.ERA5LAND_MIN_YEAR}–"
            f"{config.ERA5LAND_MAX_YEAR} (relleno previo a IMERG). Desde 2000-06 usá GPM "
            "IMERG (gpm-download), más adecuado para esa época."
        )

    import cdsapi

    client = cdsapi.Client()
    results = asyncio.run(_run(client, units, out, concurrency, force, verbose))
    shared.print_summary(results, out, console)


if __name__ == "__main__":
    app()
