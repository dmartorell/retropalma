# FMM · Veredicto de 0A · 20 de diciembre de 2026

**No pasar a Render con este catálogo.** De 27 consultas salieron seis Candidatos de fuente, ninguna Evidencia adquirida y ninguna Observación publicable. La muestra manual sí señala documentación relevante. El resultado mide lo que recuperó esta búsqueda, no lo que existe sobre la calle.

## Tres veredictos

| Eje | Veredicto | Fundamento |
| --- | --- | --- |
| Research | Válida para los invariantes técnicos de 0A | El catálogo conservó alcance, límites, consultas, candidatos y llamadas (eventos 1–62). Las 41 pruebas, incluidas las de Qwen real, pasaron. La revisión y publicación con Evidencias se comprobaron en el fixture, no en FMM. |
| Qwen2.5-0.5B-Instruct Q4_K_M | No evaluable | Sin Evidencias (58) no se puede medir interpretación histórica. Al pedir una prioridad y una búsqueda concreta, repitió el primer objetivo (60). No aportó una prioridad verificable. |
| FMM para Render | Insuficiente | Ningún candidato tiene acreditados a la vez sector, fecha pertinente y derechos. Las tres referencias manuales no autorizan una entrada de Render. No se publica Snapshot provisional. |

## Qué se ejecutó

Encargo 1, paquete [FMM v1](v1/input/encargo.json) de `8fdd0f8`. El [Área](v1/input/area.geojson) es el buffer de 300 m del eje actual, no una afirmación de trazado histórico. Se comprobaron los tres SHA-256 antes de abrir la [muestra manual](v1/review/linea-base.md). El modelo local no recibió la muestra, el checkout ni otros catálogos. Se congelaron el estado original y SQLite antes del contraste. No hubo aportaciones documentales manuales ni contenido reutilizado.

Los números de evento cuentan desde 1 en `job status 1`. El operador eligió los prefijos públicos. Commons Allimages devolvió como máximo cinco nombres por prefijo, sin paginación ni filtro espacial o temporal. El Área y los años delimitan la admisión, no garantizan que los resultados estén dentro. No se autorizaron descargas por mera coincidencia de nombre.

| Eventos | Resultado y motivo de exclusión |
| --- | --- |
| 12–13, `Martí Mora` | Candidato 1, `Martí Mora Julià, Sr Chen (veu).ogg`. El título no vincula el audio al vial ni a una fecha pertinente. |
| 38–39, `Son Cotoner` | Candidatos 2–6, `Son Cotoner-Son Serralta01.jpg` a `05.jpg`. El topónimo no sitúa las tomas en el polígono. Fecha y licencia sin verificar. No se cuentan como cinco corroboraciones. |
| Otras 25 consultas de 2–55 | Sin candidatos. Incluyeron variantes de Francesc/Francisco y Martí/Marti, Es Fortí, Son Dameto, Pascual Ribot y prefijos de Palma por década. Estos últimos no sustituyen un filtro por fecha. |
| 56–62 | Qwen consultó el catálogo vacío, pidió replanificar y terminó en `waiting_for_review`. El motivo literal fue «Busca documentación sobre edificios, solares, viario y usos del suelo dentro del Área de investigación.» No originó otra consulta. |

Esfuerzo de revisión: seis títulos, una replanificación y contraste con tres fichas manuales. No se inspeccionaron originales. No hubo Propuestas que someter a decisión humana: 0 aceptadas, 0 corregidas, 0 rechazadas y 0 no resolubles. Descartar un candidato no equivale a rechazar una Propuesta. No se calcula precisión sobre un conjunto vacío.

## Cobertura y contradicciones

En el sector de control al suroeste del eje (2.6344, 39.5843) y en el resto del buffer faltan Observaciones para las cuatro capas en los tres periodos. La tabla describe solo lo que omitió el piloto en el sector de control. No se extrapola al resto del Área.

