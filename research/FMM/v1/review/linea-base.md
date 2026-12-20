# Línea base manual FMM · v1

Solo para revisión. Consulta visual de tres vistas aéreas el 2026-12-20, antes de ejecutar Research y sin usar su catálogo, buscador ni salidas. Es una muestra, no un inventario ni un veredicto sobre la suficiencia de FMM. No se han archivado imágenes ni extraído geometrías históricas de ellas.

## Fuentes y fechas

| ID | Fuente y crédito | Fecha que respalda la Fuente | Derechos y tratamiento |
| --- | --- | --- | --- |
| FMM-M01 | [Foto 1968](https://ide.conselldemallorca.net/imgsrv/rest/services/cim/foto1968/ImageServer?f=pjson), vuelo de GEOFASA, digitalización y georreferenciación del Consell de Mallorca / IDEmallorca. Píxel de origen: 1 m. | 1968, contraste anterior. Día, mes y fotograma local no identificados. | Consulta pública. Licencia de reutilización no confirmada: `reference_only`. |
| FMM-M02 | [Foto 1973](https://ide.conselldemallorca.net/imgsrv/rest/services/cim/foto1973/ImageServer?f=pjson), GEOFASA / Consell de Mallorca / IDEmallorca. Píxel de origen: 0,5 m. | 1973, periodo principal. Día, mes y fotograma local no identificados. | Consulta pública. Licencia de reutilización no confirmada: `reference_only`. |
| FMM-M03 | [Ortofoto 1984](https://ideib.caib.es/geoserveis/rest/services/imatges/GOIB_Ortofoto_1984_IB/MapServer/info/iteminfo?f=pjson), ICGIB / IDEIB / Govern de les Illes Balears. | Vuelo nominal 1984, contraste posterior provisional. La descripción ES/EN de `iteminfo` también menciona 1989–90 para el mosaico, a diferencia de la descripción CA y del título. No se ha verificado la fecha del fotograma local. | La ficha indica CC BY-SA sin especificar versión. No se ha autorizado importación, publicación ni transferencia para el piloto. |

El [visor del Consell](https://cim.conselldemallorca.net/apps/imgmca/) lista las tres capas. Para repetir la consulta, usa `exportImage` en los dos ImageServer y `export` en el [MapServer de 1984](https://ideib.caib.es/geoserveis/rest/services/imatges/GOIB_Ortofoto_1984_IB/MapServer), con `bbox=2.628,39.575,2.645,39.590`, `bboxSR=4326`, `imageSR=4326`, `size=1200,1060`, `format=jpg` y `f=image`. Los servicios son vivos: una consulta posterior no reemplaza estas notas.

## Observaciones de contraste

Se inspeccionó el mismo sector interior del buffer, al suroeste del eje actual, alrededor de `[2.6344, 39.5843]` (lon, lat). La coordenada orienta la comparación, no identifica una parcela histórica.

| ID | Referencia | Lectura acotada | Incertidumbre que debe conservarse |
| --- | --- | --- | --- |
| FMM-O01 | FMM-M01 | En el sector de control domina una zona clara y abierta en la vista. | El contraste y la legibilidad no permiten afirmar que no hubiera construcciones pequeñas ni decidir el uso del suelo. |
| FMM-O02 | FMM-M02 | Se distingue un corredor lineal claro junto a varios recintos con límites visibles y superficies abiertas en el sector. | La imagen no identifica el nombre ni el firme del corredor. Tampoco prueba que coincidiera con toda la calle actual ni que mantuviera el mismo estado entre 1970 y 1980. |
| FMM-O03 | FMM-M03 | En ese sector se distinguen grupos de formas rectangulares compatibles con cubiertas, con un tejido más denso que en la vista de 1973. | No identifica edificios, usos o fechas de alta. Verificar la fecha del fotograma antes de usar esta vista para acotar un cambio a 1981–1985. |

Los derechos limitan el uso en Research y Render, no convierten una referencia en una ausencia histórica. No enviar a modelos el contenido restringido ni usarlo para generar derivados o publicar un Snapshot. No dar por corroborada una interpretación por encontrar dos copias del mismo vuelo.

**Huecos iniciales:** no se ha comprobado el nombre histórico de la vía ni encontrado un documento fechado que identifique edificios o usos en este sector. Una sola vista dentro del periodo principal no permite fechar la transformación. Buscar planos municipales fechados y confirmar en la ficha o índice del vuelo posterior qué fotograma cubre el sector.
