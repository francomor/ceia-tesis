# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Guía para trabajar en este repositorio. Idioma de trabajo: **español**. Toda la prosa, comentarios, mensajes de commit y contenido del documento se escriben en español argentino, salvo términos técnicos consagrados (Machine Learning, ensamble, dataset, etc.).

## Contexto del proyecto

Plan de proyecto (Trabajo Final) para la **Carrera de Especialización en Inteligencia Artificial (CEIA)** de la FIUBA.

**Título:** *Sistema inteligente de pronóstico probabilístico subestacional de eventos de precipitación para el centro de Argentina* (sistema PRONOSEQ).

**Datos cargados en el preámbulo de `charter.tex`:**
- Autor: Ing. Franco Marcelo Morero.
- Directora: Dra. Carolina Salto, LISI -- FI-UNLPam (`saltoc@ing.unlpam.edu.ar`).
- Cliente: Ing. Pablo M. Vázquez, INTA EEA Anguil.
- Fechas: inicio 28 de abril de 2026; fin de cursada GdP 16 de junio de 2026; defensa pública diciembre de 2026.
- Acta de constitución: 600 h preliminares; costo estimado ARS 9 900 000.

**Definición operativa del índice IS15d:** probabilidad de que la precipitación acumulada en los próximos 15 días sea ≥ 30 mm, condicionada a un período previo de 20 días de sequía. Calibrado para el centro de Argentina (definido en nota al pie como noreste de La Pampa, sur de Córdoba, sur de Santa Fe y oeste de Buenos Aires).

**Tres líneas de desarrollo del trabajo final (alcance refinado en sección 4):**
1. Pipeline automatizado de ingesta y preprocesamiento de datos meteorológicos sobre las fuentes curadas por el INTA (series ~40 años).
2. Desarrollo, entrenamiento y validación del modelo IS15d evaluando familias de algoritmos de aprendizaje automático.
3. Flujo de *MLOps* de reentrenamiento periódico, validación y registro de desempeño.

**Fuera de alcance explícito (sección 4):** puesta en producción operativa, despliegue nacional, interfaces gráficas/dashboards, otras regiones, otras variables meteorológicas, otros horizontes temporales, mantenimiento posterior a la defensa.

**Fuentes citadas en notas al pie (sección 1):**
- CREA (2010) — sequía 2008-2009 (-32 % producción agrícola, -2,5 % PBI).
- Reuters (2018) — pérdidas por lluvias mal pronosticadas USD 6 000 millones.
- Bolsa de Comercio de Rosario (2023) — sequía 2022-2023 (-37 % producción, USD 24 700 millones).
- Castro y Godoy (2024) — sesgo de GFS/GEFS sobre la región pampeana.

## Estructura del repositorio

```
charter.cls              # Clase LaTeX FIUBA (Patricio Bos, LSE) — NO modificar salvo necesidad fundamentada
charter.tex              # Documento principal del plan de proyecto
charter.pdf              # Salida compilada (no editar a mano)
charter_original.pdf     # Copia de referencia del PDF original de la plantilla (no editar)
Figuras/                 # AoN.png, Gantt-2.png, diagBloques.svg (autogenerado), logoFIUBA.pdf
scripts/                 # gen_diagrama_bloques.py — genera Figuras/diagBloques.svg con matplotlib
docs/                    # Material fuente: anteproyecto, PDF del cliente Vázquez, convenio CCT FI-UNLPam/INTA, chats con la directora Salto
documentos-de-ejemplo/   # Planes finales CEIA de promociones previas (referencia de formato y nivel de detalle)
presentaciones/          # Slides de cátedra de Gestión de Proyectos
es_AR.aff                # Diccionario español Argentina (hunspell) — corrector ortográfico
es_AR.dic                # Diccionario español Argentina (hunspell)
.gitignore               # Solo excluye .DS_Store; auxiliares LaTeX deben descartarse manualmente o con latexmk -c
README.md                # Descripción mínima de la plantilla original
```

