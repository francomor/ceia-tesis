"""CLI ``model-pipeline``: subcomandos ``prepare`` y ``train``."""

from __future__ import annotations

from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from . import config
from .metrics import SEASONS

app = typer.Typer(help="Pipeline de modelado PRONOSEQ: preparación de splits y entrenamiento XGBoost.")
console = Console()


@app.command()
def prepare(
    force: bool = typer.Option(False, "--force", help="Rehacer aunque el cache esté vigente."),
):
    """Corta el dataset en 3 estaciones, imputa faltantes y separa train/test."""
    from . import prepare as prep

    with console.status("Preparando splits…", spinner="dots"):
        manifest = prep.prepare_all(force=force)

    if manifest.get("cached"):
        console.print("[green]Splits vigentes (cache); nada que hacer.[/green] Usar --force para rehacer.")
        return

    table = Table(title="Splits por estación")
    table.add_column("Estación")
    table.add_column("Train", justify="right")
    table.add_column("Test", justify="right")
    table.add_column("Años test")
    table.add_column("Tasa evento train/test", justify="right")
    for season, info in manifest["seasons"].items():
        table.add_row(
            season,
            str(info["train_rows"]),
            str(info["test_rows"]),
            ", ".join(str(y) for y in info["test_years"]),
            f"{info['train_event_rate']:.3f} / {info['test_event_rate']:.3f}",
        )
    console.print(table)
    console.print(
        f"Cola descartada: {manifest['tail_dropped_target']} filas (target) + "
        f"{manifest['tail_dropped_predictors']} (predictoras). "
        f"Imputados: {manifest['imputation'] or 'ninguno'}."
    )
    console.print(f"Salida: [bold]{config.SPLITS_DIR}[/bold]")


@app.command()
def train(
    season: Optional[str] = typer.Option(None, "--season", help="Una estación (NDJF/MAMJ/JASO); sin esto, las tres."),
    force: bool = typer.Option(False, "--force", help="Re-entrenar aunque el cache esté vigente."),
    n_trials: int = typer.Option(config.N_TRIALS, "--n-trials", help="Trials de Optuna por estación."),
):
    """Entrena los XGBoost estacionales con búsqueda Optuna y CV mensual."""
    from . import train as trn

    seasons = [season] if season else list(SEASONS)
    if season and season not in SEASONS:
        raise typer.BadParameter(f"estación desconocida: {season} (usar NDJF, MAMJ o JASO)")

    table = Table(title="Modelos XGBoost PRONOSEQ")
    for col in ("Estación", "Estado", "AUC CV", "AUC test", "HSS test", "Sens", "Spec", "Umbral"):
        table.add_column(col, justify="right" if col != "Estación" else "left")

    for s in seasons:
        console.print(f"[bold]{s}[/bold]: entrenando…")
        res = trn.train_season(s, force=force, n_trials=n_trials)
        m = res["test_metrics"]
        table.add_row(
            s,
            "cache" if res.get("cached") else "entrenado",
            f"{res['cv_auc']:.3f}",
            f"{m['AUC']:.3f}" if m["AUC"] is not None else "—",
            f"{m['HSS']:.3f}",
            f"{m['sensitivity']:.3f}",
            f"{m['specificity']:.3f}",
            f"{res['threshold']:.2f}",
        )
    console.print(table)
    console.print(f"Artefactos: [bold]{config.MODELS_DIR}[/bold]")


if __name__ == "__main__":
    app()
