# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Guía para trabajar en este repositorio. Idioma de trabajo: **español**. Toda la prosa, comentarios, mensajes de commit y contenido del documento se escriben en español argentino, salvo términos técnicos consagrados (Machine Learning, ensamble, dataset, etc.).

## Contexto del proyecto

**Memoria del Trabajo Final** para la **Carrera de Especialización en Inteligencia Artificial (CEIA)** de la FIUBA, materia Taller de Trabajo Final A (TTFA). Es la etapa posterior al plan de proyecto (ya entregado en Gestión de Proyectos; vive en `../plan_trabajo/`). El código del sistema vive en `../desarrollo/` y el material fuente (paper ArgenCon, PDF del cliente, datasets, convenio) en `../docs/`.

**Título:** *Sistema inteligente de pronóstico probabilístico subestacional de eventos de precipitación para el centro de Argentina* (sistema PRONOSEQ).

**Datos confirmados (para `portada.tex` y `memorianueva.tex`):**
- Autor: Ing. Franco Marcelo Morero.
- Directora: Dra. Carolina Salto, LISI -- FI-UNLPam. En la portada va solo `(UNLPam)` (corrección de la cátedra); la pertenencia completa puede ir en el cuerpo del cap. 1.
- Cliente: Ing. Pablo M. Vázquez, INTA EEA Anguil.
- Jurados: **pendientes** (pedir al usuario; no inventar).
- Defensa pública: diciembre de 2026.

**Definición operativa del índice IS15d:** probabilidad de que la precipitación acumulada en los 15 días posteriores al día de emisión (d0+1..d0+15) sea ≥ 30 mm. Se evalúa operativamente tras un período previo de 20 días con acumulado ≤ 5 mm; en el pipeline implementado esa condición (`PPT_LE5_Tm20`) es una **variable predictora, no un filtro del target** (`dataset_builder/DECISIONES.md`, decisión 4). Redactar siempre así; no decir "condicionada" a secas. **Escribir siempre**: el índice se calcula para cualquier día y la sequía previa entra como variable predictora, nunca como filtro de los casos evaluados. Entrenado y validado sobre la media de área de `PICO_BOX` (lon −65,9/−61,9, lat −36,8/−34,1; punto de referencia General Pico 35,66°S 63,76°O), en el **norte** de La Pampa (el PDF del cliente dice "norte", no "noreste"); el INTA extiende la interpretación al centro de Argentina (norte de La Pampa, sur de Córdoba, sur de Santa Fe y oeste de Buenos Aires) por el mapa de correlación SPI. Redactar siempre esa distinción: calibración en Pico, interpretación regional. El modelo predice **todos los días** (la inferencia del nb 10 se hizo con `PPT_LE5_Tm20 = 0`); nunca escribir que "se evalúa en situaciones de sequía".

**Tres líneas de desarrollo del trabajo:**
1. Pipeline automatizado de ingesta y preprocesamiento de datos meteorológicos sobre las fuentes curadas por el INTA (series ~40 años).
2. Desarrollo, entrenamiento y validación del modelo IS15d evaluando familias de algoritmos de aprendizaje automático.
3. Flujo de *MLOps* de reentrenamiento periódico, validación y registro de desempeño.

**Fuera de alcance:** puesta en producción operativa, despliegue nacional, interfaces gráficas/dashboards, otras regiones, otras variables meteorológicas, otros horizontes temporales, mantenimiento posterior a la defensa.

**Fuentes del plan, estado tras verificación (2026-08-30):** CREA (2010) y Reuters (2018) **no son verificables** en la web; las cifras 2008-09 y 2018 se citan vía el documento del cliente (`vazquez2025pronoseq`) y las URLs que este provee (`crea2023sequia`, `reuters2023investing`). BCR 2023 verificada (`bcr2023sequia`, `necco2021sequias`). Castro y Godoy (2024) = Nota Técnica SMN 2024-168, evalúa **solo GFS** (no GEFS) a dos semanas sobre Argentina (`castro2024gfs`). "Garreaud et al. 2021, Subtropical blocking" citado por el cliente **no existe**: usar `rodrigues2017blocking` y `tibaldi1990blocking`. Ver `references.bib` (55 entradas verificadas en Crossref) antes de agregar una referencia nueva.

## Estructura del repositorio

Plantilla oficial de la cátedra: https://github.com/TTFA-TTFB/Plantilla-para-memoria (uso obligatorio).

```
memorianueva.tex           # Documento maestro: preámbulo, resumen, agradecimientos, índices, \include de capítulos y bibliografía
portada.tex                # Portada: título, autor, carrera, director, jurados, lugar y fecha
MastersDoctoralThesis.cls  # Clase LaTeX de la cátedra — NO modificar
references.bib             # Bibliografía BibTeX (biblatex backend=bibtex, style=numeric, sorting=none)
Chapters/                  # Un archivo .tex por capítulo: Chapter1.tex ... Chapter5.tex (+ ChapterTemplate.tex)
Appendices/                # Un archivo .tex por apéndice (AppendixA.tex, AppendixTemplate.tex); se incluyen descomentando en memorianueva.tex
Figures/                   # Figuras finales (.pdf vectorial preferido; .png/.jpg solo para capturas o renders)
memorianueva.pdf           # Salida compilada (no editar a mano)
memorianueva_original.pdf  # PDF original distribuido con la plantilla: guía de estilo de la cátedra (capítulo 2). No editar ni recompilar
Estructuras_Memoria_Tecnica.xlsx  # Estructura OBLIGATORIA de la memoria por carrera (hoja "Inteligencia Artificial" aplica)
Instructivo Overleaf.md    # Guía de la cátedra para compilar en Overleaf
presentaciones/            # Clases y material de la cátedra en PDF (TTFA clases 1 y 2, pautas de informe técnico, uso de letra monoespaciada). Solo lectura; consultar ante dudas de estilo o entregables
documentos_de_ejemplo/     # Memorias de Trabajo Final CEIA ya aprobadas (LSE-FIUBA, 2025) en PDF. Solo lectura; consultar como referencia de estructura, extensión, tono y formato
entregas/                  # PDF de cada entrega (memorianueva_YYYY-MM-DD.pdf), base del comparador Draftable. Guardar antes de recompilar. Ignorado por git (`memoria/.gitignore`), respaldo solo local
informe_de_avance_notas.txt  # Desvíos respecto del plan y resultados parciales, insumo del informe de avance (21/09/2026). Actualizar al cambiar algo del plan
```

Estado actual (2026-10-02; correcciones de forma de la revisión del 2026-10-01 aplicadas, reglas 58-60): **los cinco capítulos están redactados y revisados.** Páginas impresas: cap. 1, 1-6; cap. 2, 7-12; cap. 3, 13-28; cap. 4, 29-38; cap. 5, 39-41 (2,4 páginas); bibliografía 43-47. Documento de 59 páginas PDF, 47 impresas. La página 38 la ocupa ahora la figura 4.8 (corrida de Metaflow, agregada el 2026-09-24 por pedido de la cátedra); antes era la página en blanco del `openright` de la clase (cada capítulo abre en impar, no corregir). PDF previo a ese cambio: `entregas/memorianueva_2026-09-24_pre-fig-metaflow.pdf`. Pendientes de la memoria: jurados en la portada, decidir si se agrega al cap. 5 la oración sobre riesgos manifestados (regla 50). Lo que sigue describe el estado al 2026-08-31 y se mantiene por las decisiones que registra: portada, preámbulo, resumen, agradecimientos, capítulos 1 y 2 y `references.bib` **redactados** (cap. 1 entregado en `entregas/memorianueva_2026-09-07.pdf`, base del comparador Draftable de la próxima entrega). El capítulo 1 tiene 6 páginas y una figura TikZ (`fig:is15d`). El **capítulo 2 está completo** (2026-08-31): secciones 2.1 Datos y variables / 2.2 Técnicas y modelos utilizados / 2.3 Entorno tecnológico e infraestructura (estructura adaptada, **sin requerimientos**, confirmada por las notas TTFA del autor), con la tabla 2.1 (fuentes de datos), la ecuación 2.1 (corrección GPM) y las figuras 2.1-2.3 (mapas de Google Earth retocados, ver criterios del cap. 2 abajo); `\listoftables` está **activo**. Al 2026-08-31 los capítulos 3 a 5 eran esqueletos de tres líneas (`\chapter`, `\label{ChapterN}`, marcador rojo) y los capítulos escritos **no los referencian** (decisión del autor: sin `\ref` a capítulos no escritos; reponerlas al redactar cada capítulo). Los metadatos del PDF se fijan con `\thesistitle`, `\author`, `\posgrado`, `\keywords` en el preámbulo (el `\AtBeginDocument` de la clase pisa cualquier `\hypersetup{pdftitle}` manual). En el preámbulo hay además `\usepackage{tikz}` con la librería `babel` (obligatoria: sin ella la opción `>={Stealth}` rompe con babel español), `array` con la columna `L{}`, `\AtBeginBibliography{\emergencystretch=3em}` y `pageanchor=false` en la portada. `informe_de_avance_notas.txt` acumula los desvíos respecto del plan para el informe de avance (21/09).

Antes de redactar un capítulo consultar `../docs/` (paper ArgenCon, PDF del cliente, definiciones agroclimáticas, emails de construcción del dataset), `../plan_trabajo/` (objetivos, requerimientos, riesgos, cronograma planificado) y `../desarrollo/` (arquitectura real implementada, para que la memoria describa lo que efectivamente se hizo).

## Compilación

Toolchain local disponible en `/Library/TeX/texbin` (`pdflatex`, `bibtex`, `biber`, `latexmk`). El archivo a compilar es siempre `memorianueva.tex`; compilar un capítulo suelto da error.

```bash
latexmk -pdf memorianueva.tex   # preferido: resuelve pdflatex + bibtex + pasadas necesarias
latexmk -c                      # limpiar auxiliares
```

Nota: tras `latexmk -c`/`-C` la primera corrida de `latexmk -pdf` puede terminar con código 12 y un PDF con `??` (bibtex se dispara antes de que el `.aux` tenga las `\citation`). Correr la secuencia manual de abajo o `latexmk -pdf` una segunda vez; verificar siempre con `pdftotext memorianueva.pdf - | grep -c '??'` (debe dar 0).

Manual (orden obligatorio para actualizar citas: pdflatex, bibtex, pdflatex, pdflatex):

```bash
pdflatex -interaction=nonstopmode memorianueva.tex
bibtex memorianueva
pdflatex -interaction=nonstopmode memorianueva.tex
pdflatex -interaction=nonstopmode memorianueva.tex
```

Los auxiliares LaTeX (`.aux`, `.bbl`, `.blg`, `.lof`, `.lot`, `.log`, `.out`, `.toc`, `.synctex.gz`, `.fls`, `.fdb_latexmk`, etc.) ya están excluidos por el `.gitignore` de la raíz del repo (`../.gitignore`). El `.gitignore` de esta carpeta solo excluye `entregas/`; no agregarle auxiliares LaTeX. Un `Citation xxx undefined` se resuelve con la secuencia completa de arriba.

## Estructura obligatoria de la memoria (hoja "Inteligencia Artificial" del xlsx)

Cinco capítulos, nombres fijos. Páginas estimadas entre paréntesis. Cada capítulo abre con un párrafo introductorio breve que anticipa su contenido.

**Capítulo 1 — Introducción general (5 p.).** Contextualizar el problema para un lector no experto en IA. No incluir requerimientos.
- 1.1 Introducción general al tema (1 p.): área del trabajo, explicación introductoria. Figura ilustrativa del concepto.
- 1.2 Contexto y motivación (1 p.): problema a resolver, por qué la IA es adecuada, motivación. Puede describir brevemente al cliente (INTA EEA Anguil).
- 1.3 Estado del arte (2 p.): obligatorio. Trabajos previos y técnicas de IA usadas. Tabla comparativa de enfoques (modelo, dataset, métricas).
- 1.4 Objetivos del trabajo (1 p.): qué se predice y con qué métricas. Concretos y verificables.

**Capítulo 2 — Introducción específica (5 p.).** Todo lo de terceros que se menciona en el capítulo 3 y no fue desarrollado por el autor. No incluir herramientas propias ni requerimientos.
- 2.1 Frameworks y bibliotecas de IA/ML (1-2 p.): justificar elección.
- 2.2 Datasets y datos de entrenamiento (1-2 p.): origen, tamaño, características, licencia. Tabla descriptiva del dataset; histogramas de distribución. Indicar claramente qué datos son propios/curados por el INTA.
- 2.3 Modelos preentrenados y *transfer learning* (1 p.): solo si aplica.
- 2.4 Infraestructura de cómputo (1 p.): hardware, cómputo aportado por FI-UNLPam, etc.

**Capítulo 3 — Diseño e implementación (15-20 p.).** Pipeline completo. Evitar bloques de código extensos; usar diagramas de flujo.
- 3.1 Pipeline de datos (3-4 p.): recolección → preprocesamiento. Diagrama del pipeline; ejemplos de preprocesamiento; distribución de clases antes/después del balanceo. Explicar todas las transformaciones.
- 3.2 Arquitectura del modelo (1-3 p.): capas, parámetros, función de pérdida. Diagrama de arquitectura; tabla de parámetros. Justificar decisiones.
- 3.3 Entrenamiento y optimización (2-3 p.): hiperparámetros, optimizador, regularización, búsqueda de hiperparámetros. Diagrama de flujo del proceso.
- 3.4 Integración e implementación del sistema (3-4 p.): cómo se integra el modelo (MLOps, reentrenamiento, registro). Diagrama de arquitectura completa; flujo de inferencia.

**Capítulo 4 — Ensayos y resultados (10-15 p.).** Usar las métricas definidas en el capítulo 1. Comparar con *baseline* o estado del arte. Evitar tablas con información innecesaria.
- 4.1 Plan de evaluación (1 p.): métricas, conjuntos de test, condiciones. Definir claramente *split* train/validation/test (temporal en este caso).
- 4.2 Evaluación del modelo (3-4 p.): matriz de confusión, curvas ROC/PR, tablas de métricas, diagramas de confiabilidad para pronóstico probabilístico.
- 4.3 Análisis de errores (2-3 p.): dónde falla el modelo, patrones, causas, casos límite. Tan importante como las métricas.
- 4.4 Ensayos de integración del sistema (2-3 p.): pipeline + MLOps funcionando; tiempos; escenarios reales.

