"""Tests de shared.io (filesystem real contra tmp_path)."""

from __future__ import annotations

from pathlib import Path

from shared import io


def test_atomic_write_creates_dirs_and_writes(tmp_path: Path) -> None:
    dest = tmp_path / "sub" / "dir" / "file.bin"
    io.atomic_write(dest, b"hola")
    assert dest.read_bytes() == b"hola"


def test_atomic_write_leaves_no_part(tmp_path: Path) -> None:
    dest = tmp_path / "f.bin"
    io.atomic_write(dest, b"x")
    parts = list(tmp_path.glob("*.part"))
    assert parts == []


def test_atomic_write_overwrites(tmp_path: Path) -> None:
    dest = tmp_path / "f.bin"
    io.atomic_write(dest, b"viejo")
    io.atomic_write(dest, b"nuevo")
    assert dest.read_bytes() == b"nuevo"


def test_exists_nonempty_missing(tmp_path: Path) -> None:
    assert io.exists_nonempty(tmp_path / "no.bin") is False


def test_exists_nonempty_empty(tmp_path: Path) -> None:
    dest = tmp_path / "vacio.bin"
    dest.write_bytes(b"")
    assert io.exists_nonempty(dest) is False


def test_exists_nonempty_with_content(tmp_path: Path) -> None:
    dest = tmp_path / "lleno.bin"
    dest.write_bytes(b"data")
    assert io.exists_nonempty(dest) is True
