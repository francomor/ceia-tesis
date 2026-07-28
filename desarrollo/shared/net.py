"""Async HTTP helper built on curl_cffi: a single ``fetch`` with retries and an
optional proxy chain, plus proxy-file loading.

``fetch`` unifies the two original ``_fetch`` implementations: pass ``headers`` for
HTTP Range requests (GFS byte-range subset) and/or ``proxy_chain`` to fail over
across proxies (GPM geo-block workaround). The default ``proxy_chain=(None,)`` is a
plain direct connection.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from curl_cffi import AsyncSession, Response


async def fetch(
    session: AsyncSession[Response],
    url: str,
    headers: dict[str, str] | None = None,
    proxy_chain: tuple[str | None, ...] = (None,),
    retries: int = 3,
) -> Response | None:
    """GET ``url`` failing over across ``proxy_chain``. Returns the Response, or None on 404.

    Each proxy gets a single fast attempt (a dead proxy must not block the slot);
    only the final entry (typically a direct connection) is retried with exponential
    backoff.
    """
    last_error: Exception | None = None
    last = len(proxy_chain) - 1
    for i, proxy in enumerate(proxy_chain):
        kwargs: dict[str, Any] = {"timeout": 120}
        if headers:
            kwargs["headers"] = headers
        if proxy:
            kwargs["proxies"] = {"http": proxy, "https": proxy}
        attempts = retries if i == last else 1
        for attempt in range(attempts):
            try:
                r = await session.get(url, **kwargs)
                if r.status_code == 404:
                    return None
                if r.status_code in (200, 206):
                    return r
                last_error = RuntimeError(f"HTTP {r.status_code}")
            except Exception as exc:  # noqa: BLE001 - retry network/proxy errors
                last_error = exc
            if attempt < attempts - 1:
                await asyncio.sleep(2**attempt)
    if last_error:
        raise last_error
    return None


def load_proxies(path: Path) -> list[str]:
    """Read a proxy file: one ``scheme://ip:port`` per line; ignore blanks and # comments."""
    proxies: list[str] = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            proxies.append(line)
    return proxies


def proxy_chain(proxies: list[str], index: int) -> tuple[str | None, ...]:
    """Proxies to try for a unit: rotate by index, then fall back to a direct connection."""
    if not proxies:
        return (None,)
    n = len(proxies)
    chain: list[str | None] = [proxies[(index + i) % n] for i in range(n)]
    chain.append(None)  # direct connection as last resort
    return tuple(chain)
