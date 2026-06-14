"""Tests de shared.net (fetch con retry/proxy/Range, proxy_chain, load_proxies)."""

from __future__ import annotations

import pytest

from shared import net

from conftest import FakeResponse, FakeSession


async def test_fetch_returns_response_on_200():
    sess = FakeSession({"http://x/a": FakeResponse(200, content=b"ok")})
    r = await net.fetch(sess, "http://x/a")
    assert r is not None and r.content == b"ok"


async def test_fetch_returns_response_on_206():
    sess = FakeSession({"http://x/a": FakeResponse(206, content=b"chunk")})
    r = await net.fetch(sess, "http://x/a")
    assert r is not None and r.status_code == 206


async def test_fetch_returns_none_on_404():
    sess = FakeSession({"http://x/a": FakeResponse(404)})
    assert await net.fetch(sess, "http://x/a") is None


async def test_fetch_retries_then_succeeds():
    # Primero excepción, luego 200 (mismo URL, lista consumida en orden).
    sess = FakeSession({"http://x/a": [RuntimeError("net"), FakeResponse(200, content=b"ok")]})
    r = await net.fetch(sess, "http://x/a", retries=3)
    assert r is not None and r.content == b"ok"
    assert len(sess.calls) == 2


async def test_fetch_raises_after_exhausting_retries():
    sess = FakeSession({"http://x/a": RuntimeError("siempre falla")})
    with pytest.raises(RuntimeError, match="siempre falla"):
        await net.fetch(sess, "http://x/a", retries=2)
    assert len(sess.calls) == 2


async def test_fetch_passes_range_header():
    sess = FakeSession({"http://x/a": FakeResponse(206, content=b"c")})
    await net.fetch(sess, "http://x/a", headers={"Range": "bytes=0-99"})
    _, kwargs = sess.calls[0]
    assert kwargs["headers"] == {"Range": "bytes=0-99"}


async def test_fetch_passes_proxy():
    sess = FakeSession({"http://x/a": FakeResponse(200, content=b"c")})
    await net.fetch(sess, "http://x/a", proxy_chain=("http://p:8080",))
    _, kwargs = sess.calls[0]
    assert kwargs["proxies"] == {"http": "http://p:8080", "https": "http://p:8080"}


def test_proxy_chain_empty():
    assert net.proxy_chain([], 0) == (None,)


def test_proxy_chain_rotates_and_appends_direct():
    chain = net.proxy_chain(["a", "b", "c"], 1)
    assert chain == ("b", "c", "a", None)


def test_load_proxies_filters_blanks_and_comments(tmp_path):
    f = tmp_path / "proxies.txt"
    f.write_text("# comentario\n\nhttp://a:1\n  http://b:2  \n# otro\n")
    assert net.load_proxies(f) == ["http://a:1", "http://b:2"]
