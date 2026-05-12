"""Genera Figuras/diagBloques.svg con un diagrama de bloques.

Layout: fila superior horizontal con Input → Preparación → Modelado →
Output. Cada etapa contiene sus bloques apilados verticalmente con
arrow interno. Etapa transversal de Orquestación MLOps en la fila
inferior, centrada bajo la fila principal. Loop ``ciclo automatizado``
sale del lado izquierdo de MLOps, gira en L y entra por debajo de
Input.

Títulos en negro y negrita (sin color). Cajas conservan los colores
por tipo. Diseño en pulgadas para que el SVG se acerque a \\textwidth
(a4paper, margen 1in, body 11pt → textwidth ~6.27in).
"""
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
C_TITLE = "#000000"
C_FLOW = "#1a1a1a"
C_LOOP_RED = "#c00000"

FS_TITLE = 9
FS_BLOCK = 9
FS_BLOCK_SM = 8.5
FS_IO = 8
FS_LOOP = 9


def stage_container(ax, x, y, w, h, title, bg, border, title_pad=0.10):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.005,rounding_size=0.06",
        linewidth=1.2, edgecolor=border, facecolor=bg,
    )
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h - title_pad, title,
            ha="center", va="top",
            fontsize=FS_TITLE, fontweight="bold", color=C_TITLE)


def block(ax, x, y, w, h, text, fontsize=FS_BLOCK,
          fill=C_BOX_FILL, border=C_BOX_BORDER):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.005,rounding_size=0.05",
        linewidth=1.0, edgecolor=border, facecolor=fill,
    )
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h / 2, text,
            ha="center", va="center", fontsize=fontsize)


def arrow(ax, x1, y1, x2, y2, lw=1.2, color=C_FLOW):
    a = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="-|>", mutation_scale=10,
        color=color, lw=lw,
        shrinkA=2, shrinkB=2,
    )
    ax.add_patch(a)


FIG_W = 6.18
FIG_H = 3.75
fig, ax = plt.subplots(figsize=(FIG_W, FIG_H))
ax.set_xlim(0, FIG_W)
ax.set_ylim(0, FIG_H)
ax.axis("off")
fig.subplots_adjust(left=0, right=1, top=1, bottom=0)

INNER_BLOCK_W = 1.28
INNER_BLOCK_H = 0.48
INNER_PAD_TOP = 0.35
INNER_BLOCK_GAP = 0.28
INNER_BOT_PAD = 0.14

STAGE_W = 1.65
STAGE_H = INNER_PAD_TOP + 2 * INNER_BLOCK_H + INNER_BLOCK_GAP + INNER_BOT_PAD

TITLE_TOP_PAD = 0.08

IO_W = 0.77
IO_H = 0.85

GAP_IO_STAGE = 0.42
GAP_STAGE_STAGE = 0.42

TOP_Y = FIG_H - 0.10 - STAGE_H
BOT_Y = 0.08

INPUT_X = 0.04
INPUT_Y = TOP_Y + (STAGE_H - IO_H) / 2

PREP_X = INPUT_X + IO_W + GAP_IO_STAGE
PREP_Y = TOP_Y

MOD_X = PREP_X + STAGE_W + GAP_STAGE_STAGE
MOD_Y = TOP_Y

OUTPUT_X = MOD_X + STAGE_W + GAP_IO_STAGE
OUTPUT_Y = TOP_Y + (STAGE_H - IO_H) / 2

MLOPS_X = (PREP_X + STAGE_W + MOD_X) / 2 - STAGE_W / 2
MLOPS_Y = BOT_Y

block(ax, INPUT_X, INPUT_Y, IO_W, IO_H,
      "Fuentes\ncuradas\npor el INTA",
      fontsize=FS_IO, fill=C_INPUT)

stage_container(ax, PREP_X, PREP_Y, STAGE_W, STAGE_H,
                "Preparación de datos",
                C_PREP_BG, C_PREP_BORDER)

prep_inner_x = PREP_X + (STAGE_W - INNER_BLOCK_W) / 2
prep_top_y = PREP_Y + STAGE_H - INNER_PAD_TOP - INNER_BLOCK_H
prep_bot_y = prep_top_y - INNER_BLOCK_GAP - INNER_BLOCK_H

