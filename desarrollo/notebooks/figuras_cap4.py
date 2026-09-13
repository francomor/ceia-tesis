"""Figuras y tablas del capítulo 4 de la memoria (solo lectura de artefactos).

Lee ``data/modelos/results_global.json`` (XGBoost), ``results_rf.json`` (bosque
aleatorio), los modelos ``.joblib`` y los splits de ``data/curado/splits``; escribe
PDF vectoriales en ``../memoria/Figures`` y un JSON con todas las cifras del capítulo.

Uso (desde desarrollo/):  .venv/bin/python notebooks/figuras_cap4.py [salida_tablas.json]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402
from sklearn.metrics import ConfusionMatrixDisplay  # noqa: E402
from sklearn.metrics import brier_score_loss, roc_auc_score  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model_pipeline.metrics import TARGET, binary_metrics  # noqa: E402
from model_pipeline.train import _feature_list, _load_pool  # noqa: E402
from shared.features import add_derived_features  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT.parent / "memoria" / "Figures"
MOD = ROOT / "data" / "modelos"
COL = {"NDJF": "#2E5FA3", "MAMJ": "#D9772E", "JASO": "#1F9E6E"}
SEASONS = ["NDJF", "MAMJ", "JASO"]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
GRUPOS = {
    "Condiciones locales": ["PPT_LE5_Tm20", "N_TMAX_GE35_Tm20", "HR_AVE_Tm5"],
    "Teleconexiones": ["ENSO1_2_ANOM_Tm7", "MJO_Fase_T0", "MJO_amp_T0", "AAO_AVE_Tm15"],
    "Temperatura del mar": ["SST_ANOM_Z1_T0", "SST_ANOM_Z2_T0", "SST_ANOM_Z3_T0"],
    "Interacciones": ["SEQ_CALOR", "SEQ_HUMEDAD", "CALOR_HUMEDAD"],
    "Calendario": ["month_sin", "month_cos", "season_NDJF", "season_MAMJ", "season_JASO"],
}
GRUPO_COL = {
    "Condiciones locales": "#B23A48",
    "Teleconexiones": "#2E5FA3",
    "Temperatura del mar": "#1F9E6E",
    "Bloqueos": "#7A5FA8",
    "Interacciones": "#D9772E",
    "Calendario": "#4E7F86",
}

plt.rcParams.update(
    {
        "font.family": "serif",
        "font.size": 9.5,
        "axes.titlesize": 9.5,
        "axes.labelsize": 9.5,
        "legend.fontsize": 9,
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "pdf.fonttype": 42,
    }
)


COMA = FuncFormatter(lambda v, _: f"{v:.1f}".replace(".", ","))


def coma(*axes: object) -> None:
    """Coma decimal en los ejes numéricos (convención de la memoria)."""
    for ax in axes:
        for axis in (ax.xaxis, ax.yaxis):  # type: ignore[attr-defined]
            if not all(float(t).is_integer() for t in axis.get_ticklocs() if abs(t) < 1e6):
                axis.set_major_formatter(COMA)


def grupo(f: str) -> str:
    for g, cols in GRUPOS.items():
        if f in cols:
            return g
    return "Bloqueos"


def r3(x: float | None) -> float | None:
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), 3)


def main() -> None:
    out_json = (
        Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "modelos" / "cap4_tablas.json"
    )
    xgb = json.load(open(MOD / "results_global.json"))
    rf = json.load(open(MOD / "results_rf.json"))
    assert xgb["dataset_hash"] == rf["dataset_hash"], "XGB y RF con dataset distinto"
    assert xgb["n_train"] == rf["n_train"] and xgb["n_test"] == rf["n_test"]

    train, test = _load_pool()
    train, test = add_derived_features(train), add_derived_features(test)
    feat = _feature_list(train)
    assert feat == xgb["features"] == rf["features"]
    mx = joblib.load(MOD / "xgb_global.joblib")
    mr = joblib.load(MOD / "rf_global.joblib")
    test = test.copy()
    test["p_xgb"] = mx.predict_proba(test[feat].to_numpy())[:, 1]
    test["p_rf"] = mr.predict_proba(test[feat].to_numpy())[:, 1]
    test["pred_xgb"] = [int(p >= xgb["thresholds"][s]) for p, s in zip(test.p_xgb, test.season)]
    test["pred_rf"] = [int(p >= rf["thresholds"][s]) for p, s in zip(test.p_rf, test.season)]
    y_all = test[TARGET].to_numpy()

    for s in SEASONS:
        m = test.season == s
        auc = roc_auc_score(test.loc[m, TARGET], test.loc[m, "p_xgb"])
        assert abs(auc - xgb["test"]["per_season"][s]["metrics"]["AUC"]) < 1e-6, s

    T: dict = {
        "meta": {
            "dataset_hash": xgb["dataset_hash"],
            "created_xgb": xgb["created"],
            "created_rf": rf["created"],
            "n_train": xgb["n_train"],
            "n_test": xgb["n_test"],
            "n_features": len(feat),
            "test_years": xgb["test_years"],
            "best_params": xgb["best_params"],
            "rf_params": rf["best_params"],
            "n_trials": xgb["n_trials"],
            "cv_auc_xgb": r3(xgb["cv_auc"]),
            "cv_auc_rf": r3(rf["cv_auc"]),
            "thresholds_xgb": {s: round(v, 2) for s, v in xgb["thresholds"].items()},
            "thresholds_rf": {s: round(v, 2) for s, v in rf["thresholds"].items()},
            "date_range_test": [str(test.date.min().date()), str(test.date.max().date())],
            "date_range_train": [str(train.date.min().date()), str(train.date.max().date())],
        }
    }

    rate_tr = train.groupby("season")[TARGET].mean()
    rate_tr_m = train.groupby("month")[TARGET].mean()
    T["particiones"] = {
        s: {
            "n_train": int((train.season == s).sum()),
            "n_test": int((test.season == s).sum()),
            "pos_test": int(test.loc[test.season == s, TARGET].sum()),
            "neg_test": int(((test.season == s) & (test[TARGET] == 0)).sum()),
            "rate_train": r3(rate_tr[s]),
            "rate_test": r3(test.loc[test.season == s, TARGET].mean()),
            "test_range": [
                str(test.loc[test.season == s, "date"].min().date()),
                str(test.loc[test.season == s, "date"].max().date()),
            ],
        }
        for s in SEASONS
    }
    T["metricas_test"] = {}
    for s in SEASONS:
        m = (test.season == s).to_numpy()
        y = y_all[m]
        clim_s = np.full(y.shape, rate_tr[s])
        clim_m = test.loc[m, "month"].map(rate_tr_m).to_numpy()
        b_clim_s = brier_score_loss(y, clim_s)
        b_clim_m = brier_score_loss(y, clim_m)
        row: dict = {
            "climatologia": {
                "p": r3(rate_tr[s]),
                "Brier": r3(b_clim_s),
                "Brier_mensual": r3(b_clim_m),
                "AUC_mensual": r3(roc_auc_score(y, clim_m)) if len(np.unique(y)) > 1 else None,
            }
        }
        for name, res, pcol in (("xgb", xgb, "p_xgb"), ("rf", rf, "p_rf")):
            met = dict(res["test"]["per_season"][s]["metrics"])
            b = met["Brier"]
            met = {k: (r3(v) if isinstance(v, float) else v) for k, v in met.items()}
            met["BSS"] = r3(1 - b / b_clim_s)
            met["BSS_mensual"] = r3(1 - b / b_clim_m)
            p = test.loc[m, pcol]
            met["p_min"], met["p_max"], met["p_mean"], met["p_std"] = (
                r3(p.min()),
                r3(p.max()),
                r3(p.mean()),
                r3(p.std()),
            )
            met["p_deciles"] = [r3(v) for v in np.quantile(p, [0.1, 0.25, 0.5, 0.75, 0.9])]
            row[name] = met
        for nm, pred in (("siempre_si", np.ones_like(y)), ("siempre_no", np.zeros_like(y))):
            bm = binary_metrics(y, pred)
            row[nm] = {
                k: r3(v) for k, v in bm.items() if k in ("sensitivity", "specificity", "HSS", "accuracy")
            }
        T["metricas_test"][s] = row
    T["overall"] = {
        nm: {k: r3(v) if isinstance(v, float) else v for k, v in res["test"]["overall"].items()}
        for nm, res in (("xgb", xgb), ("rf", rf))
    }

    T["cv_folds"] = [
        {
            "mes": a["valid_month"],
            "n_train": a["n_train"],
            "n_valid": a["n_valid"],
            "purgadas": xgb["n_train"] - a["n_train"] - a["n_valid"],
            "AUC_xgb": r3(a["AUC"]),
            "AUC_rf": r3(b["AUC"]),
        }
        for a, b in zip(xgb["cv_folds"], rf["cv_folds"])
    ]
    T["cv_resumen"] = {
        nm: {
            "media": r3(np.mean([f["AUC"] for f in res["cv_folds"]])),
            "std": r3(np.std([f["AUC"] for f in res["cv_folds"]])),
            "min": r3(min(f["AUC"] for f in res["cv_folds"])),
            "max": r3(max(f["AUC"] for f in res["cv_folds"])),
        }
        for nm, res in (("xgb", xgb), ("rf", rf))
    }

    hx = pd.DataFrame(xgb["hindcast"]).rename(columns={"AUC": "AUC_xgb"})
    hr = pd.DataFrame(rf["hindcast"]).rename(columns={"AUC": "AUC_rf"})
    h = hx.merge(hr[["season_year", "season", "AUC_rf"]], on=["season_year", "season"])
    T["hindcast"] = json.loads(h.round(3).to_json(orient="records"))
    T["hindcast_resumen"] = {}
    for s in SEASONS:
        d = h[h.season == s]
        dd = d.dropna(subset=["AUC_xgb"])
        T["hindcast_resumen"][s] = {
            "n_anios": int(len(dd)),
            "xgb": {
                "media": r3(dd.AUC_xgb.mean()),
                "std": r3(dd.AUC_xgb.std(ddof=0)),
                "min": r3(dd.AUC_xgb.min()),
                "max": r3(dd.AUC_xgb.max()),
                "anios_bajo_0.5": int((dd.AUC_xgb < 0.5).sum()),
            },
            "rf": {
                "media": r3(dd.AUC_rf.mean()),
                "std": r3(dd.AUC_rf.std(ddof=0)),
                "min": r3(dd.AUC_rf.min()),
                "max": r3(dd.AUC_rf.max()),
                "anios_bajo_0.5": int((dd.AUC_rf < 0.5).sum()),
            },
            "peor_anio_xgb": int(dd.loc[dd.AUC_xgb.idxmin(), "season_year"]) if len(dd) else None,
            "mejor_anio_xgb": int(dd.loc[dd.AUC_xgb.idxmax(), "season_year"]) if len(dd) else None,
        }
    hh = h.dropna(subset=["AUC_xgb"])
    T["hindcast_corr_tasa_auc_xgb"] = r3(np.corrcoef(hh.event_rate, hh.AUC_xgb)[0, 1])

    bins = np.arange(0, 1.01, 0.1)
    test["bin"] = pd.cut(test.p_xgb, bins, include_lowest=True)
    rel = (
        test.groupby("bin", observed=True)
        .agg(n=("p_xgb", "size"), p_media=("p_xgb", "mean"), frec_obs=(TARGET, "mean"))
        .reset_index()
    )
    T["confiabilidad"] = [
        {"bin": str(b), "n": int(n), "p_media": r3(p), "frec_obs": r3(f)}
        for b, n, p, f in rel.itertuples(index=False)
    ]
    test["err"] = (test.pred_xgb != test[TARGET]).astype(int)
    test["fp"] = ((test.pred_xgb == 1) & (test[TARGET] == 0)).astype(int)
    test["fn"] = ((test.pred_xgb == 0) & (test[TARGET] == 1)).astype(int)
    em = (
        test.groupby("month")
        .agg(n=("err", "size"), tasa=(TARGET, "mean"), fp=("fp", "sum"), fn=("fn", "sum"))
        .reset_index()
    )
    em["pct_fp"], em["pct_fn"] = em.fp / em.n, em.fn / em.n
    T["errores_mes"] = json.loads(em.round(3).to_json(orient="records"))
    T["errores_total"] = {
        "FP": int(test.fp.sum()),
        "FN": int(test.fn.sum()),
        "mes_mas_FP": int(em.loc[em.fp.idxmax(), "month"]),
        "share_FP_mes_max": r3(em.fp.max() / max(em.fp.sum(), 1)),
        "mes_mas_FN": int(em.loc[em.fn.idxmax(), "month"]),
    }
    T["errores_sequia"] = [
        {
            "season": s,
            "PPT_LE5_Tm20": int(v),
            "n": int(len(d)),
            "tasa_obs": r3(d[TARGET].mean()),
            "tasa_error": r3(d.err.mean()),
            "p_media": r3(d.p_xgb.mean()),
        }
        for (s, v), d in test.groupby(["season", "PPT_LE5_Tm20"])
        if len(d)
    ]
    T["ppt_le5_en_test_ndjf"] = int(test.loc[test.season == "NDJF", "PPT_LE5_Tm20"].sum())
    T["media_ppt_le5_por_clase_error"] = {
        "FN": r3(test.loc[test.fn == 1, "PPT_LE5_Tm20"].mean()),
        "FP": r3(test.loc[test.fp == 1, "PPT_LE5_Tm20"].mean()),
        "acierto": r3(test.loc[test.err == 0, "PPT_LE5_Tm20"].mean()),
    }

    imp = pd.Series(xgb["importance_gain"]).sort_values(ascending=False)
    tot = imp.sum()
    T["importancia_top15"] = [
        {"feature": f, "gain": r3(v), "share": r3(v / tot), "grupo": grupo(f)}
        for f, v in imp.head(15).items()
    ]
    T["importancia_grupos"] = {
        g: r3(sum(v for f, v in imp.items() if grupo(f) == g) / tot) for g in GRUPO_COL
    }
    T["bloqueo_flags_gain"] = {f: r3(v) for f, v in imp.items() if f.startswith("BLOQUEO_")}
    impr = pd.Series(rf["importance_gain"]).sort_values(ascending=False)
    T["importancia_rf_top10"] = [{"feature": f, "imp": r3(v)} for f, v in impr.head(10).items()]

    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(T, indent=1, ensure_ascii=False))
    print(f"Tablas -> {out_json}")

    # ================================================================ FIGURAS
    FIG.mkdir(exist_ok=True)

    # matrices de confusión (una por estación y modelo)
    fig, axs = plt.subplots(2, 3, figsize=(7.2, 3.1), gridspec_kw={"wspace": 0.55, "hspace": 0.45})
    for j, s_ in enumerate(SEASONS):
        cmap = LinearSegmentedColormap.from_list(s_, ["white", COL[s_]])
        m = (test.season == s_).to_numpy()
        for i, (nm, col) in enumerate((("XGBoost", "pred_xgb"), ("Bosque aleatorio", "pred_rf"))):
            ax = axs[i][j]
            ConfusionMatrixDisplay.from_predictions(
                test.loc[m, TARGET], test.loc[m, col],
                display_labels=["Sin\nevento", "Con\nevento"],
                cmap=cmap, colorbar=False, values_format="d", ax=ax,
            )
            if i == 0:
                ax.set_title(s_, fontsize=10, pad=4)
            ax.set_xlabel("Alerta emitida" if (i, j) == (1, 1) else "", fontsize=9.5, labelpad=6)
            ax.set_ylabel(nm if j == 0 else "", fontsize=9, labelpad=2)
            ax.tick_params(labelsize=8, pad=1)
            ax.set_aspect("equal", adjustable="box")
            if i == 0:
                ax.set_xticklabels([])
            for txt in ax.texts:
                txt.set_fontsize(9)
    fig.supylabel("Evento observado", fontsize=9.5)
    fig.tight_layout()
    fig.savefig(FIG / "confusion.pdf", bbox_inches="tight")
    plt.close(fig)

    fig, axs = plt.subplots(1, 3, figsize=(7.2, 3.1), sharey=True)
    for ax, s in zip(axs, SEASONS):
        for res, ls, nm in ((xgb, "-", "XGBoost"), (rf, "--", "Bosque aleatorio")):
            roc = res["test"]["per_season"][s]["roc"]
            auc = res["test"]["per_season"][s]["metrics"]["AUC"]
            ax.plot(
                roc["fpr"], roc["tpr"], ls, color=COL[s], lw=1.4,
                label=f"{nm} (AUC {auc:.2f})".replace(".", ","),
            )
        ax.plot([0, 1], [0, 1], color="0.6", lw=0.8, ls=":")
        ax.set_title(s)
        ax.set_xlabel("Tasa de falsos positivos")
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.27), frameon=False, fontsize=8.5)
    axs[0].set_ylabel("Sensibilidad")
    coma(*axs)
    fig.tight_layout()
    fig.savefig(FIG / "roc_test.pdf", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 3.0))
    a1.plot([0, 1], [0, 1], color="0.6", lw=0.8, ls=":")
    a1.scatter(rel.p_media, rel.frec_obs, s=8 + rel.n / 2.5, color="0.25", zorder=3)
    a1.plot(rel.p_media, rel.frec_obs, color="0.25", lw=1)
    for _, r in rel.iterrows():
        a1.annotate(
            str(int(r.n)), (r.p_media, r.frec_obs), textcoords="offset points",
            xytext=(4, -9), fontsize=8, color="0.35",
        )
    a1.set_xlabel("Probabilidad emitida (media del intervalo)")
    a1.set_ylabel("Frecuencia observada del evento")
    a1.set_xlim(0, 1)
    a1.set_ylim(0, 1)
    a1.set_title("Confiabilidad (n por intervalo)")
    for s in SEASONS:
        a2.hist(test.loc[test.season == s, "p_xgb"], bins=bins, alpha=0.55, color=COL[s], label=s)
    for s in SEASONS:
        a2.axvline(xgb["thresholds"][s], color=COL[s], lw=1, ls="--")
    a2.set_xlabel("Probabilidad emitida")
    a2.set_ylabel("Días del conjunto de prueba")
    a2.set_title("Distribución por estación (umbral en trazos)")
    a2.legend(frameon=False)
    coma(a1, a2)
    fig.tight_layout()
    fig.savefig(FIG / "confiabilidad.pdf")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    for s in SEASONS:
        d = h[h.season == s]
        ax.plot(d.season_year, d.AUC_xgb, "-o", color=COL[s], ms=3.5, lw=1.4, label=f"{s} XGBoost")
        ax.plot(d.season_year, d.AUC_rf, "--", color=COL[s], lw=1.1, label=f"{s} bosque aleatorio")
    ax.axhline(0.5, color="0.5", lw=0.8, ls=":")
    ax.set_xlabel("Año de temporada")
    ax.set_ylabel("Área bajo la curva ROC")
    ax.set_ylim(0, 1)
    ax.set_xticks(sorted(h.season_year.unique()))
    ax.legend(ncol=3, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.22), fontsize=8.5)
    ax.yaxis.set_major_formatter(COMA)
    fig.tight_layout()
    fig.savefig(FIG / "hindcast_auc.pdf", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)

    # validación por mes (meses agrupados por estación)
    orden = [11, 12, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    est_de_mes = {m: s_ for s_, ms in (("NDJF", (11, 12, 1, 2)), ("MAMJ", (3, 4, 5, 6)), ("JASO", (7, 8, 9, 10))) for m in ms}
    auc_x = {f["valid_month"]: f["AUC"] for f in xgb["cv_folds"]}
    auc_r = {f["valid_month"]: f["AUC"] for f in rf["cv_folds"]}
    fig, ax = plt.subplots(figsize=(7.2, 2.9))
    xs = np.arange(len(orden))
    cols = [COL[est_de_mes[m]] for m in orden]
    ax.bar(xs - 0.2, [auc_x[m] for m in orden], width=0.4, color=cols)
    ax.bar(
        xs + 0.2, [auc_r[m] for m in orden], width=0.4,
        facecolor="white", edgecolor=cols, hatch="////", lw=0.8,
    )
    for x_, s_ in ((1.5, "NDJF"), (5.5, "MAMJ"), (9.5, "JASO")):
        ax.text(x_, 0.745, s_, ha="center", va="top", fontsize=8, color=COL[s_])
    for x_ in (3.5, 7.5):
        ax.axvline(x_, color="0.85", lw=0.8)
    ax.axhline(0.5, color="0.4", lw=0.9, ls=":")
    ax.set_xticks(xs)
    ax.set_xticklabels([MESES[m - 1] for m in orden])
    ax.set_xlim(-0.6, len(orden) - 0.4)
    ax.set_ylim(0.40, 0.75)
    ax.set_xlabel("Mes de validación")
    ax.set_ylabel("Área bajo la curva ROC")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.2f}".replace(".", ",")))
    handles = [
        plt.Rectangle((0, 0), 1, 1, facecolor="0.35"),
        plt.Rectangle((0, 0), 1, 1, facecolor="white", edgecolor="0.35", hatch="////", lw=0.8),
    ]
    ax.legend(
        handles, ["XGBoost", "Bosque aleatorio"], ncol=2, frameon=False,
        loc="upper center", bbox_to_anchor=(0.5, -0.21), fontsize=8.5,
    )
    fig.tight_layout()
    fig.savefig(FIG / "cv_mes.pdf", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)

    top = imp.head(15)[::-1]
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    ax.barh(list(top.index), top.values / tot * 100, color=[GRUPO_COL[grupo(f)] for f in top.index])
    ax.set_xlabel("Porcentaje de la ganancia total")
    ax.tick_params(axis="y", labelsize=8.5)
    for tl in ax.get_yticklabels():
        tl.set_fontfamily("monospace")
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in GRUPO_COL.values()]
    ax.legend(handles, list(GRUPO_COL.keys()), frameon=False, loc="lower right", fontsize=9)
    ax.xaxis.set_major_formatter(COMA)
    fig.tight_layout()
    fig.savefig(FIG / "importancia.pdf", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.2, 3.1))
    x = np.arange(1, 13)
    emi = em.set_index("month").reindex(x)
    ax.bar(x - 0.2, emi.pct_fp * 100, width=0.4, color="#B23A48", label="Falsos positivos")
    ax.tick_params(labelsize=9.5)
    ax.bar(x + 0.2, emi.pct_fn * 100, width=0.4, color="#2E5FA3", label="Falsos negativos")
    ax.set_ylabel("Porcentaje de los días del mes")
    ax.set_xticks(x)
    ax.set_xticklabels(MESES)
    ax2 = ax.twinx()
    ax2.plot(x, emi.tasa, "-o", color="0.25", ms=3.5, lw=1.2, label="Frecuencia del evento")
    ax2.set_ylim(0, 1)
    ax2.set_ylabel("Frecuencia del evento")
    ax2.tick_params(labelsize=9.5)
    ax2.spines["top"].set_visible(False)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3, fontsize=9.5)
    ymax = float(np.nanmax(emi[["pct_fp", "pct_fn"]].to_numpy()) * 100)
    ax.set_ylim(0, max(60.0, ymax * 1.1))
    ax2.yaxis.set_major_formatter(COMA)
    fig.tight_layout()
    fig.savefig(FIG / "errores_mes.pdf", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    print("Figuras ->", FIG)


if __name__ == "__main__":
    main()