| Periodo | Fuente y lectura de la muestra no exhaustiva | Huecos que persisten |
| --- | --- | --- |
| 1965–1969 | M01/O01, 1968: zona clara y abierta. | No confirma solar vacío, edificios pequeños, viario ni uso. Reutilización sin resolver. |
| 1970–1980 | M02/O02, 1973: corredor claro, recintos y superficies abiertas. | No identifica calle, firme, inmuebles ni uso. No acredita continuidad durante la década. Reutilización sin resolver. |
| 1981–1985 | M03/O03: formas compatibles con cubiertas y mayor densidad aparente. | No fecha edificios, transformación de solares, viario ni usos. La ficha dice 1984 pero también menciona 1989–90. No asignar el fotograma al contraste sin verificarlo. CC BY-SA sin versión confirmada ni autorización para el piloto. |

Cero coincidencias verificadas, tres fuentes y tres lecturas de la muestra omitidas, ningún hallazgo nuevo confirmado. No hay afirmaciones del piloto que contradigan la muestra. La discrepancia de M03 sigue abierta y no permite fechar el cambio respecto de 1973.

## Consumo y comprobaciones

Del evento inicial al último transcurrieron 93 s (23:57:36–23:59:09 UTC). El contador del backend mide solo operaciones. No se cronometró la revisión por separado.

| Recurso | Consumido | Límite |
| --- | ---: | ---: |
| Tiempo activo | 7,008 s | 3.600 s |
| Modelo local | 3 llamadas, 577 tokens de entrada y 59 de salida | 30 llamadas |
| Herramientas | 29: 27 búsquedas, `list_evidence` y `replan` | 100 |
| Descargas | 3.580 bytes de metadatos, 0 originales | 1.000.000.000 bytes |
| Replanificaciones consecutivas | 1 | 3 |
| Coste remoto | 0 € | 0 € |

No hubo transferencias de Evidencias. La suite de [CLI](../../tests/test_catalog_cli.py) cubre procedencia, hashes, derechos, citas, justificación, desconocidos, decisiones, reanudación, intercambio de adaptador y publicación inmutable. Las pruebas de [encargos](../../tests/test_jobs.py), [modelos](../../tests/test_models.py) y [búsqueda](../../tests/test_search.py) cubren límites, denegación previa de transferencias, contratos y adquisición. Pasaron las 41 pruebas con pesos locales y el análisis de tipos de los 15 archivos Python.

El intento `fmm-v1-20261220T235736Z` se conserva fuera de Git en `~/.local/share/retropalma/runs/`. En `results/` están el catálogo `ws/catalog.sqlite3`, las copias de cierre `original.sqlite3` y `original.json`, los parches de recogida e inferencia sobre el commit base, los manifiestos de hashes y `tests.log`. SHA-256 de `original.json`: `9ab8dc17ab66dc13434d7945061cb5226d35f1506c0a166c9f048f88ae634ed8`. El código se ajustó después del cierre para impedir publicar un Snapshot FMM vacío. No se reescribió el intento.

## Próximos pasos por prioridad

1. Admitir fichas de archivos cartográficos como referencias sin descargar originales. Comprobar primero el vuelo de 1973 en el sector suroeste: es la única vista de la muestra dentro del periodo principal y permite orientar la búsqueda de planos municipales fechados. Confirmar derechos y fotograma antes de usarla.
2. Contrastar el índice de vuelo de M03 y buscar planos que identifiquen el vial y las parcelas. Mantener abierta la fecha si no se resuelve la discrepancia. No sustituirla por el año del título.
3. Habilitar el análisis de Evidencias autorizadas en FMM. La ruta local de este intento solo evalúa huecos sin Evidencias y no puede generar Propuestas históricas. Repetir en un workspace nuevo con una referencia independiente reservada y revisión humana antes de publicar.

**Recomendación: corregir.** Ampliar la búsqueda más allá de prefijos de Commons y repetir la evaluación con fuentes fechadas y derechos comprobados antes de pasar a la prueba audiovisual.
