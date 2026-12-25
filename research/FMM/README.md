# Paquete de evaluación FMM (#9)

La versión `v1` fija el Área de investigación, el Encargo y la referencia del revisor. Los informes del [primer piloto (#10)](veredicto-0a.md), del [segundo piloto (#13)](veredicto-0a-13.md) y del [piloto visual (#18)](veredicto-0a-18.md) son solo para revisión tras congelar los resultados.

El [informe de cierre de 0A (#24)](cierre-0a.md) reúne la auditoría técnica, el contraste de los pilotos y la recomendación para el responsable. Es material de revisión, no entrada para el agente.

## Entrada geográfica

- [`encargo.json`](v1/input/encargo.json): periodo principal 1970–1980 y contrastes 1965–1969 y 1981–1985, todos inclusivos.
- [`eje.geojson`](v1/input/eje.geojson): cuatro tramos consecutivos de OpenStreetMap (© OpenStreetMap contributors, ODbL), con versiones y contraste enlazados. Se comprobó la continuidad entre nodos compartidos y se cotejó contra el vial 70400002126 de CartoCiudad. Los vértices de CartoCiudad caen a menos de 7 m del eje seleccionado. CartoCiudad omite unos 160 m entre dos segmentos cerca del extremo sur; se conserva el tramo nombrado y conectado de OpenStreetMap para no cortar esa parte del eje. No se confirman aquí nombres, intersecciones ni alineaciones de época.
- [`area.geojson`](v1/input/area.geojson): polígono de aproximadamente 1 km². Para regenerarlo, cargar el eje en QGIS, reproyectar la **capa** a ETRS89 / UTM 31N (`EPSG:25831`) y aplicar un buffer de 300 m, extremos y uniones redondos, 16 segmentos por cuadrante, sin simplificación. Exportar el polígono como GeoJSON RFC 7946 (WGS84, orden longitud/latitud). Los dos GeoJSON se distribuyen en ese orden, no en metros. Registrar `EPSG:25831` como CRS de cálculo, no como CRS de sus coordenadas.

El Área es revisable. Si se cambia el eje, el radio, el Encargo o la referencia manual, crear una versión nueva. No editar `v1` para ajustar los resultados de una ejecución ya iniciada.

## Preparar una ejecución ciega

Desde la raíz del proyecto, con el paquete sin cambios locales, preparar una carpeta nueva por intento. El siguiente bloque no abre ni importa la [línea base manual](v1/review/linea-base.md):

```sh
test -z "$(git status --porcelain -- research/FMM)" &&
run=$(mktemp -d "${TMPDIR:-/tmp}/retropalma-fmm.XXXXXXXX") &&
mkdir "$run/input" "$run/results" &&
cp research/FMM/v1/input/encargo.json research/FMM/v1/input/eje.geojson \
  research/FMM/v1/input/area.geojson "$run/input/" &&
git rev-parse HEAD > "$run/results/commit.txt" &&
(cd "$run" && shasum -a 256 input/encargo.json input/eje.geojson input/area.geojson) \
  > "$run/results/input.sha256" &&
chmod a-w "$run/input" "$run/input/"* &&
printf '%s\n' "$run"
```

1. Registrar en `results/` la fecha, la versión del paquete, proveedor, modelo, herramientas, límites y cualquier aporte manual anterior o durante la ejecución. Partir de un workspace vacío en `results/`. Aplicar los límites de 0A, incluido coste remoto de 0 € por defecto. No reutilizar un catálogo con datos de referencia.
2. Dar al agente solo los tres archivos de `input/` y acceso a sus herramientas registradas. No montar el checkout ni dar acceso al archivo de revisión, los recortes o el informe de una ejecución anterior. Usar `job create --fmm input` desde la carpeta del intento con el paquete Python disponible. Se verifican los hashes de los tres archivos de v1. No sustituir el Encargo FMM por el fixture para evaluar el modelo.
3. Cerrar la recogida y guardar el estado, las Propuestas originales y el rastro de adquisición antes de consultar la línea base. Confirmar `(cd "$run" && shasum -a 256 -c results/input.sha256)`. Si hubo exposición de la referencia, marcar la ejecución como no ciega y no usarla para juzgar la calidad del modelo. Si una Fuente aparece por búsqueda independiente, no excluirla: anotar cómo se encontró.
4. Revisar con la línea base del mismo commit, en un contexto separado. Escribir decisiones, comparación, informe y eventual Snapshot en `results/` sin cambiar `input/`, la línea base ni los resultados originales. Conservar esa carpeta fuera del árbol versionado. Otro intento parte de cero y nunca sobrescribe el anterior.

## Ejecución de #10

Con el entorno local de [Qwen](../../README.md#modelo-local-opcional-e-intercambio-de-adaptador-8) activo, copiar solo el código de Research desde la raíz. Ejemplo mínimo, no una reproducción de las 27 consultas:

```sh
cp -R retropalma "$run/" && cd "$run" || exit 1
rp() { python -m retropalma research --workspace results/ws "$@"; }
rp init
rp job create --fmm input > results/create.json
rp job search 1 --provider commons --public-query 'Francesc Martí i Mora'
```

En #10 se ejecutó `rp job run 1 --model local --gguf "$RETROPALMA_GGUF" > results/original.json` sin Evidencias adquiridas. El modelo priorizó un hueco. Conservar SQLite y seguir los pasos 3 y 4 antes de consultar el [veredicto de 0A](veredicto-0a.md).

## Piloto visual (#17, ejecución de campo en #18)

**[Cierre de #18 por cambio de estrategia](cierre-18.md).** El protocolo siguiente describe el experimento original. No repetirlo ni solicitar la revisión de P1–P3 para cerrar 0A. La precisión histórica de esas Propuestas quedó sin evaluar; no son publicables.

Seguir los pasos de aislamiento y cierre anteriores y el [procedimiento visual](../../README.md#propuestas-visuales-wms-17). Registrar las declaraciones por adquisición, sin reutilizar la del recorte para análisis ni publicación. Ejecutar `job run 1 --model visual-local --weights "$PESOS_4B"` sin red. Nunca usar `visual-simulated` como resultado del piloto. Antes del contraste, congelar SQLite, `job status` y el informe interno `reports/job-1-visual.md`. Contar aparte fichas sin descarga, imágenes sin análisis, regiones descartadas por calidad, abstenciones y Propuestas solo internas. Revisar con `job regions --region … --preview` indicando Encargo y Candidato. Comprobar coordenadas, rasgo visible frente a interpretación, fecha nominal o conflictiva y las cuatro decisiones. No publicar la imagen. Sin inferencia real, marcar la calidad visual como no evaluada. Separar validez técnica, calidad del modelo y utilidad documental para Render.

La [vertical 6](../../docs/specs/phase-0a-research-poc.md#vertical-6--interpretación-visual-revisable) sustituye la recomendación de esperar un expediente textual de 1973. El texto es opcional. Los informes #10 y #13 se conservan como resultados históricos.

Consultar el [registro de permisos por capa y uso (#16)](permisos-imagenes.md), con las solicitudes pendientes y la alternativa CNIG. No incluir ese registro en la entrada del agente. Los [recortes WMS de #14](../../README.md#recortes-wms-del-área-aprobada-14) no habilitan por sí solos Propuestas. No esperar al cierre de #16. Avisar por cada uso omitido y continuar con las imágenes aptas. Si ninguna admite análisis, completar el informe con Huecos y alternativas sin puntuar al modelo sobre fichas. Con ellas, seguir el protocolo ciego en una carpeta nueva, conservar la región de cada lectura sobre la imagen y revisar cada Propuesta antes de considerar un Snapshot.

## Propuestas sobre texto autorizado (#12)

En un intento nuevo, antes de `run`, importar texto con `rp job import 1 --file RUTA --authorize` o adquirir un Candidato de Commons con `rp job acquire 1 ID_CANDIDATO --authorize` solo tras verificar su autorización. Ni una ficha pública ni un permiso local habilitan la transferencia remota.

```sh
rp job run 1 --model local --gguf "$RETROPALMA_GGUF" > results/original.json
rp job status 1
# Solo si la pausa se debe al límite de llamadas al modelo:
rp job resume 1 --model local --gguf "$RETROPALMA_GGUF" --model-calls 40 > results/resumed.json
```

El adaptador local procesa una Evidencia por turno, sin títulos ni metadatos visuales. Solo considera texto plano UTF-8, no PDF, imágenes, OCR ni formatos estructurados. Por el contexto limitado de Qwen, ofrece líneas completas de los primeros 1.000 caracteres y solicita una cita por original. Una línea larga sin salto dentro del límite puede quedar fuera. El backend comprueba vínculo al Encargo, derechos, SHA-256, cita literal, año dentro de una ventana y sector presente en la cita. La justificación distingue periodo e incertidumbre. La pertinencia, la precisión de la fecha y la interpretación del lugar requieren revisión humana. Sin Propuestas válidas, el modelo prioriza un hueco, no una ausencia histórica.

Tras cerrar la recogida, revisar con `rp proposal review ID accept --reason MOTIVO` o `correct` (con `--claim`), `reject` o `unresolvable`. Para una Observación, indicar `--uncertainty` cuando corresponda. `rp snapshot publish 1 --crs EPSG:4326` comprueba de nuevo las Evidencias y exige al menos una Observación aceptada o corregida. No usar el CRS de cálculo del buffer.

Comprobación local fuera de CI, 21-12-2026 UTC: `RETROPALMA_GGUF` con Qwen2.5-0.5B-Instruct-Q4_K_M y `llama-cpp-python` 0.3.38. `test_fmm_local_resumes_with_a_verified_quote` ejecutó el adaptador real con un texto de control, pausa tras consultar el catálogo y reanudación hasta una Propuesta pendiente. Es una comprobación técnica, no documentación histórica ni un nuevo piloto.

## Revisión de Propuestas

Registrar ID del Encargo y de la Propuesta, Evidencias citadas y procedencia, capa y sector, fecha y precisión, derechos, justificación, decisión y, si procede, texto corregido e incertidumbre. Una evidencia de contraste no acredita vigencia durante el periodo principal. Una fecha incierta que cruza periodos se conserva como incierta, sin forzarla a una ventana. La revisión no autoriza por sí sola el uso de una Evidencia.

| Decisión | Criterio |
| --- | --- |
| `accept` (aceptada sin cambios) | Las Evidencias sostienen la afirmación tal como está, incluida su precisión espacial, temporal y semántica. |
| `correct` (aceptada con corrección) | Las Evidencias sostienen una afirmación concreta al corregir el texto, la fecha, la ubicación o el grado de certeza. Conservar el original y explicar la corrección. |
| `reject` (rechazada) | La afirmación está contradicha por Evidencia revisable, confunde el objeto o queda fuera del Encargo. Registrar el motivo. |
| `unresolvable` (no resoluble) | Faltan pruebas pertinentes, legibles o consultables para decidir. Registrar la pregunta como Hueco de cobertura, no como ausencia del objeto. |

Comparar con las referencias de la línea base por Fuente (deduplicar copias del mismo original), observación, fechas y sector. Anotar coincidencias, omisiones de la muestra, hallazgos nuevos verificables y contradicciones abiertas. Un hallazgo que no figura en la muestra no es por eso un error. Reportar recuentos por decisión y explicar casos representativos, sin imponer un porcentaje de precisión en esta primera ejecución. Registrar cobertura y Huecos por capa, sector y periodo, además de tiempo, llamadas, bytes, costes, limitaciones y riesgos.

## Veredictos de cierre

Emitir los tres por separado, con IDs de Evidencias o pasos y una razón verificable. Si no se ejercitó una dimensión, indicarlo en lugar de darla por aprobada.

| Eje | Veredicto y regla |
| --- | --- |
| Validez técnica de Research | **Válida** si se verifican las puertas obligatorias del [PoC, §13](../../docs/specs/phase-0a-research-poc.md#13-invariantes-y-criterios-de-aceptación), usando también las pruebas de 0A para invariantes no ejercitados por el piloto. **No válida** si falla alguna. **No demostrada** si falta verificar alguna. La escasez documental no es un fallo técnico. |
| Calidad del modelo | Si no hubo un modelo real, no se preservó la evaluación ciega o escasean las fuentes para juzgarlo, marcar **no evaluable**. En los demás casos: **útil** si aporta hallazgos verificables o prioriza Huecos con trazabilidad y sin errores materiales; **requiere corrección** si aporta ese valor pero comete errores materiales de localización, fecha, inferencia o cita, aunque se hayan subsanado durante la revisión; **no útil** si no aporta valor verificable dadas las fuentes disponibles. Justificar frente a la muestra manual y explicitar el esfuerzo de revisión. |
| Utilidad documental de FMM para Render | **Suficiente** si observaciones revisadas y con derechos resueltos sostienen una entrada concreta para Render en un sector, periodo y capas explícitos. **Parcial** si hay documentación aprovechable pero faltan verificaciones, cobertura o permisos obtenibles con trabajo manual. **Insuficiente** si no hay base defendible para esa entrada. Indicar una fecha o zona alternativa y por qué. |

Publicar un Snapshot provisional solo si hay Observaciones aptas y revisadas. Cerrar con **continuar** si las puertas técnicas se cumplen y hay una ruta documentada a la prueba audiovisual (otro caso si FMM es insuficiente), **corregir** si falta validar una puerta o subsanar carencias concretas y volver a evaluar, o **detener** si no queda una ruta viable bajo los límites y derechos aprobados. Nombrar el siguiente paso o el motivo de cierre. No elegir aquí el primer vuelo.
