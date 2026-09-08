"""CLI ``model-pipeline``: subcomandos ``prepare``, ``train`` y ``train-rf``."""

from __future__ import annotations

from typing import Any

import typer
from rich.console import Console
from rich.table import Table

from . import config
from .metrics import SEASONS

app = typer.Typer(
    help="Pipeline de modelado PRONOSEQ: preparación de splits y entrenamiento XGBoost."
)
console = Console()


@app.command()
def prepare(
    force: bool = typer.Option(False, "--force", help="Rehacer aunque el cache esté vigente."),
) -> None:
    """Corta el dataset en 3 estaciones, imputa faltantes y separa train/test."""
    from . import prepare as prep

    with console.status("Preparando splits…", spinner="dots"):
        manifest = prep.prepare_all(force=force)

    if manifest.get("cached"):
        console.print(
            "[green]Splits vigentes (cache); nada que hacer.[/green] Usar --force para rehacer."
        )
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
    force: bool = typer.Option(False, "--force", help="Re-entrenar aunque el cache esté vigente."),
    n_trials: int = typer.Option(config.N_TRIALS, "--n-trials", help="Trials de Optuna."),
    hindcast: bool = typer.Option(
        True,
        "--hindcast/--no-hindcast",
        help="Incluir la tabla de hindcast rolling (métrica robusta).",
    ),
    reuse_params: bool = typer.Option(
        False,
        "--reuse-params",
        help="Reusar los best_params del resultado anterior "
        "(salta Optuna; reentrenamiento rápido).",
    ),
) -> None:
    """Entrena el XGBoost global (las 3 estaciones juntas) con búsqueda Optuna y CV mensual."""
    from . import train as trn

    console.print("[bold]Modelo global[/bold]: entrenando…")
    res = trn.train_global(
        force=force, n_trials=n_trials, hindcast=hindcast, reuse_params=reuse_params
    )
    _report(res, "XGBoost global PRONOSEQ — test por estación")


@app.command("train-rf")
def train_rf(
    force: bool = typer.Option(False, "--force", help="Re-entrenar aunque el cache esté vigente."),
    hindcast: bool = typer.Option(
        True,
        "--hindcast/--no-hindcast",
        help="Incluir la tabla de hindcast rolling (métrica robusta).",
    ),
) -> None:
    """Entrena el Random Forest de comparación con el mismo protocolo que ``train``."""
    from . import train_rf as trf

    console.print("[bold]Random Forest de comparación[/bold]: entrenando…")
    res = trf.train_rf_global(force=force, hindcast=hindcast)
    _report(res, "Random Forest de comparación PRONOSEQ — test por estación")


def _report(res: dict[str, Any], title: str) -> None:
    """Salida por consola común a ``train`` y ``train-rf``."""
    estado = (
        "cache"
        if res.get("cached")
        else ("entrenado (params reusados)" if res.get("params_reused") else "entrenado")
    )
    console.print(
        f"Estado: {estado} | trials: {res['n_trials']} | AUC CV (12 folds): {res['cv_auc']:.3f} "
        f"| train: {res['n_train']} filas"
    )

    table = Table(title=title)
    columns = (
        "Estación",
        "AUC test",
        "HSS test",
        "Sens",
        "Spec",
        "Umbral",
        "Hindcast AUC (media±σ)",
    )
    for col in columns:
        table.add_column(col, justify="right" if col != "Estación" else "left")

    hind = res.get("hindcast") or []
    for s in SEASONS:
        m = res["test"]["per_season"][s]["metrics"]
        aucs = [r["AUC"] for r in hind if r["season"] == s and r["AUC"] is not None]
        if aucs:
            mean = sum(aucs) / len(aucs)
            std = (sum((a - mean) ** 2 for a in aucs) / len(aucs)) ** 0.5
            hind_txt = f"{mean:.3f}±{std:.3f}"
        else:
            hind_txt = "—"
        table.add_row(
            s,
            f"{m['AUC']:.3f}" if m["AUC"] is not None else "—",
            f"{m['HSS']:.3f}",
            f"{m['sensitivity']:.3f}",
            f"{m['specificity']:.3f}",
            f"{res['thresholds'][s]:.2f}",
            hind_txt,
        )
    ov = res["test"]["overall"]
    table.add_row(
        "[bold]global[/bold]",
        f"{ov['AUC']:.3f}" if ov["AUC"] is not None else "—",
        f"{ov['HSS']:.3f}",
        f"{ov['sensitivity']:.3f}",
        f"{ov['specificity']:.3f}",
        "por estación",
        "",
    )
    console.print(table)
    console.print(f"Artefactos: [bold]{config.MODELS_DIR}[/bold]")


if __name__ == "__main__":
    app()
