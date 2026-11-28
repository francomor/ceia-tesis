# CLAUDE.md

Guía para trabajar en `presentacion_final/`: presentación de la defensa pública del Trabajo Final (diciembre de 2026) del sistema PRONOSEQ. Idioma: **español argentino**, registro formal.

**La memoria manda.** Todo el contenido sale de `../memoria/Chapters/` (corrida del 12/09/2026). No usar cifras de `../memoria/CLAUDE.md` ni de `../memoria/informe_de_avance_notas.txt`: están desactualizadas.

## Entregables

| Qué | Dónde |
|---|---|
| Mazo (25 diapositivas + 1 de anexo) | Artifact Slides «Defensa PRONOSEQ»: https://claude.ai/artifact/MC5JN4LSF3Pk168E7gtAQR |
| Guion hablado, guion del video, preguntas del jurado, lista de ensayo | Doc de Claude: https://claude.ai/artifact/FfGR59a2gXH8RLR6dvKuM5 |
| Video de demostración (3 min 1 s) | Artifact Motion «Video de demostración PRONOSEQ»: https://claude.ai/artifact/4oqoZao33M8WubZRtLJiKr (16 escenas con los clips de `videos_pantalla/`, subtítulos y música propia; se exporta a MP4 desde la página) |

Las diapositivas no llevan notas del orador (`<aside>`): el autor pidió quitarlas el 2026-11-24. El texto hablado vive solo en el Doc.

## Estructura

```
deck/project/deck.json        # índice: orden, secciones, tipografía
deck/project/deck.css         # estilos compartidos (paleta, tamaños, cajas, tablas)
deck/project/slides/sNN.html  # una diapositiva por archivo (s01..s25), un <section> cada una
deck/project/slides/r4.html   # anexo (XGBoost frente al bosque aleatorio), pie «Anexo» en vez de número
figuras_presentacion.py       # genera los gráficos de resultados
assets/figuras/               # PNG de resultados (roc, confiabilidad, hindcast, errores_mes, importancia)
assets/figuras/_cap4/         # salida intermedia de figuras_cap4.py (tablas JSON + PDF); no se usa en el mazo
assets/logos/  assets/mapas/  assets/capturas/
presentaciones_catedra/       # pautas de la cátedra (Clase 5, técnicas para exponer, cómo armar el video). Solo lectura
video_ejemplos/               # videos de demostración CEIA 2025 (Conchari, Radhak, Salinas). Solo lectura
presentaciones_de_ejemplo/    # defensas CEIA 2025. Solo lectura
Uba_fiuba_ingenieria_logo.png # logo FIUBA usado en todas las diapositivas
```

## Cómo se edita y publica el mazo

1. Editar el archivo de la diapositiva (o `deck.css`) con Edit.
2. Publicar solo los archivos cambiados con la herramienta Artifact: `url` = el del mazo, `root` = `presentacion_final/deck`, `file_path` = un archivo cambiado, `files` = los demás.
3. `deck.json` se reenvía solo si cambia el orden, se agrega o quita una diapositiva, o cambian secciones o tipografías.

Las imágenes son assets subidos al Artifact y se referencian como `/_blob/<id>`. Si se regenera una figura hay que subirla de nuevo (`asset: true`) y reemplazar el id en la diapositiva. Ids actuales: ver los `src` en `deck/project/slides/`.

`<x-icon name>` solo acepta estos nombres exactos (cualquier otro se ve roto): Activity, Book, Chart, Chat, Check, CheckCircle, Clock, Cloud, Code, Database, Globe, GraduationCap, Home, Key, Lightbulb, Lightning, Link, Lock, PaperPlane, Play, Search, Settings, Star, ThumbsUp, Tool, Trust, Users, Verified, Warning, Wrench.

Formato de diapositiva: lienzo fijo de 1920×1080, HTML y CSS comunes, sin scripts. Antes de usar algo fuera de lo que ya hay en `deck.css`, leer `artifact-type/reference/format.md` del Artifact (lista lo que Slides descarta: `z-index`, `float`, `grid-template-areas`, etc.).

## Figuras de resultados

```bash
# desde la raíz del repo
desarrollo/.venv/bin/python presentacion_final/figuras_presentacion.py
```

Importa `../desarrollo/notebooks/figuras_cap4.py` y le redirige `FIG` a `assets/figuras/_cap4/`, así **no pisa** `../memoria/Figures/`. Después dibuja los PNG con estilo de diapositiva (sans, 25 a 27 pt, coma decimal). Tamaños fijos: `MEDIA` 8×6 in y `ANCHA` 16,4×6,2 in. Paleta por estación igual a la de la memoria: NDJF `#2E5FA3`, MAMJ `#D9772E`, JASO `#1F9E6E`.

## Previsualización local