**Capítulo 5 — Conclusiones (2 p.).** Sin tablas ni imágenes. No repetir lo ya descrito. Puede usar listado para logros.
- 5.1 Logros alcanzados (1 p.): planificado vs. logrado; dónde el modelo supera o no al estado del arte. Responder: grado de cumplimiento de requerimientos; fidelidad al cronograma; riesgos que se manifestaron y eficacia de la mitigación; causas y efectos de desvíos; técnicas útiles y no tanto.
- 5.2 Conocimientos aplicados (0,5 p.): materias de la CEIA aplicadas (ML, estadística, series temporales, MLOps, etc.).
- 5.3 Trabajo futuro (0,5 p.): más datos, otras arquitecturas, despliegue en producción, otras regiones/horizontes.

**Resumen (`memorianueva.tex`):** uno o dos párrafos. Sin itálicas, negritas, siglas no obvias, referencias ni notas al pie. Debe decir qué se hizo/logró, qué valor tiene, qué encontrará el lector y qué contenidos de la especialización se aplicaron.

**Agradecimientos y dedicatoria:** opcionales. No redactarlos sin pedido del usuario.

## Estilo y convenciones de la cátedra (de memorianueva_original.pdf, capítulo 2)

### Tiempo verbal y persona
- Siempre impersonal: "el modelo fue entrenado", "se diseñó el pipeline". Nunca "hice", "hicimos", "nuestro".
- Lo referido al **proyecto** (lo que se hizo) va en **pasado**: "se entrenó el modelo con validación temporal".
- Lo referido a la **memoria** (lo que el lector lee) va en **presente**: "En este capítulo se describe el pipeline de datos".
- Ejemplo de párrafo introductorio: "En el presente capítulo se da una visión global sobre las distintas pruebas realizadas y los resultados obtenidos. Se explica el modo en que fueron llevados a cabo los ensayos".

### Referencias internas
- Referirse a partes del documento como capítulo, sección o subsección, en minúscula y siempre con `\ref{}`: "En el capítulo \ref{Chapter1} se explica...", "En la sección \ref{sec:pipeline} se presenta...".
- Lo mismo para figuras, tablas, ecuaciones y fragmentos de código: "como puede observarse en la figura \ref{fig:x}", "la tabla \ref{tab:y}", "la ecuación \ref{eq:z}". Nunca "en la siguiente figura:" ni "la figura de abajo".
- Convención de labels: `Chapter1`..`Chapter5`, `sec:`, `subsec:`, `fig:`, `tab:`, `eq:`, `cod:`, `AppendixA`.

### Tipografía
- **No usar negritas ni subrayado** en párrafos. Negritas solo en encabezados de tablas (`\textbf{}` en la fila de títulos).
- **Itálicas** (`\textit{}`) para palabras en idioma extranjero, al menos la primera vez: *dataset*, *pipeline*, *transfer learning*, *baseline*.
- "Comillas" (`` ``...'' ``) **solo para citas textuales**. Un término acuñado por otro autor (`desierto de predictibilidad`) va sin comillas y sin itálica: la cátedra las marcó como error.
- Siglas: explicarlas en el cuerpo del texto la primera vez, **siempre con el mismo orden: sigla y luego la expansión entre paréntesis**, la extranjera en itálica: `S2S (\textit{Subseasonal to Seasonal})`, `RPSS (\textit{ranked probability skill score})`. Nunca al revés (`\textit{National Oceanic and Atmospheric Administration} (NOAA)` fue marcado por la cátedra). Después de definida, usar solo la sigla; no volver a expandirla. No usar sección de glosario. Ver la regla 18.

### Listas
- Ítems de `itemize` y `enumerate`: cada ítem comienza con mayúscula y termina con punto.

### Figuras
- Nunca insertar una figura antes de su primera referencia en el texto.
- Toda figura lleva `\caption{}` y `\label{fig:...}`; el epígrafe termina con punto.
- **Epígrafe corto** (una o dos líneas): qué muestra la figura y la fuente. La explicación del mecanismo, las leyendas de siglas y el detalle de las variables van en el párrafo que presenta la figura, **nunca en el epígrafe** (la cátedra devolvió los epígrafes de la figura 1.1 y la tabla 2.1 por largos). Si la figura usa abreviaturas, se aclaran en el texto antes de la figura.
- Texto dentro de las figuras siempre en español (traducir lo posible aun en figuras reproducidas). Figura tomada o adaptada de terceros: la fuente va como nota al pie (`\protect\footnotemark` en el epígrafe + `\footnotetext{Fuente: adaptado de \citep{clave}.}` tras el entorno `figure`), **citando una entrada de `references.bib` con la URL, nunca la URL suelta** (rompe el layout).
- Diagramas propios: limpios, sin fondos de color, flechas de sentido único, tipografía uniforme, dentro de los márgenes. En capturas o fotos, rotular los componentes sobre la imagen.
- Tipografía claramente legible. Preferir vectorial (`.pdf`) o TikZ inline. Archivos en `Figures/`, incluir con `\includegraphics[width=...]{./Figures/nombre}`.
- Varias figuras juntas: entorno `subfigure` (paquete `subcaption` ya cargado por la clase); cada subfigura con su `\caption{}` y `\label{}`, referenciables individualmente.
- Numeración por capítulo (figura 2.1, tabla 2.1); la clase lo resuelve.

Plantilla:
```latex
\begin{figure}[htbp]
    \centering
    \includegraphics[width=.8\textwidth]{./Figures/pipeline.pdf}
    \caption{Diagrama del pipeline de datos, desde la ingesta hasta el conjunto de entrenamiento.}
    \label{fig:pipeline}
\end{figure}
```

### Tablas
- Mismo criterio que figuras (referencia previa, label, epígrafe con punto), pero el **epígrafe va arriba** de la tabla.
- Usar `booktabs`: `\toprule`, `\midrule`, `\bottomrule`; sin líneas verticales; solo algunas horizontales.
- Encabezados en `\textbf{}`.
- `\caption[corto]{largo descriptivo.}` cuando el epígrafe es largo (el corto va a la lista de tablas).

Plantilla:
```latex
\begin{table}[htbp]
    \centering
    \caption[Métricas del modelo]{Métricas de evaluación del modelo IS15d sobre el conjunto de test.}
    \begin{tabular}{l c c}
        \toprule
        \textbf{Modelo} & \textbf{Brier} & \textbf{AUC} \\
        \midrule
        Climatología     & 0,21 & 0,50 \\
        Ensamble final   & 0,15 & 0,78 \\
        \bottomrule
    \end{tabular}
    \label{tab:metricas}
\end{table}
```

### Ecuaciones
- Entorno `equation` con `\label{eq:...}`; numeración automática; referenciar como "la ecuación \ref{eq:...}".

### Código
- **No incluir código.** La cátedra lo devuelve. Reemplazar por diagramas de flujo, de secuencia, de estado o de arquitectura (draw.io, PlantUML, TikZ) que expliquen lo que hace el código.
- Solo excepcionalmente, si es imprescindible: entorno `lstlisting` con `label=cod:...` y `caption=...` (paquete `listings` cargado por la clase). Referenciar como "el fragmento de código \ref{cod:...}". Configurar `language=Python` en el `\lstset` del capítulo (el ejemplo de la plantilla trae `[ANSI]C`).

### Bibliografía y citas
- Toda referencia va en `references.bib`; citar en el texto con `\citep{clave}`. Nunca poner URLs sueltas en el cuerpo: van como entrada `@MISC` con `url`, `urldate`/`note = {Disponible: AAAA-MM-DD}` y se citan.
- Formato IEEE numérico (`style=numeric, sorting=none`: se numeran por orden de aparición).
- Claves descriptivas en minúscula: `castro2024gfs`, `bcr2023sequia`, `crea2010sequia`.
- Las notas al pie del plan de proyecto se convierten en entradas `.bib`.
- Borrar las entradas de ejemplo de la plantilla (`ARTICLE:1`, `BOOK:1`, `CIAA`, `lpcopen`, RFCs, etc.) cuando el `.bib` propio esté poblado.

### Otras pautas de la cátedra
- Resumen sin formato ni siglas no obvias (ver arriba).
- Capítulo 5 sin figuras ni tablas.
- No incluir requerimientos en los capítulos 1 y 2.
- Todo lo de terceros mencionado en el capítulo 3 debe haberse presentado antes en el capítulo 2.

## Reglas de edición para Claude

- **No tocar `MastersDoctoralThesis.cls`.** Es la clase oficial de la cátedra.
- No modificar la estructura de `memorianueva.tex` más allá de: metadatos de `\hypersetup` (`pdftitle`, `pdfauthor`, `pdfkeywords`), `\posgrado{}`, `\keywords{}`, resumen, agradecimientos, dedicatoria y descomentar apéndices. Cambiar `\degreename` y `\univname` a los valores reales (Carrera de Especialización en Inteligencia Artificial / Universidad de Buenos Aires).
- Editar un capítulo por vez, en su propio archivo `Chapters/ChapterN.tex`. Mantener los nombres de capítulo y el orden de secciones de la estructura obligatoria.
- Al reemplazar el texto de ejemplo de un capítulo, eliminar por completo el tutorial de la plantilla (comandos `\newcommand{\keyword}` etc. de `Chapter1.tex`, `\lstset` de C en `Chapter3.tex`, lorem ipsum de `Chapter4.tex`).
- Antes de redactar, leer los capítulos ya completados para mantener tono, tiempo verbal y formato.
- Si un capítulo requiere figura nueva, indicar el archivo esperado en `Figures/` y dejar el `\includegraphics` apuntando a él aunque aún no exista; avisar al usuario.
- No introducir paquetes LaTeX nuevos sin verificar compatibilidad con la clase. Ya cargados por la clase: `babel`, `booktabs`, `listings`, `biblatex`, `csquotes`, `subcaption`, `graphicx`, `hyperref`, `eso-pic`. Para TikZ agregar `\usepackage{tikz}` en `memorianueva.tex` y verificar compilación.
- Datos de contacto, nombres de jurados, fechas, montos y resultados numéricos: pedirlos al usuario antes de escribirlos. Nunca inventar métricas ni resultados; si faltan, dejar marcador `\textcolor{red}{PENDIENTE: ...}` y avisar.
- **Verificar toda referencia antes de escribirla** con `WebFetch`/Crossref, incluidas las que vengan de documentos del cliente o del charter. Comprobar que la fuente respalde la afirmación exacta y que la URL resuelva (los `hdl.handle.net` del SMN dan 500: usar la URL del repositorio).
- **Mirar el PDF renderizado**, no solo el log: `pdftoppm -r 60 -png -f N -l N memorianueva.pdf salida`. Así se detectan figuras con rótulos superpuestos, tablas que parten listados y párrafos duplicados.
- **Releer el archivo antes de cada edición**: el autor edita en paralelo mientras se trabaja.
- Cuando el autor pregunta cómo escribir algo, ofrecer dos o tres opciones con una recomendación en vez de aplicar directo.
- Compilar con `latexmk -pdf memorianueva.tex` después de cada edición sustantiva y reportar errores/warnings relevantes (referencias indefinidas, floats perdidos, overfull hbox graves).
- Corrector ortográfico: usar diccionario `es_AR` (hunspell) si está disponible.
- **Siempre usar el skill `humanizer`** sobre toda prosa redactada o reescrita para la memoria (capítulos, resumen, epígrafes) antes de darla por terminada. Objetivo: eliminar marcas de texto generado por IA (vocabulario inflado, enumeraciones de a tres, paralelismos negativos, exceso de guiones largos, atribuciones vagas), manteniendo el registro impersonal y las convenciones de la cátedra descritas arriba.

## Reglas de la cátedra TTFA (de `presentaciones/` y notas de clase)

### Entregas y evaluación
- Cronograma 2026 (clases los viernes; entrega ideal el viernes, **máximo el lunes siguiente**): cap. 1 + resumen → lun 07/09; cap. 2 + correcciones cap. 1 → lun 14/09; cap. 3 (1/3) + correcciones + **informe de avance** → lun 21/09; cap. 3 (2/3) → lun 28/09; cap. 3 completo → lun 05/10; avance cap. 4 → lun 12/10 (cierre 16/10). Mínimo para aprobar: hasta el cap. 3; la meta es terminar la escritura.
- Se avanza por gate: resumen y estructura aprobados en clase (15 min por alumno) habilitan las entregas de capítulos. Cada entrega incluye siempre las correcciones de la anterior.
- Entrega por el formulario de la cátedra: PDF hecho con LaTeX **más un PDF comparador antes/después** (Draftable https://www.draftable.com/compare o `diffpdf`). Por eso: **guardar cada PDF entregado** (p. ej. `entregas/memorianueva_YYYY-MM-DD.pdf`, o tag git) antes de recompilar; no reescribir todo entre entregas, un diff enorme dificulta la corrección.
- Nota semanal +1 / 0 / -1 / -2; se aprueban al menos tres capítulos con nota mínima 4. Un capítulo se aprueba tras pasar revisión, no al entregarlo. Se puede entregar parcial.
- Orden de corrección del revisor: 1) ortografía y formato, 2) coherencia (prueba de lectura en voz alta), 3) distribución de contenidos, 4) explicación. Un fallo en un nivel devuelve el documento sin revisar los siguientes y solo marca ejemplos: corregir el resto en todo el documento. Antes de entregar, releer en voz alta y pasar por la directora.
- Informe de avance: indicar explícitamente qué se salió del plan o cambió, para que los jurados lo sepan.
- Jurados: se envían a direccion.posgrado.lse@fi.uba.ar (CV solo si no son docentes/egresados/jurados habituales del LSE). Dudas de jurados/cátedra: ccorominas@fi.uba.ar.

