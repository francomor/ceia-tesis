"""PronoseqDailyFlow: daily PRONOSEQ pipeline as a Metaflow DAG.

Replaces ``run_today.sh`` and extends it downstream: the five independent
downloads run as parallel branches, a coverage gate decides abort/warn at the
join, then dataset build -> prepare -> train -> publish leaves the model ready
to serve under ``data/modelos/serving/``.

Run (from ``desarrollo/``):

    uv run flow run
    uv run flow run --dias 14 --reuse-params false
    uv run flow resume        # retoma tras una falla

Notes:
- The download CLIs always exit 0; here each branch calls the package functions
  directly (``flows.gates.run_download``) and the join inspects the ``Result``
  statuses plus the file coverage to fail loudly instead of silently.
- ``--reuse-params`` (default true) retrains with the previous ``best_params``
  (cheap daily retrain); pass ``false`` for the full Optuna search.
- GPM auth: env ``PPS_EMAIL`` (falls back to the client email in its config).
"""

from __future__ import annotations

from typing import Any, cast

import metaflow
from metaflow import FlowSpec, Parameter, current, step

from flows.gates import (
    GATED_SOURCES,
    evaluate_coverage,
    notify_reload,
    resolve_build_days,
    run_download,
    summarize_results,
)


# Cadencia diaria declarada en el flow. Solo tiene efecto al desplegar en un
# orquestador (Argo Workflows, AWS Step Functions); en la corrida local es inerte y
# el disparo lo hace flows/com.pronoseq.daily.plist (launchd) o un cron equivalente.
@metaflow.schedule(daily=True)  # type: ignore[attr-defined]  # se expone en runtime, sin stub
class PronoseqDailyFlow(FlowSpec):
    """Descarga diaria -> dataset -> entrenamiento -> publicación del modelo."""

    dias: int = cast(
        "int",
        Parameter(
            "dias",
            default=7,
            type=int,
            help="Ventana de descarga: últimos N días (= DIAS de run_today.sh).",
        ),
    )
    n_trials: int = cast(
        "int",
        Parameter(
            "n-trials",
            default=50,
            type=int,
            help="Trials de Optuna cuando NO se reusan hiperparámetros.",
        ),
    )
    reuse_params: bool = cast(
        "bool",
        Parameter(
            "reuse-params",
            default=True,
            type=bool,
            help="Reentrenar con los best_params previos (rápido, default diario).",
        ),
    )
    force_train: bool = cast(
        "bool",
        Parameter(
            "force-train",
            default=False,
            type=bool,
            help="Re-entrenar aunque el cache de resultados esté vigente.",
        ),
    )
    rebuild: bool = cast(
        "bool",
        Parameter(
            "rebuild",
            default=False,
            type=bool,
            help="Reconstruir el dataset completo en vez de append de la cola.",
        ),
    )
    include_history: bool = cast(
        "bool",
        Parameter(
            "include-history",
            default=False,
            type=bool,
            help="Con --rebuild: anteponer el histórico PICO pre-2021.",
        ),
    )
    max_missing: int = cast(
        "int",
        Parameter(
            "max-missing",
            default=3,
            type=int,
            help="Días faltantes tolerados por fuente dentro de la ventana.",
        ),
    )
    api_url: str = cast(
        "str",
        Parameter(
            "api-url",
            default="http://localhost:8000",
            type=str,
            help="API a recargar tras publish (vacío desactiva el aviso).",
        ),
    )

    # ------------------------------------------------------------------ #
    # descarga (5 ramas paralelas, espejo de run_today.sh)
    # ------------------------------------------------------------------ #

    @step
    def start(self) -> None:
        print(
            f"PRONOSEQ daily flow · ventana {self.dias} días · "
            f"reuse_params={self.reuse_params} · rebuild={self.rebuild}"
        )
        self.next(
            self.download_gfs,
            self.download_gpm,
            self.download_sst,
            self.download_tmax,
            self.download_index,
        )

    @step
    def download_gfs(self) -> None:
        """GFS 0.25° (AWS S3): z500 para bloqueos + RH@1000 para HR_AVE_Tm5."""
        import shared
        from dataset_builder import config as db_config
        from gfs_downloader import config as cfg
        from gfs_downloader import gfs

        dates = shared.recent_dates(self.dias)
        units = gfs.build_units(
            dates, cfg.DEFAULT_CYCLES, list(cfg.CONFIGS.keys()), cfg.DEFAULT_FHOURS
        )
        out = db_config.RAW["gfs"]
        self.results = run_download(
            "gfs",
            cfg.DEFAULT_CONCURRENCY,
            lambda session, sem: [gfs.download_unit(session, sem, u, out) for u in units],
        )
        self.next(self.join_downloads)

    @step
    def download_gpm(self) -> None:
        """GPM IMERG diario (NASA PPS): precipitación líquida (target y sequía)."""
        import os

        import shared
        from dataset_builder import config as db_config
        from gpm_downloader import config as cfg
        from gpm_downloader import gpm

        dates = shared.recent_dates(self.dias)
        units = gpm.build_units(dates, [cfg.DEFAULT_SOURCE])
        out = db_config.RAW["gpm"]
        email = os.environ.get("PPS_EMAIL") or cfg.DEFAULT_EMAIL
        cache = gpm.ListingCache()
        self.results = run_download(
            "gpm",
            cfg.DEFAULT_CONCURRENCY,
            lambda session, sem: [
                gpm.download_unit(session, sem, u, out, cache, [], i) for i, u in enumerate(units)
            ],
            # PPS auth: el email registrado es usuario y contraseña (HTTP Basic).
            session_kwargs={"auth": (email, email)},
        )
        self.next(self.join_downloads)

    @step
    def download_sst(self) -> None:
        """SST diaria NOAA OISST v2.1 (NCEI): anomalías por zona del Atlántico SO."""
        import shared
        from dataset_builder import config as db_config
        from sst_downloader import config as cfg
        from sst_downloader import sst

        units = [sst.Unit(d) for d in shared.recent_dates(self.dias)]
        out = db_config.RAW["sst"]
        self.results = run_download(
            "sst",
            cfg.DEFAULT_CONCURRENCY,
            lambda session, sem: [sst.download_unit(session, sem, u, out) for u in units],
        )
        self.next(self.join_downloads)

    @step
    def download_tmax(self) -> None:
        """CPC tmax anual (PSL): el archivo del año en curso crece a diario (force)."""
        import datetime

        from dataset_builder import config as db_config
        from tmax_downloader import config as cfg
        from tmax_downloader import tmax

        units = [tmax.Unit(str(datetime.date.today().year))]
        out = db_config.RAW["tmax"]
        self.results = run_download(
            "tmax",
            cfg.DEFAULT_CONCURRENCY,
            lambda session, sem: [
                tmax.download_unit(session, sem, u, out, force=True) for u in units
            ],
        )
        self.next(self.join_downloads)

    @step
    def download_index(self) -> None:
        """Índices teleconectivos MJO/ENSO/AAO: series completas, siempre force."""
        from dataset_builder import config as db_config
        from index_downloader import config as cfg
        from index_downloader import core

        names = list(cfg.SOURCES.keys())
        out = db_config.RAW["indices"]
        self.results = run_download(
            "indices",
            cfg.DEFAULT_CONCURRENCY,
            lambda session, sem: [
                core.download_source(session, sem, n, out, force=True) for n in names
            ],
        )
        self.next(self.join_downloads)

    # ------------------------------------------------------------------ #
    # gate de cobertura
    # ------------------------------------------------------------------ #

    @step
    def join_downloads(self, inputs: Any) -> None:
        """Consolida los Result de las 5 ramas y valida la cobertura en disco."""
        import datetime

        from dataset_builder import coverage

        self.download_results = [r for inp in inputs for r in inp.results]
        print(f"Descargas: {summarize_results(self.download_results)}")
        for r in self.download_results:
            if r["status"] in ("error", "unavailable"):
                print(
                    f"  [{r['status']}] {r['source']}: {r['name']}"
                    + (f" ({r['detail']})" if r["detail"] else "")
                )

        # Un solo scan de disco por fuente; missing/tabla se derivan en memoria
        # (gfs y hr globean el mismo directorio: el scan es lo caro).
        covs = {s: coverage.scan(s) for s in (*GATED_SOURCES, "tmax")}
        window_start = datetime.date.today() - datetime.timedelta(days=self.dias)
        missing = {s: [d.date().isoformat() for d in covs[s].missing] for s in GATED_SOURCES}
        errors, warnings = evaluate_coverage(missing, window_start, self.max_missing)
        for w in warnings:
            print(f"AVISO cobertura: {w}")

        # Artefacto del run (inspección post-hoc con el cliente de Metaflow).
        self.coverage = [
            {
                "fuente": s,
                "inicio": str(c.inicio and c.inicio.date()),
                "fin": str(c.fin and c.fin.date()),
                "presentes": len(c.present),
                "faltantes": len(c.missing),
            }
            for s, c in covs.items()
        ]

        if errors:
            raise RuntimeError(
                "cobertura insuficiente para armar el dataset:\n- "
                + "\n- ".join(errors)
                + f"\n\ncobertura: {self.coverage}"
            )
        self.next(self.build_dataset)

    # ------------------------------------------------------------------ #
    # dataset -> prepare -> train -> publish
    # ------------------------------------------------------------------ #

    @step
    def build_dataset(self) -> None:
        """Actualiza data/curado/PRONOSEQ_dataset.csv (append diario o rebuild).

        Si el flow estuvo días sin correr, ``append_last`` (cola de 16 filas)
        dejaría un agujero entre el final viejo del CSV y la cola nueva: en ese
        caso se reprocesa el tramo completo del hueco.
        """
        import datetime

        import pandas as pd

        from dataset_builder import build
        from dataset_builder import config as db_config

        if self.rebuild:
            mode = "rebuild"
            df, warnings = build.build_full(include_history=self.include_history)
        else:
            last = (
                pd.to_datetime(
                    pd.read_csv(db_config.OUT_CSV, usecols=["date"])["date"],
                    format="%d/%m/%Y",
                )
                .max()
                .date()
            )
            days = resolve_build_days(last, datetime.date.today(), db_config.LOOKAHEAD)
            if days is None:
                mode = "append_last"
                df, warnings = build.append_last()
            else:
                mode = f"reprocess({days} días, cadencia diaria rota)"
                df, warnings = build.reprocess(days)
        self.dataset_rows = len(df)
        self.dataset_warnings = list(warnings)
        for w in self.dataset_warnings:
            print(f"AVISO dataset: {w}")
        print(f"Dataset actualizado: {self.dataset_rows} filas ({mode})")
        self.next(self.prepare)

    @step
    def prepare(self) -> None:
        """Splits estacionales + imputación (cacheado por hash del CSV)."""
        from model_pipeline import prepare as mp_prepare

        manifest = mp_prepare.prepare_all(force=False)
        self.prepare_cached = bool(manifest.get("cached"))
        self.prepare_rows = manifest.get("rows_total")
        print(
            f"Prepare: {'cache vigente' if self.prepare_cached else 'recalculado'} "
            f"· {self.prepare_rows} filas"
        )
        self.next(self.train)

    @step
    def train(self) -> None:
        """Entrena el XGBoost global (reuso de best_params por default)."""
        from model_pipeline import train as mp_train

        res = mp_train.train_global(
            force=self.force_train,
            n_trials=self.n_trials,
            hindcast=True,
            reuse_params=self.reuse_params,
        )
        self.train_cached = bool(res.get("cached"))
        self.params_reused = bool(res.get("params_reused"))
        self.cv_auc = res.get("cv_auc")
        self.thresholds = res.get("thresholds")
        self.test_overall = res["test"]["overall"]
        self.dataset_hash = res.get("dataset_hash")
        print(
            f"Train: {'cache' if self.train_cached else 'entrenado'} "
            f"· params_reused={self.params_reused} · AUC CV {self.cv_auc:.3f} "
            f"· AUC test {self.test_overall.get('AUC'):.3f}"
        )
        self.next(self.publish)

    @step
    def publish(self) -> None:
        """Publica el modelo en data/modelos/serving/ (dir estable para la API)."""
        import urllib.request

        from model_pipeline import artifacts as mp_artifacts
        from model_pipeline import config as mp_config
        from model_pipeline.train import MODEL_PATH, RESULTS_PATH
        from shared.inference import publish_artifacts

        results = mp_artifacts.load_json(RESULTS_PATH)
        if results is None or not MODEL_PATH.exists():
            raise FileNotFoundError(f"faltan artefactos de train en {mp_config.MODELS_DIR}")

        serving = publish_artifacts(results, MODEL_PATH, flow_run_id=current.run_id)
        self.model_dir = str(serving)
        print(f"Modelo publicado en {serving}")

        # Aviso best-effort a la API para que recargue los artefactos: sin él
        # sigue sirviendo el modelo viejo hasta un POST /reload manual.

        def _post(url: str) -> int:
            req = urllib.request.Request(url, data=b"", method="POST")
            with urllib.request.urlopen(req, timeout=5) as resp:
                return int(resp.status)

        self.reload_status = notify_reload(f"{self.api_url}/reload" if self.api_url else "", _post)
        print(f"Recarga de la API: {self.reload_status}")
        self.next(self.end)

    @step
    def end(self) -> None:
        print("--- Resumen PRONOSEQ daily flow ---")
        print(f"Descargas: {summarize_results(self.download_results)}")
        print(
            f"Dataset: {self.dataset_rows} filas · prepare "
            f"{'cache' if self.prepare_cached else 'recalculado'}"
        )
        print(
            f"Modelo: AUC CV {self.cv_auc:.3f} · AUC test {self.test_overall.get('AUC'):.3f} "
            f"· umbrales {self.thresholds}"
        )
        print(f"Publicado en: {self.model_dir}")


def main() -> None:
    """Entry point del script ``flow`` (``uv run flow run``, ``uv run flow resume``).

    Metaflow necesita ejecutar el archivo del flow como ``__main__``; runpy
    reproduce exactamente el ``python flows/daily_flow.py ...`` documentado.
    """
    import runpy

    runpy.run_path(__file__, run_name="__main__")


if __name__ == "__main__":
    PronoseqDailyFlow()  # type: ignore[no-untyped-call]
