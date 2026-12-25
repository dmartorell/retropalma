# FMM · De la lectura de imágenes a la maqueta aérea (E1–E7.3.1)

**Nota de reanudación · v1 · 25-12-2026.** Investigar por cortes y por atributo; evaluar la recreación desde el aire. Las geometrías existentes dieron al operador una base reconocible que la detección libre no proporcionó. Esto orienta el [MVP](../../MVP.md), no valida una reconstrucción, no cierra #18 ni da paso a 0B. Aplicar el [ADR 0004](../../docs/adr/0004-historically-grounded-audiovisual-recreation.md).

Francesc Martí i Mora (FMM), Palma: entorno de 300 m, objetivo 1970–1980, contrastes 1965–1969 y 1981–1985. El rectángulo de E4 (unos 208 × 248 m) es una muestra local, no toda el Área de investigación ni una elección de vuelo. **Material de revisión, no entrada para un piloto ciego**: seguir el [protocolo FMM](README.md) y congelar resultados antes de consultar esta nota.

## Qué llegó a hacer Research

La [CLI](../../README.md) permite buscar fichas, registrar referencias, adquirir recortes WMS autorizados, delimitar regiones y generar Propuestas visuales locales para revisión. La [especificación 0A](../../docs/specs/phase-0a-research-poc.md) fija los criterios de cierre. Separar estos intentos:

