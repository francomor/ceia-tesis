"""Figura de la salida de terminal de una corrida real de Metaflow (solo lectura de logs).

Lee los ``0.runtime_stdout.log`` de la corrida 1789246965736599 en ``.metaflow/``,
reconstruye un extracto de la salida de consola con el formato y los colores de
Metaflow 2.19.35 y escribe ``../memoria/Figures/corrida_metaflow.pdf`` (vía SVG de rich
y rsvg-convert). Los pid no se guardan en los logs: son inventados y fijos.

Uso (desde desarrollo/):  .venv/bin/python notebooks/figura_corrida_metaflow.py
"""

from __future__ import annotations

import io
import json
import re
import subprocess
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from rich.console import Console
from rich.text import Text

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT.parent / "memoria" / "Figures"
RUN_ID = "1789246965736599"
RUN = ROOT / ".metaflow" / "PronoseqDailyFlow" / RUN_ID
TZ = ZoneInfo("America/Argentina/Buenos_Aires")
WIDTH = 100  # columnas; lo que excede se parte como en una terminal real
SERVING = str(ROOT / "data" / "modelos" / "serving")
# paso, task id, pid (inventado)
TASKS = {
    "start": (1, 48211),
    "download_gfs": (2, 48219),
    "download_gpm": (3, 48220),
    "download_sst": (4, 48221),
    "download_tmax": (5, 48222),
    "download_index": (6, 48223),
    "join_downloads": (7, 48262),
    "build_dataset": (8, 48270),
    "prepare": (9, 48281),
    "train": (10, 48290),
    "publish": (11, 48301),
    "end": (12, 48312),
}
MFLOG = re.compile(r"^\[MFLOG\|0\|([^|]+)\|runtime\|[^\]]+\](.*)$")


def ts(t: float) -> str:
    return datetime.fromtimestamp(t, TZ).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]


def task_dir(step: str) -> Path:
    return RUN / step / str(TASKS[step][0])


def stdout(step: str) -> list[tuple[str, str]]:
    """Líneas (timestamp local, texto) del stdout del paso; strip() como runtime.py."""
    out = []
    for raw in (task_dir(step) / "0.runtime_stdout.log").read_text().splitlines():
        m = MFLOG.match(raw)
        utc = datetime.fromisoformat(m[1].replace("Z", "+00:00")).replace(tzinfo=UTC)
        text = (
            m[2]
            .strip()
            .replace(SERVING, "…/desarrollo/data/modelos/serving")
            .replace(", cadencia diaria rota", "")  # término rechazado en la memoria
        )
        out.append((ts(utc.timestamp()), text))
    return out


def started(step: str) -> float:
    return json.loads((task_dir(step) / "0.attempt.json").read_text())["time"]


def finished(step: str) -> float:
    return (task_dir(step) / "0.DONE.lock").stat().st_mtime


def log(stamp: str, body: str, step: str | None = None, system: bool = False) -> Text:
    """Formato de metaflow.cli.logger: timestamp magenta, cabecera verde, cuerpo."""
    t = Text().append(stamp + " ", style="magenta")
    if step:
        tid, pid = TASKS[step]
        t.append(f"[{RUN_ID}/{step}/{tid} (pid {pid})] ", style="green")
    t.append(body, style="bold" if system else None)
    return t


def task_log(step: str, idx: int | None = None) -> list[Text]:
    lines = stdout(step)
    if idx is not None:
        lines = [lines[idx]]
    return [log(s, b, step) for s, b in lines]


def starting(step: str) -> Text:
    return log(ts(started(step)), "Task is starting.", step, system=True)


def done(step: str) -> Text:
    return log(ts(finished(step)), "Task finished successfully.", step, system=True)


def gap() -> Text:
    return Text("⋮", style="bright_black")


def build() -> list[Text]:
    downloads = ["download_gfs", "download_gpm", "download_sst", "download_tmax", "download_index"]
    header = Text().append("Metaflow 2.19.35", style="bold magenta")
    header.append(" executing ", style="magenta").append("PronoseqDailyFlow", style="bold red")
    header.append(" for ", style="magenta").append("user:francomorero", style="bold red")
    params_done = (RUN / "_parameters" / "0" / "0.DONE.lock").stat().st_mtime
    gpm = stdout("download_gpm")
    # la advertencia de gpm llega partida en dos líneas por el ancho de 80 columnas: se une
    gpm_warn = log(
        gpm[0][0],
        gpm[0][1].replace("(sin   report.py:54", "(sin archivo diario)   report.py:54"),
        "download_gpm",
    )
    return [
        Text("$ uv run flow run --dias 50 --reuse-params false"),
        header,
        Text("Validating your flow...", style="magenta"),
        Text("    The graph looks good!", style="bold green"),
        Text("Running pylint...", style="magenta"),
        Text("    Pylint not found, so extra checks are disabled.", style="green"),
        log(ts(params_done), f"Workflow starting (run-id {RUN_ID}):", system=True),
        starting("start"),
        *task_log("start"),
        done("start"),
        *[starting(s) for s in downloads],
        gap(),
        *task_log("download_sst", 0),
        gpm_warn,
        *task_log("download_gfs"),
        gap(),
        *task_log("join_downloads"),
        gap(),
        *task_log("build_dataset"),
        gap(),
        *task_log("prepare"),
        gap(),
        *task_log("train"),
        gap(),
        *task_log("publish"),
        gap(),
        *task_log("end"),
        log(ts(finished("end") + 0.004), "Done!", system=True),
    ]


def main() -> None:
    console = Console(
        record=True, width=WIDTH, force_terminal=True, color_system="truecolor", file=io.StringIO()
    )
    for line in build():
        # corte duro en la columna WIDTH, como una terminal
        for piece in line.divide(range(WIDTH, len(line), WIDTH)):
            console.print(piece, no_wrap=True, overflow="ignore", crop=False)
    svg = console.export_svg(title="uv run flow run")
    svg = svg.replace("Fira Code, monospace", "Menlo, monospace")
    # rsvg no respeta los &#160; con Menlo: espacios comunes y xml:space="preserve"
    svg = svg.replace("&#160;", " ").replace("<svg ", '<svg xml:space="preserve" ', 1)
    with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False) as f:
        f.write(svg)
    out = FIG / "corrida_metaflow.pdf"
    subprocess.run(["rsvg-convert", "-f", "pdf", "-o", str(out), f.name], check=True)
    print(out)


if __name__ == "__main__":
    main()
