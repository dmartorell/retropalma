# Cierre de 0A · Auditoría de Research y FMM (#24)

**Decisión del responsable (25-12-2026):** aceptar 0A con la corrección auditada de #25 y autorizar la [preparación de 0B](../../docs/specs/phase-0b-render-poc.md), no su implementación. #25 y #24 se cerraron tras la verificación. El resto del informe conserva el estado observado durante la auditoría.

**Recomendación: continuar con la versión corregida, no con el catálogo de FMM.** En `main` local, `db14c61` **más los cambios sin commit de [#25](https://github.com/dmartorell/retropalma/issues/25)**, el Hueco de parcela 2 llega al borrador y al Snapshot sin convertirse en Observación. En `db14c61` solo se perdía al exportar: el dictamen anterior era corregir. La nueva recomendación presupone conservar el cambio auditado y someterlo a la decisión del responsable. Ni el código base por sí solo ni el estado de los tickets justifican avanzar.

| Veredicto | Motivo decisivo |
| --- | --- |
| **Validez técnica: válida para el PoC con #25 local** | Se satisfacen las puertas de §13 con las pruebas actuales y los registros históricos de ejecución real e intercambio. Comprobé de nuevo ambos recorridos y la conservación del desconocido de §4.3 en JSON y Markdown. No es certificación de proveedores en vivo ni de una reconstrucción histórica. |
| **Calidad histórica del modelo: no evaluable en FMM** | El textual no tuvo originales en #10/#13. El visual sí recibió píxeles en la repetición de #18, con 4 respuestas inválidas de 8 y sin evaluación histórica individual. Hay problemas operativos demostrados, no una tasa de acierto. |
| **Utilidad documental de FMM para Render: insuficiente** | Ninguna Observación revisada, fechada y publicable sostiene una entrada en un sector y corte concretos. No procede exigir ni producir un Snapshot de campo vacío. Las pistas sí sirven para investigar. |

## Alcance y nivel de prueba

Regla de decisión: [#1](https://github.com/dmartorell/retropalma/issues/1), [#24](https://github.com/dmartorell/retropalma/issues/24), [especificación vigente](../../docs/specs/phase-0a-research-poc.md) §§3.4, 13 y 17–19 y [rúbrica FMM](README.md#veredictos-de-cierre). Consulté cuerpos y comentarios y las dependencias nativas de #24: [#18](https://github.com/dmartorell/retropalma/issues/18), [#22](https://github.com/dmartorell/retropalma/issues/22) y [#23](https://github.com/dmartorell/retropalma/issues/23) cerradas, #25 aún abierta y bloqueante en GitHub al verificar. La matriz evalúa comportamiento, no cierre administrativo. Para identificar el parche local: `git diff -- retropalma tests README.md | shasum -a 256` → `d9e99044effac5ae947e27000a17dc82ed618fe6c0be9184166ab5018b1faf02` (excluye este informe y su índice). El [cambio de estrategia de #18](cierre-18.md) sustituye la exigencia de revisión individual de la [auditoría de `adc4891`](auditoria-0a.md), no los controles de publicación.

**Actual** = código inspeccionado y prueba offline en este corte; **histórica** = ejecución documentada, no repetida; **omitida** = prueba identificada y no ejecutada; **no demostrada** = no hay base suficiente para afirmar el resultado. Solo lectura de GitHub mediante `gh` y documentación versionada; pruebas adicionales en directorio temporal con material sintético. No abrí originales, catálogos congelados ni prototipos privados. No revalidé sus hashes, aislamiento, servicios vivos, permisos externos ni rendimiento del M1. No hubo inferencia real nueva, coste remoto ni transferencia de Evidencias.

## Recorridos #22 y #23 y comprobación independiente de #25

**#22 · Actual.** Ejecuté la [receta del Archivo](../../docs/specs/phase-0a-agent-tools.md) por CLI. `job create --fixture --tool-calls 2`, `job run 1 --model simulated-tools --authorize-archive`: `paused_limit` después de adquirir. `job resume 1 --model simulated-tools --authorize-archive --tool-calls 10`: `waiting_for_review`, 8 turnos simulados, 7 herramientas, 1 registro nuevo, 1 Propuesta pendiente, 0 replanificaciones, 0 bytes de red, 0 €; 0,0021 s activos del backend en la repetición local, no tiempo de proceso ni de revisión.

| Paso propuesto | Resultado observado tras validación y ejecución del backend |
| --- | --- |
| `search_candidates` | Candidato 1, `plano`, del índice local. |
| `acquire` | Identificador y SHA-256 del blob; todavía no es Evidencia registrada. |
| `register_evidence` | Evidencia `plano`, `new_evidence=1`, sin repetir la adquisición tras la pausa. |
| `list_evidence` | Mismo hash, derechos `cleared`, estado de parcela 2 desconocido. |
| `propose` | `job-1-5`, edificio A en el plano, con justificación y referencia, sin Decisión. |
| `list_gaps` | Parcela 2, 1974–1978, plano ilegible, contrastar con otra fuente legible. |
| `generate_report` | Mismo Hueco, un hallazgo automático, sin aportes manuales, referencias externas ni reutilización. Es un resultado de herramienta, no el Markdown publicado. |

[Backend](../../retropalma/jobs.py), `_execute`, `_archive_tool`, `_local_history`; [diez pruebas del registro](../../tests/test_agent_tools.py): `test_model_receives_every_result` compara cada evento con el `Step` recibido en el turno siguiente; `test_cli_resumes_after_acquisition_and_registration` cubre dos pausas. Se ensayan errores de nombre, argumentos y permiso, aislamiento incluso con bytes coincidentes, recuentos por procedencia, revalidación y reintento de registro fallido. El operador habilita el perfil; el modelo no elige rutas, concede permisos, revisa ni publica. No demuestra siete herramientas en Qwen, búsqueda web autónoma ni red en visión. El Hueco del Archivo es específico del fixture, no un cálculo general de cobertura.

**Reproducción por CLI.** Partir de la receta anterior en un directorio nuevo y continuar con `rp` definido allí. El primer intento de publicación debe fallar:

```sh
rp report generate 1 --crs EPSG:25831
if rp snapshot publish 1 --crs EPSG:25831; then exit 1; fi
rp proposal review job-1-5 accept --reason control
rp report generate 1 --crs EPSG:25831
rp snapshot publish 1 --crs EPSG:25831
rp proposal review job-1-5 correct --reason control --claim A
rp report generate 1 --crs EPSG:25831
rp snapshot publish 1 --crs EPSG:25831
```

**Antes, `db14c61`.** En la auditoría inicial, tras aceptar solo A, `observations: 1, gaps: []` en el borrador y `gaps: []` en el JSON v1, aunque `list_gaps` y `generate_report` ya describían la carencia del [glosario](../../GLOSSARY.md). El evento sobrevivía en SQLite. También ejecuté la nueva regresión `test_archive_gap_survives_review_and_publication` contra una copia temporal del paquete de ese commit: falla ya en la forma del Hueco, sin `status`, `job_id`, `layer` ni `sector`. No es un fallo de la suite corregida.

**Ahora, #25 local.** La misma regresión pasa. Repetí el recorrido en procesos CLI separados, comprobando también los ficheros, no solo stdout. `jobs.pending_coverage` usa eventos confirmados del Encargo y reconstruye el aviso con datos del backend; [`snapshots._build`](../../retropalma/snapshots.py) lo integra con las Decisiones. El [README de producto](../../README.md) documenta el esquema 2, independiente del número de publicación.

| Criterio de #25 | Resultado actual y evidencia |
| --- | --- |
| Continuidad, reanudación y aislamiento | **Conforme.** Una sola entrada idéntica desde las dos herramientas hasta el borrador y los JSON v1 y v2 leídos de disco: `pending`, Encargo 1, edificios, parcela 2, 1974–1978, «Plano ilegible en esta parcela», «Contrastar con otra fuente legible». Ambos Markdown publicados y los borradores tras revisión muestran esos datos y «No implica ausencia histórica». El Encargo 2 de #23 no hereda el aviso. |
| Revisión y representación segura | **Conforme.** Antes de aceptar, borrador con Hueco y cero Observaciones, sin ID de la Propuesta en Markdown; publicación denegada. Después, solo A como Observación. `pending` describe cobertura, no una Propuesta publicable. `[]` significa sin Huecos registrados, no cobertura completa. No existe resolución automática de la parcela por aceptar A. |
| Derechos, no resolubles e inmutabilidad | **Conforme en sintético.** Comparé byte a byte JSON y Markdown v1 después de v2. [Búsqueda y visión](../../tests/test_search.py) `test_visual_review_by_acquisition_and_resume` verifica la última Decisión, Hueco autorizado sin ID visual, exclusión de pendientes y restringidas y v1 intacta; `test_visual_uniform_authorized_image_skips_local_model_and_weights` contrasta aviso agregado, permiso de publicación, revocación y rechazo del Snapshot vacío. |
| Regresión offline y recorridos independientes | **Conforme.** Nueva prueba CLI de parcela 2, suite y repeticiones de #22/#23 descritas aquí. La fecha de escritura de la prueba respecto al código no se deduce del diff; sí se reprodujo el problema antes del cambio y se comprobó la regresión contra ambas versiones. |

**Control adicional de permisos.** Con `SearchCLI` de `test_search.py`, HTTP simulado y workspace nuevo: Encargo FMM de prueba con `--model-calls 1`, texto sintético local y `visual_crop("idemallorca", False)`. Tras la pausa marqué la primera Propuesta sintética `unresolvable` con motivo testigo y reanudé `visual-simulated --model-calls 40`. Añadí y acepté solo una Propuesta manual sobre el texto. Generé borrador y publicación antes y después de `job visual-rights … --revoke` con otro motivo testigo. En ambas versiones, una Observación manual y un único aviso «Cobertura visual sin verificar» con capa y sector nulos. Ninguno de los ocho IDs visuales (uno no resoluble, siete pendientes), ID de Evidencia visual, capa ni motivos testigo apareció en las salidas comprobadas. V1 intacta. El informe visual operativo sigue siendo interno. Los motivos de revisión autorizados para exportación son texto humano: deben redactarse para publicación, no se acredita un filtro semántico universal.

**#23 · Actual.** En el mismo directorio, otro Encargo nuevo `--fixture --model-calls 0 --tool-calls 0`, sin cargar el corpus ni usar `run`: `job import 2 --file … --authorize` de texto sintético → `proposal create 2` con su referencia, justificación, sector, capa, incertidumbre y `--date unknown` → `proposal review … accept` → `report generate` → `snapshot publish`. Una Observación, intervalo `[null,null]`, cero llamadas, descargas y coste. `gaps: []` en este Encargo; el Markdown advierte que no acredita cobertura completa. En workspace vacío independiente, [CLI](../../tests/test_catalog_cli.py) `test_manual_cli_from_local_file_without_agent` prueba cinco Propuestas: aceptación y corrección publicadas, rechazo y pendiente fuera, no resoluble como Hueco; original, motivo, procedencia, autoría y hash persistentes, borrador separado y v1 intacta tras v2. `test_manual_cli_checks_scope_integrity_and_current_rights` rechaza referencias ajenas, fechas inválidas, revocación y alteración del blob. Véanse [manual](../../retropalma/manual.py), [revisión](../../retropalma/reviews.py) y [comandos](../../README.md). El operador importa antes de proponer; no es continuación manual de `paused_limit` ni autoriza cualquier formato.

## Matriz de invariantes (§13)

Referencias de prueba: [CLI](../../tests/test_catalog_cli.py), [Encargos](../../tests/test_jobs.py), [Modelos](../../tests/test_models.py), [Búsqueda y visión](../../tests/test_search.py), [Regiones](../../tests/test_regions.py) y [Registro](../../tests/test_agent_tools.py). Los nombres abreviados identifican casos `test_…`.

| Invariante | Estado | Evidencia y límite |
| --- | --- | --- |
| Origen, derechos y hash o nulo | Conforme actual | [Catálogo](../../retropalma/catalog.py), CLI `import_and_inspect_offline`, `duplicate_and_reimport_preserve_sources_and_originals`, Búsqueda `reference_is_explicit_idempotent_and_never_authorizes_an_original`: blob único, adquisiciones distintas, referencia sin original. |
| Región visual comprobable; rasgo ≠ interpretación | Conforme actual en sintético | [Visión](../../retropalma/vision.py) `_apply`, [acceso](../../retropalma/visual_access.py), Regiones y `visual_review_by_acquisition_and_resume`: adquisición, hash, modelo, fecha, cuadrícula/CRS, máscara, píxel y vista reproducible. No comprobé vistas privadas. |
| Referencias y justificación | Conforme actual | `_execute`, `manual.create`, `_apply`; CLI `simulated_job_produces_audited_proposals_offline`, Búsqueda `fmm_requires_a_literal_dated_sector_and_rejects_fixture_tools`. La cita no garantiza veracidad. |
| Revisión antes de publicar | Conforme actual | `reviews.review`, `snapshots._latest_decisions`, CLI `rejected_pending_and_unresolvable_proposals_do_not_become_observations` y control visual de publicación por adquisición. La decisión no sustituye derechos. |
| Desconocidos explícitos | Conforme actual con #25 | Fecha manual nula, conflicto cartográfico y Hueco de parcela 2 preservados. La salida visual restringida usa un aviso sin identificar la adquisición. Reproducción arriba. |
| Reanudación sin duplicar ni perder decisiones | Conforme actual | CLI `resume_preserves_steps_evidence_and_review_decisions`, Registro dos pausas, Búsqueda `crop_resumes_once_after_byte_limit` y reanudación visual. |
| Contrato neutral | Conforme actual en simulación; real histórico | [Modelo](../../retropalma/model.py), Modelos `structured_tool_and_completion_across_protocols` y errores normalizados; OpenAI, Anthropic, Google y local simulados. No acredita APIs reales. |
| Intercambio sin migración | Conforme histórico; parcial actual | [#8](https://github.com/dmartorell/retropalma/issues/8), `273f7f5`: local → simulado en el mismo Encargo, alternativa válida de §7.3. Hoy `local_failure_is_safe_and_resumable_with_simulator` prueba recuperación, no éxito con pesos. No se exige intercambio visual en caliente. |
| Inmutabilidad | Conforme actual por CLI | `snapshots.publish`, CLI `review_and_publish_versioned_immutable_snapshot` y #23: ID, versión, hashes, archivos JSON y Markdown anteriores sin cambios. No protege contra edición externa. |
| Límites y pausa recuperable | Conforme actual en rutas probadas | `jobs._drive`, Encargos `limits_are_cumulative_and_invalid_transitions_leave_job_unchanged`, presupuesto previo, replanificaciones, tiempo y cancelación; Búsqueda `visual_timeout_defers_tool_without_repeating_inference`. |
| Transferencia denegada antes del envío | Conforme actual en contrato | `jobs._remote_request`, Encargos `remote_denial_precedes_inference_and_is_audited`, `external_instruction_cannot_grant_another_transfer`, `remote_grant_is_bound_to_job_and_evidence`; autorización por Encargo/Evidencia, auditoría y rechazo de material restringido. Sin envíos reales. |

## Entregables y puertas (§§18–19)

| Entregable | Estado y evidencia | Carencia o frontera |
| --- | --- | --- |
| CLI | Actual: [entrada](../../retropalma/__main__.py), #22 y #23 y pruebas de estados | `job status` permite inspeccionar; exportación al publicar. Los tres tipos de informe no son equivalentes. |
| SQLite y contenidos | Actual: `catalog.py`, `jobs.py`, deduplicación y persistencia entre comandos | No se auditó el almacenamiento privado. |
| Fixture y suite | Actual: [fixture](../../retropalma/fixture.py), acta de 1974 frente a terminación en 1977 según nota de 1978, copia, plano compatible, foto restringida y parcela ilegible | Contradicción sintética, no de FMM. |
| Contrato y simulador | Actual: Modelos y Registro, validación y efectos exclusivos del backend | Perfil acotado, sin autonomía general. |
| Modelo real, buscador y experimento | Histórica: #8, #10, #13, #18; actual: contratos de búsqueda, URL, redirección, recortes, abstención y revocación | Sin nueva comprobación en vivo; controles no equivalen a precisión histórica. |
| Revisión y Snapshot | Actual: cuatro decisiones, versiones, derechos y Huecos del esquema 2 | Confianza opcional por Observación, no por cada atributo de una frase compuesta. Conviene separar afirmaciones. |
| Catálogo, Evidencias e informes FMM | Histórica: informes abajo, registros congelados y [cierre](cierre-18.md) con verificación previa de tres entradas y seis archivos | No demostrada aquí su integridad actual. Sin Observaciones aptas; Snapshot de campo no aplicable. |
| Evaluación técnica, documental, coste y rendimiento | Este informe y registros por ejecución | Sin cronometraje humano de la repetición ni medición comparable de rendimiento entre proveedores. |
| Mejoras priorizadas | Plan al final | Requiere decisión del responsable. |

**Selecciones técnicas.** [Geometría v1](README.md#entrada-geográfica): eje actual OSM cotejado con CartoCiudad, discontinuidad de unos 160 m en esta última, buffer revisable de 300 m en EPSG:25831, GeoJSON en EPSG:4326. Suficiente para delimitar, no para fechar. [Buscador](../../retropalma/search.py): Commons operativo por prefijos públicos sin clave; [catálogos cartográficos](../../retropalma/maps.py) ampliaron la recuperación. El operador eligió consultas, no el modelo. [Modelo local](../../retropalma/local.py): Qwen2.5-0.5B-Instruct Q4_K_M con llama.cpp en M1, sin credenciales comerciales; #8 registra 6,46 s, 5 llamadas, 0 €, dos Propuestas y confusión de parcela en la segunda. El intercambio real está registrado, no reejecutado. Estas evidencias acreditan opciones usadas, no la secuencia estricta de todas las verticales: #10 ya usaba el modelo real.

**Pruebas actuales.** Python 3.13.7, `env -u RETROPALMA_GGUF PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -v`: con #25 local, 96 casos en 15,411 s, **92 correctos, 4 omitidos, 0 fallos**. En `db14c61` fueron dos pasadas de 95 casos (13,806 y 13,894 s), 91 correctos, 4 omitidos y ningún fallo de suite; faltaba la regresión de parcela 2. Omitidos por pesos locales: `test_real_fixture_and_adapter_switch`, `test_local_resume_checks_current_rights_before_inference`, `test_fmm_without_evidence_records_a_gap_not_a_historical_claim`, `test_fmm_local_resumes_with_a_verified_quote`. Las 41 pruebas de #10 y 58 de #13 con pesos son históricas, no resultados de este corte.

## Campo: qué se recuperó y cuánto costó

Todos los datos de esta sección son **históricos**. Límites por Encargo: 3.600 s activos, 30 llamadas al modelo, 100 herramientas, 1.000.000.000 B, 3 replanificaciones consecutivas sin nueva Evidencia, 0 € remotos. No sumar controles ni equiparar peticiones HTTP con herramientas. Sin transferencia de Evidencias a modelos remotos.

| Registro | Segundos activos / transcurridos | Modelo / herramientas / replanificaciones | Descarga y coste remoto | Resultado |
| --- | ---: | ---: | --- | --- |
| [#10](veredicto-0a.md), eventos 1–62 | 7,008 / 93 | 3 / 29 / 1 | 3.580 B metadatos, 0 € | 27 consultas Commons, seis títulos sin vínculo acreditado, cero originales. |
| [#13](veredicto-0a-13.md), eventos 1–25 | 8,229 / 28 | 3 / 9 / 1 | 28.673 B metadatos, 13 HTTP, 0 € | Siete búsquedas, tres fichas registradas manualmente, cero originales. |
| [#18 intento inicial](veredicto-0a-18.md), `60b4dc8`, eventos 2–14 | 6,524 / no consta | 0 / 2 / 0 | 28.573 B metadatos, 8 HTTP, 0 € | Tres avisos, tres referencias, sin `GetMap`, carga, regiones, errores de inferencia ni abstenciones. No se evaluó visión. |
| [#18 repetición real](https://github.com/dmartorell/retropalma/issues/18#issuecomment-7901279028), `cfa2dc3` | 39,95 / no consta | 8 / 11 / 0 | 1.208.620 B totales, 0 € | Dos solo referencias; una imagen interna IDEIB de 1024 × 1024. De 13 regiones, 5 sin cobertura suficiente y 8 inferencias: 3 Propuestas, 1 abstención, 3 lecturas inválidas y 1 herramienta o argumentos inválidos. |

En #10 y #13 no se importaron originales manuales ni se reutilizó catálogo. Qwen textual repitió el objetivo sin priorizar un Hueco concreto; 577/59 y 464/59 tokens de entrada/salida respectivamente. Cero Propuestas en ambos; se cotejaron seis títulos en #10, tres fichas en #13 y la muestra, sin tiempo humano separado. #18 inicial sin aportes manuales: 0 minutos de revisión **regional solo en ese intento**. En la repetición constan entrada v1 aislada, autorización del operador y recorte del proveedor, no aportes documentales adicionales acreditados. **P1–P3 pendientes en `waiting_for_review`, sin revisión individual, sin Decisiones, precisión histórica no evaluada y tiempo humano no registrado.** No se imputa cero, rechazo ni «no resoluble». No se pide repetir ni revisar esas Propuestas para cerrar 0A. Sin publicación.

La [preparación de #18](https://github.com/dmartorell/retropalma/issues/18) fue separada: una carga abortada por presión de memoria; después Qwen3-VL-4B-Instruct-4bit local, control propio, abstención válida sin identificar la franja, 6,33 s y pico MLX 3.536.132.296 B; en campo 3.536.138.228 B. En la [comparación de controles](../vision-comparison.md) ambos modelos localizaron 5/8 positivos y el 4B produjo 8/12 falsos positivos; el 8B no se midió. Riesgos: recursos del M1, falsas lecturas y cambio de tarea entre control y piloto.

### Contraste por fuente, sector, capa y periodo

[Muestra manual v1](v1/review/linea-base.md) anterior e independiente, tres vistas del sector SO, no inventario de todo el buffer. Según los registros se congelaron resultados antes del contraste. El mismo servicio repetido no es otra corroboración. #10 recuperó 0/3 fuentes; #13, 3/3 fichas pero 0/3 lecturas; #18 inicial, las mismas tres sin imágenes. La repetición no constituye una nueva evaluación individual.

| Fuente y ventana inclusiva | Lectura manual SO y capas | Diferencia en la repetición y Huecos abiertos |
| --- | --- | --- |
| M01 IDEmallorca `foto1968`, 1965–1969 | O01: superficie clara abierta | Solo referencia sin descarga autorizada. No confirma solar vacío, ausencia de edificios pequeños, viario ni uso. |
| M02 IDEmallorca `foto1973`, 1970–1980 | O02: corredor, recintos, superficies abiertas | Solo referencia sin descarga autorizada. No constan identidad o firme del vial, límites de solares, edificios, uso ni vigencia durante la década. |
| M03 IDEIB `0`, contraste 1981–1985 **sin asignar** | O03: posibles cubiertas y densidad aparente mayor | Única imagen analizada. Título 1984 frente a mención 1989–90: fecha local sin resolver. Según el cierre, el punto orientativo SO no cae en las tres ventanas propuestas; no verifica ni refuta lecturas. Sin fecha de transformación, identidad, viario ni usos. |

En el SO y fuera de él **las cuatro capas en las tres ventanas carecen de Observaciones publicables**; fuera del control tampoco hay patrón manual. No se acreditan hallazgos históricos nuevos ni contradicciones individuales con la muestra. La discordancia de fecha es de metadatos, no del modelo. [Permisos](permisos-imagenes.md): falta de acreditación no es denegación expresa. Para IDEIB se pasó de referencia a autorización interna por uso, no a publicación o transferencia. Ni ficha pública, solape de envolventes ni aceptación humana sustituyen autorización.

### Lo que no es producto

Según la [nota versionada E1–E7.3.1](experimentos-e1-e731.md), las pruebas privadas de segmentación, cruces, volúmenes y diario son externas a Research. E1 y E3 sin ejecución acreditada; E2 orienta con OSM actual; E4 dio 16/16 inciertas; E5 no prueba resolución nativa; E6 dejó 12/16 indeterminadas. E7.1 no aporta corte de 1973; en E7.2 solape con Catastro/OSM no acredita continuidad. E7.3 y E7.3.1 son hipótesis de volumen, no alturas medidas ni doce cortes observados. Ni reconocimiento del operador ni testimonios sustituyen Evidencia. No son conectores, resultados de #18 ni validación de Render.

## Prioridades y decisión propuesta

1. **Conservar la corrección verificada:** incorporar #25 con sus regresiones y documentación de esquema antes de basar una decisión en el nuevo dictamen. Si cambia el parche, repetir las comprobaciones afectadas. Mantener la distinción entre Hueco pendiente, Decisión no resoluble y falta de registros; no interpretar listas vacías como cobertura completa. Prever que futuros consumidores distingan esquema 1 y 2 sin reescribir publicaciones anteriores.
2. **Para preparar una decisión sobre 0B:** documentar un caso alternativo mejor cubierto, por ejemplo un corte posterior con huella y fecha comprobables. El [inventario CNIG](permisos-imagenes.md#alternativa-y-hueco-de-cobertura) señala una ortofoto y siete fotogramas de 1981–1986 por envolvente, no cobertura confirmada. Verificar fichero, atribución, permisos por uso, fecha efectiva y un segundo testigo independiente. Si cae en 1981–1985 será contraste, nunca prueba de los setenta; si falla, buscar otro sector con cartografía fechada y ortofoto autorizada. No trasladar licencias entre servicios.
3. **Para una futura entrega documental:** separar ocupación, forma y altura con evidencia, confianza e incertidumbre propias; controlar desplazamientos, agrupaciones y sesgo hacia edificios supervivientes. Contrastar geometría histórica con referencias actuales sin inferir continuidad. Revisar humanamente cada Observación que se pretenda publicar, revalidar derechos y entregar únicamente un Snapshot versionado e inmutable. Mantener hipótesis audiovisuales separadas según [ADR 0004](../../docs/adr/0004-historically-grounded-audiovisual-recreation.md). Registrar en adelante esfuerzo humano separado del tiempo activo.

**Continuar**, porque las puertas técnicas del PoC cuentan con evidencia y existe una ruta concreta hacia un caso mejor documentado, no porque FMM ya sea utilizable. No recomiendo detener Research ni exigir precisión visual, integración GIS o una nueva inferencia para cerrar esta auditoría. Si se mantiene solo `db14c61`, sigue vigente **corregir**. La verificación técnica de #25 y el informe de #24 no levantan por sí solos el bloqueo en GitHub. **El responsable decide si acepta #1 y autoriza otro paso.** Este informe no selecciona vuelo ni inicia 0B.