### Contenido por capítulo (complementa la estructura obligatoria)
- Nombres, orden y títulos de capítulos son inamovibles.
- Enfoque práctico, no teórico: nombrar el algoritmo/técnica usado y remitir con cita a dónde ampliar. Los capítulos 1 y 2 llevan citas en cada párrafo de contexto o estado del arte; un párrafo sin referencias se marca como error. Verificar que ninguna referencia sea inventada.
- Cap. 1: contexto de la problemática para lector no experto. Estado del arte: sistemas comerciales similares y/o investigaciones afines.
- Cap. 2: listado de todo lo usado y no desarrollado por el autor (herramientas, algoritmos, datos, hardware).
- Cap. 3: el sistema en detalle, con muchos diagramas; sin código.
- Cap. 4: cómo se probó, con qué configuración, qué métricas. Si los requerimientos son fundamentales, van como anexo y el cap. 4 incluye su validación; si no, no se mencionan.
- Cap. 5: resumen general de lo hecho.
- Cada capítulo abre con un resumen de dos a tres líneas, sin título propio, justo después de `\chapter{}`; su ausencia es motivo de devolución.
- Nunca abrir una sección ni introducir un listado, tabla o figura sin un párrafo previo que lo presente.

### Elementos flotantes
- Figuras, tablas y fragmentos van **siempre después** de su primera mención y no pueden partir un párrafo ni un listado. Configurar LaTeX para eso (`[htbp]` sin `h` solo, `\FloatBarrier` de `placeins` al final de sección si hace falta, o `\clearpage` con criterio); no dejar figuras huérfanas: el texto que las explica debe rodearlas.
- Tablas: sin colores de fondo ni relleno (aun si vienen del plan), solo `booktabs`; las celdas pueden tener varias líneas, no recortar contenido.

### Letra monoespaciada (`\texttt{}`)
- Test: ¿el término aparece exactamente igual en el código, un archivo, una configuración o una base de datos propia? Sí → `\texttt{}`. Nombra una tecnología, producto, biblioteca, algoritmo, modelo, métrica o dataset externo → redonda, con referencia.
- Sí: variables, funciones, clases, módulos propios (`\texttt{model\_pipeline}`, `\texttt{dataset\_builder}`), archivos y rutas (`\texttt{run\_today.sh}`, `\texttt{config.yaml}`), comandos, variables de entorno, columnas y etiquetas (`\texttt{IS15d}` como variable), hiperparámetros (`\texttt{learning\_rate}`), endpoints (`\texttt{POST /predict}`), artefactos (`\texttt{modelo\_final.pkl}`), particiones (`\texttt{train}`).
- No: Python, Metaflow, FastAPI, XGBoost, ERA5, GFS, GEFS, GPM, ECMWF, INTA, Brier, AUC, nombres oficiales de datasets, ni el nombre propio del sistema (PRONOSEQ va en redonda; su identificador en código sí en `\texttt{}`).
- Biblioteca en redonda, su función en monoespaciada: pandas vs. `\texttt{pandas.read\_csv()}`. Dataset en redonda, su archivo en monoespaciada.
- Nunca como énfasis ni por ser palabra en inglés. Un mismo identificador conserva el formato en toda la memoria.

### Redacción: precisiones adicionales
- Itálicas solo para extranjerismos sin traducción y para la expansión de siglas extranjeras; preferir el término en español cuando existe (conjunto de datos, flujo de trabajo, referencia). Nombres de productos y tecnologías en redonda.
- No usar raya ni guion largo como inciso en texto académico: comas, paréntesis u oración aparte.
- Nunca separar sujeto y predicado con coma; el inciso explicativo va entre dos comas. No encadenar "y… y… y…" con comas. Punto y coma seguido de minúscula; nunca antes de "si"/"aunque". Dos puntos también introducen explicación o consecuencia; no abren listas de oraciones sueltas. Títulos sin punto final y sin capitalizar cada palabra.
- Gerundio: solo modifica al verbo, nunca a un sustantivo; prohibidos "siendo" y los gerundios de resultado ("logrando", "lográndose"). Ante la duda, evitarlo.
- Tildes: "solo" y los demostrativos sin tilde; "aun" sin tilde cuando es "incluso"; interrogativos indirectos con tilde ("dónde debía ir"). No poner punto tras `?` o `!`.
- Unidades: espacio entre número y símbolo, sin punto ni plural (25 g), respetar mayúsculas del símbolo (kHz, V). Años sin separador de miles. Criterio único para cifras en letras vs. números.
- Léxico técnico preciso en vez de vago ("presentó fallas", no "se rompió"). Evitar "el cual", dos adverbios en -mente en una oración y "el mismo" anafórico. Conectores formales (asimismo, no obstante, por ende, en cambio) sin abusar.
- Marcas de IA a eliminar: "en resumen", "en conclusión", "en síntesis", "en contraste", "en conjunto", abuso de gerundios, negritas y guiones, mayúscula tras dos puntos, primera persona, referencias falsas. Pasar `humanizer` y luego validar a mano: la responsabilidad final es del autor.

## Datos disponibles para el proyecto (informativo, no en repo)

- Modelos globales de referencia: GFS, GEFS, ECMWF.
- Fuentes meteorológicas curadas por el INTA EEA Anguil (acceso vía cliente); datasets en `../docs/` (Pico_HR diaria 1981-2024, índices AAO, SST Atlántico SW, bloqueo subtropical, zonas Niño).
- Cómputo: aportado por la Facultad de Ingeniería (UNLPam).
- Código del sistema: `../desarrollo/` (descargadores ERA5/ERA5-Land/GFS/GPM/SST/índices, `dataset_builder`, `model_pipeline`, `flows` Metaflow, `serving`).

## Hallazgos del relevamiento (2026-08-30) para los capítulos 2 a 5

Resultado de 26 subagentes sobre `../docs/`, `../desarrollo/`, `../plan_trabajo/`, la cátedra y bibliografía web. Verificar contra el código antes de escribir cifras; lo que sigue es el estado al 2026-08-30.

**Sistema implementado (`../desarrollo/`, fuente de verdad para el cap. 3):**
- Monorepo Python 3.12 (uv), 12 paquetes, 200 tests sin red. Descargadores CLI: `gfs-download` (AWS S3 `noaa-gfs-bdp-pds`, GRIB2 0,25°, z500/RH, desde 2021), `gpm-download` (IMERG GIS diario NASA PPS, 0,1°), `sst-download` (NOAA OISST v2.1, desde 1981-09), `tmax-download` (CPC Global Daily Temperature, 0,5°, desde 1979), `index-download` (MJO RMM BoM, ENSO semanal `wksst9120.for`, AAO diario CPC), `era5-download`/`era5land-download` (CDS, backfill pre-2021). Infra común en `shared/` (curl_cffi, escritura atómica, resume).
- `dataset_builder` produce `data/curado/PRONOSEQ_dataset.csv`: 40 columnas del esquema de 52 del cliente (12 opcionales excluidas: `GPCC_DI_T0`, `fcast_SMN_*`, `V850_T0`, `ADVEC_*`). Sufijos: `_T0` día 0, `_TmN` ventana trailing incluye d0, `_T15` ventana futura d0+1..d0+15 (nunca predictor). GPM corregido por sesgo con la regresión de Echevarría et al. 2025 (`obs = (GPM − 13,26/30,44)/0,80`). Bloqueos Tibaldi–Molteni adaptados al HS sobre z500 GFS: 4 sectores (WEST/CENTRAL/EAST/EE) × 3 bandas, `GHGN>0 y GHGS<−1 m/°lat`, 3 días consecutivos, sin suavizado; anomalías >50 m → `Z_ANOM_MAX_*` (4) y `AREA_PERC_ANOM_*` (12). SST: 3 zonas (SACZ/BRASIL/ARGENTINA) con climatología mensual sobre toda la serie. `ENSO1_2_ANOM_Tm7` tiene lag real 6 días (el "Tm7" es nombre heredado del cliente). Dataset híbrido: PICO del INTA para <2021 + reconstrucción propia 2021+; 16 244 filas en el CSV (16 241 tras `prepare`, 28 de cola descartadas) 1982-01-15 → 2026-07-31. Validación vs INTA (nb 05, 763 días solapados): índices corr 1,000; SST 0,77-0,88; `PPT_GE30_T15` coincide 83,9 % (corrimiento de 1 día por convención exclude-d0).
- `model_pipeline` v3: **un XGBoost global** (3 estaciones juntas, `binary:logistic`, `tree_method=hist`, seed 42), 38 features (30 predictores del dataset + 3 interacciones V5 `SEQ_CALOR/SEQ_HUMEDAD/CALOR_HUMEDAD` + `month_sin/cos` + one-hot estación). Optuna TPE 50 trials maximiza AUC medio de CV **leave-one-month-out (12 folds) con purga** de ventanas `[d+1,d+15]` que pisan el mes de validación. Test = últimos 3 años de temporada (2024-2026). Umbral por estación con el score V5 `0,45·HSS + 0,35·Sens + 0,20·Spec` (piso sens 0,20) sobre predicciones out-of-fold. Hindcast rolling desde 2018. Imputación solo interior (≤10 días). `best_params` (2026-07-31): n_estimators 273, max_depth 3, lr 0,0262, subsample 0,769, colsample 0,742, min_child_weight 7, reg_alpha 0,243, reg_lambda 0,940, scale_pos_weight 1,088. No hay regresión logística, LightGBM ni ensambles. No hay BSS, reliability diagram, baseline climatológico ni benchmark SMN calculados para el XGBoost final (el benchmark SMN existe solo en nb 01 sobre el RF; `calibration_curve` solo en notebooks RF): **pendientes a implementar antes del cap. 4**, porque el objetivo 4 del cap. 1 los promete. La CV LOMO agrupa todos los años (un fold de enero entrena con años posteriores): no decir que "evita información futura"; solo el test es cronológico.
- `flows/daily_flow.py` (Metaflow): start → 5 descargas en paralelo → `join_downloads` con gate de cobertura (`--max-missing` 3 sobre gfs/hr/gpm/sst) → `build_dataset` → `prepare` → `train` (`--reuse-params` por defecto) → `publish` (copia atómica a `data/modelos/serving/`, `xgb_global.json`, `model_card.json`). `serving/`: FastAPI (`GET /health`, `/info`, `/series`, `POST /predict` con lon/lat/fecha, `/reload`) + frontend Alpine/Tailwind/Google Maps en un HTML. **El frontend excede el alcance del charter** (que excluía interfaces): presentarlo como demo interna.

**Resultados registrados (cap. 4; fuente `data/modelos/results_global.json`, 2026-07-31):**
- Test 2024-2026: NDJF AUC 0,523 / HSS 0,000 / sens 1,000 / spec 0,000 (colapsa a "siempre llueve", tasa de evento 0,84); MAMJ AUC 0,903 / HSS 0,702 / Brier 0,130; JASO AUC 0,839 / HSS 0,510 / Brier 0,168; global 0,867 / 0,635 (inflado por mezcla de tasas base: no comparar con los estacionales). CV LOMO AUC medio 0,582. Hindcast: MAMJ 0,66-0,97, JASO 0,76-0,99 (JASO 2026 n=11 sin AUC), NDJF 0,22-0,71. Importancia por ganancia: `month_cos` 254, `season_NDJF` 248, `N_TMAX_GE35_Tm20` 139, `season_MAMJ` 77, `PPT_LE5_Tm20` 76; los 4 `BLOQUEO_*` binarios = 0.
- Hallazgo metodológico central (nb 07): el split aleatorio 70/30 del R original infla el AUC (NDJF 0,805 vs 0,546 temporal; JASO 0,890 vs 0,494). El "AUC≈0,95, HSS≈0,66-0,77" del RF base (nb 01) y la frase de `desarrollo/CLAUDE.md` que dice que supera al SMN con esos valores **no deben citarse sin esa salvedad**. Benchmark SMN sobre 1862 filas 2017-12→2023-02: sens 0,237, spec 0,933, HSS 0,189.
- Experimentos nb 08: E1 costura 2021 no es la causa; E2 test fijo de 3 años es ruidoso → adoptar hindcast; E3 evaluar solo en sequía no concluyente (NDJF n=0); E4 modelo global > estacionales → migración.
- Inferencia (nb 09/10, 2026-07-28): d0 real atrasa 3 días respecto de hoy; P = 0,198 para 2026-07-26→08-09.
- Dos corridas del global conviven en notebooks (2026-07-28, umbrales 0,66/0,59/0,56) y en el JSON vigente (2026-07-31, umbrales 0,53/0,44/0,40): usar el JSON.

