"""CLI for the daily GPM IMERG GeoTIFF downloader (NASA PPS)."""

from __future__ import annotations

import asyncio
import os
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

from . import config, gpm

app = typer.Typer(
    add_completion=False,
    help="Descarga precipitación diaria GPM IMERG (GeoTIFF) desde NASA PPS: "
    "IMERG Final (histórico calibrado) + IMERG Late (complemento reciente).",
)
console = Console()


def _resolve_sources(sources: list[str]) -> list[str]:
    if not sources:
        return [config.DEFAULT_SOURCE]
    invalid = [s for s in sources if s not in config.SOURCE_CHOICES]
    if invalid:
        valid = ", ".join(config.SOURCE_CHOICES)
        raise typer.BadParameter(
            f"fuente inválida: {', '.join(invalid)}. Opciones: {valid}"
        )
    return sources


def _resolve_dates(start: Optional[str], end: Optional[str], days: Optional[int]) -> list[str]:
    if days is not None:
        if start or end:
            raise typer.BadParameter("usá --days o --start/--end, no ambos")
        return gpm.recent_dates(days)
    if start:
        return list(gpm.date_range(start, end or start))
    raise typer.BadParameter("indicá --days N o --start YYYYMMDD [--end YYYYMMDD]")


async def _run(
    units: list[gpm.Unit],
    out_dir: Path,
    email: str,
    concurrency: int,
    proxies: list[str],
    verbose: bool,
) -> list[gpm.Result]:
    sem = asyncio.Semaphore(concurrency)
    cache = gpm.ListingCache()
    results: list[gpm.Result] = []
    labels = {"ok": "ok", "skipped": "ya existe", "unavailable": "no disponible",
              "error": "error"}
    colors = {"ok": "green", "skipped": "dim", "unavailable": "yellow", "error": "red"}
    # PPS auth: the registered email is both username and password (HTTP Basic).
    async with AsyncSession(
        impersonate="chrome", auth=(email, email), max_clients=concurrency
    ) as session:
        tasks = [
            gpm.download_unit(session, sem, u, out_dir, cache, proxies, i)
            for i, u in enumerate(units)
        ]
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


def _summary(results: list[gpm.Result], out_dir: Path) -> None:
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
    source: list[str] = typer.Option(
        [], "--source", "-s",
        help="Fuente (repetible): " + ", ".join(config.SOURCE_CHOICES) + ". Default: auto.",
    ),
    email: Optional[str] = typer.Option(
        None, "--email",
        help="Email registrado en PPS (usuario y contraseña). Default: env PPS_EMAIL o el del cliente.",
    ),
    proxy_file: Optional[Path] = typer.Option(
        None, "--proxy-file",
        help="Archivo txt con un proxy por línea (scheme://ip:port). Rotativo, con fallback directo.",
    ),
    concurrency: int = typer.Option(
        config.DEFAULT_CONCURRENCY, "--concurrency", help="Descargas concurrentes."
    ),
    out: Path = typer.Option(Path(config.DEFAULT_OUT), "--out", help="Directorio de salida."),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Log detallado por unidad."),
):
    """Descarga el GeoTIFF de acumulación diaria para el rango de fechas indicado."""
    sources = _resolve_sources(source)
    dates = _resolve_dates(start, end, days)
    email = email or os.environ.get("PPS_EMAIL") or config.DEFAULT_EMAIL

    proxies: list[str] = []
    if proxy_file is not None:
        if not proxy_file.exists():
            raise typer.BadParameter(f"no existe el archivo de proxies: {proxy_file}")
        proxies = gpm.load_proxies(proxy_file)

    units = gpm.build_units(dates, sources)

    resolved = sorted({u.source for u in units})
    console.print(
        f"[bold]GPM IMERG diario[/]  ·  {len(dates)} fecha(s) "
        f"({dates[0]}…{dates[-1]})  ·  fuentes {', '.join(resolved)}  ·  "
        f"{len(units)} unidades"
        + (f"  ·  {len(proxies)} proxies" if proxies else "")
    )
    if any(d < config.FINAL_MIN for d in dates):
        console.print(
            f"[yellow]Aviso:[/] IMERG (esta herramienta) cubre desde {config.FINAL_MIN}; "
            "fechas previas se marcarán como no disponibles."
        )

    results = asyncio.run(_run(units, out, email, concurrency, proxies, verbose))
    _summary(results, out)


if __name__ == "__main__":
    app()
