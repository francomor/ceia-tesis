# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Guía para redactar el **Informe de avance** del Trabajo Final (TTFA, CEIA FIUBA). Idioma de trabajo: **español argentino**. El entregable es un archivo Word (`Informe de avance.docx`) que se edita directamente, no un LaTeX. **La memoria (`../memoria/`) es la guía principal**: el informe tiene que sonar igual que los capítulos, usar las mismas palabras y no contradecir ninguna cifra ni decisión que ya esté escrita allí. Leer `../memoria/CLAUDE.md` completo antes de escribir una línea; este archivo lo complementa, no lo reemplaza.

## Contexto del entregable

- **Qué es:** informe obligatorio de la cátedra TTFA que resume lo hecho hasta la fecha y declara el estado de tareas, requerimientos y riesgos del plan de proyecto (`../plan_trabajo/charter.tex`, revisión 4 del 30 de mayo de 2026). Los jurados lo leen antes de la defensa.
- **Entrega:** lunes 21 de septiembre de 2026, junto con el primer tercio del cap. 3, por el formulario de la cátedra (antes de la clase 4). El charter lo planificaba como tarea 5.3 (4 h) para el 23 de agosto de 2026.
- **Regla de la cátedra que gobierna todo el documento:** indicar explícitamente qué se salió del plan de proyecto o cambió, para que los jurados lo sepan. Un desvío no declarado es peor que el desvío.
- **Constancia del director:** la última página la firma la directora (Dra. Carolina Salto) e indica un porcentaje de avance de implementación. TTFA exige un mínimo del 75 %. El porcentaje lo decide el autor con la directora; **no proponerlo ni escribirlo sin que lo den.**
- **Autor:** Ing. Franco Marcelo Morero. **Directora:** Dra. Carolina Salto (UNLPam). **Cliente:** Ing. Pablo M. Vázquez, INTA EEA Anguil. Título del trabajo, literal de la memoria: *Sistema inteligente de pronóstico probabilístico subestacional de eventos de precipitación para el centro de Argentina*.

## Estructura de la carpeta

```
Informe de avance.docx     # Plantilla oficial de la cátedra (versión tradicional), generada en Google Docs. ÚNICO archivo a editar
documentos_de_ejemplo/     # Tres informes de avance CEIA 2025 (Vallejo, Conchari, Salinas) en PDF. Solo lectura
README.md                  # Descripción corta de la carpeta
CLAUDE.md                  # Este archivo
```

Fuentes fuera de la carpeta, en orden de prioridad:

1. `../memoria/Chapters/Chapter1.tex` a `Chapter5.tex` y el resumen de `../memoria/memorianueva.tex`: **lo que la memoria afirma es lo que el informe afirma**. Los seis objetivos específicos, los logros, los desvíos y el trabajo futuro ya están redactados en los caps. 1 y 5; el informe los reutiliza con las mismas palabras.
2. `../memoria/CLAUDE.md`: reglas de la cátedra y los 53 criterios de escritura del autor. Las secciones "Estilo y convenciones de la cátedra", "Reglas de la cátedra TTFA" y los bloques "Criterios de escritura del autor" aplican al informe sin cambios.
3. `../memoria/informe_de_avance_notas.txt`: notas acumuladas durante la redacción de la memoria, pensadas para este informe. Tiene cuatro secciones: 1 desvíos respecto del plan (1.1 a 1.18, con decisiones fechadas), 2 resultados parciales vigentes (fuente: corrida del 12 de septiembre de 2026), 3 cronograma, horas y riesgos, 4 pendientes administrativos. Es la **fuente de verdad de los desvíos** y de qué se declara y qué no. Si el informe declara un desvío que no está ahí, primero agregarlo a las notas.
4. `../plan_trabajo/charter.tex`: lo que el plan prometió. De ahí salen, literales, las tareas del WBS (sección 9), el camino crítico (sección 10), los requerimientos (sección 6) y los riesgos (sección 13) que van en las tablas 2, 3 y 4 del informe.
5. `documentos_de_ejemplo/`: referencia de extensión, tono y formato de las tablas. No copiar prosa de ahí.