**Datos del cliente (`../docs/`, cap. 2):**
- `PRONOSEQ_dataset_PICO.xlsx`: hoja `xlsx` 16 829×55 (1980-2024) y hoja `csv` 14 994×52 (1982-01-15→2023-02-02, ventana común de todas las fuentes; es la que usan los R). Trampa: `PPT_mm` de la hoja `csv` es el acumulado 15 d, no lluvia diaria (la diaria es `PPT` en la hoja `xlsx`). Flags `PPT_GE*_T15` del Excel difieren 5-9 % del recálculo desde `PPT`. `fcast_SMN_*` solo 2017-12→2024 (~2500 días).
- Estadísticas General Pico (`PPT` 1982-2024): media 2,22 mm/día ≈ 812 mm/año; 21,5 % días con lluvia; P99 39 mm; máx 138 mm. Evento ≥30 mm/15 d: frecuencia 40,7 % global, fuertemente estacional (jun 0,05 → ene 0,66). `PPT_LE5_Tm20` 22,3 %. Ciclo anual: máx marzo 114 mm, mín junio 14 mm.
- Otras planillas: HR diaria 1981-2024 (mínimo 0,00 % sospechoso), TSMAX 1981-2025 (umbral efectivo ≥35 vía `>34`; leakage 15d+ incluía d0, corregido), AAO 1979-2025 (fecha en 3 columnas), SST AS 1981-10→2023-02 (semanal interpolada a diaria, 3 zonas; corte 2023-02 es la restricción más severa), Niños (hoja semanal con orden 1+2/3/3.4/4 distinto de la mensual; TSAI con −99,99 centinela), Bloqueo 32 MB (Z500 por bloque, 48 sub-bloques, hoja de cálculo del índice TM).
- Scripts R del cliente: V1 (RF 800 árboles, split 70/30 aleatorio, umbral optimizado **en test** → inválido), V4.1.1 (10 esquemas de split temporal, grid 150 configs, criterio especificidad → modelo conservador), V5 (39 predictores con interacciones y niveles 850/500, score 0,45/0,35/0,20, vuelve a holdout único). El pipeline Python replica el set de 30 predictores V4 + 3 interacciones V5; pendientes T850-T500, HR500, V850.
- Paper propio ArgenCon 2026 (Vazquez, Alfonso, Minetti, Salto, Echevarría, Carreño; `vazquez2026rf`, venue no impreso en el PDF): RF, 6 estrategias de validación, LOYO la mejor (AUC ~0,97 JASO/NDJF, HSS >0,55 JASO); vs SMN 11 544 casos 2017-2023: HSS 0,19 vs 0,00, AUC 0,749, Brier 0,204, sens 0,304. Sin comparación GFS/GEFS/ECMWF. No usa el nombre IS15d.
- PDF cliente V2.0: figura reproducible de pérdidas (2008 5,0 / 2012 3,2 / 2018 6,0 / 2023 24,7 USD mil M), mapa de correlación SPI (r>0,7 centrado en NE La Pampa, GPCC 1980-2024, TerrSet), alerta operativa si p ≥ 0,60, grilla 0,25°, 12 celdas de bloqueo (WEST 75-65°O, CENTRAL 65-55, EAST 55-45, ATL_EAST 45-35; bandas 20-27/27-33/33-40°S). Inconsistencias internas (umbral GHGS −10 vs 0 vs −1; Tmax >35 vs >32; hindcast 2000-2024 vs 2018-2024): usar los valores del código.
- Convenio FI-UNLPam–INTA (no firmado, 2026): cláusula NOVENA obliga a mencionar la colaboración de ambas partes en toda publicación; SÉPTIMA: datos y resultados confidenciales, publicar con conformidad de ambas partes. Responsables: Pablo Vázquez (INTA), Gabriela Minetti (Facultad); Salto figura como participante.
- INTA EEA Anguil "Ing. Agr. Guillermo Covas": RN 5 km 580, región semiárida, línea de agrometeorología (`inta2025anguil`). Cifras institucionales del INTA (52 EEA, etc.) no verificadas en página oficial vigente: no publicarlas.

**Estado del arte y bibliografía (para los caps. 2 y 4):**
- No existe trabajo publicado de ML para pronóstico subestacional probabilístico de precipitación específico de la región pampeana: argumento de originalidad defendible con Klingaman 2021 y Castro y Godoy 2024.
- Métricas: el pipeline **sí calcula** HSS (`model_pipeline/metrics.py:70`, y es el 45 % del score con el que se elige el umbral por estación) y Brier (`train.py:182`), además de AUC, sensibilidad, especificidad, precisión y matriz de confusión; todo queda en `results_global.json`. Lo que **no** está implementado: diagrama de confiabilidad, BSS, baseline climatológico y benchmark SMN sobre el modelo final.
- Referencias ML/S2S verificadas: `vitart2022challenge` (RPSS), `weyn2021dlwp`, `horat2024postprocessing`, `mouatadid2023abc` (Nat Comm) y `mouatadid2023usa` (NeurIPS). Regionales: `klingaman2021sudamerica`, `osman2017predictability`, `aldeco2025analogos` (SMN análogos, año a confirmar). Métricas: `brier1950verification`, `murphy1973partition`, `mason2002roc`, `wilks2011stats`; agregar si hace falta Bröcker & Smith 2007 (WAF 22:651, barras de consistencia del reliability diagram) y Jolliffe & Stephenson 2012.
- El umbral de 30 mm no tiene respaldo bibliográfico externo ni justificación agronómica escrita en el PDF del cliente (solo "precipitación agrícola significativa"): es definición operativa del cliente, no escribir "porque recompone las reservas del suelo"; apoyarlo en `vazquez2025pronoseq` y, como marco de índices de umbral fijo, en Zhang et al. 2011 (WIREs Clim Change 2:851, ETCCDI) si se cita.
- Herramientas a citar en el cap. 2: `chen2016xgboost`, `akiba2019optuna`, `breiman2001rf`, `hersbach2020era5`, `huffman2020imerg`, `huang2021doisst`, `fan2008cpctemp`, `wheeler2004rmm`, `gong1999aao`, `cpc2026aao`, `cpc2026wksst`, `bom2026rmm`, `aws2026gfs`; falta agregar Metaflow, FastAPI, scikit-learn, pandas/xarray/cfgrib (buscar cita oficial de cada uno).

**Estilo del autor (charter.tex) a sostener:** oraciones de 20-35 palabras; punto y coma para casos paralelos; "En primer lugar… En segundo lugar… Por último" en prosa, anunciando la cantidad antes; dos puntos + minúscula para aposición; `32\,\%`, `USD 6\,000 millones`, `$\geq$\,30\,mm`; sigla = nombre extranjero en itálica + (SIGLA); "Formalmente, X se define como"; "En la figura~\ref{} se presenta… Se observa que…"; consecuencia con "lo que", nunca gerundio; tríada fija "siembra, logística de cosecha y contratación de seguros". `hunspell -d ../plan_trabajo/es_AR -t -l archivo.tex` está disponible (instalado 2026-08-30).

**Decisiones del usuario ya tomadas (no reabrir):** portada CABA diciembre 2026; agradecimientos con texto propio, sin dedicatoria; objetivos sin cota numérica; sin tabla comparativa en 1.3; sin referencias a capítulos no escritos; el servicio web y la interfaz de consulta **sí** son objetivo del trabajo (objetivo específico 6) y salieron de las exclusiones. Cifras económicas: 2008-09 con `necco2021sequias`; 2018 corregida a la sequía 2017-2018 (−31 % soja, −20 % maíz, USD 3400 M, `nasa2018sequia`) porque los USD 6000 M del charter no se pudieron verificar; 2022-23 con `crea2023sequia`, `reuters2023investing` y `bcr2023sequia`. La entrada del documento del cliente (`vazquez2025pronoseq`) fue **eliminada** del `.bib` por el autor: ninguna cifra debe depender de ella.

**Decisiones del cap. 2 (2026-08-31, no reabrir):** sin sección de requerimientos (regla de la cátedra confirmada por las notas TTFA del autor; si se consideran fundamentales van como anexo + validación en el cap. 4). **ERA5/ERA5-Land no se mencionan en la memoria ni en el `.bib`** (los descargadores existen pero los datos no integran el dataset; lo no integrado no se cuenta, criterio a sostener en el cap. 3). *Transfer learning* no se menciona; solo "sin partir de modelos preentrenados". Las figuras 2.1-2.3 citan su fuente como nota al pie (ver regla 39). Hardware real de 2.3: MacBook Pro, Apple M1 Pro, 16 GB, "sin GPU **dedicada**" (el M1 trae GPU integrada). Inicio de la serie ENSO `wksst9120.for` = septiembre de 1981 (el "9120" es la base climatológica). `fan2008cpctemp` se cita en par con `psl2026cpctemp` (el paper es mensual, el producto diario se cita aparte). `bergmeir2012crossvalidation` respalda la validación por bloques, no la premisa del sobreajuste (esa va con `roberts2017crossvalidation`).

## Criterios de escritura del autor (de las correcciones del cap. 1, 2026-08-30)

Reglas destiladas de una sesión completa de revisión con el autor. **Aplicarlas al redactar; evitan la mayor parte de las devoluciones.**

### 1. Explicar el término, no nombrarlo

Cada término técnico se explica en palabras comunes la primera vez. Si no se puede explicar en media línea, va al capítulo 2.

- Mal: `Las herramientas son los modelos globales de circulación corridos en modo de conjunto o ensamble.`
- Bien: `Las herramientas son los modelos numéricos globales, los mismos programas que simulan la atmósfera de todo el planeta para el pronóstico del tiempo. Para llegar más allá de la primera semana se los ejecuta en modo de conjunto o ensamble.`

- Mal: `Ese trabajo comparó seis estrategias de validación temporal y encontró que la validación por año excluido es la de mejor desempeño.`
- Bien: `Ese trabajo probó seis formas de separar los datos en el tiempo para entrenar y validar, y la mejor resultó ser dejar un año entero afuera en cada prueba.`

- Mal: `El esquema semanal por análogos del SMN se construye sobre repronósticos del GEFS.`
- Bien: `El SMN emite además un pronóstico semanal por análogos, que busca en el pasado situaciones parecidas a la actual y estima la lluvia a partir de lo que ocurrió entonces.`

Términos que el autor rechazó por jerga: *posprocesar*, *corrección adaptativa de sesgo*, *predicción por terciles*, *estado hídrico antecedente*, *habilidad probabilística*, *variables agregadas por región*, *el techo de calidad de la variable objetivo*, *estado de la circulación regional*, *destreza* (usar siempre **habilidad**), *potenciación de gradiente* (usar `árboles potenciados por gradiente (\textit{gradient boosting})`).

### 2. Una idea por oración; cortar antes que subordinar

- Mal (63 palabras, tres ideas): `Una evaluación de cuatro modelos S2S mostró desempeño útil hasta la tercera semana en el sudeste del continente, que incluye la región pampeana, y de apenas una semana sobre la Amazonia sur y los Andes, con sesgos sustanciales y una fuerte dependencia de la fase de la MJO y del estado de El Niño.`
- Bien: `Una evaluación de cuatro modelos S2S mostró desempeño útil hasta la tercera semana en el sudeste del continente, que incluye la región pampeana, y de apenas una semana sobre la Amazonia sur y los Andes. Los sesgos son grandes y el desempeño depende de la fase de la oscilación de Madden-Julian y del estado de El Niño.`

Nunca encadenar con punto y coma tres ítems que pueden ser tres oraciones. Párrafos de 120 palabras como techo: si se pasa, partir.

### 3. Sin cifras de adorno

El autor saca números que no sostienen una decisión del lector. En la introducción va el hallazgo cualitativo; las cifras van al capítulo 4.

- Mal: `Sobre 11\,544 casos del período 2017-2023 detectó lluvias que el SMN no anticipó, con un puntaje de habilidad de Heidke de 0,19 frente a 0,00 y un área de 0,75 bajo la curva ROC.`
- Bien: `Sobre el período 2017-2023 detectó lluvias que el pronóstico del SMN no anticipó.`

Tampoco ejemplos numéricos inventados para explicar un concepto (`si 30 de 50 simulaciones pronostican lluvia...`): describir el mecanismo y listo.

### 4. Cada afirmación con su fuente, y la fuente tiene que decir eso

Verificar **toda** URL y DOI antes de escribirlos (`WebFetch`), y que la fuente cubra la afirmación exacta. Errores reales cometidos en esta sesión:

- Una cita de 2023 (CREA, investing.com) respaldando cifras de 2008-09 y 2018. Cada cifra lleva la fuente de su propio año.
- `hdl.handle.net` devuelve HTTP 500: usar la URL directa del repositorio (`http://repositorio.smn.gob.ar/handle/...`).
- "Garreaud et al. 2021, Subtropical blocking" **no existe**: verificar en Crossref antes de citar algo que aparezca en un documento del cliente.
- Afirmar "con minutos de cómputo" sin decir de qué (era el tiempo de generar el pronóstico, no de entrenar).
- **Antes de resumir un paper en una oración, leerlo (subagente con WebFetch al texto completo) y citar solo lo que afirma**; lo que "todo el mundo sabe" de un método no se le atribuye a una cita que no lo dice.

### 5. Nada de causalidad inventada ni de repetir lo ya dicho

- Mal: `Sobre esa base los sistemas operativos extendieron sus horizontes: la versión 12 del GEFS corre 31 simulaciones hasta 35 días...` (la base de datos S2S no causó la extensión, y los horizontes ya se dieron en 1.1).
- Bien: `Entre esos centros están los dos sistemas ya mencionados: el GEFS, con 31 miembros por corrida, y el sistema de pronóstico extendido del ECMWF, con un ensamble de 101 miembros.` (la versión con el "101" suelto al final la devolvió la cátedra: una cifra nunca queda colgada por elipsis; se repite el sustantivo).

### 6. Enlazar párrafos, no dejarlos sueltos

Si una oración presenta algo, el párrafo siguiente lo retoma con esas palabras.

- `...ni aprovecha las señales de gran escala que anticipan la lluvia en la región.` → párrafo siguiente: `La literatura regional identificó cuáles son esas señales.`

Las aclaraciones van dentro del elemento que aclaran, no en el párrafo siguiente: la nota sobre para qué sirve la interfaz web se puso dentro del objetivo 6, no antes de las exclusiones.

### 7. Preferencias de formato explícitas del autor

- **Sin dos puntos** cuando puede ser punto seguido (`la salida útil es una probabilidad. La pregunta ya no es...`).
- **Sin tablas** si no aportan: eliminó la tabla comparativa del estado del arte (el xlsx la sugiere, pero 3 de las 4 memorias CEIA aprobadas no la tienen). Si no hay ninguna tabla en el documento, **comentar `\listoftables`** para que no quede un índice vacío.
- **Sin referencias a capítulos que aún no existen**: nada de `\ref{Chapter2}`..`\ref{Chapter5}` mientras esos capítulos sean esqueletos, ni párrafo de recorrido al final del capítulo.
- **Miembro** vs. **simulaciones** (de un ensamble): el autor prefería "simulaciones", pero aceptó "miembros" en la redacción que propuso la cátedra para el estado del arte. Usar la que ya esté en el párrafo; no mezclar las dos en la misma oración.
- Etiqueta de eje en TikZ: separarla de la última marca (`\node[anchor=north east] at (17.5,-0.62)`), no dejarla pisando el número.

### 8. Alcance: decir lo que se hizo, no lo que se planeó

