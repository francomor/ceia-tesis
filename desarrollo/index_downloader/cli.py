"""CLI for the climate-index downloader (single-file time series)."""

from __future__ import annotations

import asyncio
from pathlib import Path

import typer
from curl_cffi import AsyncSession
from rich.console import Console

import shared

from . import config, core

app = typer.Typer(
    add_completion=False,
    help="Descarga series completas de índices climáticos (un archivo por fuente): "
    "MJO (BoM), ENSO Niño semanal (CPC) y los índices diarios AAO/AO/NAO/PNA (CPC).",
)
console = Console()


def _resolve_sources(sources: list[str]) -> list[str]:
    if not sources or "all" in sources:
        return list(config.SOURCES.keys())
    invalid = [s for s in sources if s not in config.SOURCES]
    if invalid:
        valid = ", ".join(config.SOURCE_CHOICES)
        raise typer.BadParameter(f"fuente inválida: {', '.join(invalid)}. Opciones: {valid}")
    return sources


async def _run(
    names: list[str], out_dir: Path, concurrency: int, force: bool, verbose: bool
) -> list[shared.Result]:
    sem = asyncio.Semaphore(concurrency)
    async with AsyncSession(impersonate="chrome", max_clients=concurrency) as session:
        tasks = [core.download_source(session, sem, n, out_dir, force) for n in names]
        return await shared.run_batch(tasks, console, verbose)


@app.command()
def main(
    source: list[str] = typer.Option(
        [],
        "--source",
        "-s",
        help="Fuente (repetible): " + ", ".join(config.SOURCE_CHOICES) + ". Default: all.",
    ),
    force: bool = typer.Option(
        False,
        "--force",
        "-f",
        help="Re-descargar aunque el archivo ya exista (las series se reescriben enteras).",
    ),
    concurrency: int = typer.Option(
        config.DEFAULT_CONCURRENCY, "--concurrency", help="Descargas concurrentes."
    ),
    out: Path = typer.Option(Path(config.DEFAULT_OUT), "--out", help="Directorio de salida."),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Log detallado por fuente."),
) -> None:
    """Descarga las series de índices climáticos indicadas (o todas)."""
    names = _resolve_sources(source)

    console.print(
        f"[bold]Índices climáticos[/]  ·  {len(names)} fuente(s): "
        f"{', '.join(names)}" + ("  ·  --force" if force else "")
    )

    results = asyncio.run(_run(names, out, concurrency, force, verbose))
    shared.print_summary(results, out, console)


if __name__ == "__main__":
    app()
