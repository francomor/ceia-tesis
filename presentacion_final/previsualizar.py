"""Previsualización local aproximada de diapositivas del mazo (Chrome headless).

Arma una página por diapositiva con deck.css y reemplaza /_blob/<id> por el
archivo local. No reproduce x-shape ni x-icon como Slides: sirve para ver
desbordes, saltos de línea y alineación.

Uso:  python3 presentacion_final/previsualizar.py CARPETA_SALIDA s13 s14 ...
"""

import json
import pathlib
import re
import subprocess
import sys

D = pathlib.Path(__file__).resolve().parent
A = D / "assets"
BLOB = {
    "3d4a4b92f006b54b649b66174d663399": D / "Uba_fiuba_ingenieria_logo.png",
    "f7290bba21657644c162f43ee1c4289a": A / "logos/inta.png",
    "3f6a492502d11be57f5464d65899f6aa": A / "logos/unlpam/Logo_UNLPam.png",
    "ac477fce079327f2b30a0fbb6cb7d3e2": A / "figuras/roc.png",
    "51a4fa2746261a962d12ffc431a80cb1": A / "figuras/confiabilidad.png",
    "9ab17ceec9e327117fe517fa4ad94d2e": A / "figuras/hindcast.png",
    "45147ecfe602272a79d6e4021ae60f40": A / "figuras/errores_mes.png",
    "3860d04b6b3c5fd82d582356058d96aa": A / "figuras/importancia.png",
    "76bc89b8d7147ca3f8bc889427a5a8d3": A / "mapas/area_pico.png",
    "d6a271494bd42acd38000955c9009b16": A / "mapas/zonas_sst.png",
    "b7efc3bab9bfc7a2a0b3bd8dffe8ccb6": A / "mapas/sectores_bloqueo.png",
    "ebac66f754b0891d76f23fd795f2f479": A / "capturas/interfaz_mapa.png",
    "2b6f106bec5560d34fb89fd689add728": A / "capturas/interfaz_panel.png",
}
BASE = """* { margin: 0 } body { font: 32px/1.2 sans-serif }
body > section { width: 1920px !important; height: 1080px !important; overflow: hidden !important; box-sizing: border-box !important; position: relative; isolation: isolate }
aside { display: none !important }
p, li, h1, h2, h3, td, th { overflow-wrap: break-word; text-wrap: pretty }
table { width: 100%; border-collapse: separate; border-spacing: 0; border: solid #0003; border-width: 2px 0 0 2px }
th, td { padding: .35em .6em; text-align: left; border: solid #0003; border-width: 0 2px 2px 0 }
x-shape, x-icon { display: block }
x-icon { border: 3px solid currentColor; border-radius: 50%; box-sizing: border-box }
"""
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
FUENTE = "https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap"

out = pathlib.Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)
ids = sys.argv[2:] or json.loads((D / "deck/project/deck.json").read_text())["order"]
css = (D / "deck/project/deck.css").read_text()
for sid in ids:
    h = (D / f"deck/project/slides/{sid}.html").read_text()
    h = re.sub(r"/_blob/([0-9a-f]{32})", lambda m: BLOB[m.group(1)].as_uri(), h)
    page = out / f"{sid}.html"
    page.write_text(
        f"<!doctype html><meta charset=utf-8><link rel=stylesheet href='{FUENTE}'>"
        f"<style>{BASE}{css}</style><body>{h}</body>"
    )
    subprocess.run(
        [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={out / 'perfil'}",
         "--window-size=1920,1080", "--virtual-time-budget=4000", f"--screenshot={out / (sid + '.png')}", page.as_uri()],
        check=False, capture_output=True,
    )
    print(out / f"{sid}.png")