## Estructura obligatoria del informe (plantilla de la cátedra)

La plantilla trae cuatro secciones con título fijo y una **consigna en gris** (`B7B7B7`) debajo de cada título. Aviso literal de la plantilla: "IMPORTANTE: No borrar las consignas". Se conservan todas, incluida la de la sección 1 (uno de los ejemplos la borró; no imitarlo).

| Bloque | Qué va | Estado en el docx actual |
|---|---|---|
| Portada | Título del trabajo, "Autor" + nombre con título de grado, "Director del trabajo" + nombre con título | Placeholders en rojo (`Título del Trabajo`, `Esp. Ing. Juan Perez`, `Mg. Ing. Pirulo`) |
| Encabezado | Logo UBA-FIUBA + "Informe de Avance del Trabajo Final de la Carrera de Especialización en Inteligencia Artificial" + fecha | "Carrera de Especialización o Maestría (elegir...)" y "Fecha: dd/mm/aa" en rojo. Los tres ejemplos dejaron "Carrera de Especialización en Inteligencia Artificial" y borraron la fecha del encabezado |
| Página 2 | Leyenda "Este plan de trabajo ha sido realizado en el marco de la asignatura ... entre ... y ... de ...", tabla de contenido (campo TOC), aviso IMPORTANTE, tabla de revisiones | Asignatura y meses en rojo; revisión `1.0 / Creación del documento / 01/09/2018` con fecha en rojo. Para este trabajo: Taller de Trabajo Final A, entre agosto y septiembre de 2026 |
| 1. Breve resumen del trabajo realizado hasta la fecha | Prosa continua, **de dos a tres páginas**. Es la única sección redactada | Dos párrafos vacíos después de la consigna |
| 2. Avance en las tareas | Tabla de tareas del WBS con color de estado, símbolos de costo (`**`, `*`, `$`, `$$`, `$$$`) y de tiempo (`--`, `-`, `=`, `+`, `++`), borde grueso en el camino crítico | Tabla de ejemplo de 7 tareas a reemplazar |
| 3. Cumplimiento de los requerimientos | Un requerimiento del charter por celda, con color de estado | Cuatro celdas de ejemplo (`Req #1: Tal cosa`) |
| 4. Gestión de riesgos | Un riesgo del charter por celda, con color de estado | Cuatro celdas de ejemplo (`Riesgo #1: Tal cosa`) |
| Constancia del director | Texto fijo de la cátedra con tres campos: nombre del alumno, porcentaje de avance, TTF A / TTF B; lugar y fecha, firma, aclaración | Campos entre corchetes en rojo. No está en ninguno de los tres ejemplos: es un agregado nuevo de la cátedra |

Los tres ejemplos tienen entre 8 y 10 páginas, de las cuales 2 a 3 son la sección 1 y el resto son consignas y tablas. El modelo a imitar en extensión y estructura es el de Conchari (sección 1 de unas 1200 palabras, figuras numeradas con epígrafe, desvío declarado con la decisión acordada y párrafo de cierre sobre lo que falta). De Salinas se toma el formato tabular con encabezado para requerimientos (`Req # | Requisito`) y riesgos (`Riesgo`). Ninguno incluye tabla de hitos planificado contra real, Gantt ni horas consumidas: la plantilla no lo pide y no se agrega.

Códigos de color de la plantilla: verde `00FF00`, amarillo `FFFF00`, rojo `FF0000`; celda sin pintar para tarea no iniciada; gris `CCCCCC` en los encabezados de tabla. El significado de cada color está en la consigna gris de cada sección; releerla antes de pintar.

## Sección 1: qué contar y en qué orden

La sección 1 es una versión corta y en pasado del recorrido que hacen el resumen y el cap. 5 de la memoria. Estructura recomendada, un bloque por párrafo o par de párrafos:

