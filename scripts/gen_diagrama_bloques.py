"""Genera Figuras/diagBloques.svg con un diagrama de bloques estilo etapas."""
import os

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SVG_PATH = os.path.join(PROJECT_ROOT, "Figuras", "diagBloques.svg")

C_INPUT = "#fde0a0"
C_OUTPUT = "#fde0a0"
C_PREP_BG = "#cfe2f3"
C_PREP_BORDER = "#3d85c6"
C_MODEL_BG = "#d9ead3"
C_MODEL_BORDER = "#6aa84f"
C_OPS_BG = "#fce5cd"
C_OPS_BORDER = "#e69138"
C_BOX_FILL = "#ffffff"
C_BOX_BORDER = "#3c3c3c"


def stage_container(ax, x, y, w, h, title, bg, border):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.15",
        linewidth=1.6, edgecolor=border, facecolor=bg,
    )
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h - 0.22, title,
            ha="center", va="center", fontsize=11, fontweight="bold")


def block(ax, x, y, w, h, text, fontsize=9,
          fill=C_BOX_FILL, border=C_BOX_BORDER):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.10",
        linewidth=1.2, edgecolor=border, facecolor=fill,
    )
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h / 2, text,
            ha="center", va="center", fontsize=fontsize)


def arrow(ax, x1, y1, x2, y2, lw=1.6, color="#1a1a1a"):
    a = FancyArrowPatch((x1, y1), (x2, y2),
                        arrowstyle="-|>", mutation_scale=14,
                        color=color, lw=lw,
                        shrinkA=2, shrinkB=2)
    ax.add_patch(a)


fig, ax = plt.subplots(figsize=(14, 4.6))
ax.set_xlim(0, 14)
ax.set_ylim(0, 4.6)
ax.axis("off")

STAGE_H = 1.5
TOP_Y = 2.6
OPS_Y = 0.6
BLOCK_H = 0.85
TOP_BLOCK_Y = TOP_Y + 0.15
OPS_BLOCK_Y = OPS_Y + 0.15

block(ax, 0.2, TOP_Y + 0.10, 1.7, 1.0,
      "Fuentes\ncuradas\npor el INTA",
      fontsize=9, fill=C_INPUT)

stage_container(ax, 2.3, TOP_Y, 3.9, STAGE_H,
                "Etapa de preparación de datos",
                C_PREP_BG, C_PREP_BORDER)

block(ax, 2.5, TOP_BLOCK_Y, 1.3, BLOCK_H, "Descarga", fontsize=9)
block(ax, 4.4, TOP_BLOCK_Y, 1.6, BLOCK_H, "Preprocesamiento", fontsize=9)

stage_container(ax, 6.6, TOP_Y, 4.9, STAGE_H,
                "Etapa de modelado y predicción",
                C_MODEL_BG, C_MODEL_BORDER)

block(ax, 6.8, TOP_BLOCK_Y, 2.3, BLOCK_H,
      "Definición y\nentrenamiento del modelo",
      fontsize=8.5)
block(ax, 9.55, TOP_BLOCK_Y, 1.75, BLOCK_H,
      "Predicción IS15d",
      fontsize=9)

block(ax, 11.9, TOP_Y + 0.10, 1.7, 1.0,
      "Probabilidad\nde sequía\nen los próximos\n15 días",
      fontsize=8, fill=C_OUTPUT)

mid_top = TOP_BLOCK_Y + BLOCK_H / 2

arrow(ax, 1.9, mid_top, 2.5, mid_top)
arrow(ax, 3.8, mid_top, 4.4, mid_top)
arrow(ax, 6.0, mid_top, 6.8, mid_top)
arrow(ax, 9.1, mid_top, 9.55, mid_top)
arrow(ax, 11.3, mid_top, 11.9, mid_top)

stage_container(ax, 4.6, OPS_Y, 4.6, STAGE_H,
                "Orquestación MLOps",
                C_OPS_BG, C_OPS_BORDER)

block(ax, 4.85, OPS_BLOCK_Y, 1.8, BLOCK_H,
      "Reentrenamiento\nperiódico",
      fontsize=9)
block(ax, 7.15, OPS_BLOCK_Y, 1.8, BLOCK_H,
      "Validación",
      fontsize=9)

mid_ops = OPS_BLOCK_Y + BLOCK_H / 2
arrow(ax, 6.65, mid_ops, 7.15, mid_ops)

x_loop_down = 5.75
y_loop_top = OPS_BLOCK_Y
y_loop_bottom = OPS_Y - 0.30
x_loop_left = 1.05

ax.plot([x_loop_down, x_loop_down], [y_loop_top, y_loop_bottom],
        color="#a64d00", lw=1.6)
ax.plot([x_loop_down, x_loop_left], [y_loop_bottom, y_loop_bottom],
        color="#a64d00", lw=1.6)
arrow(ax, x_loop_left, y_loop_bottom, x_loop_left, TOP_Y + 0.10,
      lw=1.6, color="#a64d00")

ax.text(3.0, y_loop_bottom - 0.25, "ciclo automatizado",
        fontsize=8, style="italic", color="#a64d00")

plt.savefig(SVG_PATH, bbox_inches="tight",
            pad_inches=0.05, facecolor="white")
plt.close()
print(f"Generado: {SVG_PATH}")