Si algo se construyó, va como objetivo aunque el charter lo excluyera (caso del servicio web y la interfaz de consulta), y el desvío se declara en `informe_de_avance_notas.txt`. A la inversa: no prometer lo que no se midió (comparación contra GFS/GEFS/ECMWF) ni métricas no implementadas (diagrama de confiabilidad).

Antes de escribir un objetivo, cruzar tres fuentes: **el alcance del charter** (`../plan_trabajo/charter.tex`, sección 4), **lo que el código hace** (`../desarrollo/`) y **lo que el capítulo 4 podrá reportar** (`results_global.json`). Huecos detectados así en esta sesión: faltaba el control de calidad e imputación, la definición del umbral por estación y la verificación del dataset reconstruido contra el del cliente.

### 9. Método de trabajo que funcionó

1. Escribir, compilar y **mirar el PDF renderizado** (`pdftoppm -r 60 -png -f N -l N`), no solo el log: así se detectaron la figura con rótulos superpuestos, la tabla que partía el listado y un párrafo duplicado al final del archivo.
2. Verificar siempre: `Overfull`, `Citation undefined`, `Reference undefined`, y `pdftotext memorianueva.pdf - | grep -c '??'` (debe dar 0).
3. Releer el archivo antes de cada edición: el autor edita en paralelo y hay que respetar sus cambios.
4. Cuando el autor pregunta "¿cómo puedo escribir esto?", responder con dos o tres opciones y una recomendación, no aplicar directo.

## Criterios de escritura del autor (de las correcciones del cap. 2, 2026-08-31)

Sesión completa de revisión frase por frase. El patrón dominante: el autor pidió "escribir más simple" sobre casi todo párrafo con subordinadas, aposiciones o jerga. **Escribir simple de entrada**; todos los ejemplos son reales.

### 10. Oraciones cortas; la definición va en oración aparte

- Mal: `La variable objetivo es \texttt{PPT\_GE30\_T15}, binaria, con valor 1 cuando la lluvia acumulada en los 15 días posteriores al día de emisión, sin incluirlo, alcanza los 30\,mm.`
- Bien: `La variable objetivo es \texttt{PPT\_GE30\_T15}. Es binaria y vale 1 cuando la lluvia acumulada en los 15 días posteriores al día de emisión, sin incluirlo, alcanza los 30\,mm.`

- Mal: `un árbol único se ajusta demasiado a las particularidades de la muestra con la que se entrenó` (y la versión corta "Un árbol solo se ajusta demasiado" es ambigua: se lee "solo se ajusta").
- Bien: `Un único árbol memoriza los detalles de los datos con los que se entrenó y falla frente a datos nuevos.`

### 11. Sin dos puntos ni etiqueta conceptual antes del hecho

El autor saca sistemáticamente el patrón "X es <etiqueta>: <explicación>". Decir el hecho directo.

- Mal: `El conjunto de datos final es híbrido: combina ese aporte curado con la reconstrucción desde las fuentes públicas y reúne 16\,269 filas...`
- Bien: `El conjunto de datos final combina ese aporte curado con la reconstrucción desde las fuentes públicas. Reúne 16\,269 filas diarias entre 1982 y 2026, con 40 columnas.`

También sacó el punto y coma aun donde era válido ("...la operación del flujo; en esta etapa..." → punto seguido). Ante la duda, punto.

### 12. Contar el mecanismo, no nombrar la técnica

Si el concepto se puede contar como una pequeña historia causal, eso reemplaza al término técnico. Los nombres de esquemas quedan para el cap. 3.

- Mal: `Sortear al azar los días no sirve con series autocorrelacionadas... Las alternativas respetan el orden temporal: particiones cronológicas, validación cruzada por bloques y exclusión de períodos completos, junto con la purga de las ventanas de acumulación que pisan el período reservado para evaluar.`
- Bien: `Si los días se reparten al azar entre entrenamiento y prueba, muchos días de prueba quedan pegados a días de entrenamiento casi iguales. El modelo acierta por haber visto esos vecinos y el desempeño medido resulta mejor que el real. La alternativa es separar por tiempo. Se entrena con el pasado y se prueba con períodos posteriores, o se dejan afuera bloques enteros de tiempo en cada prueba.`

- Mal: `el puntaje de Brier, error cuadrático medio entre la probabilidad emitida y la ocurrencia observada... Su descomposición separa la confiabilidad de la capacidad de discriminar situaciones.`
- Bien: `Compara cada probabilidad emitida con lo que después ocurrió, donde el evento vale 1 si sucedió y 0 si no, y promedia las diferencias al cuadrado. Un pronóstico perfecto da 0. El puntaje se puede descomponer en partes que responden dos preguntas distintas. La primera es si las probabilidades emitidas coinciden con la frecuencia real del evento. La segunda, si el modelo separa los días con evento de los días sin evento.`

### 13. Léxico rechazado en el cap. 2 (además de la lista del cap. 1)

`apartamiento` (→ "la diferencia entre cada valor y el promedio"), `sortear` (→ "repartir al azar"), `intercepto` (→ "el coeficiente $a$"), `alimenta` (→ "con X se calculan Y"), `medido en superficie` (→ "los pluviómetros en tierra"), `híbrido`, `estacionalidad marcada`, `series autocorrelacionadas`, `purga`, `muestrea el espacio de hiperparámetros`, `heterogéneos en tipo y en escala` (→ "de tipos y escalas distintas"), `índices de circulación adimensionales` (→ "índices sin unidad"), `elementos/técnicas de terceros` en la prosa (la palabra "terceros" no le gusta en el texto; queda para la consigna de la cátedra), `predicción vigente` (→ "la predicción más reciente").

### 14. Nada que dependa de algo definido después, ni deícticos vagos

- Mal: `la convención de ventanas que excluye el día de emisión` (la ventana se define recién en el párrafo siguiente).
- Bien: `la acumulación de lluvia contada desde el día siguiente al de emisión` (se explica sola).
- Mal: `adaptada al hemisferio sur en el antecedente directo del trabajo` ("¿qué trabajo?").
- Bien: `adaptada al hemisferio sur en el modelo previo del INTA y la UNLPam`.
- Mal: cerrar con `Los dos tipos de métrica hacen falta...` después de listar **tres** métricas.
- Bien: `Hacen falta métricas sobre la probabilidad y métricas sobre la alerta, porque el usuario recibe una probabilidad pero decide con un umbral.`

### 15. Atribuciones: decisiones sí, autores no

No poner apellidos de autores en la prosa (van solo en la cita) ni escribir "las definió el cliente" sobre elementos técnicos; la decisión metodológica sí se atribuye ("siguiendo el criterio del cliente").

- Mal: `se corrigió con la regresión lineal ajustada por Echevarría y colaboradores, que... y obtuvieron la relación entre ambas mediciones.`
- Bien: `siguiendo el criterio del cliente, ... se la corrigió con la regresión lineal de un estudio que comparó los valores de IMERG contra 26 estaciones pluviométricas de La Pampa \citep{echevarria2025satelites}.`

Cuidado con las citas falsas al reasignar: el autor pidió "cambiar Echevarría por Vázquez" y la respuesta correcta fue atribuir la **decisión** al cliente manteniendo la cita al estudio real (Vázquez no firma esa regresión).

### 16. Listas para elementos paralelos

Prefiere `enumerate`/`itemize` a los párrafos "En primer lugar... En segundo lugar..." cuando hay 3+ elementos comparables (lo pidió para las predictoras y para las bibliotecas). Reglas: reformular el ítem para que empiece con mayúscula cuando el nombre va en minúscula (`Los GeoTIFF se abrieron con rioxarray y rasterio.`, no `rioxarray y rasterio abren...`); sin oración de cierre que repita la presentación de la lista; el detalle largo (bloqueos) cabe como un ítem más, no como párrafo aparte.

### 17. Figuras de mapas (Google Earth)

Flujo asentado con las figuras 2.1-2.3: partir de los originales de `../desarrollo/notebooks/images/`, recortar el panel de UI y el limbo terrestre ("aro de luz"), y redibujar los rótulos ilegibles con PIL (Arial Bold, amarillo `(255,228,80)` con borde oscuro, tamaño ~22 px por cada 1000 px de ancho), en español (Brasil, Perú). Para borrar rótulos sobre celdas de color: relleno por columna; degradé vertical solo si la franja no pisa un límite entre celdas (si lo pisa, color plano de la celda que contiene el texto). Sobre fondo satelital no se borra: se dibuja encima centrado en el rótulo viejo. La fuente va como nota al pie con el texto `Figura elaborada con Google Earth \citep{google2026earth}.` (ver regla 39; la cátedra corrigió "Elaborada" por "Figura elaborada"). `\mbox{}` para nombres que no deben cortarse con guion (FastAPI).

## Correcciones de la cátedra sobre los caps. 1 y 2 (revisión del 2026-09-04, Lionel Gutiérrez)

Primera devolución externa. Todos los comentarios fueron de **forma**, no de contenido: el texto se entiende, pero la cátedra marca cada desvío de un criterio único. El autor aplicó los del cap. 1 (portada, resumen y `Chapter1.tex`); los del cap. 2 siguen pendientes (ver lista al final). **Estas reglas se aplican en todo capítulo nuevo antes de mostrarlo.**

### 18. Siglas: sigla primero, expansión entre paréntesis, una sola vez

- Formato único en toda la memoria: `INTA (Instituto Nacional de Tecnología Agropecuaria)`, `GFS (\textit{Global Forecast System})`. La cátedra marcó como error el orden inverso (`\textit{Global Forecast System} (GFS)`) y pidió "unificar criterios y controlar todos los casos".
- Una vez definida, la sigla se usa siempre sola. Volver a escribir "Organización Meteorológica Mundial" después de haber definido OMM fue marcado ("ya la mencionaste antes, usaría la sigla directamente").
- Si la sigla es de otro capítulo pero el lector la va a leer en este, igual vale la definición previa: no se redefine.
- Antes de entregar: `grep -o '\\textit{[^}]*} ([A-Z][A-Za-z0-9+]*)' Chapters/*.tex` debe dar vacío (expansión-primero), y cada sigla debe aparecer expandida una sola vez en todo el documento.

### 19. Nada de símbolos matemáticos ni fechas numéricas en la prosa

- `$\geq$\,30\,mm` en un párrafo → `mayor o igual a 30 mm`. `$\leq$\,5\,mm` → `menor o igual a 5 mm`. Los símbolos quedan para ecuaciones y figuras (en la figura 1.1 se aceptaron).
- Fechas en letras: `15 de enero de 1982`, nunca `15/01/1982` ("queda más prolijo").
- Ecuaciones: sin coma ni punto dentro del entorno `equation` después del paréntesis de cierre (`\right),` fue marcado "quitar"). La puntuación va en el texto siguiente ("donde...") o se omite.

### 20. Puntuación que la cátedra corrige sistemáticamente

- **Coma antes de "y"**: no va cuando une dos oraciones o cierra una enumeración simple (`El índice se calcula para cualquier día y la sequía previa es...`; `su uso en investigación y el conjunto del INTA`: la cátedra marcó "sin coma"). Sí va cuando la enumeración tiene ítems que ya contienen "y" y hace falta separar el último (`las fuentes de datos y las variables del modelo, las técnicas de aprendizaje automático aplicadas, y las herramientas y la infraestructura`: la cátedra la agregó). Criterio: coma antes de "y" solo para desambiguar.
- **Sin punto y coma** en prosa: `no tiene registro; el resto` → la cátedra puso coma; si las dos partes son oraciones completas, punto seguido. Coincide con la regla 11.
- **Inciso entre dos comas**: `Los predictores son, además, de distinto tipo`, no `son además de distinto tipo`.
- **Sin comillas** salvo cita textual (regla en Tipografía).

### 21. Epígrafes cortos; la explicación va en el texto

- El epígrafe dice qué se ve y de dónde salió, en una o dos líneas. La cátedra devolvió el de la figura 1.1 ("todo esto no va en el epígrafe, que quede explicado en el texto y el epígrafe sea algo corto") y el de la tabla 2.1 ("podés explicar estas referencias antes en el texto cuando presentas la figura así el lector tiene la referencia").
- Las leyendas de siglas (`CPC: Climate Prediction Center; OISST: ...`) se resuelven definiendo las siglas en el párrafo que presenta la tabla, con el formato de la regla 18. Si eso ya está hecho, el epígrafe no las repite.
- Frases de mecanismo (`La precipitación y la humedad relativa entran al modelo como media de área sobre este recuadro`) se sacan del epígrafe ("esto quitalo") y, si hacen falta, van al párrafo previo.
- Fuente de figuras propias con herramienta externa: nota al pie con `Figura elaborada con Google Earth \citep{...}.` (regla 39).
- Esto **reemplaza** la pauta vieja de "epígrafe detallado, entendible sin el cuerpo": prevalece la corrección de la cátedra.
- **Caso resuelto con la tabla 2.1 (2026-09-05).** Epígrafe final: `\caption{Fuentes de datos utilizadas por el sistema.}`, sin `\caption[corto]{largo}` porque ya es corto. Las siglas que aparecen en las celdas (CPC, OISST, RMM, BoM) se definen en el párrafo que presenta la tabla, en una oración que enumera las fuentes (`Las fuentes utilizadas son el producto satelital IMERG (...), el análisis del GFS, ...`), y las que ya se definieron en el cap. 1 (GPM, MJO, AAO) no se redefinen. Después de esa oración, las expansiones repetidas más abajo en el capítulo se sacan. El autor rechazó separar esa enumeración en un párrafo aparte (repetía "fuentes públicas") y el conector "En concreto": la oración va pegada al párrafo, sin conector.
- Tablas del cuerpo: `\small` dentro del entorno `table` es aceptable y ayuda a que entren en la página de su párrafo (ver regla 25).

### 22. Nombrar el tema concreto, no la categoría

- Título de sección: `Introducción general al pronóstico meteorológico`, no `Introducción general al tema` ("acá poné al pronóstico meteorológico o a qué tema específico se hace la introducción"). Vale para toda sección: el título dice de qué habla.
- Lugares y fenómenos con su sustantivo la primera vez: `el norte de la provincia de La Pampa`, `el fenómeno El Niño-Oscilación del Sur`, `el estado del fenómeno del Niño`, `la sequía de los años 2008-2009`. Las siguientes menciones pueden ir cortas.
- Cifras nunca por elipsis (`..., 101`): repetir el sustantivo (`con un ensamble de 101 miembros`).

