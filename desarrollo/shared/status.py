"""Shared result model and status -> Spanish-label/color maps.

Every downloader returns a ``Result``; the four states (``ok`` / ``skipped`` /
``unavailable`` / ``error``) are mapped to Spanish labels and Rich colors only at
print time, in ``lib.report``.
"""

from __future__ import annotations

from dataclasses import dataclass

# Per-unit log labels and colors.
STATUS_LABELS = {
    "ok": "ok",
    "skipped": "ya existe",
    "unavailable": "no disponible",
    "error": "error",
}
STATUS_COLORS = {"ok": "green", "skipped": "dim", "unavailable": "yellow", "error": "red"}

# Summary-table labels (Rich markup, slightly different wording).
SUMMARY_LABELS = {
    "ok": "[green]ok[/]",
    "skipped": "[dim]ya existían[/]",
    "unavailable": "[yellow]no disponible[/]",
    "error": "[red]error[/]",
}


@dataclass
class Result:
    """Outcome of one download unit.

    ``name`` is the output file name (used in the per-unit log); ``status`` is one of
    the four states above; ``size`` is the bytes written; ``detail`` is a free note.
    """

    name: str
    status: str  # "ok" | "skipped" | "unavailable" | "error"
    size: int = 0
    detail: str = ""