- [#10](veredicto-0a.md): seis Candidatos, ninguna Evidencia adquirida. [#13](veredicto-0a-13.md): tres fichas de la muestra, ninguna de sus Observaciones recuperada. [Primer intento #18](veredicto-0a-18.md): tres referencias, cero imágenes y cero llamadas al modelo por falta de permisos acreditados. Su veredicto describe ese intento, no la repetición.
- **Preparación y control independiente** tras la [revisión de permisos](permisos-imagenes.md). La previsualización no era inferencia. Con el [protocolo de #18](../vision-protocol.md), tras un primer intento con presión de memoria elevada, Qwen3-VL-4B local se abstuvo ante la franja sintética (6,33 s; pico MLX 3,54 GB). Respuesta válida, no acierto. No sumar este control a FMM ni confundirlo con la [comparación #21](../vision-comparison.md).
- **Repetición real #18**, catálogo separado: IDEmallorca 1968 y 1973 quedaron como referencias. Un recorte IDEIB capa 0, 1024 × 1024, solo para investigación interna. La fecha sigue en conflicto (1984 nominal frente a 1989–90). De 13 regiones, 5 sin cobertura suficiente y 8 llamadas: 3 Propuestas internas pendientes, 1 abstención, 3 lecturas inválidas y 1 llamada con herramienta o argumentos inválidos. El registro congelado indica `waiting_for_review`, 39,95 s activos y 0 € remotos. Sin Decisiones de revisión en ese registro ni permiso de publicación. No es una tasa de acierto ni acredita el periodo central.

## Exploración privada posterior, fuera de la CLI

No se repitió el protocolo ciego en cada ensayo. Los recuentos describen salidas, no una evaluación contra edificios conocidos. Los juicios de ajuste y reconocimiento son del operador.

| Ensayo | Qué se probó y qué se aprendió |
| --- | --- |
| Qwen A–C | Tres ventanas de 256 px: descripción libre, categorías con indicios y dudas, y JSON con cajas (4, 1 y 4 entradas). Poder describir o emitir coordenadas no equivale a localizar una cubierta. |
| Qwen D–F | Cajas, polígonos y comparación de contexto a 256/512/1024 px, sin ganar detalle. Ocho listas vacías al omitir dudas; al admitir candidatos aparecieron marcas, no delimitaciones fiables para el operador. F compara las cajas en distintas ventanas, no es otro detector. |
| SAM 2 automático | Rejilla de puntos y filtrado: 34, 40 y 17 máscaras en las tres ventanas. El operador vio agrupaciones de edificios. Una máscara no identifica un inmueble. **E1**, SAM semiautomático por clic, quedó propuesto, sin ejecución acreditada. |
| E2 | Superposición de huellas, vías y eje actuales de OpenStreetMap (OSM) sobre la imagen. Buen ajuste aparente para orientarse, sin validar el trazado antiguo. **E3**, investigación de la red viaria, fue una propuesta sin ejecución acreditada; dibujar ejes no la demuestra. |
| E4 | Clasificar en vez de dibujar: Qwen respondió `incierto` en 16/16 huellas OSM señaladas (F01–F16). La muestra moderna no incluye por diseño todos los posibles edificios desaparecidos. |
| E5 | Comparar el recorte inicial de 165 × 165 px con peticiones del mismo ámbito a pasos aproximados de 1, 0,50 y 0,25 m/px. C (416 × 497) se reutilizó como fondo. Más píxeles de salida no certifican resolución nativa, fecha ni mayor precisión. |
| E6 | Clasificar la superficie interior con más contexto: 12/16 huellas indeterminadas, 2 construidas, 2 abiertas; también indeterminados los 3 controles de viario y 3 de posible terreno abierto. El operador no consideró fiable la clasificación. Los controles no son verdad histórica. |

**Cambio de método:** partir de geometrías con procedencia y buscar discrepancias concretas. Mantener la IA como ayuda para proponer o revisar indicios, no como autoridad sobre presencia, perímetros o usos. Estos resultados no descartan otros modelos ni miden su precisión general.

## E7 · De las fuentes a los volúmenes

**Viabilidad.** La nota local `research/FMM/viabilidad-e7.md` estudia fuentes y propone contrastar 16 huellas históricas, no validar las 16 referencias modernas de E4. No consta completado ese piloto. Buscar ortofotos autorizadas de 1973 y 1968, un segundo testigo fechado e independiente y expedientes de obra ejecutada. Una licencia de obra no acredita ejecución; una cubierta desplazada no fija el perímetro en el suelo. No hay base para reconstruir automáticamente cada año de 1965 a 2026.

**E7.1 · Carta Històrica de Palma.** En el marco exacto de E4 quedaron 4, 32, 35, 36, 36 y 14 entidades `Edifici` con área positiva para 1900, 1956, 1984, 1995, 2006 y 2015. En 1984 la consulta devolvió 36 antes de recortar. No hay corte de 1973. El fondo de E5 no cambia con el selector ni corrobora por sí solo la Carta. El operador percibió buen ajuste por grupos o manzanas, no correspondencias edificio a edificio. Ni la igualdad geométrica 1995–2006 ni el descenso de entidades en 2015 prueban continuidad o derribos.

**E7.2 · Contraste 2D.** El WFS de Catastro vigente sí respondió en este ensayo. De 121 `Building` (BU) y 894 `BuildingPart` en la envolvente quedaron 119 y 780 con área positiva en el marco. Frente a 115 huellas OSM, la intersección de las uniones cubre el 99,47 % del área OSM y el 91,93 % del área BU. Concuerda con el buen ajuste visual señalado por el operador; no demuestra identidad ni antigüedad.

- En 1984 la Carta solapa el 95,83 % del área BU. A la inversa, el 15,69 % del área de Carta no solapa ni BU ni OSM. Revisar agrupaciones, patios, desplazamientos y cobertura antes de investigar posibles cambios. No contar ese resto como edificios desaparecidos.
- El filtro exploratorio dio 62 BU compatibles, 11 posteriores sobre ocupación cartografiada y 46 ambiguas. Los extremos catastrales son años de las unidades más antigua y más reciente de la agrupación, no la vigencia de cada parte. **F15**: la Carta indica ocupación en 1984 y la candidata actual indica 1999. Ni solar vacío en 1984 ni sustitución fechada en 1999 son conclusiones válidas.

**E7.3 · Maqueta 3D privada.** La vista orbital y el paseo de inspección permitieron comparar la Carta plana, el volumen actual y una hipótesis por corte. Se elevaron 761 partes actuales con plantas positivas y 451 en la hipótesis de 1984. Suelo plano, ejes modernos simbólicos y 3 m por planta ajustables: ni topografía ni alturas históricas medidas. El operador reconoció la maqueta y señaló las torres del suroeste que faltaban en la hipótesis. Caminar sirvió para inspeccionar; el producto prioritario es el sobrevuelo.

**E7.3.1 · Separar lectura estricta y recreación.** Se revisó cómo tratar los bordes, el solape respecto a la BU completa y las agrupaciones con años mixtos. Para 1984 la lectura compatible elevó 528 partes de 84 BU; la audiovisual, 586 de 92 BU, incluidas 35 partes de la agrupación SO. El aumento frente a E7.3 se debe a reglas distintas, no a nuevos edificios documentados. El umbral de solape del 80 % y el filtro de partes altas para estimaciones (40 % del máximo de plantas de la agrupación, redondeado hacia arriba) son heurísticas de esta maqueta, no normas históricas ni criterios de aceptación de Research.

- **Torres SO:** el operador recuerda su presencia en 1984. Los extremos 1972–2019 de la agrupación no fechan las torres ni sus partes. Se desconocen la fecha exacta y la altura histórica. El diario privado permite corregir o retirar el testimonio conservando el historial; modifica la indicación audiovisual, no habilita geometría ni verifica el dato.
- **1972–1983:** doce ensayos hipotéticos que adelantan formas actuales apoyadas en el corte de 1984 según el extremo catastral inferior. No son doce cortes observados ni prueban la presencia de las torres desde 1972. Al operador le gustó E7.3.1 y distinguió los ensayos de los cortes cartográficos. Las pruebas locales de geometría, selector y diario verifican el comportamiento del prototipo, no su exactitud histórica ni el rendimiento de Render.

## Cómo reanudar

1. Leer el ADR, la especificación y los veredictos enlazados. Para #18, contrastar por separado el control (`~/retropalma-pre18.*/control-2.log`) y el segundo registro (`~/retropalma-fmm.j9DGs2RG/results/frozen/`, `final.json` e informe visual). Consultar el [cierre por cambio de estrategia](cierre-18.md): no se revisarán P1–P3 para 0A. Los tres veredictos globales corresponden a #24. No incorporar los ensayos al catálogo ciego.
2. En el equipo original, consultar sin red `~/retropalma-qwen4b/{abc,def}`, `~/retropalma-sam` y `~/retropalma-{e2,e4,e5,e6}` (scripts, registros y resúmenes). Para `~/retropalma-{e71,e72,e73,e731}`, revisar `LEEME.md` y `SHA256SUMS` antes de regenerar nada. En E7.3.1 consultar también `policy.js` y `pruebas.txt`. Conservar en privado el diario, imágenes, geometrías, HTML y demás derivados. Comprobar por separado los derechos de cada capa y salida, incluidas atribución, CC BY-SA, condiciones DGC y ODbL; no presumir compatibilidad ni transferir material restringido.
3. Volver a F15 y las torres SO. Para cada corte anotar por separado **ocupación**, **forma** y **altura**, con Fuente, fecha efectiva o incertidumbre, interpretación, estimación y revisión. Buscar testigos independientes de los años setenta; distinguir ausencia observada de falta de cobertura. Si el expediente o la imagen no permiten resolverlo, mantener el Hueco.
4. **E7.4 · siguiente experimento, no implementado.** Probar desde una trayectoria aérea corta si se reconocen manzanas, calles, cubiertas y siluetas, comparando la lectura estricta y la audiovisual con el mismo encuadre. Anotar qué estimaciones afectan al resultado y qué investigar antes de avanzar. No es el primer vuelo del MVP: año, zona y recorrido siguen abiertos.