1. **Qué es el trabajo y para quién**, en dos o tres oraciones tomadas del resumen y del cap. 5 ("El sistema PRONOSEQ descarga los datos, construye el conjunto curado, reentrena el modelo y publica la probabilidad del índice IS15d en cada corrida."). Definir IS15d con la redacción del cap. 1: probabilidad de que la precipitación acumulada en los 15 días siguientes al día de emisión sea mayor o igual a 30 mm. La sequía previa entra como variable predictora, nunca como filtro.
2. **Qué se construyó**, siguiendo el orden de los seis objetivos específicos del cap. 1 (flujo de datos, verificación del conjunto, comparación de algoritmos, umbral y evaluación, flujo diario, servicio web e interfaz de consulta). La lista de logros del cap. 5, sección 5.1, ya tiene un ítem por objetivo con la redacción aprobada: reutilizarla. Acá pueden ir una o dos figuras (la arquitectura general del cap. 3 y la captura de la interfaz web, `../memoria/Figures/`), numeradas y con epígrafe corto terminado en punto.
3. **Resultados parciales**, con pocas cifras y solo las que sostienen una decisión del lector: el modelo supera a la climatología en las tres estaciones y separa los días con evento de los sin evento en MAMJ y JASO; en NDJF ninguna de las dos familias lo hace. Si se dan números, salen de la sección 2 de las notas (corrida del 12 de septiembre de 2026) y coinciden con la tabla 4.3 de la memoria. Nunca las cifras de julio ni las de los notebooks.
4. **Desvíos respecto del plan**, con la estructura fijada por la regla 50 de `../memoria/CLAUDE.md`: anunciar los frentes y recorrerlos en orden, sin contar puntos. Redacción aprobada del cap. 5, que el informe amplía pero no contradice:

   > El trabajo se apartó del plan en los datos, en la evaluación y en el sistema. En los datos, las variables se reconstruyeron desde fuentes públicas y no desde series ya curadas, ya que el conjunto histórico del INTA cubre solo los años previos a 2021. En la evaluación, el plan preveía comparar el modelo contra los modelos globales, pero en el trabajo las referencias fueron la climatología y el bosque aleatorio. En el sistema, la interfaz de consulta estaba excluida del alcance original y se incorporó, junto con el servicio web, como sexto objetivo para la demostración del uso del índice. El disparo automático del flujo quedó configurado y sin activar, porque exige el despliegue en producción, excluido del alcance. Por último, el cómputo comprometido por la UNLPam no hizo falta, porque todo el desarrollo y el entrenamiento se resolvieron en la computadora personal.

   El informe, a diferencia del cap. 5, **sí declara** lo que las notas piden declarar ante los jurados y el cap. 5 omitió por decisión del autor: el cambio de la sequía previa de condición del índice a variable predictora (notas 1.2), la corrección de la cifra económica de 2018 que ya se había entregado en Gestión de Proyectos (notas 1.4), el cronograma (los caps. 4 y 5 se escribieron en septiembre; el WBS 5.5 los ubicaba entre octubre y diciembre) y los riesgos que se manifestaron (sección 3 de las notas). Cada desvío lleva el hecho, la causa, la decisión tomada y con quién se acordó cuando corresponda (directora o cliente). El cómputo de la UNLPam **no** es un desvío: es un recurso que no hizo falta.
5. **Qué falta y por qué se va a terminar**: entregas restantes de la memoria según el cronograma TTFA (cap. 3 el 21/09, 28/09 y 05/10; cap. 4 el 12/10; cap. 5 cuando la cátedra lo habilite), jurados, video y presentación final. Los cinco capítulos ya están redactados y revisados al 13 de septiembre de 2026; decirlo en positivo.

Prohibido en la sección 1: ejemplos numéricos inventados, cifras de adorno, comparación contra el SMN (eliminada de la memoria el 12 de septiembre de 2026), mención de ERA5 o ERA5-Land (descargadores implementados, datos no integrados: no se reportan), "AUC de 0,95" del script R del cliente (split aleatorio, no comparable) y cualquier causa que no esté escrita en los caps. 1 a 4.

## Secciones 2 a 4: qué va en las tablas

