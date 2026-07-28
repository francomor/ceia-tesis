"""Cobertura temporal de las fuentes crudas a partir de los NOMBRES de archivo.

No abre los datos: parsea la fecha (o el año, para tmax) embebida en el nombre, deduplica
(GFS escribe varios archivos por fecha) y reporta, por fuente, la fecha de inicio, la fecha
de fin, cuántas unidades hay y cuáles **faltan** entre el inicio y el fin (huecos).

Granularidad por fuente:
- ``sst`` / ``gpm`` / ``gfs``: **diaria**, ``YYYYMMDD`` en el nombre.
- ``tmax``: **anual**, ``YYYY`` en el nombre (CPC publica un archivo por año).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

import pandas as pd

from . import config

# Cada fuente: dir crudo, regex con un grupo de captura (la fecha/año) y granularidad.
# El grupo 1 captura la fecha/año. (SST baja la versión preliminar como fallback de los días
# recientes pero la guarda bajo el nombre final ``...{date}.nc``, así que en disco la fecha
# siempre queda seguida de ``.``.)
SOURCES: dict[str, dict[str, Any]] = {
    "sst": {"dir": config.RAW["sst"], "regex": r"\.(\d{8})\.", "freq": "D"},
    "gpm": {"dir": config.RAW["gpm"], "regex": r"\.(\d{8})\.", "freq": "D"},
    "gfs": {"dir": config.RAW["gfs"], "regex": r"gfs\.(\d{8})\.", "freq": "D"},
    # HR: subconjunto de GFS, solo los análisis de RH@1000 (config sfc-rh; el regex matchea
    # también el nombre viejo sfc-rh-tmax). Es la cobertura específica de HR_AVE_Tm5.
    "hr": {"dir": config.RAW["gfs"], "regex": r"gfs\.(\d{8})\.t\d+z\.sfc-rh.*\.anl", "freq": "D"},
    "tmax": {"dir": config.RAW["tmax"], "regex": r"tmax\.(\d{4})\.", "freq": "Y"},
}


@dataclass
class Coverage:
    """Resultado de cobertura de una fuente."""

    source: str
    freq: str  # "D" diaria | "Y" anual
    present: list[pd.Timestamp] = field(default_factory=list)  # unidades presentes, ordenadas
    missing: list[pd.Timestamp] = field(default_factory=list)  # huecos entre inicio y fin

    @property
    def inicio(self) -> pd.Timestamp | None:
        return self.present[0] if self.present else None

    @property
    def fin(self) -> pd.Timestamp | None:
        return self.present[-1] if self.present else None


def _full_range(lo: pd.Timestamp, hi: pd.Timestamp, freq: str) -> pd.DatetimeIndex:
    """Rango completo esperado entre lo..hi (inclusive) según la granularidad."""
    return pd.date_range(lo, hi, freq="YS" if freq == "Y" else "D")


def _parse_present(source: str) -> list[pd.Timestamp]:
    """Fechas presentes (únicas, ordenadas) leyendo solo los nombres de archivo."""
    spec = SOURCES[source]
    pat = re.compile(spec["regex"])
    keys: set[pd.Timestamp] = set()
    for f in spec["dir"].glob("*"):
        m = pat.search(f.name)
        if not m:
            continue
        token = m.group(1)
        ts = (
            pd.Timestamp(int(token), 1, 1)
            if spec["freq"] == "Y"
            else pd.to_datetime(token, format="%Y%m%d")
        )
        keys.add(ts)
    return sorted(keys)


def scan(source: str) -> Coverage:
    """Cobertura de una fuente: presentes + huecos (no abre los archivos)."""
    if source not in SOURCES:
        raise KeyError(f"fuente desconocida: {source!r} (válidas: {', '.join(SOURCES)})")
    freq = SOURCES[source]["freq"]
    present = _parse_present(source)
    cov = Coverage(source=source, freq=freq, present=present)
    if present:
        full = _full_range(present[0], present[-1], freq)
        have = set(present)
        cov.missing = [d for d in full if d not in have]
    return cov


def _fmt(ts: pd.Timestamp | None, freq: str) -> str | None:
    if ts is None:
        return None
    return str(ts.year) if freq == "Y" else ts.date().isoformat()


def coverage_table(sources: list[str] | None = None) -> pd.DataFrame:
    """Tabla resumen: una fila por fuente con inicio, fin, presentes y faltantes.

    >>> coverage_table()            # las 4 fuentes
    >>> coverage_table(["gpm"])     # una sola
    """
    names = sources or list(SOURCES)
    rows = []
    for s in names:
        cov = scan(s)
        rows.append(
            {
                "fuente": s,
                "granularidad": "anual" if cov.freq == "Y" else "diaria",
                "inicio": _fmt(cov.inicio, cov.freq),
                "fin": _fmt(cov.fin, cov.freq),
                "presentes": len(cov.present),
                "faltantes": len(cov.missing),
            }
        )
    return pd.DataFrame(rows).set_index("fuente")


def missing_dates(source: str) -> list[str]:
    """Lista de fechas (o años, para tmax) faltantes entre el inicio y el fin de la fuente."""
    cov = scan(source)
    fmt = "%Y" if cov.freq == "Y" else "%Y-%m-%d"
    return [d.strftime(fmt) for d in cov.missing]


def missing_ranges(source: str) -> list[tuple[str, str, int]]:
    """Huecos agrupados en tramos consecutivos: ``(inicio, fin, cantidad)``.

    Mucho más legible que la lista cruda cuando faltan cientos de días seguidos (p. ej. GPM).
    """
    cov = scan(source)
    if not cov.missing:
        return []
    step = pd.DateOffset(years=1) if cov.freq == "Y" else pd.Timedelta(days=1)
    fmt = "%Y" if cov.freq == "Y" else "%Y-%m-%d"
    runs: list[tuple[str, str, int]] = []
    start = prev = cov.missing[0]
    n = 1
    for d in cov.missing[1:]:
        if d == prev + step:
            prev, n = d, n + 1
        else:
            runs.append((start.strftime(fmt), prev.strftime(fmt), n))
            start = prev = d
            n = 1
    runs.append((start.strftime(fmt), prev.strftime(fmt), n))
    return runs


def print_report(sources: list[str] | None = None) -> None:
    """Imprime la tabla de cobertura y, debajo, los huecos por fuente agrupados en tramos."""
    names = sources or list(SOURCES)
    print(coverage_table(names).to_string())
    for s in names:
        ranges = missing_ranges(s)
        if not ranges:
            print(f"\n{s}: sin huecos ✓")
            continue
        total = sum(n for _, _, n in ranges)
        print(f"\n{s}: {total} faltantes en {len(ranges)} tramo(s):")
        for a, b, n in ranges:
            print(f"  {a}" if a == b else f"  {a} → {b}  ({n})")
