"""CLI for the historical GFS 0.25 degree downloader (AWS S3, .idx subset)."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Optional

import typer
from curl_cffi import AsyncSession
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

from . import config, gfs

app = typer.Typer(
    add_completion=False,
    help="Descarga histórica de GFS 0.25° desde AWS S3 (mismo dato que NOMADS, "
    "subset por byte-range vía .idx; histórico desde 2021).",
)
console = Console()


def _resolve_configs(configs: list[str]) -> list[str]:
    if not configs or "all" in configs:
        return list(config.CONFIGS.keys())
    invalid = [c for c in configs if c not in config.CONFIGS]
    if invalid:
        valid = ", ".join([*config.CONFIGS.keys(), "all"])
        raise typer.BadParameter(
            f"config inválida: {', '.join(invalid)}. Opciones: {valid}"
        )
    return configs


def _resolve_dates(start: Optional[str], end: Optional[str], days: Optional[int]) -> list[str]:
    if days is not None:
        if start or end:
            raise typer.BadParameter("usá --days o --start/--end, no ambos")
        return gfs.recent_dates(days)
    if start:
        return list(gfs.date_range(start, end or start))
    raise typer.BadParameter("indicá --days N o --start YYYYMMDD [--end YYYYMMDD]")


async def _run(
    units: list[gfs.Unit], out_dir: Path, concurrency: int, verbose: bool
) -> list[gfs.Result]:
    sem = asyncio.Semaphore(concurrency)
    results: list[gfs.Result] = []
    # Spanish labels shown in the per-unit log.
    labels = {"ok": "ok", "skipped": "ya existe", "unavailable": "no disponible",
              "error": "error"}
    colors = {"ok": "green", "skipped": "dim", "unavailable": "yellow", "error": "red"}
    async with AsyncSession(impersonate="chrome", max_clients=concurrency) as session:
        tasks = [gfs.download_unit(session, sem, u, out_dir) for u in units]
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            MofNCompleteColumn(),
            TimeElapsedColumn(),
            console=console,
        ) as progress:
            task = progress.add_task("Descargando", total=len(tasks))
            for fut in asyncio.as_completed(tasks):
                res = await fut
                results.append(res)
                progress.advance(task)
                if verbose or res.status in ("error", "unavailable"):
                    color = colors.get(res.status, "white")
                    label = labels.get(res.status, res.status)
                    progress.console.log(
                        f"[{color}]{label:>13}[/] {res.unit.out_name}"
                        + (f"  ({res.detail})" if res.detail else "")
                    )
    return results


def _summary(results: list[gfs.Result], out_dir: Path) -> None:
    counts: dict[str, int] = {}
    total_bytes = 0
    for r in results:
        counts[r.status] = counts.get(r.status, 0) + 1
        total_bytes += r.size
    table = Table(title="Resumen de descarga", show_edge=False)
    table.add_column("Estado")
    table.add_column("Cantidad", justify="right")
    labels = {"ok": "[green]ok[/]", "skipped": "[dim]ya existían[/]",
              "unavailable": "[yellow]no disponible[/]", "error": "[red]error[/]"}
    for status in ("ok", "skipped", "unavailable", "error"):
        if status in counts:
            table.add_row(labels[status], str(counts[status]))
    console.print()
    console.print(table)
    mb = total_bytes / (1024 * 1024)
    console.print(f"Salida: [cyan]{out_dir}[/]  ·  {mb:.1f} MB descargados")


@app.command()
def main(
    start: Optional[str] = typer.Option(None, "--start", help="Fecha inicio YYYYMMDD."),
    end: Optional[str] = typer.Option(None, "--end", help="Fecha fin YYYYMMDD (default = start)."),
    days: Optional[int] = typer.Option(None, "--days", help="Últimos N días hasta hoy."),
    config_: list[str] = typer.Option(
        [], "--config", "-c",
        help="Config a bajar (repetible): "
        + ", ".join([*config.CONFIGS.keys(), "all"]) + ". Default: all.",
    ),
    cycle: list[str] = typer.Option(
        [], "--cycle", help="Ciclo(s) 00/06/12/18 (repetible). Default: 00."
    ),
    fhour: list[str] = typer.Option(
        [], "--fhour",
        help="Hora(s) de pronóstico fNNN para componentes de forecast (TMAX). Default: f006.",
    ),
    concurrency: int = typer.Option(
        config.DEFAULT_CONCURRENCY, "--concurrency", help="Descargas concurrentes."
    ),
    out: Path = typer.Option(Path(config.DEFAULT_OUT), "--out", help="Directorio de salida."),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Log detallado por unidad."),
):
    """Descarga las configuraciones pedidas para el rango de fechas indicado."""
    configs = _resolve_configs(config_)
    dates = _resolve_dates(start, end, days)
    cycles = tuple(cycle) if cycle else config.DEFAULT_CYCLES
    fhours = tuple(fhour) if fhour else config.DEFAULT_FHOURS

    units = gfs.build_units(dates, cycles, configs, fhours)

    console.print(
        f"[bold]GFS 0.25° desde S3[/]  ·  {len(dates)} fecha(s) "
        f"({dates[0]}…{dates[-1]})  ·  ciclos {', '.join(cycles)}  ·  "
        f"configs {', '.join(configs)}  ·  {len(units)} unidades"
    )
    if any(d < config.MIN_DATE for d in dates):
        console.print(
            f"[yellow]Aviso:[/] S3 tiene histórico desde {config.MIN_DATE}; "
            "fechas previas se marcarán como no disponibles (para ~40 años usar ERA5)."
        )

    results = asyncio.run(_run(units, out, concurrency, verbose))
    _summary(results, out)


if __name__ == "__main__":
    app()