**Tabla de tareas (sección 2).** Las 24 tareas del WBS del charter, con su numeración y nombre literales, agrupadas por paquete: 1.1 a 1.3 revisión bibliográfica (60 h), 2.1 a 2.5 pipeline de datos (140 h), 3.1 a 3.7 modelo (180 h), 4.1 a 4.3 flujo de MLOps (100 h), 5.1 a 5.6 documentación y entrega (120 h). Total planificado 600 h. Los bordes gruesos van en las tareas del camino crítico de la sección 10 del charter (diagrama AoN); leerlo, no adivinar. Lo que las notas ya establecen: los paquetes 1 a 4 están cumplidos; 3.7 no se ejecutó como estaba definida (sin comparación contra GFS, GEFS y ECMWF, reemplazada por climatología y bosque aleatorio); la API y la interfaz web son trabajo fuera del WBS; 5.3 es este informe; 5.4 y 5.5 tienen los capítulos escritos pero las entregas en curso y el video pendiente; 5.6 no iniciada. **Los símbolos de costo y tiempo por tarea y las horas reales no están registrados en ningún lado** (pendiente explícito de las notas): proponer una tabla completa al autor y que él la confirme o corrija celda por celda. No pintar ni marcar nada como decisión propia.

**Tabla de requerimientos (sección 3).** Los diez requerimientos del charter, sección 6, con su número y texto literales: funcionales 1.1 a 1.4, no funcionales 2.1 y 2.2, de datos 3.1 y 3.2, de documentación 4.1, de testing 5.1. Estado propuesto a partir de las notas, **a confirmar con el autor**: 1.1 (series curadas por el INTA) y 3.1 (datos disponibles desde fuentes curadas) se cumplieron con una reinterpretación, porque el INTA entregó planillas y direcciones y el sistema reconstruye desde fuentes públicas; 1.2 se cumple con la definición ajustada (sequía previa como predictora); 1.3 se cumple con dos familias bajo un protocolo común; 1.4 se cumple con el flujo diario, con el disparo automático configurado y sin activar; 5.1 (efectividad acordada y evaluada con el cliente, criterio de verificación "mejora respecto de los modelos base") queda parcial porque la comparación contra los modelos globales no se hizo. La reinterpretación de cada uno se explica en la sección 1, no en la celda.

**Tabla de riesgos (sección 4).** Los cinco riesgos del charter, sección 13, literales: R1 demora en la entrega de datos por parte del INTA EEA Anguil; R2 el modelo IS15d no supera a los modelos globales GFS, GEFS y ECMWF; R3 las series históricas tienen datos faltantes o de mala calidad; R4 retrasos en el cumplimiento de los plazos; R5 el cómputo de la FI-UNLPam no está disponible cuando se necesita. Lo que dicen las notas (sección 3): R1 no se manifestó como demora sino como cambio de naturaleza del insumo; R2 parcialmente (sin medición contra los modelos globales; NDJF sin poder predictivo); R3 se manifestó (fuga de información en la planilla de temperatura máxima, indicadores inconsistentes, SST semanal interpolada, corte de la serie de SST en febrero de 2023) y se mitigó con la reconstrucción propia; R4 no se manifestó; R5 resuelto con la computadora personal. El color lo decide el autor con la leyenda de la consigna.

## Estilo: lo que manda la memoria

Todo lo de `../memoria/CLAUDE.md` vale. Lo que más se olvida al pasar de LaTeX a Word:

