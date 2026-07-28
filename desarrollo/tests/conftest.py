"""Fakes y fixtures compartidas para la suite.

Toda salida a red de los descargadores pasa por ``shared.fetch(session, url, ...)``,
que internamente hace ``await session.get(url, **kwargs)`` sobre un ``AsyncSession``
de curl_cffi. Los tests fakean ese único punto (``session.get``) con ``FakeSession``,
de modo que también se ejercita la lógica real de retry/proxy/Range de ``fetch`` sin
tocar la red. El filesystem se usa real contra ``tmp_path``.
"""

from __future__ import annotations

import asyncio
from typing import Any, cast

import pytest
from curl_cffi import AsyncSession, Response


class FakeResponse:
    """Respuesta mínima: solo los atributos que el código consume."""

    def __init__(self, status_code: int, content: bytes = b"", text: str = "") -> None:
        self.status_code = status_code
        self.content = content
        self.text = text


class FakeSession:
    """``AsyncSession`` falso y programable.

    ``routes`` mapea URL -> respuesta. Cada valor puede ser:
      - un ``FakeResponse`` (se devuelve siempre),
      - una ``Exception`` (se lanza, para probar ramas de retry/error),
      - una lista de los anteriores (se consume en orden, para fallbacks de layout /
        preliminary; al agotarse repite el último).
    URLs no registradas devuelven 404 por defecto.

    Registra cada llamada en ``self.calls`` como ``(url, kwargs)`` para asertar
    headers Range y proxies.
    """

    def __init__(self, routes: dict[str, Any] | None = None, default_404: bool = True) -> None:
        self.routes = routes or {}
        self.default_404 = default_404
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def get(self, url: str, **kwargs: Any) -> FakeResponse:
        self.calls.append((url, kwargs))
        if url not in self.routes:
            if self.default_404:
                return FakeResponse(404)
            raise AssertionError(f"URL inesperada: {url}")
        entry = self.routes[url]
        if not isinstance(entry, list):
            item = entry
        elif len(entry) > 1:
            item = entry.pop(0)
        else:
            item = entry[0]
        if isinstance(item, Exception):
            raise item
        assert isinstance(item, FakeResponse)
        return item


def as_session(fake: FakeSession) -> AsyncSession[Response]:
    """``FakeSession`` con el tipo del ``AsyncSession`` real.

    Los descargadores solo consumen ``session.get``, así que el fake alcanza en
    runtime; el cast documenta ese duck typing para el type checker.
    """
    return cast("AsyncSession[Response]", fake)


class FakeCdsClient:
    """``cdsapi.Client`` falso y programable para el descargador ERA5.

    A diferencia del resto, ERA5 no usa ``shared.fetch``: llama
    ``client.retrieve(dataset, request, target)`` (3 args posicionales) dentro de un
    ``asyncio.to_thread``. ``retrieve`` es **síncrono** y escribe el archivo él mismo.
    Este fake registra cada llamada en ``self.calls`` (lista de dicts con
    ``dataset``/``request``/``target``) y, según ``error``, o bien escribe
    ``content`` en ``target`` (caso ok) o lanza una excepción (caso error).
    """

    def __init__(self, content: bytes = b"GRIB-DATA", error: Exception | None = None) -> None:
        self.content = content
        self.error = error
        self.calls: list[dict[str, Any]] = []

    def retrieve(self, dataset: str, request: dict[str, Any], target: str) -> None:
        self.calls.append({"dataset": dataset, "request": request, "target": target})
        if self.error is not None:
            raise self.error
        with open(target, "wb") as fh:
            fh.write(self.content)


@pytest.fixture(autouse=True)
def _no_backoff(monkeypatch: pytest.MonkeyPatch) -> None:
    """Anula el sleep de backoff de ``shared.net.fetch`` para no esperar en los tests."""

    async def _instant(_seconds: float) -> None:
        return None

    monkeypatch.setattr("shared.net.asyncio.sleep", _instant)


@pytest.fixture
def sem() -> asyncio.Semaphore:
    return asyncio.Semaphore(2)


# --- Datos de muestra -----------------------------------------------------------


@pytest.fixture
def gfs_idx_text() -> str:
    """`.idx` de muestra: offsets crecientes, formato real ``n:offset:date:var:level:...``."""
    return (
        "1:0:d=2024010100:HGT:500 mb:anl:\n"
        "2:1000:d=2024010100:TMP:500 mb:anl:\n"
        "3:2500:d=2024010100:RH:500 mb:anl:\n"
        "4:4000:d=2024010100:UGRD:500 mb:anl:\n"
        "\n"  # línea en blanco a descartar
        "mal formada\n"  # < 5 campos: descartar
    )


@pytest.fixture
def gpm_listing_late() -> list[str]:
    """Listado PPS de muestra (nrt-late) con el nombre que matchea el patrón real."""
    return [
        "3B-HHR-L.MS.MRG.3IMERG.20240101-S000000-E002959.0000.V07C.zip",
        "3B-DAY-L.GIS.IMERG.20240101.V07C.zip",
        "subdir/",
    ]