`Figuras/diagBloques.svg` se **regenera** ejecutando `python scripts/gen_diagrama_bloques.py` desde la raíz del repo (requiere `matplotlib`). Editar el SVG a mano se pierde en la próxima corrida; modificar el script en lugar del SVG.

Antes de redactar una sección nueva consultar `docs/` (definiciones agroclimáticas del cliente, anteproyecto, convenios) y `documentos-de-ejemplo/` (formato y profundidad esperados por la cátedra) para alinearse con el contenido oficial y el tono.

`charter.cls` define los comandos de metadatos (`\titulo`, `\autor`, `\director`, `\posgrado`, `\fechaINICIO`, `\fechaFINALPlan`, `\fechaFINALTrabajo`, `\cliente`, etc.). Cargar metadatos editando el preámbulo de `charter.tex`, no la clase.

Posgrado activo en `charter.tex`:
```latex
\posgrado{Carrera de Especialización en Inteligencia Artificial}
```

## Compilación

`charter.tex` carga el paquete `svg` para incluir `Figuras/diagBloques.svg` vía `\includesvg`. Requiere **Inkscape instalado y en `PATH`**, y compilar con `--shell-escape`:

```bash
pdflatex -shell-escape -interaction=nonstopmode charter.tex
pdflatex -shell-escape -interaction=nonstopmode charter.tex
```

O con `latexmk` (preferido si está disponible):

```bash
latexmk -pdf -pdflatex="pdflatex -shell-escape -interaction=nonstopmode" charter.tex
latexmk -c   # limpiar auxiliares (.aux, .log, .toc, .out)
```

Salida: `charter.pdf`. No commitear archivos auxiliares (`.aux`, `.log`, `.out`, `.toc`, `.synctex.gz`, `svg-inkscape/`).

## Convenciones de escritura

- Texto envuelto en `\begin{consigna}{red} ... \end{consigna}` corresponde a contenido de plantilla pendiente. Al completar una sección, eliminar el bloque `consigna` (incluidas las marcas de apertura/cierre) y dejar el texto definitivo en negro.
- Mantener la **tabla de "Registros de cambios"** actualizada por cada revisión entregable: agregar fila con número de revisión, detalle y fecha.
- Citas y referencias bibliográficas: actualmente se usan notas al pie numeradas (`\footnotetext[n]{...}` con `\setcounter{footnote}{n}` al cierre del bloque). Si se incorpora bibliografía formal con BibTeX/biblatex, nombrar el archivo `referencias.bib`.
- Figuras nuevas van en `Figuras/`. Preferir `.svg` (con `\includesvg`) o `.pdf` vectorial; usar `.png` solo para capturas o renders.
- Fechas en el preámbulo siguen el formato literal `"28 de abril de 2026"` (string, no parseable).

## Reglas de edición para Claude

- **No tocar `charter.cls`** salvo pedido explícito; es la clase oficial de la cátedra.
- Editar `charter.tex` por secciones; preservar la estructura existente (Acta de constitución, Registros de cambios, secciones numeradas del plan).
- Antes de reemplazar el bloque `consigna` de una sección, leer las secciones ya completadas (1 a 5) para mantener tono, registro impersonal y formato.
- Si una sección requiere figura nueva, mencionar el archivo esperado en `Figuras/` y dejar el `\includegraphics`/`\includesvg` apuntando a él aunque aún no exista.
- No introducir paquetes LaTeX nuevos sin verificar compatibilidad con `charter.cls` (basada en `article` a4paper). Paquetes ya cargados: los provistos por la clase más `svg`.
- Datos de contacto, nombres, fechas y montos: solicitar al usuario antes de inventarlos. Datos confirmados están en el preámbulo de `charter.tex` y en este archivo.

## Datos disponibles para el proyecto (informativo, no en repo)

- Modelos globales de referencia: GFS, GEFS, ECMWF.
- Fuentes meteorológicas curadas por el INTA EEA Anguil (acceso vía cliente).
- Cómputo: aportado por la Facultad de Ingeniería (UNLPam).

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