block(ax, prep_inner_x, prep_top_y, INNER_BLOCK_W, INNER_BLOCK_H,
      "Descarga", fontsize=FS_BLOCK)
block(ax, prep_inner_x, prep_bot_y, INNER_BLOCK_W, INNER_BLOCK_H,
      "Preprocesamiento", fontsize=FS_BLOCK)
arrow(ax, PREP_X + STAGE_W / 2, prep_top_y,
      PREP_X + STAGE_W / 2, prep_bot_y + INNER_BLOCK_H)

stage_container(ax, MOD_X, MOD_Y, STAGE_W, STAGE_H,
                "Modelado y predicción",
                C_MODEL_BG, C_MODEL_BORDER)

mod_inner_x = MOD_X + (STAGE_W - INNER_BLOCK_W) / 2
mod_top_y = MOD_Y + STAGE_H - INNER_PAD_TOP - INNER_BLOCK_H
mod_bot_y = mod_top_y - INNER_BLOCK_GAP - INNER_BLOCK_H

block(ax, mod_inner_x, mod_top_y, INNER_BLOCK_W, INNER_BLOCK_H,
      "Entrenamiento\ndel modelo", fontsize=FS_BLOCK_SM)
block(ax, mod_inner_x, mod_bot_y, INNER_BLOCK_W, INNER_BLOCK_H,
      "Predicción IS15d", fontsize=FS_BLOCK_SM)
arrow(ax, MOD_X + STAGE_W / 2, mod_top_y,
      MOD_X + STAGE_W / 2, mod_bot_y + INNER_BLOCK_H)

block(ax, OUTPUT_X, OUTPUT_Y, IO_W, IO_H,
      "Probabilidad\nde sequía\n(15 días)",
      fontsize=FS_IO, fill=C_OUTPUT)

mid_top = TOP_Y + STAGE_H / 2
io_mid = INPUT_Y + IO_H / 2
arrow(ax, INPUT_X + IO_W, io_mid, PREP_X, io_mid, lw=1.4)
arrow(ax, PREP_X + STAGE_W, mid_top, MOD_X, mid_top, lw=1.4)
arrow(ax, MOD_X + STAGE_W, mid_top, OUTPUT_X, io_mid, lw=1.4)

stage_container(ax, MLOPS_X, MLOPS_Y, STAGE_W, STAGE_H,
                "Orquestación MLOps",
                C_OPS_BG, C_OPS_BORDER)

mlops_inner_x = MLOPS_X + (STAGE_W - INNER_BLOCK_W) / 2
mlops_top_y = MLOPS_Y + STAGE_H - INNER_PAD_TOP - INNER_BLOCK_H
mlops_bot_y = mlops_top_y - INNER_BLOCK_GAP - INNER_BLOCK_H

block(ax, mlops_inner_x, mlops_top_y,
      INNER_BLOCK_W, INNER_BLOCK_H,
      "Reentrenamiento\nperiódico",
      fontsize=FS_BLOCK_SM)
block(ax, mlops_inner_x, mlops_bot_y,
      INNER_BLOCK_W, INNER_BLOCK_H,
      "Validación",
      fontsize=FS_BLOCK)
arrow(ax, MLOPS_X + STAGE_W / 2, mlops_top_y,
      MLOPS_X + STAGE_W / 2, mlops_bot_y + INNER_BLOCK_H)

loop_y_horiz = MLOPS_Y + STAGE_H / 2
loop_x_up = INPUT_X + IO_W / 2

ax.plot([MLOPS_X, loop_x_up], [loop_y_horiz, loop_y_horiz],
        color=C_LOOP_RED, lw=1.4)
arrow(ax, loop_x_up, loop_y_horiz,
      loop_x_up, INPUT_Y, lw=1.4, color=C_LOOP_RED)

ax.text((loop_x_up + MLOPS_X) / 2, loop_y_horiz + 0.06,
        "ciclo automatizado",
        fontsize=FS_LOOP, color=C_LOOP_RED,
        ha="center", va="bottom", style="italic")

plt.savefig(SVG_PATH, bbox_inches="tight",
            pad_inches=0.04, facecolor="white")
plt.close()
print(f"Generado: {SVG_PATH}")