### 23. Deícticos y verbos que la cátedra rechaza

- `Este escenario justifica un enfoque...`: "Este" al inicio de párrafo refiriendo a todo lo anterior fue marcado, y `justifica` también ("reemplazar por otra palabra más correcta"). Alternativas: `Por esas razones se eligió un enfoque...`, `Ese conjunto de limitaciones llevó a...`.
- Párrafo que introduce el enfoque propio: "falta introducir un poco más al lector". Antes de decir "se usa aprendizaje automático" hay que decir que existen varios métodos que mejoran a los modelos dinámicos y por qué se elige uno. Una oración puente alcanza.
- Conectores de enumeración cortos: `mientras que los estudios...` en vez de `y los estudios...` cuando la segunda parte contrasta con la primera.

### 24. Listas: mismo formato en todos los ítems

- Ítem con nombre y desarrollo: `Variables locales: la sequía previa ..., la cantidad de días ... y la humedad relativa media de 5 días.` Dos puntos y minúscula tras el nombre, no `Variables locales. La sequía previa...`. La cátedra pidió "igual formato en puntos siguientes": una vez elegido, todos los ítems de la lista lo siguen.
- Sigue valiendo la regla de la cátedra original: cada ítem empieza con mayúscula y termina en punto.

### 25. Flotantes: nunca un párrafo aislado entre dos flotantes

- Con `[htbp]` LaTeX puede dejar un párrafo de cuatro líneas entre una tabla y una figura ("cuidado que te quedó este párrafo en medio de la imagen y tabla... lo importante que no queden párrafos en medio de figura y/o tablas"). Al mirar el PDF renderizado (regla 9), controlar que cada flotante quede pegado al texto que lo presenta y que entre dos flotantes haya o bien nada o bien un bloque de texto completo.
- Soluciones en orden de preferencia: reordenar los párrafos para que la mención al flotante quede justo antes; `\FloatBarrier`; achicar la imagen (`width=.7\textwidth`) para que entre en la misma página que su párrafo ("fijate si podés subir esto arriba así no queda tan lejos del texto, sino achicá un poquito la imagen"); `\clearpage` solo como último recurso.
- Cuando se saca texto de un epígrafe (regla 21), la tabla se achica y puede subir: recompilar y volver a mirar la página.
- **Caso resuelto con la tabla 2.1 (2026-09-05).** Con el epígrafe corto la tabla seguía cayendo arriba de la página siguiente y partía el párrafo de la ecuación. Lo que funcionó, en este orden: `\begin{table}[!htbp]` (el `!` relaja los límites de tamaño), `\small` antes del `tabular` y una columna 3 mm más angosta para que entre en el espacio libre, y `\FloatBarrier` después de `\end{table}` (paquete `placeins`, ya cargado en `memorianueva.tex`) para que nunca pase de su párrafo. Si el flotante no entra, `\FloatBarrier` solo deja un hueco al pie de página: primero achicar, después barrera.
- **Ancho de las figuras de mapa**: `width=\textwidth`, no 0.85. El autor pidió agrandar la 2.2 "para que vaya acorde al ancho del texto"; todas las figuras de página completa se alinean con los márgenes del texto.

### 26. Resumen: sin párrafo de "qué se hizo"

La cátedra quitó del resumen el párrafo que enumeraba lo automatizado y la validación ("quitar esto"). El resumen queda en dos partes: qué es el sistema y para quién, y qué conocimientos de la especialización se aplicaron. Redacción fijada: `Para su implementación fueron fundamentales los conocimientos adquiridos durante la especialización en...` ("durante" evita "en... en").

### 27. Portada

Pertenencia de la directora solo con la sigla de la universidad: `Dra. Carolina Salto (UNLPam)`, sin laboratorio ni facultad ("dejarías solo UNLPam que es la sigla de la Universidad").

## Criterios de escritura del autor (de la revisión del cap. 3, 2026-09-08 a 2026-09-12)

Sesión de revisión frase por frase de las seis secciones del cap. 3, que lo llevó de 22 a 16 páginas. Estas reglas continúan las 1-27 y explican la mayor parte de los cambios pedidos.

### 28. Escribir en positivo

El autor rechaza abrir una oración con lo que el sistema no hace. "El modelo no predice punto por punto" → "El modelo emite una sola probabilidad por día". "En la corrida diaria `build_dataset` no rehace el conjunto entero. Reescribe solo las últimas 16 filas" → "En la corrida diaria `build_dataset` reescribe solo las últimas 16 filas". Lo mismo con "no es un producto final", que sí acepta cuando es una salvedad y no la idea principal.

### 29. Presentar el objeto antes de decir qué se hace con él

"Por último agrega una fila al historial… Ese historial es el registro del desempeño" → "El historial es el registro del desempeño de cada reentrenamiento. Por último se le agrega una fila…". Pidió el mismo reordenamiento para la ficha del modelo. Vale también para las etapas: si el párrafo dice "Antes de particionar", primero hay que haber dicho para qué se particiona.

### 30. Sin referencias cruzadas a otras secciones

En el cap. 3 se sacaron casi todas las de la forma "según se explica en la sección~\ref{...}". Sobreviven solo las de figuras, tablas y ecuaciones. Si el lector necesita el dato, se repite en dos palabras; si no, se saca. Tampoco se anuncia lo que viene después: el cierre del capítulo no debe decir "los ensayos se presentan en el capítulo de ensayos y resultados".

### 31. El capítulo describe lo implementado, no de dónde salió

Se eliminaron todas las menciones a "los programas del cliente", "el modelo previo del INTA", "la versión anterior del pipeline" y "la grilla de tres valores fijos del cliente". La comparación con el antecedente va al cap. 1 y al cap. 4, no al 3. Excepción: cuando la decisión metodológica es del cliente y hay que atribuirla (regla 15), o cuando el dato viene de su planilla.

### 32. Cifras que se van y cifras que quedan

Se sacaron: las tasas de evento por estación en la sección del umbral, la grilla 0,30-0,75, los pesos 0,45/0,35/0,20 del score, el piso de sensibilidad numérico, las 630 filas purgadas, el 4 % del conjunto, los AUC del experimento de control, los AUC de global contra estacional, y la tabla completa de tiempos. Quedan las que el lector necesita para entender el diseño: 38 variables, 12 particiones, 15 días, 16 filas, 3 días de tolerancia, 7 días de ventana, 10 días de imputación. **Los tiempos del flujo se reponen en el cap. 4** (están en la memoria de proyecto `tiempos-flujo-diario`).

### 33. Revisar el párrafo entero, no la oración

Casi todas las devoluciones fueron por repetición de un sustantivo a dos o tres oraciones de distancia: umbral, caja, área, zona, servicio, mapa, estación, entrenamiento, hiperparámetros, variable, archivo, corrida. Al reescribir una oración hay que releer el párrafo completo y contar. Sinónimos que aceptó: caja → recuadro → región → área de referencia; servicio → API (solo si ya se definió la sigla); estación → período del año.

### 34. Los nombres del texto y los de la figura o tabla tienen que coincidir

Pidió que el párrafo nombrara los hiperparámetros con la misma descripción de la tabla ("fracción de filas por árbol") y en el mismo orden que las filas, y que el párrafo que presenta una figura nombrara todas sus cajas. A la inversa: si una caja sale del diagrama, su nombre sale del texto (pasó con `join_downloads`).

### 35. Figuras: etiquetas cortas y el mecanismo en la prosa

Criterio aplicado a las cinco figuras TikZ del capítulo. Cada caja lleva un rótulo de una línea, todas del mismo alto y ancho, sin descripciones adentro, sin notas al pie del diagrama y sin líneas de tiempo. Todo lo que explicaba el dibujo pasó al párrafo que lo presenta. Los diagramas se rehacen en formato horizontal cuando eso los hace más bajos y permite que entren en la misma página que su párrafo. Las flechas no se cruzan ni con otras ni con un rótulo, y ninguna caja toca a otra ni a una línea de vida.

### 36. Escala de las figuras

Todas usan `\resizebox` sobre el `tikzpicture`, así que el tamaño aparente de la letra depende de la proporción entre el ancho natural del dibujo y su contenido, no del `font=` declarado. Para que una figura tenga la letra del mismo tamaño que las otras del capítulo hay que ensanchar el dibujo, no cambiar el `font`. Factores que quedaron: 0,74 (fig. 3.6, para que entre con su párrafo), 0,94 (fig. 3.5) y `\textwidth` en el resto. Verificar siempre en el PDF renderizado, no en el log.

### 37. Verificar contra el código antes de afirmar

Errores reales detectados en esta sesión y corregidos: las regularizaciones L1 y L2 actúan sobre los pesos de las hojas, no sobre la cantidad de cortes (eso es `gamma`, que no se busca); el reentrenamiento diario reajusta el modelo sobre todo el conjunto de entrenamiento y no es un ajuste incremental sobre los datos nuevos; el día de emisión queda 1 a 3 días antes de la última corrida, no antes de "hoy"; la temperatura máxima se descarga en un archivo por año y no en uno con la serie completa; la captura de la interfaz no muestra el marcador del punto consultado ni el bloque de detalles técnicos. Cuando el autor pregunta "¿esto es así?", la respuesta se busca en `../desarrollo/` y se cita el archivo y la línea.

### 38. Trampa de edición con scripts

Nunca cortar un bloque con `s.index()` sobre una frase que puede aparecer más de una vez en el archivo. En esta sesión la frase "y la interfaz de consulta sobre el mapa" aparecía en la sección 3.1 y al final de la 3.5, y el corte duplicó las secciones 3.2 a 3.5 enteras. Verificar siempre que el índice de cierre sea mayor que el de apertura, y controlar la estructura con `grep -n "^\\section"` después de cada edición grande.

## Criterios de escritura del autor (de la redacción y revisión del cap. 5, 2026-09-13)

El cap. 5 se planificó en modo plan (xlsx, 4 memorias de ejemplo analizadas por subagentes, caps. 1-4 releídos), se redactó, pasó por tres QA en paralelo (fidelidad contra caps. 1-4, forma de la cátedra, estilo) y un cuarto cruce contra `../plan_trabajo/charter.tex`, y después el autor lo revisó frase por frase. Quedó en 2,4 páginas (39-41): párrafo introductorio, 5.1 con un `itemize` de seis ítems (uno por objetivo específico del cap. 1, en el mismo orden) más tres párrafos (antecedente, verano, desvíos), 5.2 con un `itemize` de cinco asignaturas, 5.3 en tres párrafos (datos, modelo, sistema). Sin cifras, sin tablas ni figuras, una sola cita (`vazquez2026rf`).

### 48. El cap. 5 solo afirma lo que ya está escrito, y el QA de fidelidad lo comprueba frase por frase

Tres errores reales que el QA detectó en el borrador: decir que en verano el modelo no aporta "frente a la climatología" (el cap. 4 muestra que sí la supera en Brier; lo correcto es que no separa los días con evento de los sin evento); reformular los tres puntos abiertos del antecedente (el cap. 1 dice: conjunto armado a mano, ajuste único, sin reentrenamiento; no inventar otros); usar "calibración" para el entrenamiento en General Pico (en los caps. 2 y 4 es solo la coincidencia entre probabilidad y frecuencia). Toda causa que no esté en los caps. 1-4 se saca aunque sea cierta (el "porque no se descargaron los pronósticos" de los modelos globales).

### 49. Léxico: el término se busca con `grep` en los caps. 1-4 y se copia; si el autor no lo reconoce, se cambia aunque exista

Rechazados en esta sesión y su reemplazo: "produjeron" (estaba en el cap. 3, igual se cambió por "que usó cada entrenamiento"); "vigente" (→ "el que está en servicio", cap. 3); "interacciones como variables" (→ "el calendario y las interacciones", cap. 3); "publica la predicción sin intervención" (→ la redacción literal del objetivo 5: "genera la predicción sin intervención, controla que no falten datos"); "interfaz web" junto a "servicio web" (→ "interfaz de consulta", objetivo 6); "pesaron" y "se aplicaron" (→ "las cinco más relevantes"); "región de referencia" y "área de referencia" cuando "área" o "región" ya está en la oración (→ "recuadro de General Pico"); "necesitarían una versión preparada para ese mismo despliegue" (→ "una versión definitiva", para no repetir "producción"). Repeticiones marcadas una por una: corrida, diferencias, web, área, región, producción. Releer el párrafo entero después de cada cambio (regla 33 sigue vigente).

### 50. Desvíos respecto del plan: anunciar los frentes y recorrerlos en orden, sin contar puntos

"El trabajo se apartó del plan en cuatro puntos" seguido de oraciones sin orden fue devuelto. Redacción aceptada: "El trabajo se apartó del plan en los datos, en la evaluación y en el sistema. En los datos, ... En la evaluación, ... En el sistema, ... Por último, ..." (el esquema de ordenadores de los caps. 1-3). Lo que dice el charter y hay que respetar al declarar desvíos: la interfaz gráfica estaba excluida, el servicio web no; el orquestador era una tarea planificada (WBS 4.2) y lo excluido es la puesta en producción; la comparación contra GFS/GEFS/ECMWF era el riesgo 2, la tarea 3.7 y el criterio de verificación de dos requerimientos, así que se declara como "el plan preveía... no se hizo"; el cómputo de la UNLPam no es un desvío sino un recurso que no hizo falta (el charter ya preveía la computadora personal como respaldo). El autor decidió no traer al cap. 5 el cronograma ni los riesgos del charter y sacó la oración sobre la sequía previa como cambio de definición. Queda a su criterio agregar una oración sobre el riesgo 3 (calidad de las series), que el xlsx pide.

### 51. Cada oración del trabajo futuro se engancha con la anterior

