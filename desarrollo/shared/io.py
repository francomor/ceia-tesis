"""Filesystem helpers: resume check and atomic write."""

from __future__ import annotations

from pathlib import Path


def exists_nonempty(dest: Path) -> bool:
    """True if the file exists and is non-empty (used for resume / skip)."""
    return dest.exists() and dest.stat().st_size > 0


def atomic_write(dest: Path, data: bytes) -> None:
    """Write bytes atomically: temp ``.part`` file then rename over ``dest``."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    tmp.write_bytes(data)
    tmp.replace(dest)
