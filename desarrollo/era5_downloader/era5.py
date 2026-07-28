"""Core: per-month ERA5 z500 request building and download via the CDS API."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import shared

from . import config


@dataclass(frozen=True)
class Unit:
    """A download unit: one monthly GRIB file of ERA5 z500."""

    year: int
    month: int

    @property
    def out_name(self) -> str:
        return f"era5.{self.year}{self.month:02d}.z500.grib2"

    @property
    def dataset(self) -> str:
        return config.DATASET

    def request(self) -> dict[str, Any]:
        """Build the CDS request for this month (all 31 days; CDS ignores invalid ones)."""
        return {
            "product_type": ["reanalysis"],
            "variable": [config.VARIABLE],
            "year": [str(self.year)],
            "month": [f"{self.month:02d}"],
            "day": [f"{d:02d}" for d in range(1, 32)],
            "time": [config.ERA5_TIME],
            "pressure_level": [config.PRESSURE_LEVEL],
            "area": list(config.ERA5_AREA),
            "data_format": config.DATA_FORMAT,
            "download_format": config.DOWNLOAD_FORMAT,
        }


def check_credentials() -> str | None:
    """Return None if CDS credentials exist, else an actionable Spanish message."""
    if config.credentials_present():
        return None
    return (
        "[red]Faltan credenciales del CDS.[/] Para descargar ERA5:\n"
        "  1. Creá una cuenta gratis en https://cds.climate.copernicus.eu\n"
        "  2. Aceptá los términos de uso del dataset "
        f"'{config.DATASET}' (una vez, desde la web).\n"
        "  3. Copiá tu token al archivo ~/.cdsapirc con el formato:\n"
        "       url: https://cds.climate.copernicus.eu/api\n"
        "       key: <tu-token>\n"
        "  (alternativa: exportá las variables CDSAPI_URL y CDSAPI_KEY)."
    )


async def download_unit(
    client: Any,
    sem: asyncio.Semaphore,
    unit: Unit,
    out_dir: Path,
    force: bool = False,
) -> shared.Result:
    dest = out_dir / unit.out_name
    if not force and shared.exists_nonempty(dest):
        return shared.Result(unit.out_name, "skipped", detail="ya existe (--force para refrescar)")

    async with sem:
        # cdsapi writes the file itself, so it can't use shared.atomic_write; the
        # .part temp + replace pattern is the equivalent atomic guard (incl. the
        # parent mkdir that atomic_write would otherwise handle).
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(".grib2.part")
        try:
            await asyncio.to_thread(client.retrieve, unit.dataset, unit.request(), str(tmp))
        except Exception as exc:  # noqa: BLE001
            return shared.Result(unit.out_name, "error", detail=str(exc))

    tmp.replace(dest)
    return shared.Result(unit.out_name, "ok", size=dest.stat().st_size)