La oración "Entrenar con varios puntos permitiría..." quedó suelta hasta que se le antepuso la limitación actual con las palabras del cap. 3 ("la predicción es hoy la misma para cualquier punto del recuadro, porque las variables locales son promedios de área"). El cierre anuncia la idea y después contrasta: "queda el paso a producción. El flujo se puede desplegar sin cambios en un orquestador... El servicio web y la interfaz de consulta, en cambio, se construyeron como demostración y necesitarían una versión definitiva". El autor pidió explicitar qué parte no necesita cambios y cuál sí.

### 52. Sección 5.2: asignaturas con los nombres del resumen, en orden alfabético

Redacción fijada: "El trabajo tomó contenidos de varias asignaturas de la especialización. Las cinco más relevantes fueron las siguientes:" y un `itemize` con "Nombre de la asignatura: aplicación concreta." con los nombres que ya tenía el resumen y en orden alfabético: Análisis de datos, Aprendizaje de máquina, Gestión de proyectos, Operaciones de aprendizaje de máquina, Probabilidad y estadística. El resumen conserva su propio orden (recorrido del trabajo). El autor descartó los nombres oficiales del plan CEIA (con "I" y "para Inteligencia Artificial"): los nombres del resumen mandan. Las 4 memorias de ejemplo no tienen esta sección; se incluye porque el xlsx la exige.

### 53. Lo que el autor sacó del cap. 5 y no hay que reponer

El párrafo de técnicas útiles y menos útiles (validación temporal, umbral por estación, imputación, bloqueos binarios sin uso, sequía previa en verano, frecuencia mayor en prueba); la oración "Reentrenarlo con más peso en los últimos años corregiría las probabilidades altas y el umbral"; la oración sobre la sequía previa como cambio respecto del plan. El párrafo introductorio se reescribe al final para reflejar solo lo que quedó.

## Como escribir correctamente

Pasos para escribir:
* Elegir el tema.
* Recopilar, ordenar y clasificar información.
* Formular el plan general del escrito.
* Redactar y reformular el borrador.
* Redactar el trabajo definitivo.
* Revisarlo antes de la presentación o entrega.

Principios:
CLARIDAD
* Correcta sintaxis.
* Transparencia expositiva.
* Simplificar lo complejo.

Ejemplo mal:
“Es por esto que logrando generar las señales que el equipo mide para la toma de decisiones es posible verificar su comportamiento”.
Ejemplo bien (corregido):
“El comportamiento se puede verificar con la generación de señales que mide el equipo…”.

CONCISIÓN
* Menos es más.
* Precisión en el lenguaje.
* Evitar lo superfluo y la redundancia.

Ejemplo mal:
“A continuación, se procede a mencionar algunos instrumentos disponibles a nivel comercial y de uso común en diversas instituciones, para aportar una mejor comprensión del dispositivo en general y tener una noción de sus capacidades”.
Ejemplo bien (corregido):
“A continuación, se mencionarán instrumentos disponibles a nivel comercial y de uso común en diversas instituciones, para comprender el dispositivo y sus capacidades”.

SENCILLEZ
* Expresar ideas sin artificios ni adornos.

Ejemplo mal:
“El objetivo del proyecto es la elaboración debidamente fundamentada y con un robusto marco teórico de un modelo de inteligencia artificial que mediante el análisis

de vibraciones mecánicas permita predecir fallas en los rodamientos de maquinarias industriales además se espera que dicho modelo sea adaptable a distintos sistemas de

ingesta de datos”.
Ejemplo bien (corregido):
“El objetivo del proyecto es elaborar un modelo de inteligencia artificial que permita predecir fallas en los rodamientos de maquinarias industriales mediante el análisis

de vibraciones mecánicas. Además, se espera que dicho modelo se adapte a distintos sistemas de ingesta de datos”.

COHERENCIA
* Unidad temática: Todo gira en torno a un tema.
* Relación semántica: Todas las partes se relacionan entre sí.
* Orden y progresión: Información ordenada y progresión temática.

Ejemplo mal:
“Me gusta la música clásica y mañana tengo un examen de Lengua. El euro es la moneda de la Unión Europea. La ballena es un mamífero y a mí me encanta la pizza y montar en bicicleta”. 
Ejemplo bien (corregido):
“Me gusta la música clásica. Mi compositor favorito es Beethoven. Precisamente el próximo viernes la Orquesta Nacional interpreta la novena sinfonía en el auditorio municipal. Pienso asistir con mi amigo Marcos. Ya tenemos las entradas”. 

ADECUACIÓN
* Adaptar el texto a la situación comunicativa:
* Relación informal/formal.
* Lenguaje coloquial/culto.
* Intención (informar, persuadir, enseñar, etc.).
* Canal oral/escrito.

Ejemplo mal:
“Las mediciones salieron mal porque el osciloscopio mostraba cosas raras en la pantalla”.
Ejemplo bien (corregido):
“Las mediciones no fueron confiables porque el osciloscopio presentaba fluctuaciones en la señal mostrada en la pantalla”.

COHESIÓN
* Mecanismo de conexión: Enlace entre las oraciones a nivel formal.
* Producto de relaciones: Un texto no es solo la suma de las oraciones que lo componen, sino el producto de las relaciones entre ellas.

Mecanismos de cohesion:
- Elipsis: Con ella se omiten términos que ya aparecieron.
Ejemplos:
¿El multímetro marcaba 5 voltios? Sí, lo hacía. (lo suprimido: el multímetro marcaba 5 voltios).
El osciloscopio mostró ruido en la señal. Estaba saturado. (lo suprimido: el osciloscopio).
Se conectó el circuito en la protoboard. Allí aparecieron interferencias. (lo suprimido: en la protoboard).

- Mecanismos léxicos: Consisten en repetir un término o concepto, en forma idéntica o mediante sinónimos, antónimos, hiperónimos, hipónimos.
* Sinónimos (diferentes palabras con el mismo significado): universidad, casa de altos estudios.
Ejemplo: “El microcontrolador procesa la señal. Esta unidad de control también gestiona la comunicación.”
* Antónimos (términos opuestos para marcar contraste): ausente-presente. 
Ejemplo: “El LED se enciende cuando hay tensión y se apaga cuando el circuito queda abierto.”

- Conectores: Permiten relacionar distintas partes del texto. Facilitan la comprensión. Dan pistas, marcas, señales de conexión.
* Adición: y, además, de igual forma.
* Corrección: Mejor dicho, o sea.
* Cierre discursivo: En fin, por fin, por último.
* Ejemplificación: por ejemplo, como, tal como.
* Explicación: es decir, esto es, a saber.
* Oposición: pero, sin embargo.
* Consecuencia o causa: luego, por lo tanto, por consiguiente.
* Ordenadores del discurso: en primer lugar, para terminar, a continuación.

Ejemplo mal:
«El cliente de este proyecto es el CTO de la empresa, quien espera recibir un desarrollo al terminar la especialización con los requerimientos solicitados. El cliente valora un desarrollo económico pero funcional…».
Ejemplo bien (corregido):
«La extracción folicular generalmente no puede realizarse en un entorno de laboratorio, sino que se realiza en campos donde se realiza la crianza de las vacas, los ovocitos deben ser transportados desde el campo al laboratorio».

Ejemplo mal:
“Se diseñó la etapa de alimentación. El microcontrolador ESP32 hace lecturas de sensores. Los datos van por Wi-Fi. Hubo pruebas en el laboratorio. Se programó el sistema.”
Ejemplo bien (corregido):
“En primer lugar, se diseñó la etapa de alimentación para garantizar una tensión estable de 5 V. Luego, se implementó el microcontrolador ESP32 encargado de la lectura de sensores. Además, se programó la transmisión de datos por Wi-Fi hacia la base de datos. Por último, se verificó el funcionamiento del sistema mediante pruebas en laboratorio.”


Tips para lograr concision y claridad:
* Oraciones cortas y claras: mejor dos frases simples que una larga.
* Párrafos breves: una idea por párrafo, máximo 120 palabras.
* Economía de palabras: escribir de manera simple y precisa, evitar repeticiones de términos.

Ejemplo mal:
“El circuito funcionaba correctamente y los resultados fueron presentados claramente en el informe.”
Ejemplo bien (corregido):
“El circuito funcionaba correctamente y los resultados se presentaron con claridad en el informe.”

Ejemplo mal:
“El circuito de control, el cual fue diseñado en KiCad, incluye un microcontrolador ESP32, el cual se conecta a sensores de temperatura, los cuales permiten medir diferentes puntos del sistema”.
Ejemplo bien (corregido):
“El circuito de control fue diseñado en KiCad. Incluye un microcontrolador ESP32 conectado a sensores de temperatura que miden diferentes puntos del sistema”.


Signos de puntuacion
Importancia:
* No son un detalle: hacen al sentido del texto.
* Marcan pausas y entonación.
* Estructuran y organizan la información.
* Dan coherencia y cohesión.
* Diferencian entre un texto claro y uno confuso.

Dos puntos
* Introducen una enumeración o lista.
* Se usan antes de citas textuales.
* Nunca se usan después de preposiciones.
* Después de los dos puntos se escribe con minúscula (salvo en nombres propios o citas textuales).

Punto y coma
* Pausa intermedia entre coma y punto.
* Une oraciones relacionadas sin separarlas del todo.
* Separa elementos complejos en una lista.



Ejemplo bien:
a. La industria, especialmente en sus yacimientos, tiene grandes deficiencias.
Ejemplo mal:
b. La industria, especialmente en sus yacimientos tiene grandes deficiencias.
Ejemplo mal:
c. La industria especialmente en sus yacimientos, tiene grandes deficiencias.


Ejemplo mal:
a. Mis amigos, mis hermanos, y yo nos vemos siempre en el café Berlín.
Ejemplo mal:
b. La clave de esta solución, se enfoca en su capacidad de resolver problemas.
Ejemplo bien:
c. En consecuencia, me tendrá que devolver el dinero.

Ejemplo mal:
a. Si vienes más tarde; no podremos ir al cine.
Ejemplo bien:
b. Se reunieron Pérez, el director; Díaz, el intendente; y Báez, el doctor.
Ejemplo mal:
c. Tiene pocas posibilidades; aunque ha presentado toda la documentación.

Ejemplo mal:
a. El marco jurídico data de 1967. Del cual la República Argentina es miembro.
Ejemplo mal:
b. Título: Evaluador de microcontroladores para misiones espaciales.
Ejemplo bien:
c. Carlos paseaba por Buzios. El calor era abrasador, pero no se quejaba.

Ejemplo bien:
a. ¡Ojalá 2022 sea un gran año!
Ejemplo mal:
b. ¡Ojalá 2.022 sea un gran año!
Ejemplo mal:
c. ¡Ojalá 2 022 sea un gran año!

Ejemplo mal:
a. ¿Cuántos años tiene usted?.
Ejemplo mal:
b. ¡Qué lindo día!.
Ejemplo mal:
c. Si no te apuras….
Ejemplo bien:
d. ¡Sálvese quien pueda!

Ejemplo mal:
a. Ella me dijo: “No te quiero ver más”. 
Ejemplo bien:
b. El trabajo fue realizado por: Marta, Virginia y Milagros. 
Ejemplo mal:
c. Apenas tiene gasolina: no podrá ir muy lejos con ese coche.




Mas ejemplos:

Ejemplo bien:
a. La Directora General inaugurará la nueva planta eólica.
Ejemplo mal:
b. El presidente ha convocado sesiones extraordinarias en el Congreso.
Ejemplo bien:
c. Juan Carlos se recibió de Ingeniero el Martes 1 de Junio. 

Ejemplo mal:
a. Hemos rediseñado la estrategia de ventas logrando el 23% más de ganancias. 
Ejemplo bien:
b. Escapó de Alcatraz cavando un túnel.
Ejemplo bien:
c. Jaime caminó dando saltitos.

Ejemplo mal:
a. Me dijo que ésta mañana vendría.
Ejemplo bien:
b. Quien no quiera ir que no vaya.
Ejemplo mal:
c. Tiene sólo dos horas para estudiar.
Ejemplo mal:
d. Preguntó donde debía ir. 

Ejemplo mal:
a. 25 Gr. de azúcar.
Ejemplo bien:
b. 25 g de azúcar.
Ejemplo mal:
c. 25g de azúcar. 


Tips:
* Mayúsculas: Nunca usar en cargos, meses, días de la semana (sust. comunes). Solo usarlas en nombres propios. Nunca usarlas luego de dos puntos.
* El mismo / La misma: Solo usarlo como adjetivo, no con valor anafórico. Reemplazarlo por pronombres demostrativos, posesivos o personales (por ejemplo, «estos», «mi», «él»).
* El cual / La cual: Siempre que se pueda, utilizar el pronombre relativo «que» en vez de «lo cual/la cual».

Gerundio
* No usar gerundio de posterioridad

Ejemplo mal:
“El microcontrolador registró los datos de temperatura, enviándolos después a la nube.”
Ejemplo bien (corregido):
“El microcontrolador registró los datos de temperatura y luego los envió a la nube.”


Mayúsculas y minúsculas
* Mantener siempre el mismo criterio en todo el documento.
Ejemplo: no escribir en una parte “Sistema de Control de Potencia” y en otra “sistema de control de potencia”.

Enumeraciones con ítems
* Ser consistente: todos con mayúscula inicial y punto final, o todos en minúscula sin punto.

Cursivas
* Utilizarlas en los términos extranjeros.

Uso de términos
* Elegir una forma y sostenerla: Wi-Fi o wifi, microcontrolador o uC, pero no ir alternando.
* Evitar variantes incorrectas o mezclas (descripto/descrito).

Uso de siglas o abreviaturas
* Explicar siempre la primera vez que aparecen.
Ejemplo: “Se utilizó un microcontrolador ESP32 (MCU) para la lectura de sensores” (después se puede usar solo “MCU”).

Cifras y símbolos o unidades de medida
* Siempre dejar un espacio entre número y unidad o símbolo.
Correcto: 12 V – Incorrecto: 12V.

Persona que narra
* Usar forma impersonal (se midió, se realizó).
* Evitar primera persona singular (yo) o plural (nosotros).
Incorrecto: “Nuestra problemática es la no existencia de un arrancador para el SoC mencionado en párrafos anteriores. Por ende, se plantea desarrollar…”. 

