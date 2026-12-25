# #18 · Cierre del experimento visual por cambio de estrategia

**25-12-2026 · Decisión del responsable.** Se abandona la evaluación pendiente de [#18](https://github.com/dmartorell/retropalma/issues/18), no se declara superada. Interpretar píxeles mediante un modelo multimodal no es requisito del MVP ni del cierre de 0A. Se conserva la capacidad experimental sin ampliar su desarrollo ni repetir el piloto.

## Qué se probó

- El [primer intento](veredicto-0a-18.md) solo obtuvo referencias. No hubo inferencia. El control independiente posterior comprobó que el modelo podía responder en el M1, no su precisión en FMM.
- En la [repetición real](https://github.com/dmartorell/retropalma/issues/18#issuecomment-7901279028), Qwen3-VL-4B local procesó una imagen autorizada para uso interno. De 13 regiones, 5 se descartaron por cobertura. Hubo 8 inferencias: 3 Propuestas, 1 abstención y 4 respuestas inválidas. Se registraron 11 llamadas a herramientas, 39,95 s activos, 1.208.620 bytes y 0 € remotos. El tiempo activo no mide esfuerzo humano.
- La comprobación de integridad pasó para las tres entradas y los seis archivos congelados. El Encargo permanece en `waiting_for_review`. P1–P3 siguen pendientes, sin Decisiones de revisión ni tiempo de revisión registrado. No se les asigna `reject` ni `unresolvable`. No se publican ni se genera un Snapshot vacío.

## Contraste y límites

La [muestra manual](v1/review/linea-base.md) cubre un sector SO, no todo el buffer. [#10](veredicto-0a.md) no recuperó sus fuentes; [#13](veredicto-0a-13.md) encontró las tres fichas, no sus lecturas. En la repetición de #18, IDEmallorca 1968 y 1973 quedaron como referencias: no se cotejaron la zona abierta ni el corredor y recintos del periodo principal. Solo se analizó IDEIB, de fecha conflictiva (1984 nominal frente a 1989–90), sin asignarla al contraste posterior. El punto orientativo del sector SO no cae en ninguna de las tres ventanas propuestas. No cabe usar la lectura manual de posibles cubiertas como verificación de esos puntos ni deducir errores por falta de coincidencia. No se realizó el contraste individual de P1–P3.

## Conclusiones para #24

- **Técnica:** ejecución local demostrada hasta la cola de revisión. No demuestra por sí sola la validez integral de Research; #24 verificará los invariantes, incluido el control de publicación, con pruebas independientes.
- **Modelo:** precisión histórica no evaluada. Las respuestas inválidas son un problema operativo, no una medida de acierto histórico. El cambio de estrategia no se basa en atribuir errores a P1–P3.
- **Utilidad documental:** este piloto no aporta Observaciones revisadas, fechadas y publicables para Render. No implica ausencia de construcciones ni descarta otras fuentes de FMM.

Los [ensayos privados](experimentos-e1-e731.md) orientan la decisión, no validan el piloto. Priorizar geometrías históricas y ortofotos autorizadas por corte, con Carta Històrica donde tenga cobertura y Catastro y OSM como referencias actuales. Revisar por separado ocupación, forma y altura; un solape no prueba continuidad. La IA puede proponer correspondencias, no decidirlas. Se mantiene el [ADR 0004](../../docs/adr/0004-historically-grounded-audiovisual-recreation.md).

**Siguiente paso:** completar #22 y #23 antes del informe #24. No se exige integrar GIS en 0A. Este cierre no aprueba #1, no inicia 0B y no selecciona el primer vuelo.