Chrome headless sobre una página armada con `deck.css` + la diapositiva, reemplazando `/_blob/<id>` por la ruta local del asset. Necesita `--user-data-dir` propio y el sandbox de Bash desactivado; sin ese perfil no escribe la captura. `x-shape` y `x-icon` no se dibujan igual que en Slides: es una aproximación para detectar desbordes y saltos de línea.

## Reglas de formato (cátedra, Clase 5, más notas del autor)

- 25 diapositivas como máximo; la de anexo va aparte y sin número.
- Una sola tipografía (Inter). Cuerpo 48 px (= 24 pt), rótulos de diagramas, tablas y epígrafes 40 px (= 20 pt), pie 28 px. Las tablas de respaldo usan 32 px.
- Máximo 6 líneas por diapositiva, bullets cortos y de largo parejo, sin párrafos.
- Títulos en minúscula tipo oración, específicos, un solo título por diapositiva.
- Numeración «n / 25» y logo FIUBA en la misma posición en todas.
- Paleta: azul `#003D7A`, naranja `#FF8C42` (solo en formas; para texto naranja usar `#B4540F`), tinta `#1F2D3D`, fondo `#FBFCFE`.
- Sin código, sin emojis, sin tablas pegadas de LaTeX. Figuras del mismo tamaño y estilo, simétricas.
- Portada: logos, título, carrera, autor, directora y los tres jurados sin filiación.
- Usar bien el espacio: la clase `.fill` reparte el contenido en el alto disponible.
- No usar el design system «Explorer Pay» de la organización.

## Reglas de contenido

- No mencionar ERA5, la comparación con el SMN, accuracy, el AUC 0,95 del script R, ni los pesos del criterio de umbral.
- No mostrar el AUC global 0,875: la memoria informa por estación.
- Verano: «no separa los días con evento de los días sin evento». Nunca «no agrega nada frente a la climatología» (el BSS de NDJF es 0,130).
- Estaciones con su sigla y los meses (NDJF nov a feb, MAMJ mar a jun, JASO jul a oct). «Verano» solo para NDJF.
- La sequía previa es una variable de entrada, no un filtro: el índice se calcula todos los días.
- El flujo diario termina en publicar el modelo; la probabilidad la calcula el servicio web.
- La interfaz no tiene selector de fecha ni de horizonte y da la misma probabilidad en todo el recuadro.
- El antecedente INTA-UNLPam se nombra como investigación en curso, sin hablar de su publicación.
- No usar figuras ni cifras de `../docs/` (convenio en borrador, cifras sin fuente).
- Toda prosa nueva pasa por el skill `humanizer`: sin rayas largas, sin tríadas forzadas, oraciones cortas para decir en voz alta.

## Video de demostración

El guion vigente está en el Doc (sección «Guion del video») y la diapositiva 22 anuncia lo mismo; si cambia uno, cambiar el otro. Criterios fijados el 2026-11-23 a partir de la presentación de la cátedra y de los tres videos de ejemplo:

- **Sin diapositivas** (pedido del autor, 2026-11-28): la única es la portada. Todo lo demás es captura real del sistema (terminal del flujo, carpetas de datos, pytest, `/docs` de la API, interfaz), como en los tres videos de ejemplo. El problema y los resultados quedan para la exposición.
- Estructura de la cátedra: portada 5 s, introducción 40 s, desarrollo 60 s, demostración 60 s, créditos 15 s. El guion usa 3:10 en 13 escenas; duración final entre 3:00 y 3:30.
- Tiene que entenderse sin voz: en la defensa se pasa sin sonido y queda publicado en la web del posgrado.
- Subtítulos con un solo formato, abajo y centrados, oraciones completas de 8 a 14 palabras. Rótulo de sección aparte, arriba a la izquierda.
- Grabar en 1080p con el navegador limpio y ampliado; acelerar las esperas con rótulo «×8»; placas de al menos 6 s.
- Música de fondo baja (media −28 a −32 dB, picos bajo −6 dB) y créditos de música e imágenes.
- Herramientas sugeridas por la cátedra: OBS Studio, Clipchamp, Pixabay y Pexels.
- No resaltar la línea «AUC test 0.875» del registro de Metaflow.

## Verificación antes de dar un cambio por terminado

- Cada cifra nueva se busca con `grep` en `../memoria/Chapters/Chapter{1..5}.tex` (en LaTeX los miles van como `16\,312`).
- Buscar términos vetados y rayas: `grep -il "era5\|accuracy\|0,875\|SMN" deck/project/slides/*.html` y `grep -c "—\|–"`.
- El guion completo ronda las 2 750 palabras (unos 21 min leído, 24 con pausas). Si crece, recontar.
- Renderizar las diapositivas tocadas y mirar la imagen.

## Pendientes del autor

- Grabar el video e insertarlo en la diapositiva 22.
- Probar la descarga a PowerPoint y PDF en la computadora de la defensa.
