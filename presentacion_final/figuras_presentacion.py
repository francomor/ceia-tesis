"""Figuras de resultados para la presentación de defensa (estilo único para diapositivas).

Reutiliza ``desarrollo/notebooks/figuras_cap4.py`` para calcular las cifras del
capítulo 4 (sin tocar ``memoria/Figures``) y dibuja PNG con letra grande.

Uso (desde la raíz del repo):
    desarrollo/.venv/bin/python presentacion_final/figuras_presentacion.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DES = AQUI.parent / "desarrollo"
OUT = AQUI / "assets" / "figuras"
TMP = OUT / "_cap4"  # PDF y tablas intermedias del script de la memoria
TMP.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(DES / "notebooks"))
import figuras_cap4 as f4  # noqa: E402

f4.FIG = TMP  # la salida del script original va acá, no a memoria/Figures
sys.argv = ["figuras_cap4.py", str(TMP / "cap4_tablas.json")]
f4.main()

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

T = json.loads((TMP / "cap4_tablas.json").read_text())
XGB = json.loads((f4.MOD / "results_global.json").read_text())
COL, SEASONS, MESES = f4.COL, f4.SEASONS, f4.MESES
TINTA, GRIS = "#1F2D3D", "#8A96A3"
ANCHA, MEDIA = (16.4, 6.2), (8.0, 6.0)  # pulgadas a 100 px/in = px en la diapositiva

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["Inter", "Helvetica Neue", "Helvetica", "Arial"],
        "font.size": 27,
        "axes.labelsize": 27,
        "xtick.labelsize": 25,
        "ytick.labelsize": 25,
        "legend.fontsize": 25,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": GRIS,
        "axes.labelcolor": TINTA,
        "text.color": TINTA,
        "xtick.color": TINTA,
        "ytick.color": TINTA,
        "lines.linewidth": 4,
        "figure.dpi": 100,
        "savefig.dpi": 200,
    }
)
C1 = FuncFormatter(lambda v, _: f"{v:.1f}".replace(".", ","))


def c2(v: float) -> str:
    return f"{v:.2f}".replace(".", ",")


def guardar(fig: plt.Figure, nombre: str) -> None:
    fig.savefig(OUT / f"{nombre}.png", facecolor="white")
    plt.close(fig)


# Curvas ROC del XGBoost por estación
fig, ax = plt.subplots(figsize=MEDIA, layout="constrained")
for s in SEASONS:
    r = XGB["test"]["per_season"][s]
    ax.plot(r["roc"]["fpr"], r["roc"]["tpr"], color=COL[s], label=f"{s}  AUC {c2(r['metrics']['AUC'])}")
ax.plot([0, 1], [0, 1], color=GRIS, lw=2, ls=":")
ax.set(xlim=(0, 1), ylim=(0, 1), xlabel="Tasa de falsos positivos", ylabel="Sensibilidad")
ax.set_xticks([0, 0.5, 1])
ax.set_yticks([0, 0.5, 1])
ax.xaxis.set_major_formatter(C1)
ax.yaxis.set_major_formatter(C1)
ax.legend(frameon=False, loc="lower right", handlelength=1.2)
guardar(fig, "roc")

# Diagrama de confiabilidad
rel = T["confiabilidad"]
fig, ax = plt.subplots(figsize=MEDIA, layout="constrained")
ax.plot([0, 1], [0, 1], color=GRIS, lw=2, ls=":")
ax.plot([r["p_media"] for r in rel], [r["frec_obs"] for r in rel], color="#003D7A")
ax.scatter(
    [r["p_media"] for r in rel],
    [r["frec_obs"] for r in rel],
    s=[60 + r["n"] * 2.2 for r in rel],
    color="#003D7A",
    zorder=3,
)
ax.set(xlim=(0, 1), ylim=(0, 1), xlabel="Probabilidad emitida", ylabel="Frecuencia observada")
ax.set_xticks([0, 0.5, 1])
ax.set_yticks([0, 0.5, 1])
ax.xaxis.set_major_formatter(C1)
ax.yaxis.set_major_formatter(C1)
guardar(fig, "confiabilidad")

# Hindcast 2018-2026, solo XGBoost
fig, ax = plt.subplots(figsize=ANCHA, layout="constrained")
for s in SEASONS:
    d = [h for h in XGB["hindcast"] if h["season"] == s and h["AUC"] is not None]
    xs, ys = [h["season_year"] for h in d], [h["AUC"] for h in d]
    ax.plot(xs, ys, "-o", color=COL[s], ms=13)
    ax.text(2026.25, ys[-1] if s != "JASO" else ys[-1] - 0.06, s, color=COL[s], va="center", weight="bold")
ax.axhline(0.5, color=GRIS, lw=2, ls=":")
ax.text(2017.75, 0.52, "azar", color=GRIS, fontsize=23)
ax.set(xlim=(2017.7, 2027.1), ylim=(0, 1.02), ylabel="Área bajo la curva ROC")
ax.set_xticks(range(2018, 2027))
ax.set_yticks([0, 0.5, 1])
ax.yaxis.set_major_formatter(C1)
guardar(fig, "hindcast")

# Errores por mes
em = {int(r["month"]): r for r in T["errores_mes"]}
x = list(range(1, 13))
fig, ax = plt.subplots(figsize=MEDIA, layout="constrained")
ax.bar([i - 0.2 for i in x], [em[i]["pct_fp"] * 100 for i in x], 0.4, color="#2E5FA3", label="Falsos positivos")
ax.bar([i + 0.2 for i in x], [em[i]["pct_fn"] * 100 for i in x], 0.4, color="#B23A48", label="Falsos negativos")
ax.set_xticks(x)
ax.set_xticklabels([m[0].upper() for m in MESES])
ax.set_ylabel("% de los días del mes")
ax.set_yticks([0, 20, 40, 60])
ax.legend(frameon=False, loc="upper left", handlelength=1)
guardar(fig, "errores_mes")

# Importancia por grupo de variables
g = sorted(T["importancia_grupos"].items(), key=lambda kv: kv[1])
fig, ax = plt.subplots(figsize=MEDIA, layout="constrained")
barras = ax.barh([k for k, _ in g], [v * 100 for _, v in g], color=[f4.GRUPO_COL[k] for k, _ in g])
ax.bar_label(barras, labels=[f"{v * 100:.0f} %" for _, v in g], padding=8)
ax.set_xlim(0, 60)
ax.set_xticks([])
ax.spines["bottom"].set_visible(False)
ax.tick_params(axis="y", length=0)
guardar(fig, "importancia")

print("Figuras ->", OUT)
