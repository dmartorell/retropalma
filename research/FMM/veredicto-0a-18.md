# FMM · Piloto visual ciego #18 · 21 de diciembre de 2026 UTC

**Corregir antes de pasar a 0B.** Se localizaron las tres fuentes de la muestra, pero ninguna imagen apta para analizar. No se evaluó la visión en FMM. No hay Observaciones publicables ni Snapshot.

## Recogida y cierre

Encargo 1, intento `retropalma-fmm.a6MgeNLN`, commit `60b4dc8a5419cd9e6be9e79143a49ea0bf3640cb`. Se siguió el [protocolo v1](README.md#preparar-una-ejecución-ciega) fuera de CI con un catálogo nuevo, una copia del paquete Python y solo las tres entradas de v1 en lectura: eje, buffer de 300 m y Encargo. Sin aportes manuales. El registro de permisos se consultó para decidir usos, no se entregó al agente. No se importaron resultados anteriores.

- Eventos 2–5: `job search` real con IDEmallorca (5 peticiones HTTP, 13.048 bytes) e IDEIB (3, 15.525 bytes). Sin errores de búsqueda. No se consultó Commons.
- Eventos 6–11: `job crop` sin autorización para cada Candidato. Tres avisos de descarga y tres referencias `reference_only`. El [cierre de #16](https://github.com/dmartorell/retropalma/issues/16) no acredita permisos ni implica denegación expresa.
- Eventos 12–14: `job run` con `visual-local` registró «Sin recortes» y terminó en `waiting_for_review`. Adaptador seleccionado: Qwen3-VL-4B-Instruct-4bit, revisión `2fd8dacbdb8f1e54b8c005f081ec5bf79c56376b`. Sin pesos aportados, carga ni simulación. Memoria y latencia de inferencia no medidas. No se comprobó la viabilidad del modelo en este intento.

Consumo frente a límites: 6,524/3.600 s activos, 2/100 llamadas a herramientas, 0/30 al modelo, 0/3 replanificaciones, 28.573/1.000.000.000 bytes (solo metadatos), 0/0 € remotos. Sin `GetMap`: no hay parámetros de petición, resolución efectiva ni SHA-256 de imagen. Los ID de referencia no son hashes de píxeles.

Antes de consultar la muestra y los informes se verificaron los tres hashes de entrada y se congelaron en `results/frozen/` fuera del repositorio:

| Artefacto | SHA-256 |
| --- | --- |
| `catalog.sqlite3` | `780ac3b923b4592b23f2a8f1b7051c0e1ec5b95dce44229eb5b7a2df297a7a5e` |
| `original.json` y `final.json` (`job status`, eventos y Propuestas) | `98c8b24096a5adf86034965a6798c6779deb804727d6adab7833b2eb545a5a58` |
| `job-1-visual.md` | `1629f053487d6e14af924b383be2b36cf9dab736bfe26701830f559eccd0b59c` |

## Contraste posterior al cierre

La [muestra manual v1](v1/review/linea-base.md) sitúa el control al suroeste del eje, cerca de `[2.6344, 39.5843]`, no en una parcela identificada. Las envolventes de servicio no acreditan cobertura legible del sector. Para **cada fila** se omitieron descarga y conservación del recorte, análisis local, derivados, conservación de interpretaciones y publicación. No faltaba solo permiso de publicación.

| Periodo | Candidato y capa | Motivo y lectura de la muestra no comprobada |
| --- | --- | --- |
| 1965–1969 | 1 · IDEmallorca `cim/foto1968` / `foto1968` · M01 | Sin licencia acreditada para el recorte. O01: superficie clara abierta. No confirma solar vacío ni descarta construcciones pequeñas. |
| 1970–1980 | 2 · IDEmallorca `cim/foto1973` / `foto1973` · M02 | Sin autorización acreditada para esta capa. O02: corredor, recintos y superficies abiertas. No identifica vía, firme, parcelas, usos ni vigencia durante la década. |
| 1981–1985 sin cubrir | 3 · IDEIB `imatges/GOIB_Ortofoto_1984_IB` / `0` · M03 | CC BY-SA anunciada sin condiciones operativas aclaradas para el recorte. 1984 nominal frente a 1989–90: sin asignar. O03: posibles cubiertas y mayor densidad aparente, sin fechar edificios ni cambios. |

[#10](veredicto-0a.md) encontró seis candidatos de Commons, ninguno de M01–M03. [#13](veredicto-0a-13.md) y #18 localizaron las mismas tres fichas, no seis corroboraciones. Ningún intento verificó O01–O03. No hay hallazgos visuales nuevos ni base para resolver la discrepancia de M03. Edificios, solares, viario y usos siguen sin Observaciones para las tres ventanas, tanto en el control como en el resto del Área.

Balance: 3 fichas sin descarga, 0 imágenes adquiridas o analizadas, 0 regiones descartadas por calidad, 0 lecturas, errores de inferencia o abstenciones. Sin intentos, no procede calcular precisión. Cero Propuestas internas o publicables: 0 aceptadas, corregidas, rechazadas o no resolubles. Esfuerzo de revisión humana de regiones: 0 regiones, 0 minutos. No se cronometró trabajo humano de preparación ni se imputó el tiempo de la muestra anterior.

## Veredictos para #1

- **Validez técnica: no demostrada de extremo a extremo en campo.** Funcionaron búsqueda, límites registrados, exclusión por permisos y cierre con Hueco. Las 7 pruebas visuales de `test_search.py` pasaron. Suite completa: 80 aprobadas, 4 omitidas. No se ejercitó la cadena real imagen → modelo → revisión.
- **Calidad visual del modelo: no evaluable.** Cero entradas de píxeles. La recuperación de fichas corresponde a los proveedores, no al modelo.
- **Utilidad documental para Render: insuficiente.** Las referencias orientan la búsqueda, pero no sostienen una entrada revisada con fecha, sector y derechos adecuados.

Próximo paso: conseguir una sola imagen real con procedencia y permisos acreditados para análisis y revisión interna, preferentemente de 1970–1980. Como alternativa, verificar huella, fecha y atribución del [Vuelo Nacional del CNIG](permisos-imagenes.md#alternativa-y-hueco-de-cobertura). Una captura de 1981–1985 serviría solo de contraste. Repetir en un workspace nuevo con pesos locales verificados y revisión humana por región. Si falta solo publicación, conservar la evaluación interna sin exportar. No se exige texto ni se elige el primer vuelo.
