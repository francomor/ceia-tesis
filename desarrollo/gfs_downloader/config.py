"""Reference dictionaries and download configurations for GFS 0.25 degree.

Data comes from the real .idx indexes of the noaa-gfs-bdp-pds bucket (analysis has
32 variables; forecast adds 61 more). The CLI only exposes the CONFIGS entries;
VARIABLES and VAR_LEVELS are reference material for extending it.

Variable descriptions are kept in Spanish on purpose: they are domain content that
may be surfaced to the user.
"""

# --- Full GFS 0.25 degree variable dictionary (code -> description) ---
# Codes listed in FORECAST_ONLY do not exist in the analysis file (.anl).
VARIABLES: dict[str, str] = {
    # Common to analysis and forecast (32)
    "PRMSL": "Presión reducida al nivel medio del mar",
    "PRES": "Presión",
    "MSLET": "Presión a nivel del mar (reducción modelo Eta)",
    "HGT": "Altura geopotencial",
    "TMP": "Temperatura",
    "POT": "Temperatura potencial",
    "RH": "Humedad relativa",
    "SPFH": "Humedad específica",
    "PWAT": "Agua precipitable",
    "CWAT": "Agua de nube",
    "UGRD": "Componente U del viento",
    "VGRD": "Componente V del viento",
    "VVEL": "Velocidad vertical (presión)",
    "DZDT": "Velocidad vertical (geométrica)",
    "ABSV": "Vorticidad absoluta",
    "VWSH": "Cizalladura vertical del viento",
    "CAPE": "Energía potencial convectiva disponible",
    "CIN": "Inhibición convectiva",
    "LFTX": "Índice de elevación en superficie",
    "4LFTX": "Mejor índice de elevación (4 capas)",
    "PRATE": "Tasa de precipitación",
    "O3MR": "Razón de mezcla de ozono",
    "TOZNE": "Ozono total",
    "CLMR": "Razón de mezcla de agua de nube",
    "ICMR": "Razón de mezcla de hielo",
    "RWMR": "Razón de mezcla de lluvia",
    "SNMR": "Razón de mezcla de nieve",
    "GRLE": "Graupel",
    "ICETMP": "Temperatura del hielo",
    "ICAHT": "Altitud de engelamiento",
    "SOTYP": "Tipo de suelo",
    "VEG": "Vegetación",
    # Forecast only (61)
    "APCP": "Precipitación total acumulada",
    "ACPCP": "Precipitación convectiva acumulada",
    "CPRAT": "Tasa de precipitación convectiva",
    "WATR": "Escorrentía de agua",
    "TMAX": "Temperatura máxima",
    "TMIN": "Temperatura mínima",
    "DPT": "Temperatura de punto de rocío",
    "APTMP": "Temperatura aparente",
    "GUST": "Velocidad de ráfaga de viento",
    "TSOIL": "Temperatura del suelo",
    "SOILW": "Contenido volumétrico de humedad del suelo",
    "SOILL": "Humedad volumétrica líquida del suelo (no congelada)",
    "WILT": "Punto de marchitez",
    "FLDCP": "Capacidad de campo",
    "CNWAT": "Agua superficial en el dosel vegetal",
    "WEASD": "Equivalente en agua de la nieve acumulada",
    "SNOD": "Espesor de nieve",
    "PEVPR": "Tasa de evaporación potencial",
    "GFLUX": "Flujo de calor del suelo",
    "LHTFL": "Flujo neto de calor latente",
    "SHTFL": "Flujo neto de calor sensible",
    "DLWRF": "Flujo de radiación de onda larga descendente",
    "ULWRF": "Flujo de radiación de onda larga ascendente",
    "DSWRF": "Flujo de radiación de onda corta descendente",
    "USWRF": "Flujo de radiación de onda corta ascendente",
    "ALBDO": "Albedo",
    "SUNSD": "Duración de la insolación",
    "UFLX": "Flujo de momento, componente U",
    "VFLX": "Flujo de momento, componente V",
    "U-GWD": "Flujo zonal de estrés por ondas de gravedad",
    "V-GWD": "Flujo meridional de estrés por ondas de gravedad",
    "FRICV": "Velocidad de fricción",
    "SFCR": "Rugosidad de superficie",
    "HPBL": "Altura de la capa límite planetaria",
    "HLCY": "Helicidad relativa a la tormenta",
    "USTM": "Componente U del movimiento de tormenta",
    "VSTM": "Componente V del movimiento de tormenta",
    "VIS": "Visibilidad",
    "VRATE": "Tasa de ventilación",
    "TCDC": "Cobertura nubosa total",
    "HCDC": "Cobertura nubosa alta",
    "MCDC": "Cobertura nubosa media",
    "LCDC": "Cobertura nubosa baja",
    "CWORK": "Función de trabajo de nube",
    "REFC": "Reflectividad compuesta",
    "REFD": "Reflectividad",
    "CRAIN": "Lluvia categórica",
    "CFRZR": "Lluvia engelante categórica",
    "CICEP": "Cinarra/hielo categórico",
    "CSNOW": "Nieve categórica",
    "CPOFP": "Porcentaje de precipitación congelada",
    "HINDEX": "Índice de Haines",
    "PLPL": "Presión del nivel de la parcela elevada",
    "LAND": "Cobertura de tierra (1=tierra, 0=mar)",
    "ICEC": "Cobertura de hielo",
    "ICETK": "Espesor de hielo",
    "ICEG": "Tasa de crecimiento de hielo",
}

