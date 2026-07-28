"""CLI for the PRONOSEQ dataset builder (Typer + Rich).

Entry point ``dataset-build``. Three mutually exclusive modes:
- ``full``               : rebuild the whole dataset from the raw data.
- ``append``             : add the latest day and re-close any target that just completed.
- ``reprocess --days N`` : recompute and merge the most recent N days.
"""

from __future__ import annotations

import pandas as pd
import typer
from rich.console import Console
from rich.table import Table

from . import build, config

app = typer.Typer(
    add_completion=False,
    help="Arma el dataset de features PRONOSEQ (IS15d) desde los datos crudos en data/.",
)
console = Console()


@app.command()
def main(
    mode: str = typer.Option("full", "--mode", help="full | append | reprocess."),
    days: int | None = typer.Option(
        None, "--days", help="Días a reprocesar (solo con --mode reprocess)."
    ),
    history: bool = typer.Option(
        False,
        "--history/--no-history",
        help="Rellenar el período pre-2021 con PRONOSEQ_dataset_PICO.csv (solo con --mode full).",
    ),
) -> None:
    """Construye el dataset según el modo elegido y reporta un resumen."""
    if mode not in {"full", "append", "reprocess"}:
        raise typer.BadParameter("modo inválido: usar full | append | reprocess")
    if mode == "reprocess" and not days:
        raise typer.BadParameter("--mode reprocess requiere --days N")
    if mode != "reprocess" and days:
        raise typer.BadParameter("--days solo aplica a --mode reprocess")
    if history and mode != "full":
        raise typer.BadParameter("--history solo aplica a --mode full")

    console.print(
        f"[bold]PRONOSEQ dataset[/]  ·  modo [cyan]{mode}[/]"
        + (f"  ·  {days} día(s)" if days else "")
        + ("  ·  [magenta]con relleno histórico PICO[/]" if history else "")
    )

    with console.status("Calculando features…", spinner="dots"):
        if mode == "full":
            df, warnings = build.build_full(include_history=history)
        elif mode == "append":
            df, warnings = build.append_last()
        else:
            assert days is not None  # ya validado arriba
            df, warnings = build.reprocess(days)

    _summary(df, warnings)


def _summary(df: pd.DataFrame, warnings: list[str]) -> None:
    t = Table(title="Resumen", show_header=True, header_style="bold")
    t.add_column("métrica")
    t.add_column("valor", justify="right")
    t.add_row("filas escritas/calculadas", str(len(df)))
    t.add_row("columnas", str(len(df.columns)))
    if len(df):
        t.add_row("rango", f"{df['date'].iloc[0]} … {df['date'].iloc[-1]}")
        target_known = int(df["PPT_GE30_T15"].notna().sum())
        t.add_row("filas con target IS15d", f"{target_known}/{len(df)}")
    t.add_row("salida", str(config.OUT_CSV))
    console.print(t)

    if warnings:
        console.print(f"[yellow]Avisos de validación ({len(warnings)}):[/]")
        for w in warnings:
            console.print(f"  [yellow]·[/] {w}")
    else:
        console.print("[green]Validación de esquema OK.[/]")


if __name__ == "__main__":
    app()