Uso de los términos “proyecto” y “trabajo”
* Proyecto: está en desarrollo.
* Trabajo: ya se realizó.
Incorrecto: “Mi proyecto se basa en utilizar imágenes multiespectrales para detectar el estado fenológico en que se encuentran los cultivos. Este trabajo que voy a realizar viene con una colaboración con el INTA”.

Epígrafes
* Siempre terminan con punto final.




### 39. La fuente de la figura va en nota al pie, no en el epígrafe (cátedra, 2026-09-09)

Lionel Gutiérrez marcó sobre la figura 2.1: "estas aclaraciones las pondría como nota al pie, lo mismo en las siguientes figuras". Reemplaza el criterio anterior de cerrar el epígrafe con la fuente.

```latex
\caption[corto]{Texto del epígrafe.\protect\footnotemark{}}
\label{fig:x}
\end{figure}
\footnotetext{Figura elaborada con Google Earth \citep{google2026earth}.}
```

Aplicado a las figuras 2.1-2.3 el 2026-09-12: con `[htbp]` y estas tres páginas, cada nota cae al pie de la página de su figura. Verificar siempre en el PDF renderizado (regla 9): si la nota se separa de la figura, achicar la imagen o mover el flotante, no volver al epígrafe.

## Criterios de escritura del autor (de la redacción y revisión del cap. 4, 2026-09-12 y 2026-09-13)

El cap. 4 se escribió con subagentes y después se revisó frase por frase, igual que el cap. 3. Quedó en 10 páginas (29-38), 3666 palabras, con 4 secciones, 7 figuras, 4 tablas y 2 ecuaciones. Estas reglas continúan las 1-39.

### 40. Toda cifra del texto se tiene que poder leer en la figura o la tabla que la acompaña

El párrafo de errores por mes daba conteos (32 falsos positivos de 60 días) mientras la figura graficaba porcentajes, y decía "uno de cada cuatro del total" justo donde la barra marca 53 %. El autor lo devolvió como "los números no son los mismos que se ven en la imagen". Los conteos eran correctos: el problema es que la figura no permitía verificarlos y una de las dos cifras de septiembre chocaba con la otra. Al presentar un resultado junto a un flotante, usar la misma unidad que el flotante y dejar en el texto solo las cifras que el flotante no muestra.

Controlar además que las sumas cierren. La lista del calendario daba 19+18+6+5 = 48 contra un total de 49 porque faltaba la quinta variable, `season_JASO`, con el 1 %. Los seis grupos suman 100 y hay que poder comprobarlo leyendo el párrafo.

### 41. Ningún término que aparezca una sola vez en la memoria

El autor marcó uno por uno: régimen de lluvia, desfase, cifra (como sinónimo de métrica), cadencia diaria, hiperparámetros reutilizados, caché, habilidad, estados en que termina una descarga. Antes de escribir un sustantivo técnico, `grep` en los capítulos 1 a 3 y usar el que ya está. Equivalencias que quedaron fijadas en el cap. 4:

| No usar | Usar |
|---|---|
| régimen de lluvia | frecuencia del evento |
| habilidad | poder predictivo |
| la cadencia diaria se rompió | el flujo estuvo días sin correr |
| hiperparámetros reutilizados, caché | sin búsqueda, el modelo ya guardado |
| el conjunto del INTA | el conjunto histórico del INTA |
| la reconstrucción | los días reconstruidos desde las fuentes públicas |
| AUC prueba global | AUC prueba, o el área medida sobre la prueba completa |
| interfaz | interfaz web |

### 42. Definir la medida antes de compararla

El párrafo que contrapone la importancia de XGBoost con la del bosque aleatorio no se entendía porque "ganancia" nunca se había definido. La definición va en el párrafo que presenta la figura, en una línea: la ganancia mide cuánto mejora el modelo cada vez que usa esa variable. Vale para cualquier magnitud que después se compare con otra.

### 43. Un resultado incómodo se escribe en positivo

El área bajo la curva ROC medida sobre la prueba completa (0,875) supera a la de cualquier estación por separado porque el calendario ya ordena verano sobre invierno. La primera redacción cerraba con "ese valor mide el ciclo anual y no la calidad del pronóstico", y el autor pidió "que no suene a que el trabajo que hicimos está mal". La versión final usa el mismo dato para sostener la decisión de informar por estación. Regla: el hallazgo justifica un criterio del trabajo, no denuncia un error.

### 44. Figuras de resultados

Se generan todas con `../desarrollo/notebooks/figuras_cap4.py`, que lee los artefactos y escribe PDF vectoriales en `Figures/`. Lecciones de esta sesión:

- El tamaño aparente de la letra depende de la relación entre el ancho natural del PDF y el `width` del `\includegraphics`, igual que con `\resizebox` en TikZ (regla 36). Guardar siempre con `bbox_inches="tight", pad_inches=0.02`: recorta el margen muerto bajo las leyendas y deja todas las figuras en unos 500 pt de ancho, que es lo que iguala la letra entre ellas.
- Paleta fija por estación (NDJF `#2E5FA3`, MAMJ `#D9772E`, JASO `#1F9E6E`) y por grupo de variables. Al elegir un color nuevo, mirar qué barras quedan adyacentes en el gráfico, no solo la leyenda: el magenta del calendario se descartó por su vecindad con el violeta de bloqueos y el celeste por llamativo; quedó un verde azulado apagado.
- El texto nunca nombra un color. Las series se identifican por su rótulo y los grupos por "el color del grupo al que pertenece", así un cambio de paleta no obliga a tocar la prosa.
- `\mbox{XGBoost}` en los epígrafes para que el nombre no se parta con guion (regla 17).

### 45. Dos tablas en una página

Cuando una tabla junta dos temas, se separa en dos. Para que las dos entren donde entraba la original: un solo párrafo que anuncie las dos, sin `\FloatBarrier` entre ellas y con la barrera solo al final. Si aun así la segunda se va de página, acortar el párrafo de presentación antes que bajar el cuerpo a `\footnotesize`; el `\small` de la regla 25 se mantiene en todas.

### 46. Nunca inventar una cifra, aunque se pida

El paso de entrenamiento con el modelo ya guardado corrió una sola vez y midió 0,268 s. El autor pidió escribir "0,3 a 0,4" como mínimo y máximo. Corresponde decir con una oración que ese valor no sale de ninguna medición, aplicar lo que el autor decida y dejar constancia. No negociar la cifra ni repetir la objeción.

### 47. Al borrar un párrafo, decir qué evidencia se pierde

En esta revisión salieron la tabla de nueve publicaciones del modelo, el párrafo del control de cobertura y el relato de las diez corridas. Con ellos se fueron tres resultados que no están en ningún otro lado: que ninguna corrida se detuvo por el tope de días faltantes, que una corrida interrumpida se retomó 91 segundos después sin repetir trabajo, y la corrida lanzada tras 43 días sin correr. Avisarlo en una oración al informar el cambio, sin reponerlo por cuenta propia.

## Correcciones de la cátedra sobre el cap. 4 y revisión del autor (2026-09-24)

Comentarios de Lionel Gutiérrez sobre la sección 4.4 y el plan de evaluación, y la revisión frase por frase del texto nuevo. Continúan las reglas 1-53.

### 54. La cátedra pide evidencia real del sistema funcionando

Sobre la sección 4.4: "más allá que en la figura 3.8 mostrar la IU de la aplicación, sería interesante sumar acá alguna imagen de las pruebas o de las corridas en metaflow". Se resolvió con la figura 4.8 (`fig:corridaMetaflow`, `Figures/corrida_metaflow.pdf`), generada por `../desarrollo/notebooks/figura_corrida_metaflow.py`. El script lee los `0.runtime_stdout.log` (formato MFLOG, hora UTC) de la corrida `1789246965736599` del 12 de septiembre de 2026 en `../desarrollo/.metaflow/PronoseqDailyFlow/` y copia el formato y los colores de la consola de Metaflow 2.19.35 (`cli.py`, `runtime.py` del venv). Arma la ventana con `rich` (`export_svg`) y la pasa a PDF con `rsvg-convert`.

- Es un extracto (unas 44 líneas) y los tres puntos en vertical marcan los tramos quitados.
- Retoques declarados, que no son del registro: los PID son ficticios (Metaflow no los guarda), la línea del comando `$ uv run flow run --dias 50 --reuse-params false` se dedujo de los parámetros, las horas de `Task is starting/finished` salen de `0.attempt.json` y `0.DONE.lock`, el aviso de GPM partido en dos líneas va unido, la ruta de `serving` está acortada y se sacó ", cadencia diaria rota" (término rechazado, regla 41). Todo retoque va en el script, nunca editando el PDF a mano.
- A `\textwidth` la letra queda en unos 7 pt y las líneas largas se parten como en una terminal real. La figura ocupa casi una página.
- Epígrafe corto y sin nota al pie, porque es propia (igual que la 3.8).

### 55. El párrafo que presenta una corrida real

- Se presenta en presente ("se presentan los registros de Metaflow") y la corrida se relata en pasado ("arrancaron", "empezó", "duró", "tardó"). No mezclar los tiempos dentro del relato.
- En la prosa no se nombran los pasos por su identificador si los demás del mismo párrafo no lo llevan. El autor sacó `\texttt{publish}` ("dejó el modelo disponible" → "el modelo quedó disponible y se recargó el servicio web") y `\texttt{join\_downloads}` del relato.
- El identificador que aparece en la figura va en la tabla: la fila "Control de cobertura" de la tabla 4.4 pasó a `\texttt{join\_downloads}` y el párrafo que la presenta dice "El control de cobertura figura como \texttt{join\_downloads}". Así texto, tabla y figura coinciden (regla 34).
- Fidelidad (regla 40): los dos `[unavailable]` son archivos que las fuentes todavía no publicaron. Los `AVISO cobertura` son tres días sin datos anteriores a la ventana de 7 días, que no son esos dos archivos. No confundirlos.
- Rechazados en esta revisión: "Esos huecos solo se informan" (repite "informó"), "no cuentan para el corte" ("queda mal"), "faltantes" dos veces en dos oraciones seguidas. Quedó: "Informó dos archivos que las fuentes todavía no publicaron y avisó de tres días sin datos anteriores a la ventana de 7 días. Esos faltantes quedaban dentro de lo tolerado, así que el flujo siguió."

### 56. Cifras de cuatro dígitos con separador de miles

La cátedra marcó "1019 filas" (4:34). El documento ya usaba el separador en cuatro cifras (`3\,400`, `4\,700` en el cap. 1) y en la misma oración `15\,265`. Criterio único: toda cifra de cuatro o más dígitos lleva `\,` (`1\,019`), salvo los años y los niveles de presión (`1000\,hPa`, por convención). Corregido en 4:34 y 3:343. Pendiente de confirmar con el autor: el rango `200 a 1000` de `n\_estimators` en la tabla de hiperparámetros del cap. 3 (3:518).

### 57. Ante un comentario ambiguo de la cátedra, no reescribir la oración

El primer intento sobre "1019 filas" reescribió la aposición (", 1019 filas en total" → "y suma 1019 filas") y el autor lo devolvió: "mejorar para ser fiel a la corrección". Cuando el comentario solo cita un fragmento, buscar primero un error de forma en ese fragmento (formato de cifra, sigla, tilde) contra el criterio del resto del documento con `grep`, y cambiar solo eso.


## Correcciones de la cátedra sobre tablas y formatos (revisión del 2026-10-01)

Comentarios de forma sobre las tablas 2.1 y 3.1 y sobre los nombres de formatos, aplicados el 2026-10-02. Continúan las reglas 1-57.

### 58. Las celdas descriptivas de una tabla terminan en punto

"Sumar un punto final a cada una de las características de las variables" (tabla 2.1, columna Variable) y "finalizar con punto final cada contenido de definición por fila" (tabla 3.1, columna Definición). La regla se aplica solo a la columna de texto descriptivo. Las columnas de valores cortos (fuente, resolución, inicio, formato, `No aplica`, `Media de área`) quedan sin punto. El punto va antes del `&`. Después del cambio, mirar la página renderizada: un punto puede agregar una línea a la celda y mover la tabla de página.

### 59. Formatos de archivo en `\texttt{}`, solo donde se marcó

La cátedra pidió `\texttt{}` para "GRIB2, GeoTIFF, NetCDF" en la oración del cap. 3 sobre el directorio `data/` (3:96). El autor extendió el criterio a `\texttt{CSV}` y `\texttt{JSON}` en el mismo bloque del cap. 3 (sección 3.1 y paquete `serving`). **Decisión del autor: cambiar solo lo que la cátedra marca.** Las demás menciones de los formatos siguen en redonda (tabla 2.1, cap. 2 líneas 36, 53, 55 y 119-121, cap. 4 línea 270). No propagar el cambio por la regla de "un mismo identificador conserva el formato" sin que el autor lo pida.

### 60. Dos puntos antes de una ecuación en display

El autor agregó dos puntos al final de la oración que presenta una ecuación en el cap. 4: "El HSS se define en la ecuación~\ref{eq:hss}:" y "...\citep{murphy1973partition, wilks2011stats}:". La puntuación va en el texto previo a la ecuación, nunca dentro del entorno `equation` (regla 19).

### 61. Tablas cortas al ancho natural, no a `\textwidth`

Sobre las tablas 4.1 y 4.2 la cátedra pidió "acortar un poco la extensión del espacio entre las columnas... para evitar el excedente". Con `tabular*{\textwidth}` y `\extracolsep{\fill}` las columnas quedaban separadas por huecos grandes. Se pasaron a `tabular` común (`{l c c}` y `{l l c}`), del ancho de su contenido, con un poco más de aire entre columnas: `\setlength{\tabcolsep}{12pt}` en la 4.1 y `{10pt}` en la 4.2 (el valor por defecto es 6 pt). El autor probó igualar el ancho de las dos y lo descartó: anchos distintos, levemente más holgados. Solo se cambiaron esas dos; la 4.3 y la 4.4 siguen con `tabular*` hasta que la cátedra las marque (regla 59).
