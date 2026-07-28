"""Tests de shared.status (modelo Result y tablas de etiquetas)."""

from __future__ import annotations

from shared import status
from shared.status import Result


def test_result_defaults() -> None:
    r = Result("archivo.bin", "ok")
    assert r.name == "archivo.bin"
    assert r.status == "ok"
    assert r.size == 0
    assert r.detail == ""


def test_result_full() -> None:
    r = Result("f", "error", size=10, detail="boom")
    assert (r.size, r.detail) == (10, "boom")


def test_status_labels_cover_all_states() -> None:
    for state in ("ok", "skipped", "unavailable", "error"):
        assert state in status.STATUS_LABELS
        assert state in status.STATUS_COLORS