- **Impersonal siempre.** "Se construyó", "se evaluó", "el modelo fue entrenado". Nunca "hice", "hicimos", "nuestro", "mi trabajo". Lo hecho va en pasado; lo que el lector lee, en presente ("En este informe se resume...").
- **Trabajo, no proyecto.** La cátedra distingue: proyecto es lo que está en desarrollo, trabajo lo realizado. La memoria usa "el trabajo"; el informe también. "El plan de proyecto" se llama así porque es el nombre del documento.
- **Una idea por oración; párrafos de 120 palabras como techo.** Punto seguido antes que punto y coma; sin dos puntos delante de una explicación ("X es <etiqueta>: <hecho>" se reescribe como el hecho directo).
- **Escribir en positivo** (regla 28). "El modelo emite mejores probabilidades que la climatología en las tres estaciones y separa los días con evento en MAMJ y JASO", no "el modelo no funciona en verano". Un resultado incómodo justifica un criterio del trabajo, no denuncia un error (regla 43).
- **Explicar el término, no nombrarlo** (regla 1). El lector es el jurado, no necesariamente meteorólogo. Si un término no se explica en media línea, se saca.
- **Siglas: sigla primero, expansión entre paréntesis, una sola vez** en todo el informe. `INTA (Instituto Nacional de Tecnología Agropecuaria)`, `GFS (*Global Forecast System*)`. Después, solo la sigla. La expansión extranjera va en cursiva.
- **Cursiva** solo para extranjerismos sin traducción (*pipeline*, *hindcast*, *gradient boosting*) y expansiones de siglas extranjeras. **Sin negrita** en el cuerpo (solo encabezados de tabla). **Sin comillas** salvo cita textual. **Sin raya ni guion largo** como inciso.
- **Números:** decimales con coma (0,903), miles con espacio (15 265), espacio entre número y unidad (30 mm), años sin separador. Sin símbolos matemáticos en la prosa: "mayor o igual a 30 mm". Porcentajes con espacio: 40,7 %.
- **Fechas en letras** en la prosa: "12 de septiembre de 2026", nunca 12/09/2026. Las fechas numéricas quedan solo en la tabla de revisiones y en la constancia, donde la plantilla las pide así.
- **Figuras y tablas:** siempre después de su primera mención, nombradas en minúscula ("en la figura 1 se presenta..."), epígrafe corto que termina en punto, el mecanismo explicado en el párrafo. Nunca "la siguiente figura". Texto de las figuras en español.
- **Listas:** solo para tres o más elementos paralelos, presentadas por un párrafo previo, cada ítem con mayúscula inicial y punto final, mismo formato en todos.
- **Sin referencias cruzadas** a capítulos de la memoria por número ("como se explica en el capítulo 3"); el jurado lee el informe solo. Si el dato hace falta, se repite en dos palabras.
- **Marcas de IA a eliminar:** "en resumen", "en conclusión", "en síntesis", "cabe destacar", "es importante mencionar", "se anticipa con confianza", enumeraciones de a tres, gerundios de resultado ("logrando"), "el cual", "el mismo" anafórico. Pasar el skill `humanizer` sobre toda la prosa antes de mostrarla y después releer a mano.
- **Ningún término que aparezca una sola vez**: antes de escribir un sustantivo técnico, buscarlo con `grep` en `../memoria/Chapters/` y copiar la forma que ya existe (regla 49). Si no está en la memoria, probablemente no va en el informe.

## Glosario: las palabras de la memoria

