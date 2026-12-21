# FMM · Segundo piloto ciego (#13) · 21 de diciembre de 2026

**Corregir antes de pasar a Render.** Research localizó las tres fuentes de la muestra, frente a ninguna en [#10](veredicto-0a.md). No recuperó ninguna de sus tres observaciones. El avance corresponde a la búsqueda cartográfica, no a la interpretación de Qwen.

## Ejecución y cierre

Encargo 1, commit `47ed426790f781dcfff1275eb0a85d31d2c287df`. Antes de buscar se reservó la [muestra manual v1](v1/review/linea-base.md) del 20 de diciembre (blob Git `1c33f0741d396e7c5102d91b3bd17fb0d8a2f9ed`). Es la misma muestra independiente y no exhaustiva de #10, no un conjunto nuevo para medir generalización. Se mantuvieron sin cambios el [Encargo](v1/input/encargo.json), el eje actual y su buffer de 300 m.

Se copió solo el paquete Python y los tres archivos de entrada a un directorio nuevo fuera del checkout. El operador eligió los proveedores y prefijos según el protocolo y conservó todas las fichas con `job reference`. No importó documentos ni reutilizó contenido o catálogos. El agente local no recibió la muestra, el informe anterior, recortes ni el checkout. Se comprobaron los SHA-256 de entrada y se congelaron SQLite, pasos y Propuestas en solo lectura antes de abrir la muestra y el informe para el contraste. No se volvió a invocar al agente.

Archivo local independiente: `~/.local/share/retropalma/runs/fmm-v1-20261221T021821Z/`. Desde ahí, `shasum -a 256 -c freeze.sha256` comprueba el catálogo y las salidas de la CLI. SHA-256 de `results/ws/catalog.sqlite3`: `56f95e06e4b064c5605c98f568c0fa8ce170549486945835a238abd4868e1202`. El de `results/original.json` coincide con `results/final.json`: `5da55b2c394622e67e67cbbd50647ba5db735f7d222c564250a013389bb25969`.

## Adquisición y esfuerzo de revisión

Eventos de `job status 1`, numerados desde 1. Las búsquedas fueron dirigidas por el operador, los Candidatos los encontró el proveedor automáticamente.

| Eventos | Operación | HTTP | Bytes | Resultado |
| --- | --- | ---: | ---: | --- |
| 2–3 | IDEmallorca | 5 | 13.048 | Candidatos 1 y 2 |
| 4–5 | IDEIB | 3 | 15.525 | Candidato 3 |
| 6–15 | Commons | 5 | 100 | Ningún candidato |
| 16–18 | Registro manual de las tres referencias | 0 | 0 | `reference_only`, sin original ni hash de contenido |
| 19–25 | Qwen2.5-0.5B-Instruct Q4_K_M local, llama-cpp-python 0.3.38 | 0 | 0 | `list_evidence` vacío, `replan`, `waiting_for_review` |

Prefijos de Commons: `Francesc Martí i Mora`, `Francisco Martí Mora Palma`, `Martí i Mora Palma`, `Es Fortí Palma 1970` y `Son Cotoner Palma 1975`. No se repitieron las 27 consultas de #10. Sus seis candidatos de Commons (audio y cinco imágenes) siguen sin vinculación verificada al sector y periodo. No se comparan tasas de rendimiento entre consultas distintas.

De 02:18:21 a 02:18:49 UTC: 28 s transcurridos, 8,229 de 3.600 s activos. Consumo: 3/30 llamadas al modelo (464 tokens de entrada, 59 de salida), 9/100 herramientas contabilizadas (7 búsquedas y 2 pasos del agente), 1/3 replanificaciones, 13 peticiones HTTP, 28.673/1.000.000.000 bytes, 0 € de 0 €. Sin transferencias de Evidencias. En #10: 93 s transcurridos, 7,008 activos, 3 llamadas al modelo, 29 herramientas, 1 replanificación, 3.580 bytes y 0 €.

El contraste exigió cotejar tres fichas, tres lecturas y una replanificación, sin inspeccionar originales. No se cronometró por separado. Como en #10, no hubo Propuestas que remitir a revisión humana: 0 aceptadas, 0 corregidas, 0 rechazadas y 0 no resolubles. Las referencias no son decisiones de revisión. Sin Observaciones aptas, no se publicó Snapshot provisional.

## Contraste por fuente y cobertura

Sector de control al suroeste del eje (2.6344, 39.5843). Se coteja el servicio de origen, no la URL concreta de cada ficha. La intersección de envolventes no prueba cobertura local. Las lecturas siguientes proceden solo de la muestra.

| Ventana inclusiva | Candidato, referencia y fuente coincidente | Lectura omitida y límites |
| --- | --- | --- |
| 1965–1969 | 1 · `reference-9b77a105…` · M01 `foto1968` | O01: zona clara abierta. No demuestra solar vacío ni descarta edificios pequeños. Sin licencia confirmada. |
| 1970–1980 | 2 · `reference-29216678…` · M02 `foto1973` | O02: corredor, recintos y superficies abiertas. No identifica la vía, firme, parcelas ni usos, ni acredita vigencia durante la década. Sin licencia confirmada. |
| 1981–1985, sin asignar | 3 · `reference-8e23414a…` · M03 `GOIB_Ortofoto_1984_IB` | O03: posibles cubiertas y mayor densidad aparente. El título indica 1984 y la descripción también menciona 1989–90. El proveedor dejó el periodo nulo. CC BY-SA sin versión confirmada ni autorización operativa. |

En las tres ventanas quedan sin Observaciones los edificios, solares, viario y usos del suelo tanto en el sector de control como en el resto del Área. Fuera del sector no hay muestra para contrastar. Ninguna fuente de la muestra omitida, ningún hallazgo adicional verificado ni afirmación contradictoria del agente. La discrepancia de M03 impide fechar la transformación respecto de 1973.

## Veredictos y siguiente paso de #1

- **Research: válida técnicamente.** Los eventos 1–25 conservan alcance, procedencia, fechas inciertas, derechos y consumo. El paso 21 excluyó las referencias sin contenido. Para las demás [puertas de 0A](../../docs/specs/phase-0a-research-poc.md#13-invariantes-y-criterios-de-aceptación), pasaron las 58 pruebas con Qwen real (`tests.log`): [CLI](../../tests/test_catalog_cli.py) para hashes, citas, justificación, desconocidos, revisión, reanudación sin duplicados, intercambio de adaptador e inmutabilidad, [encargos](../../tests/test_jobs.py), [modelos](../../tests/test_models.py) y [búsqueda](../../tests/test_search.py) para límites, contratos y bloqueo previo de transferencias. Mypy sin errores en 18 archivos. La publicación se probó con fixture, no con FMM.
- **Modelo: no evaluable.** En el evento 23 repitió el primer objetivo, igual que en #10. No priorizó un hueco concreto. Sin texto autorizado, no se ejercitó la extracción histórica de #12. No se estima precisión.
- **FMM para Render: insuficiente.** Ninguna capa tiene una Observación revisada con derechos resueltos. Como alternativa a reconstruir toda la década, acotar la comprobación al sector de control en 1973: M02 es la única pista de la muestra dentro del periodo principal. No se elige un vuelo.

**Corregir.** Obtener primero del Archivo Municipal un documento textual fechado que identifique el vial o los recintos de ese sector, con procedencia y permiso de uso local explícitos. Pedir al Consell derechos e identificación del fotograma de M02 y contrastar M03 con el índice de vuelo. Repetir en un catálogo nuevo con texto autorizado independiente de la muestra, congelar las Propuestas y someterlas a revisión humana antes de reconsiderar Render.
