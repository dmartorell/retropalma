# Fase 0A — PoC de Retropalma Research

**Estado:** especificación aprobada

**Revisión:** 25 de diciembre de 2026 · orientación geoespacial tras los [ensayos FMM](../../research/FMM/experimentos-e1-e731.md). La vertical 6 se conserva como experimento. El [cierre de #18](../../research/FMM/cierre-18.md) sustituye el requisito de evaluar individualmente P1–P3, no los invariantes de §13.

**Issue canónico:** [#1 — Fase 0A: validar el PoC de Retropalma Research](https://github.com/dmartorell/retropalma/issues/1)

**Documento maestro:** [`MVP.md`](../../MVP.md)

**Ámbito:** prototipo y validación de Retropalma Research

## 1. Decisión que debe permitir

La fase 0A debe responder:

> ¿Puede Retropalma convertir un encargo histórico acotado en evidencias trazables y datos revisables que resulten útiles para construir un snapshot?

La fase no intenta demostrar una investigación histórica completa ni la arquitectura final. Debe permitir decidir entre continuar, corregir el enfoque o detener Research antes de ampliar Render e infraestructura.

Se evaluarán por separado:

1. **Validez del sistema:** el flujo funciona, conserva trazabilidad y maneja correctamente la ausencia de datos.
2. **Calidad del modelo:** el modelo probado usa herramientas y produce propuestas útiles sin controlar directamente los efectos.
3. **Utilidad documental de FMM:** las evidencias encontradas permiten o no preparar datos útiles para Render.

FMM puede resultar documentalmente insuficiente sin invalidar el sistema Research. En ese caso, la fase 0B deberá usar otro caso mejor documentado.

## 2. Usuario y forma del prototipo

El usuario inicial es un operador técnico del proyecto que trabaja desde CLI, puede inspeccionar archivos, revisar propuestas y corregir metadatos o geometrías manualmente.

La fase se construirá como una vertical completa:

```text
Encargo FMM
  → búsqueda acotada
  → adquisición o importación
  → registro de evidencia
  → propuesta
  → revisión humana
  → informe
  → snapshot provisional
```

No se diseñará todavía para historiadores no técnicos ni usuarios finales.

## 3. Casos de validación

### 3.1 Fixture controlado

Corpus sintético, reproducible y sin dependencia de Internet. Debe incluir como mínimo:

- dos evidencias compatibles;
- una contradicción de fechas;
- un contenido duplicado adquirido desde dos procedencias;
- un recurso con derechos sin resolver;
- un elemento cuyo estado sea desconocido;
- una propuesta aceptable;
- una propuesta que deba rechazarse.

El fixture valida de forma determinista catálogo, trazabilidad, herramientas, revisión, reanudación, deduplicación y publicación del snapshot.

### 3.2 Piloto FMM

- **Área:** calle Francesc Martí i Mora y buffer inicial de 300 m.
- **Periodo principal:** 1970–1980.
- **Contraste anterior:** 1965–1969.
- **Contraste posterior:** 1981–1985.
- **Geometría inicial:** preparada y verificada manualmente en un CRS métrico antes de ejecutar el encargo.

La geometría es una entrada revisable, no una conclusión histórica. El agente debe seguir buscando variantes lingüísticas o históricas del nombre, calles colindantes y posibles cambios de trazado.

Antes de la ejecución evaluada se preparará una línea base manual pequeña e independiente. El agente no recibirá directamente sus resultados. La línea base no pretende ser exhaustiva: sirve para comprobar hallazgos relevantes, tratamiento de fechas y ausencia de conclusiones incompatibles.

### 3.3 Piloto de la vertical 6: interpretación visual sin texto obligatorio

Protocolo original del experimento, no una instrucción de repetirlo. Para el cierre rige §3.4.

El segundo piloto encontró tres fichas, no tres imágenes utilizables. Priorizar recortes WMS de IDEmallorca (1973 y contraste de 1968) e IDEIB (1984 nominal, con menciones a 1989–90). No exigir un expediente escrito, las tres capas ni un año exacto para iniciar el análisis. El texto autorizado sigue siendo complementario para contrastar nombres, usos y fechas. Una fecha nominal no fecha el fotograma local ni permite inferir vigencia durante una década.

El piloto no depende del cierre de #16. Para evaluar el modelo en FMM basta con disponer de al menos una imagen real del Área autorizada para análisis local, incluso de aportación manual. Si no hay ninguna, completar el informe con los Huecos y alternativas, sin publicar un Snapshot vacío ni declarar evaluada la capacidad visual. Un control sintético o una prueba en otra zona no acreditan cobertura de FMM. No abrir la referencia ni los informes anteriores al agente. Congelar catálogo, pasos y Propuestas antes del contraste humano.

### 3.4 Estado y orientación tras los ensayos de FMM

La [CLI de Research](../../README.md) ya permite buscar fichas, controlar permisos, adquirir recortes WMS, inspeccionar regiones y someter Propuestas visuales a revisión. El [primer intento de #18](../../research/FMM/veredicto-0a-18.md) no analizó imágenes. Tras revisar los [permisos por capa](../../research/FMM/permisos-imagenes.md), la repetición con una imagen real de IDEIB dejó tres Propuestas internas pendientes en el registro congelado. No acredita fecha, cobertura de 1970–1980 ni derecho de publicación. Se cierra #18 por cambio de estrategia, sin evaluar la precisión histórica de P1–P3. La interpretación directa de imágenes por un modelo no es requisito del MVP. Se prioriza la investigación geoespacial por cortes, sin exigir nuevos conectores en 0A.

Los ensayos posteriores de segmentación, cruce de capas, maqueta 3D y diario de testimonios fueron **privados y externos a Research**. No son conectores, herramientas ni modos de la CLI. No añaden una vertical, no sustituyen el piloto ciego y no cambian los criterios de aceptación. No entregar la nota de ensayos al agente de una ejecución ciega.

Para orientar la investigación y la revisión manual, incluida la selección de datos útiles para un futuro sobrevuelo:

1. **Localizar ocupación por corte.** Usar geometrías históricas cuando existan. La Carta Històrica de Palma puede agrupar una manzana y no ofrece un corte comparable de 1970–1980. Buscar ortofotos autorizadas y documentación fechada; registrar cobertura, precisión, derechos y dependencia entre fuentes. Ni el selector de año ni el título de la capa fechan una Observación.
2. **Proponer correspondencias.** Contrastar con Catastro vigente (huellas agregadas, partes y plantas) y OSM como referencia actual. Revisar escala, desplazamientos, bordes y relaciones de uno a muchos. Ningún solape acredita identidad o continuidad; una diferencia no demuestra derribo. La IA puede sugerir qué revisar, no resolverlo por autoridad.
3. **Revisar por atributo.** Separar ocupación, forma y altura, con su justificación e incertidumbre. Una manzana cartografiada no determina la silueta de cada edificio. Ni los años extremos de las unidades catastrales ni el número actual de plantas fechan o miden un volumen histórico. Un recuerdo orienta la búsqueda sin verificar por sí solo fechas y cotas. Conservar el Hueco cuando no se pueda resolver.
4. **Distinguir uso documental y audiovisual.** Según el [ADR 0004](../adr/0004-historically-grounded-audiovisual-recreation.md), mantener la Observación acotada a su Evidencia. Una hipótesis entre cortes o una extrusión estimada no se publica como Observación en 0A. Para valorar utilidad futura, priorizar trazado, manzanas, cubiertas y siluetas visibles desde el aire sobre detalle de fachada o recorrido a pie. Ni volar ni caminar forman parte de esta fase.

## 4. Persistencia y artefactos

### 4.1 Fuente de verdad

- **SQLite:** catálogo, encargos, pasos, límites, candidatos, evidencias, propuestas y decisiones de revisión.
- **Sistema de archivos:** contenidos originales y derivados.
- **JSON/GeoJSON y Markdown:** exportaciones legibles e interoperables.
- **SHA-256:** identidad de contenido y deduplicación.

No se utilizarán PostgreSQL ni PostGIS en 0A.

### 4.2 Identidad y procedencia

Cuando el mismo contenido se obtiene desde varias procedencias:

- se conserva un único blob identificado por hash;
- se registra cada fuente y adquisición por separado;
- se preservan todas las relaciones entre las procedencias y el contenido.

Deduplicar contenido nunca elimina corroboración ni procedencia.

### 4.3 Snapshot provisional

Debe contener como mínimo:

- identificador y versión;
- área, periodo y CRS;
- observaciones aceptadas y sus intervalos temporales;
- geometría opcional en GeoJSON;
- confianza y evidencia por atributo;
- estado de derechos;
- decisiones humanas;
- huecos de cobertura;
- hashes de entradas;
- versiones del motor y del esquema.

Un snapshot publicado es inmutable. Cualquier corrección produce una nueva versión. Render solo podrá consumir snapshots publicados.

## 5. Estados del encargo

| Estado | Significado |
|---|---|
| `pending` | Creado pero no iniciado |
| `running` | Ejecutando modelo o herramientas |
| `waiting_for_review` | Necesita una decisión humana |
| `paused_limit` | Alcanzó un límite y puede reanudarse |
| `completed` | Terminó y generó sus resultados |
| `failed` | Error no recuperable automáticamente |
| `cancelled` | Cancelación solicitada por el operador |

Cada transición y paso ejecutado queda registrado. Reanudar un encargo no debe duplicar evidencias ni perder propuestas o decisiones.

## 6. Autoridad del agente y herramientas

El modelo nunca modifica directamente SQLite, el sistema de archivos ni el estado del encargo.

El ciclo es:

1. el modelo propone una llamada a una herramienta registrada;
2. el backend valida herramienta, argumentos, permisos y límites;
3. el backend ejecuta el efecto;
4. el resultado normalizado vuelve al modelo;
5. el modelo propone el siguiente paso.

Registro inicial de herramientas:

- consultar el catálogo;
- buscar candidatos de fuente;
- obtener o importar un recurso;
- registrar una evidencia;
- proponer una observación histórica;
- consultar huecos de cobertura;
- generar el informe.

Quedan fuera de la primera vertical la georreferenciación avanzada, OCR, análisis visual, comparación raster, segmentación y vectorización automática.

## 7. Modelos y proveedores

### 7.1 Capacidades iniciales

El primer modelo real solo necesita:

- texto;
- salida estructurada;
- llamadas a herramientas.

La vertical 6 añade una capacidad opcional de imagen al contrato neutral. El adaptador multimodal local recibe píxeles reales de un recorte autorizado y devuelve Propuestas estructuradas o indica que no puede resolver la lectura. No basta con interpretar la ficha, el nombre de la capa o una descripción textual. Los adaptadores solo textuales y el modo manual siguen operativos.

### 7.2 Selección del modelo real

La elección se realizará después de completar la vertical simulada. Se compararán únicamente opciones realmente disponibles según:

- fiabilidad de salida estructurada;
- llamadas a herramientas;
- coste autorizado;
- política de datos;
- rendimiento en el M1 cuando sea local;
- disponibilidad real de credenciales.

0A no se considera completamente aprobada hasta ejecutar al menos un modelo real. Si ninguno es viable, el flujo manual continúa, pero la limitación queda registrada.

La puerta visual probará un modelo multimodal real en el M1 con imágenes de control propias, sin red durante la inferencia ni coste remoto. Registrar licencia, versión, configuración, resolución efectiva, memoria, latencia y errores. Variar los píxeles manteniendo instrucciones y metadatos para comprobar que el modelo responde a la imagen. Si no hay opción viable, documentar la limitación y continuar manualmente sin declarar validada la capacidad visual.

### 7.3 Intercambiabilidad exigida en 0A

- pruebas de contrato simuladas para OpenAI, Anthropic, Google y local;
- ejecución del fixture con un modelo real;
- pausa y continuación del mismo encargo con adaptador simulado o modo manual;
- ningún cambio o migración del catálogo al sustituir el adaptador.

No se exigen dos proveedores reales en 0A. Esa comprobación permanece como objetivo posterior del MVP cuando existan credenciales autorizadas.

## 8. Fuentes y búsqueda

### 8.1 Alcance inicial

- importación manual de archivos y URLs;
- catálogo curado de fuentes conocidas;
- descarga HTTP directa de recursos autorizados;
- búsqueda mediante un contrato `SearchProvider` intercambiable;
- importación de resultados obtenidos externamente.

Los conectores exhaustivos para IGN, IDEIB, Catastro, Ayuntamiento y archivos históricos se aplazan.

### 8.2 Búsqueda automatizada

0A debe disponer de al menos un `SearchProvider` operativo para ejecutar el piloto FMM. Puede requerir habilitación explícita, pero no se convierte en dependencia obligatoria del flujo manual.

El informe distinguirá:

- hallazgos automáticos;
- aportaciones manuales;
- recursos ya presentes en el catálogo;
- referencias externas importadas.

La selección concreta del buscador se hará en una puerta técnica junto con la selección del primer modelo real.

## 9. Derechos y transferencia de datos

Una fuente con derechos sin resolver puede registrarse como referencia. Mientras permanezca como `reference_only`, su contenido no puede:

- incorporarse al snapshot;
- enviarse a un modelo remoto;
- generar derivados;
- incorporarse a Render.

Solo se conservan sus metadatos públicos, URL y restricciones conocidas.

Para imágenes, comprobar por capa y por uso los permisos de adquisición, análisis local y conservación de interpretaciones, derivados y publicación. Registrar fuente del permiso, licencia y atribución. `job crop` de #14 registra `restricted` con `local_research`: no basta para proponer. Exigir autorización adicional verificable para el análisis y las Propuestas internas, sin relajar la denegación general de material restringido. Revalidar derechos en cada uso, incluida la reanudación. Una revisión favorable no autoriza publicar. Sin permiso de publicación de los datos resultantes, excluirlos del Snapshot. No enviar imágenes a modelos remotos en esta vertical.

La falta de permiso para una operación no pausa ni hace fallar el Encargo. El agente avisa en la CLI, el estado y el informe, identificando imagen o Candidato, capa, uso omitido, motivo y cómo resolverlo. El backend omite solo el uso no autorizado y continúa con las demás imágenes. Si falta únicamente permiso de publicación, siguen permitidos el análisis y la revisión interna ya autorizados, sin exportar esos resultados.

Política predeterminada para modelos remotos:

- metadatos públicos y texto autorizado: permitidos;
- originales públicos con licencia compatible: requieren habilitación explícita del encargo;
- material privado, restringido o con derechos desconocidos: prohibido;
- cada envío queda registrado por proveedor, modelo y evidencia.

## 10. Límites de ejecución

Todo encargo declara límites configurables de coste, llamadas, tiempo, descarga y replanificación.

Valores iniciales:

| Límite | Valor predeterminado |
|---|---:|
| Coste remoto | 0 € |
| Llamadas al modelo | 30 |
| Llamadas a herramientas | 100 |
| Tiempo | 60 minutos |
| Descarga | 1 GB |
| Replanificaciones consecutivas sin nueva evidencia | 3 |

Al alcanzar un límite, el encargo pasa a `paused_limit`, conserva su checkpoint y explica el motivo. No existe cambio automático a un proveedor de pago.

## 11. Revisión humana

La CLI permite:

- listar e inspeccionar propuestas;
- aceptar;
- rechazar;
- corregir;
- registrar la justificación de la decisión.

Corregir una propuesta crea una decisión de revisión y conserva la propuesta original. Ninguna propuesta entra en un snapshot sin revisión humana.

Cada Propuesta visual debe permitir al revisor localizar la región sobre el recorte recibido: ID y SHA-256 de Evidencia, capa de origen, cuadrícula y CRS, región en píxeles, sector, fecha con su precisión, modelo y versión, rasgo visible, interpretación, justificación e incertidumbre. El backend valida la pertenencia al Encargo y al polígono, no solo a la envolvente WMS. Conserva la transformación si cambia la resolución. Una superficie clara no acredita un solar vacío, una cubierta no identifica el uso de un edificio y una imagen ilegible no prueba ausencia. Registrar los Huecos explícitamente.

Categorías de evaluación:

- aceptada sin cambios;
- aceptada con corrección;
- rechazada;
- no resoluble con la evidencia disponible.

La primera ejecución establece una línea base. No se fija todavía un porcentaje arbitrario de precisión histórica.

## 12. CLI mínima

Interfaz conceptual:

```text
retropalma research job create|run|resume|status|cancel
retropalma research evidence import|list|show
retropalma research proposal list|show|accept|reject|correct
retropalma research report generate
retropalma research snapshot publish|show|export
```

Los nombres pueden ajustarse sin ampliar el alcance. No se añaden comandos de Render ni administración web.

## 13. Invariantes y criterios de aceptación

El flujo solo es técnicamente válido si cumple todos estos invariantes:

- cada evidencia conserva origen y derechos, con hash del contenido adquirido o hash nulo para una mera referencia;
- toda Propuesta visual permite comprobar la región en la imagen autorizada y distinguir lectura de inferencia;
- cada propuesta referencia evidencias y una justificación;
- ninguna propuesta entra en el snapshot sin una decisión humana;
- los valores desconocidos permanecen explícitamente desconocidos;
- reanudar no duplica evidencias ni pierde decisiones;
- los adaptadores satisfacen el mismo contrato interno;
- sustituir un adaptador no requiere migrar datos;
- un snapshot publicado es inmutable;
- los límites detienen el trabajo de forma reanudable;
- las restricciones de transferencia se aplican antes de llamar a servicios remotos.

La utilidad documental de FMM se decide por separado. Puede concluir:

- suficiente para preparar una entrada de Render;
- parcial y aprovechable con trabajo manual adicional;
- insuficiente, recomendando otra fecha o zona.

## 14. Pruebas

- **Unitarias:** estados, límites, hashes, deduplicación, intervalos y validación de esquemas.
- **Contrato:** adaptadores de modelos, búsqueda y herramientas.
- **Integración offline:** fixture completo desde encargo hasta snapshot.
- **Regresión:** exportaciones e invariantes del snapshot del fixture.
- **Visual offline:** recorrer la CLI con recortes sintéticos, adaptador simulado y sin Evidencias textuales. Probar abstención, fechas ambiguas, regiones fuera del polígono, permisos revocados, pausa, revisión y publicación permitida o denegada. Mantener los contratos textuales.
- **Piloto vivo:** FMM fuera de CI, con red y resultados variables.
- **Seguridad:** argumentos inválidos, URLs no permitidas, límites, material restringido e instrucciones maliciosas en contenido externo.

Las pruebas automáticas no dependen de Internet ni de APIs comerciales.

## 15. Verticales de implementación

### Vertical 1 — Catálogo y fixture

- estructura mínima del paquete y CLI;
- SQLite y migración inicial;
- almacenamiento por hash;
- importación manual;
- fixture controlado;
- exportación legible.

**Salida:** fixture importado, deduplicado e inspeccionable.

### Vertical 2 — Herramientas y agente simulado

- contrato neutral de modelos;
- adaptador simulado;
- registro y validación de herramientas;
- máquina de estados;
- límites y checkpoints.

**Salida:** ejecución reproducible del fixture sin modelo real.

### Vertical 3 — Revisión y snapshot

- propuestas y evidencias enlazadas;
- CLI de revisión;
- informe Markdown;
- publicación y exportación de snapshot inmutable.

**Salida:** fixture revisado y snapshot válido.

### Vertical 4 — Búsqueda real y piloto FMM

- contrato `SearchProvider`;
- un buscador operativo;
- geometría inicial de FMM;
- línea base manual;
- ejecución, revisión y evaluación del piloto.

**Salida:** informe FMM y veredicto de utilidad documental.

### Vertical 5 — Modelo real e intercambiabilidad

- puerta de selección de modelo;
- un adaptador real;
- ejecución del fixture;
- reanudación con otro adaptador o modo manual;
- pruebas simuladas para los proveedores restantes.

**Salida:** veredicto técnico del flujo inicial.

### Vertical 6 — Interpretación visual revisable

- En paralelo, verificar permisos por capa y probar el modelo local con imágenes propias.
- Integrar recortes de #14, validación, revisión y exclusión de datos no publicables. Demostrar el flujo sin documentos textuales.
- Documentar la repetición real ya ejecutada fuera de CI y el cambio de alcance de #18. Comparar cobertura con la muestra, #10 y #13 por fuente, sector, capa y periodo, distinguiendo fichas, imágenes analizadas y Observaciones aprovechables.

**Salida:** tres veredictos y decisión de cierre según §17. Publicar Snapshot solo si hay Observaciones revisadas con derechos suficientes. No exigir una conclusión positiva ni una reconstrucción completa.

Cada vertical debe funcionar de extremo a extremo antes de iniciar la siguiente.

## 16. Fuera de alcance

- interfaz web y FastAPI;
- PostgreSQL/PostGIS;
- Blender y Render;
- OCR, análisis visual general de documentos y comparación raster automática;
- georreferenciación automática;
- segmentación y vectorización automática;
- conectores exhaustivos por archivo;
- dos proveedores reales obligatorios;
- esquema geoespacial definitivo;
- investigación autónoma sin límites ni revisión.

Se permite importar GeoJSON generado manualmente o mediante QGIS.

## 17. Informe de cierre

Para #18, distinguir ambos intentos y consignar la precisión histórica como no evaluada. No exigir decisiones ni tiempos para P1–P3, ni imputarles valores. Permanecen pendientes y excluidas del Snapshot. La revisión humana y los derechos siguen siendo obligatorios para publicar.

Debe incluir:

1. veredicto sobre validez técnica de Research;
2. veredicto sobre calidad del modelo probado;
3. veredicto sobre utilidad documental de FMM para Render;
4. comparación con la línea base manual;
5. cobertura, huecos y contradicciones;
6. tiempos, llamadas, descargas y costes;
7. limitaciones y riesgos;
8. recomendación explícita: continuar, corregir o detener.

## 18. Entregables

- CLI funcional para el alcance definido;
- catálogo SQLite y almacenamiento de contenidos;
- fixture sintético y pruebas offline;
- contrato neutral y adaptador simulado;
- un modelo real y un buscador real probados, más el registro del experimento multimodal y sus limitaciones según §3.4;
- revisión humana y snapshot inmutable;
- catálogo, evidencias e informe del piloto FMM;
- evaluación técnica, documental, de rendimiento y coste;
- lista priorizada de mejoras para las fases siguientes.

## 19. Decisiones aplazadas mediante puertas explícitas

No quedan decisiones arquitectónicas silenciosamente abiertas para iniciar las tres primeras verticales. Antes de las verticales 4 y 5 deberán resolverse mediante pruebas cortas:

- implementación concreta de `SearchProvider`;
- proveedor y modelo real inicial;
- credenciales o runtime local autorizados;
- suficiencia de la geometría preparada para FMM.

Estas selecciones no modifican el dominio, el catálogo, las herramientas ni el contrato del snapshot.