| Usar (literal) | No usar |
|---|---|
| el sistema PRONOSEQ (redonda) | Pronoseq, el proyecto PRONOSEQ |
| el índice IS15d | IS-15d, el target, la clase |
| la sequía previa (variable predictora) | condición de sequía, filtro, "se evalúa en situaciones de sequía" |
| el día de emisión | fecha de corrida, hoy |
| el conjunto curado, el conjunto de datos, el conjunto histórico del INTA | el dataset (en prosa), el conjunto del INTA |
| los días reconstruidos desde las fuentes públicas | la reconstrucción (a secas) |
| bosque aleatorio, bosques aleatorios (*random forest*, una sola vez) | Random Forest, RF |
| árboles potenciados por gradiente (*gradient boosting*); la implementación es XGBoost | potenciación de gradiente, XGB, boosting |
| la validación temporal, las 12 particiones de validación, una por mes | LOMO, leave-one-month-out, cross-validation |
| el *hindcast* (glosado la primera vez: la reconstrucción del pronóstico que el sistema habría emitido en años pasados) | repronóstico (reservado para GEFS y ECMWF), backtesting |
| la climatología (la frecuencia con la que el evento ocurrió históricamente) | baseline, línea base, modelo base (salvo al citar el charter) |
| estación (NDJF, MAMJ, JASO), el período del año | temporada (reservado para los años: "las temporadas 2024, 2025 y 2026") |
| el umbral de alerta (por estación) | punto de corte, threshold |
| la corrida (del flujo) | el run, la ejecución |
| el flujo diario, la corrida diaria, sin intervención | el flujo desatendido, el pipeline de MLOps (salvo al citar el charter) |
| el servicio web y la interfaz de consulta (sobre el mapa), la interfaz web | frontend, dashboard, interfaz gráfica, endpoint (se dice punto de acceso) |
| el área bajo la curva ROC, el puntaje de Brier, el BSS, el HSS o puntaje de habilidad de Heidke, la sensibilidad, la especificidad | AUC-ROC, score, skill, destreza, habilidad como métrica (se dice poder predictivo) |
| la frecuencia del evento | régimen de lluvia, tasa base (en prosa) |
| el recuadro de General Pico, el área de referencia, la región | la caja (repetida), noreste de La Pampa (es norte) |
| el centro de Argentina (norte de La Pampa, sur de Córdoba, sur de Santa Fe, oeste de Buenos Aires) | la región pampeana como sinónimo del área del modelo |
| el cliente, el INTA EEA Anguil; la directora | el paper, "el modelo del cliente" (en la memoria es "el antecedente directo, el modelo de bosques aleatorios del INTA y la UNLPam") |
| el análisis del GFS, el producto satelital IMERG de la misión GPM, OISST, la temperatura máxima del CPC, los índices climáticos (MJO, AAO, Niño 1+2) | ERA5, ERA5-Land (no se mencionan) |

Identificadores propios del código (`model_pipeline`, `build_dataset`, `POST /predict`, `PPT_GE30_T15`) van en fuente monoespaciada solo si el lector los necesita; en el informe casi nunca hacen falta. Nombres de tecnologías (Python, Metaflow, FastAPI, XGBoost, Optuna) en redonda.

## Cómo editar el docx

No hay Word ni LibreOffice en la máquina. `python-docx` 1.2.0 está instalado en el `.venv` de la raíz del repo (`../.venv`, Python 3.12), instalado el 2026-09-14 para este entregable; no está en `desarrollo/.venv` y no se agrega a su `pyproject.toml`. Herramientas verificadas:

```bash
# Leer el contenido actual (texto plano, pierde colores de celda)
pandoc -f docx -t markdown --wrap=none "Informe de avance.docx"

# Editar con python-docx (correr desde informe_avance/)
../.venv/bin/python script.py          # el script se escribe en $TMPDIR, no en la carpeta

# Verificar cómo se ve (única forma local de ver los colores renderizados; exportar a PDF desde Pages)
open -a Pages "Informe de avance.docx"
```

Mapa del documento tal como lo ve python-docx (`Document(...)`, 82 párrafos y 4 tablas): `paragraphs[0]` es el título (`Title`); los cuatro títulos de sección son `Heading 3` en los índices 30, 35, 52 y 60; `tables[0]` revisiones, `tables[1]` tareas (6 filas por 8 celdas de ejemplo), `tables[2]` requerimientos, `tables[3]` riesgos. Los índices cambian al insertar párrafos: ubicar siempre por texto del título, no por número fijo.

Reglas de edición del archivo:

