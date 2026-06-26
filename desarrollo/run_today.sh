#!/usr/bin/env bash
# Descarga datos recientes con todos los CLIs de descarga (default: últimos 7 días).
#
# - GFS, GPM y SST: se piden los últimos N días hasta hoy (los más recientes pueden no
#   estar publicados aún por latencia; el CLI los marca "no disponible"/usa preliminar
#   y sigue).
# - Índices climáticos (MJO/ENSO/AAO/AO/NAO/PNA): son series completas en un único
#   archivo; se refrescan enteros con --force.
#
# NOTA: era5-download NO va en este batch. Es backfill histórico de período fijo
#   (1980-2020), una corrida única (no diaria); se ejecuta a mano por separado:
#     uv run era5-download --start-year 1980 --end-year 2020
#
# Uso:  ./run_today.sh         (últimos 7 días)
#       DIAS=14 ./run_today.sh  (otros N días)
set -euo pipefail
cd "$(dirname "$0")"

DIAS="${DIAS:-7}"
echo "==> Descargando datos de los últimos $DIAS días"

echo "==> GFS 0.25° (predictores: z500 bloqueos, T/RH@500, RH@1000 para HR)"
uv run gfs-download --days "$DIAS" --config all   # 'all' incluye sfc-rh (RH@1000 -> HR_AVE_Tm5)

echo "==> GPM IMERG (precipitación diaria)"
uv run gpm-download --days "$DIAS"

echo "==> SST OISST v2.1"
uv run sst-download --days "$DIAS"

echo "==> CPC tmax (temperatura máxima diaria, año en curso, refresco)"
uv run tmax-download --force

echo "==> Índices climáticos (serie completa, refresco)"
uv run index-download --source all --force

echo "==> Listo (últimos $DIAS días)"