# Variables that only exist in forecast files (.fNNN), not in the analysis.
# fmt: off
FORECAST_ONLY: frozenset[str] = frozenset({
    "APCP", "ACPCP", "CPRAT", "WATR", "TMAX", "TMIN", "DPT", "APTMP", "GUST",
    "TSOIL", "SOILW", "SOILL", "WILT", "FLDCP", "CNWAT", "WEASD", "SNOD",
    "PEVPR", "GFLUX", "LHTFL", "SHTFL", "DLWRF", "ULWRF", "DSWRF", "USWRF",
    "ALBDO", "SUNSD", "UFLX", "VFLX", "U-GWD", "V-GWD", "FRICV", "SFCR",
    "HPBL", "HLCY", "USTM", "VSTM", "VIS", "VRATE", "TCDC", "HCDC", "MCDC",
    "LCDC", "CWORK", "REFC", "REFD", "CRAIN", "CFRZR", "CICEP", "CSNOW",
    "CPOFP", "HINDEX", "PLPL", "LAND", "ICEC", "ICETK", "ICEG",
})
# fmt: on

# Standard isobaric levels available in GFS 0.25 degree (reference).
# fmt: off
PRESSURE_LEVELS: tuple[str, ...] = (
    "1000 mb", "975 mb", "950 mb", "925 mb", "900 mb", "850 mb", "800 mb",
    "750 mb", "700 mb", "650 mb", "600 mb", "550 mb", "500 mb", "450 mb",
    "400 mb", "350 mb", "300 mb", "250 mb", "200 mb", "150 mb", "100 mb",
    "70 mb", "50 mb", "40 mb", "30 mb", "20 mb", "15 mb", "10 mb",
    "7 mb", "5 mb", "3 mb", "2 mb", "1 mb",
)
# fmt: on


# --- Configurations exposed by the CLI ---
# Each component: (variable, level, source). source is "anl" or "forecast".
CONFIGS: dict[str, list[dict[str, str]]] = {
    "500-tmp-rh": [
        {"var": "TMP", "level": "500 mb", "source": "anl"},
        {"var": "RH", "level": "500 mb", "source": "anl"},
    ],
    "500-hgt": [
        {"var": "HGT", "level": "500 mb", "source": "anl"},
    ],
    # RH@1000 hPa (surface humidity) -> feeds HR_AVE_Tm5 in the dataset builder. The GFS
    # forecast TMAX is NOT downloaded: the observed TMAX comes from CPC (tmax-download),
    # so the GFS forecast max was unused (removed 2026-06-26).
    "sfc-rh": [
        {"var": "RH", "level": "1000 mb", "source": "anl"},
    ],
}

# User-facing descriptions (Spanish).
CONFIG_DESC: dict[str, str] = {
    "500-tmp-rh": "Temperatura y humedad relativa a 500 hPa",
    "500-hgt": "Altura geopotencial a 500 hPa (bloqueos atmosféricos)",
    "sfc-rh": "Humedad relativa a 1000 mb (análisis; fuente de HR_AVE_Tm5)",
}

# --- Defaults ---
S3_BASE = "https://noaa-gfs-bdp-pds.s3.amazonaws.com"
MIN_DATE = "20210101"  # S3 historical limit
ATMOS_SINCE = "20210323"  # since this date files live under /atmos (GFS v16)
DEFAULT_CYCLES = ("00",)
# For components with source="forecast"; none of the current CONFIGS use it (the GFS
# forecast TMAX was removed 2026-06-26).
DEFAULT_FHOURS = ("f006",)
DEFAULT_CONCURRENCY = 8
DEFAULT_OUT = "data/gfs"