- **Commitear el docx antes de cada sesión de edición.** Git es el respaldo; no crear copias `*_backup.docx` en la carpeta.
- El cuerpo usa solo los estilos `Title`, `Heading 3` (los cuatro títulos de sección) y `Normal`. El texto nuevo de la sección 1 va en `Normal`, insertado después de la consigna gris de la sección 1 (`paragraph.insert_paragraph_before` sobre el título de la sección 2). No inventar estilos nuevos.
- Los placeholders a completar están en **rojo** (`RGBColor(0xFF,0,0)` en el `run.font.color`); al completarlos, el texto nuevo va sin color explícito. Antes de entregar, recorrer todos los runs del cuerpo, del encabezado (`section.header`) y de las tablas y comprobar que no queda ningún run rojo fuera de las celdas de estado ni ningún texto entre corchetes.
- Las consignas grises (`B7B7B7`) no se tocan ni se mueven.
- La tabla de contenido es un campo `TOC` con `PAGEREF` a los cuatro títulos; python-docx no lo recalcula. Después de editar hay que actualizarla abriendo el archivo en Word o Pages (Pages la recalcula al exportar). Avisar al autor si no se pudo verificar.
- Las tablas de tareas, requerimientos y riesgos se reescriben reutilizando filas existentes (`copy.deepcopy(row._tr)` para agregar, `row._tr.getparent().remove(row._tr)` para quitar), así se conservan anchos y bordes de la plantilla. El color de celda se pone con un elemento `w:shd` (`w:val="clear"`, `w:fill="00FF00"`) dentro de `cell._tc.get_or_add_tcPr()`; python-docx no tiene API alta para sombreado. El borde grueso del camino crítico va con `w:tcBorders` de mayor `w:sz` en la misma `tcPr`.
- Figuras: `run.add_picture(ruta_png, width=Cm(15))` en un párrafo `Normal` centrado, con el epígrafe en el párrafo siguiente ("Figura 1. ..."). Reutilizar los PDF de `../memoria/Figures/` convertidos a PNG con `pdftoppm -r 200 -png`.
- Después de cada edición, reabrir el archivo con `Document()` y con `pandoc` para comprobar que sigue siendo válido, y mirar el PDF exportado desde Pages antes de dar por terminado.
- Nada de `.gitignore` nuevos ni archivos auxiliares en la carpeta.

## Reglas de edición para Claude

- **No inventar** horas reales, porcentaje de avance, símbolos de costo y tiempo, fechas de firma, ni nombres de jurados. Proponer con la evidencia de las notas y pedir confirmación; si el autor no lo da, dejar el campo en rojo y avisar.
- **No contradecir la memoria.** Toda cifra que entre al informe se busca en `../memoria/Chapters/Chapter4.tex` o en la sección 2 de las notas y se copia. Si las dos fuentes difieren, manda el capítulo (las notas conservan cifras de julio como referencia histórica).
- **Todo desvío que se declare tiene que estar en `../memoria/informe_de_avance_notas.txt`.** Si aparece uno nuevo, agregarlo primero a las notas con fecha y después al informe.
- **Releer el docx antes de cada edición**: el autor puede editarlo en paralelo desde Pages o Word.
- Cuando el autor pregunta cómo escribir algo, ofrecer dos o tres opciones con una recomendación en vez de aplicar directo.
- Pasar `humanizer` sobre la sección 1 antes de darla por terminada. Después releer el párrafo entero, no la oración: la mayoría de las devoluciones del autor fueron por un sustantivo repetido a dos oraciones de distancia (regla 33).
- Antes de entregar, control de forma en este orden, igual que el revisor de la cátedra: ortografía y formato, coherencia en voz alta, distribución de contenidos, explicación. Un fallo en un nivel devuelve el documento sin leer los siguientes.
- La memoria y el charter se citan por nombre de documento, no por ruta ni archivo, en la prosa del informe.
- `docs/`, `documentos_de_ejemplo/` y `../plan_trabajo/charter.tex` son solo lectura.

## Notas operativas

- `uv run` falla dentro del sandbox por la caché de `uv` (`~/.cache/uv`); usar directamente `../.venv/bin/python`, que corre sandboxeado. `pip install` dentro del sandbox falla al leer los certificados HTTPS; instalar paquetes exige desactivar el sandbox.
- `pandoc -o salida.pdf` pierde los colores de celda; para verificar el aspecto final hay que exportar desde Pages.
- Los tres PDF de ejemplo se leen con `pdftotext -layout`; las páginas se miran con `pdftoppm -r 60 -png -f N -l N`.
