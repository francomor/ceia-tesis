"""Tests del descargador de índices climáticos: resolución y download_source."""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
import typer
from conftest import FakeResponse, FakeSession, as_session

from index_downloader import cli, config, core


def test_resolve_sources_all_expands() -> None:
    assert cli._resolve_sources(["all"]) == list(config.SOURCES.keys())


def test_resolve_sources_empty_defaults_to_all() -> None:
    assert cli._resolve_sources([]) == list(config.SOURCES.keys())


def test_resolve_sources_invalid() -> None:
    with pytest.raises(typer.BadParameter):
        cli._resolve_sources(["noexiste"])


async def test_download_source_happy(tmp_path: Path, sem: asyncio.Semaphore) -> None:
    url = config.SOURCES["mjo"]["url"]
    out_name = config.SOURCES["mjo"]["out_name"]
    sess = FakeSession({url: FakeResponse(200, content=b"SERIE")})
    res = await core.download_source(as_session(sess), sem, "mjo", tmp_path)
    assert res.status == "ok"
    assert (tmp_path / out_name).read_bytes() == b"SERIE"


async def test_download_source_skipped_without_force(
    tmp_path: Path, sem: asyncio.Semaphore
) -> None:
    out_name = config.SOURCES["mjo"]["out_name"]
    (tmp_path / out_name).write_bytes(b"ya")
    sess = FakeSession({})
    res = await core.download_source(as_session(sess), sem, "mjo", tmp_path, force=False)
    assert res.status == "skipped"
    assert sess.calls == []


async def test_download_source_force_redownloads(tmp_path: Path, sem: asyncio.Semaphore) -> None:
    url = config.SOURCES["mjo"]["url"]
    out_name = config.SOURCES["mjo"]["out_name"]
    (tmp_path / out_name).write_bytes(b"viejo")
    sess = FakeSession({url: FakeResponse(200, content=b"nuevo")})
    res = await core.download_source(as_session(sess), sem, "mjo", tmp_path, force=True)
    assert res.status == "ok"
    assert (tmp_path / out_name).read_bytes() == b"nuevo"


async def test_download_source_error(tmp_path: Path, sem: asyncio.Semaphore) -> None:
    url = config.SOURCES["mjo"]["url"]
    sess = FakeSession({url: RuntimeError("boom")})
    res = await core.download_source(as_session(sess), sem, "mjo", tmp_path)
    assert res.status == "error" and "boom" in res.detail
