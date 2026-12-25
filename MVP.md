# Retropalma — Documento de inicio del MVP

**Creación:** 19 de diciembre de 2026

**Última revisión:** 25 de diciembre de 2026 (v0.7 de la especificación)

**Estado:** [0A aprobada para el PoC de Research](research/FMM/cierre-0a.md) con la corrección de #25. [0B en preparación](docs/specs/phase-0b-render-poc.md), sin implementación ni primer vuelo elegido. El catálogo de FMM es insuficiente para Render. Las maquetas privadas no son Render ni una reconstrucción histórica acreditada.

**Nombre del proyecto:** Retropalma

**Nombre sugerido del repositorio:** `retropalma`

Documento maestro que consolida las decisiones, investigación, propuestas técnicas, fuentes, limitaciones y objetivos tratados durante la conversación de definición. No es una transcripción literal: organiza toda la información relevante del proyecto y distingue las decisiones confirmadas de las hipótesis de trabajo.

**v0.7:** [Cierre de #18 por cambio de estrategia](research/FMM/cierre-18.md). El análisis directo de imágenes por modelos queda como capacidad experimental, no como requisito del MVP. Se mantiene la revisión humana antes de publicar.

**v0.6:** [recreación audiovisual históricamente fundamentada](docs/adr/0004-historically-grounded-audiovisual-recreation.md), investigación geoespacial por cortes y prioridad del sobrevuelo. [Resultados y guía de reanudación de FMM](research/FMM/experimentos-e1-e731.md).

**v0.5:** se incorporó a 0A la interpretación de imágenes cartográficas autorizadas con un modelo multimodal local y revisión humana, sin exigir documentación textual.

**Revisión anterior:** se prioriza la creación y prueba del agente especializado de Retropalma Research como primera fase del plan. Su arquitectura será agnóstica de modelo y proveedor (OpenAI, Anthropic, Google Gemini, modelos locales y futuros proveedores). Se conserva el referente audiovisual, el flujo híbrido de documentación, la prueba visual temprana posterior al piloto de Research y la separación Research–Render. Sin servicios de pago obligatorios. Se confirma el alcance del primer piloto documental: FMM, buffer inicial de 300 m, periodo objetivo 1970–1980 y contraste 1965–1985. El año y zona del primer vuelo siguen abiertos.

## 1. Visión

Retropalma es un motor de reconstrucción histórica tridimensional de Palma de Mallorca. Su objetivo es experimentar la ciudad en diferentes momentos de su historia, como si una cámara contemporánea se hubiera trasladado físicamente al pasado.

> Reconstruir el pasado con rigor documental y experimentarlo con la calidad visual del presente.

La experiencia no debe parecer una filmación de archivo, una fotografía antigua animada ni un videojuego visualmente desfasado. Queremos imágenes actuales de una ciudad histórica: color natural, texturas y materiales realistas, sombras, perspectiva y movimiento coherentes.

El primer producto audiovisual será un vuelo virtual de dron. A largo plazo podría evolucionar hacia la exploración libre a pie, comparable conceptualmente a un explorador geográfico histórico con selector de año. Esta segunda experiencia queda fuera del MVP.

### 1.1 Reutilización

No queremos crear un vídeo artesanal de Palma en un año determinado, sino un proceso reutilizable que, a partir de parámetros, construya escenarios y produzca vídeos.

- Seleccionar un año o periodo.
- Seleccionar una zona mediante un polígono o rectángulo.
- Seleccionar trayectoria y características del vuelo.
- Elegir datos históricos compatibles con la fecha.
- Reconstruir terreno, edificios y apariencia visual.
- Generar vídeo manteniendo la coherencia espacial.
- Reutilizar escenarios, recursos y evidencias entre vuelos, zonas y periodos.
- Reutilizar el mismo agente de investigación parametrizable y cambiar de modelo o proveedor de IA sin modificar el dominio histórico ni el motor 3D.

Palma es la primera ciudad. El motor debe evitar dependencias rígidas de topónimos, fechas o geometrías de Palma; así se facilita una futura aplicación a otras ciudades.

### 1.2 Referente audiovisual y nivel de ambición

El usuario señala como referencia el vídeo de [Flyandrone — reconstrucción de Barcelona en 1850](https://www.youtube.com/watch?v=4UWTc7miSQ8), publicado el 15 de diciembre de 2026, de 10 minutos y 24 segundos. El referente recrea la ciudad amurallada anterior al ensanche. Lo utilizaremos como objetivo cualitativo, no como requisito de reproducir su duración, su escala ni sus imágenes.

La descripción y los créditos del autor explican que es una reconstrucción tridimensional asistida por IA, basada en planos, grabados, fotografías y documentación escrita, con interpretación en los lugares donde la información es incompleta. Cita, entre otros, el plano de Manuel Saurí y José Matas de 1852, vistas de Alfred Guesdon de 1856, un modelo de elevación Copernicus, materiales de Poly Haven y fuentes sonoras como PDSounds y Wikimedia Commons. Algunas referencias son de años distintos del representado: son indicios, no pruebas automáticas del estado de la ciudad en la fecha elegida.

**Alcance de la comprobación:** se consultaron la descripción, créditos y algunas miniaturas de la línea temporal, pero la reproducción del vídeo completo no pudo verificarse. No conocemos los programas exactos, el hardware, el tiempo de renderizado ni la cantidad de intervención manual de su autor. No se debe deducir de este ejemplo que Retropalma pueda alcanzar la misma calidad automáticamente.

Objetivos visuales que queremos evaluar frente a esa referencia:

- Ciudad histórica reconocible, con volúmenes, trazado, cubiertas y escala urbana creíbles.
- Sensación de una cámara aérea real actual, físicamente coherente, con luz natural, perspectiva y movimiento continuo.
- Variedad arquitectónica y material, no una sucesión evidente de edificios genéricos repetidos.
- Mantener el mismo edificio, calles y solares al cambiar de posición o realizar otro vuelo.
- Acabado documental: sin confundir una reconstrucción convincente con una fotografía auténtica ni una estimación con un hecho histórico.

**¿Es realista aspirar a algo similar?** Sí como objetivo visual progresivo sobre un área acotada, con Blender, modelos procedurales y documentación adecuada; no está demostrado que el M1 pueda producir una ciudad completa de esa calidad en plazos asumibles. Un proyecto reutilizable es más exigente que realizar un vídeo artesanal de una sola fecha: además del arte visual, necesita un motor de datos temporales y generación parametrizable. Por tanto, se empezará con unas pocas manzanas, un fotograma de calidad y un vuelo de 10–20 segundos. La viabilidad se decidirá por resultado y mediciones, no por la promesa de automatización. No se reutilizarán imágenes, modelos ni audio de ese vídeo sin los permisos correspondientes.

## 2. Decisiones confirmadas

| Tema | Decisión |
|---|---|
| Nombre | Retropalma |
| Objetivo audiovisual inicial | Vuelo aéreo virtual fotorrealista |
| Paseo a pie y navegación libre | Futuro, no MVP |
| Ciudad inicial | Palma |
| Año inicial | No decidido. Se elegirá después de evaluar las fuentes disponibles |
| Zona inicial | No decidida. Se elegirá por viabilidad documental y técnica |
| Interfaz | Web local |
| Motor | Independiente del frontend, utilizable mediante API y CLI |
| Adquisición de datos | Híbrida: investigación y adquisición automática cuando sea viable, importación manual, edición y validación humana |
| Agente de investigación | Asiste en la búsqueda, el contraste y la formulación de Propuestas. El backend controla las operaciones y el operador decide; la IA no determina el estado histórico |
| Independencia de IA | Compatibilidad prevista con APIs de OpenAI, Anthropic y Google Gemini, modelos locales y nuevos proveedores; modelo configurable por ejecución, sin acoplamiento al motor |
| Primer piloto de Research | Francesc Martí i Mora (FMM), Palma, y entorno inicial de 300 m; periodo principal 1970–1980, contraste 1965–1969 y 1981–1985. Piloto documental confirmado; no determina el primer vuelo |
| Referente audiovisual | Vídeo de Flyandrone sobre Barcelona en 1850; calidad como aspiración, no duración ni escala obligatorias |
| Datos incompletos | Estimación históricamente plausible, explícitamente identificada y trazable |
| Fidelidad | Rigor documental en Research; en la recreación, plausibilidad histórica y coherencia visual sin exigir exactitud absoluta de cada detalle |
| Coste | Ninguna licencia ni servicio de pago obligatorio |
| Ejecución | Motor, almacenamiento, GIS y render locales en el Mac; llamadas a APIs remotas únicamente si el usuario las habilita |
| Compatibilidad | Apple Silicon ARM64 y macOS; no exigir CUDA |
| Fuentes | Reutilización únicamente conforme a derechos y licencias |
| Escalabilidad | Motor parametrizable por zona y fecha, no escenas codificadas a mano |

**1913, 1956, 1960 y 2024 fueron fechas exploradas a modo de ejemplo. Ninguna de ellas es un requisito del MVP.** No se ha cerrado tampoco la elección de casco antiguo, Son Dameto o Son Cotoner. Las propuestas de zona, superficie, resolución y duración que aparecen más adelante son puntos de partida revisables.

**Propuesta de ejecución tras la revisión (no nuevas fechas ni compromisos de rendimiento):** organizar el producto en Retropalma Research y Retropalma Render, con un contrato de datos compartido. Construir primero el agente de Research con su catálogo mínimo, probar la investigación documental y la independencia de modelo, y a continuación hacer una prueba audiovisual acotada con datos reales. Consolidar persistencia, automatización avanzada y webapp después de validar ambos prototipos. Las especificaciones y etapas que siguen describen la evolución del producto, no funcionalidades ya implementadas.

## 3. Requisitos y alcance del MVP

### 3.1 Incluido

- Catálogo de fuentes históricas y cartográficas, con fecha, cobertura, resolución, licencia y procedencia.
- Importación de ortofotografías, mapas, elevaciones, geometrías de edificios y fotografías históricas.
- Georreferenciación consistente.
- Base de datos geoespacial y temporal.
- Reconstrucción 3D de terreno, costa, calles y edificios; distintos niveles de detalle.
- Selección de año y área en interfaz web local.
- Comparación de ortofotografías y evaluación de disponibilidad de fuentes.
- Research: agente especializado con planificación, búsqueda de nuevas fuentes, análisis de documentos e imágenes, ejecución de herramientas GIS e importación/descarga, registro de evidencia, detección de lagunas y revisión humana.
- Capa de IA intercambiable y adaptadores independientes para OpenAI, Anthropic y Google Gemini, con vía local y modo sin IA; verificar compatibilidad real según modelo y credenciales disponibles.
- Modo manual e importación de investigaciones externas para mantener el coste obligatorio en 0 €. No se exige investigación autónoma universal.
- Render: construcción y render sobre un conjunto geoespacial validado y versionado, con procedencia y reglas por época.
- Previsualización del escenario y edición/validación de datos cuando sea necesario.
- Generación de una trayectoria de cámara virtual y vídeo.
- Realismo visual contemporáneo; documentación y señalización de incertidumbre histórica.
- Ejecución mediante CLI o API, independiente de la UI.
- Caché de recursos y resultados, procesamiento por sectores.
- Software y recursos gratuitos, con revisión individual de licencias.
- Capacidad de generar un segundo vuelo con otros parámetros sin modificar el motor.

### 3.2 Fuera del MVP

- Paseos a pie, navegación libre en tiempo real y realidad virtual.
- Interiores, escaparates y animaciones individuales complejas de peatones.
- Reconstrucción simultánea de toda Palma con máximo detalle.
- Autenticación, cuentas multiusuario, cloud, publicación pública y sistemas de pago.
- Dependencia obligatoria de APIs comerciales de mapas, generación de vídeo o IA. Los proveedores de IA remotos son integraciones opcionales y sustituibles.
- Generación autónoma de información histórica que se presente como verificada sin evidencia.
- Agente investigador general que navegue y descargue sin límites desde cualquier archivo; automatización completa de identificación y datación de edificios.
- Reproducir desde el inicio los diez minutos o la extensión urbana de la referencia audiovisual.

### 3.3 Criterio de éxito

Producir un vuelo coherente, reconocible y visualmente convincente de una zona y fecha seleccionadas a partir de datos históricos, además de demostrar reutilización mediante una segunda configuración de fecha o zona sin cambios en la lógica del motor. Incorporar nuevos datos, reglas de época y correcciones documentadas sí es admisible.

La primera prueba de Research evaluará la búsqueda y clasificación documental, correcciones, trazabilidad y sustitución de modelos. La primera prueba audiovisual, posterior a la validación inicial del agente, será deliberadamente pequeña: unas pocas manzanas, una imagen de calidad y posteriormente un vuelo corto de 10–20 segundos (orientativos), antes de exigir una UI completa o una base de datos definitiva. No tiene que cubrir una superficie fija ni tener una duración o resolución definitivas. El resultado se evaluará por continuidad temporal, coherencia geométrica, reconocimiento de lugares, apariencia contemporánea y trazabilidad. Se registrarán tiempos, memoria, errores y cobertura documental.

## 4. Concepto de reconstrucción por capas

| Capa | Contenido | Fuente preferida |
|---|---|---|
| Relieve | Altitud del terreno, pendientes, montañas, curvas y rasantes | MDT, LiDAR, cartografía |
| Superficie urbana histórica | Calles, manzanas, parcelas, zonas agrícolas, costa, puerto | Ortofotografías y planos de época |
| Geometría arquitectónica | Huellas, alturas, volúmenes, tejados, monumentos | Cartografía, catastro, fotogrametría, expedientes |
| Apariencia | Fachadas, cubiertas, piedra, carpintería, colores, texturas | Fotografías históricas, edificios conservados, materiales |
| Entorno | Vegetación, agua, vehículos, embarcaciones, mobiliario, infraestructura | Documentación de época y recursos generados con trazabilidad |
| Cámara | Altura, trayectoria, inclinación, focal, velocidad, luz | Configuración del usuario y motor de render |

La escena debe ser persistente: un edificio, calle o esquina no puede cambiar arbitrariamente entre planos. La geometría es la referencia, no un vídeo inventado plano a plano por IA.

### 4.1 Terreno, elevaciones y alturas

- **MDT**, modelo digital del terreno: cota del suelo sin edificios ni vegetación.
- **MDS**, modelo digital de superficies: cota de la superficie observada, incluyendo cubiertas y vegetación.
- **LiDAR**: nube tridimensional obtenida mediante mediciones láser.
- Si MDT y MDS son compatibles espacial y temporalmente, se puede estimar altura del edificio: `height = roofElevation - groundElevation`.
- Ejemplo: suelo a 12 m y cubierta a 30 m → edificio de unos 18 m.
- IGN publica modelos con pasos de malla de 5 m, 2 m y 50 cm para distintas coberturas; verificar disponibilidad y fecha exactas en Palma.
- El relieve natural puede reutilizarse con cautela; los desmontes, rellenos, obras viarias, líneas costeras y rasantes históricas requieren corrección.
- Un LiDAR actual no acredita la geometría de edificios desaparecidos ni la altitud histórica.
- Modelar el mar y cursos de agua de manera separada; no asumir que una cota interpolada aparente en el agua es batimetría fiable.

### 4.2 Fotogrametría

Si existen varias capturas originales de un vuelo histórico con solapamiento y suficiente información, utilizar Structure-from-Motion (SfM) para estimar cámaras y estructura dispersa, y Multi-View Stereo (MVS) para densificar, fusionar nubes y generar mallas.

Una ortofoto aislada sirve para conocer trazado y cubiertas, pero no contiene por sí misma las alturas completas ni vistas de fachadas. Priorizar negativos/fotogramas originales, datos de cámara, orientación y calibración, cuando existan. Los fotogramas analógicos digitalizados del CNIG anteriores a 2004 pueden tener solo posición aproximada y carecer de ángulos de cámara; será necesario ajustar con puntos de control y evaluar errores.

COLMAP es una opción para SfM. En M1 no se puede ejecutar su etapa densa dependiente de CUDA; evaluar OpenMVS sin CUDA u otra opción compatible. No convertir la fotogrametría densa en requisito para la primera escena.

### 4.3 Modelo arquitectónico por niveles de detalle

- LOD 0: huella 2D de edificio.
- LOD 1: volumen extruido con altura.
- LOD 2: geometría de cubierta y volumen más precisos.
- LOD 3: fachadas, ventanas y elementos arquitectónicos detallados.

Son niveles operativos del proyecto, no una afirmación de conformidad automática con un estándar CityGML. Los monumentos, los edificios principales y los elementos cercanos a la cámara necesitan mayor detalle; los secundarios y lejanos pueden usar volúmenes simplificados. El MVP aéreo evita la complejidad del paseo a pie.

## 5. Inventario de fuentes y evidencia encontrada

La investigación de la conversación localizó los siguientes recursos mediante consultas públicas. Es un inventario inicial, no un registro de adquisiciones. Los ensayos posteriores de FMM no verifican la cobertura de cada año y parcela. Una ficha de catálogo o un visor no equivale a disponer de originales ni a tener permiso de redistribución. Las URLs y condiciones deben revalidarse durante la fase 0.

### 5.1 Cartografía, vuelos y alturas

| Fuente | Uso, disponibilidad y cautelas |
|---|---|
| [IGN / CNIG — Centro de Descargas](https://centrodedescargas.cnig.es/) | Principal fuente nacional de datos. Examinar coberturas y metadatos por fecha. |
| [Ortofotos históricas del PNOA](https://centrodedescargas.cnig.es/CentroDescargas/ortofotos-historicas-pnoa) | Mosaicos georreferenciados desde 2004, formato COG. No asumir vuelos todos los años sobre todas las zonas. |
| [Visualizadores PNOA y LiDAR](https://pnoa.ign.es/pnoa-lidar/visualizadores-y-servicios-web) | Comparación de cartografía y ortofotos históricas y actuales. |
| [Comparador PNOA](https://visualizadores.ign.es/comparador_pnoa/) | Comparar antes y después por áreas geográficas. |
| [Fototeca Digital del CNIG](https://fototeca.cnig.es/) | Fotogramas originales de vuelos históricos y PNOA. |
| [Fotos e imágenes aéreas del CNIG](https://centrodedescargas.cnig.es/CentroDescargas/fotos-imagenes-aereas) | Catálogo de fotogramas, vuelos PNOA y quinquenales (1998-2003); consultar originales disponibles, fecha, solape y restricciones. El CNIG indica contacto fototeca@cnig.es para material no disponible a descarga. |
| [Modelos digitales de elevaciones](https://centrodedescargas.cnig.es/CentroDescargas/modelos-digitales-elevaciones) | MDT y modelos de superficie; pasos de malla y periodos según cobertura. |
| [Política de datos IGN](https://www.ign.es/web/ign/portal/politica-datos) | Licencia general compatible con CC BY 4.0; atribución y revisión de requisitos específicos por producto. |
| [IDEIB](https://ideib.caib.es/) | Infraestructura de datos espaciales de Baleares. Cartografía, ortofotos, servicios REST y datos de relieve. |
| [IDEIB — ortofoto 1956-1957](https://ideib.caib.es/geoserveis/rest/services/imatges/GOIB_Ortofoto_1956_IB/MapServer) | Existencia confirmada del servicio de vuelo histórico. Coordenadas ETRS89/UTM 31N (EPSG:25831). Revisar condiciones de origen CECAF/Estado y Govern antes de redistribuir. |
| [IDEIB — ortofoto 1989-1990](https://ideib.caib.es/geoserveis/rest/services/imatges/GOIB_Ortofoto_1989_IB/MapServer) | Mosaico histórico. El catálogo indica que la hoja 1:50.000 de Palma no se hizo; no asumir disponibilidad de esa zona. |
| [Geoportal 3D del Ayuntamiento de Palma / IMI](https://cartografia3d.palma.cat/geoportal/) | Consulta de nubes de puntos, medición de distancias y alturas, perfiles, clasificaciones y exportación LAS según el visor. Verificar acceso, fechas y permisos. |
| [Visor histórico de ortofotos de Palma — noticia de presentación](https://www.ultimahora.es/noticias/palma/2025/05/26/2394855/viaje-tiempo-descubre-como-era-palma-1956-este-nuevo-visor-aereo.html) | Visor gratuito presentado en 2025; archivo municipal con más de 20.000 fotogramas desde 1981, además de vuelos de otras entidades desde 1956. Consultar directamente al servicio de cartografía para originales. |
| [Catastro — productos catastrales](https://www.catastro.hacienda.gob.es/es-ES/productos.html) | Geometría urbana actual gratuita, con sus condiciones de reutilización. No es catastro histórico por defecto. |
| [Catastro INSPIRE edificios (ATOM)](https://www.catastro.hacienda.gob.es/INSPIRE/buildings/ES.SDGC.bu.atom.xml) | Descarga de geometrías de edificios y partes, GML. Verificar atributos de plantas y fecha de construcción que estén realmente presentes. |
| [Catastro — mosaico histórico de ortofotos 80-90](https://www.catastro.hacienda.gob.es/ayuda/ayuda_orto_historica.htm) | Mosaicos históricos gratuitos; confirmar cobertura y si corresponden a las zonas urbanas de Palma. |
| [OpenStreetMap](https://www.openstreetmap.org/) | Referencia para calles y edificios actuales, no reconstrucción directa del pasado. Revisar licencia ODbL y atribución. |
| [Comparador histórico del Consell de Mallorca, descrito por IDEE](https://blog.idee.es/en/archivo/-/blogs/la-evolucion-de-mallorca-a-traves-de-sus-ortofotos-desde-1968-hasta-la-actualidad) | Complemento para explorar cambios territoriales desde 1968; verificar disponibilidad y derechos de originales. |

### 5.2 FAM — Fotos Antiguas de Mallorca

- [Blog original](https://fotosantiguasdemallorca.blogspot.com/) (no accesible directamente durante la investigación).
- [Facebook](https://www.facebook.com/fotosantiguasdemallorca) (el acceso automatizado completo a los álbumes no fue posible).
- Proyecto iniciado en 2010 por Llorenç Miró, con colaboradores como Sebastià Bauzà, Pep Llodrà, Josep Maria Martí Corbella y otros integrantes.
- Según [reportaje de enero de 2026](https://www.ultimahora.es/noticias/local/2026/01/19/2552037/rastreadores-del-pasado-mallorca.html), cerca de 14.000 fotografías publicadas y casi 10.000 adicionales inéditas. Anunciaron una pausa de publicaciones, no necesariamente el cierre definitivo del archivo.
- [Palma, retrato de un tiempo pasado — galería de 18 fotografías](https://www.ultimahora.es/fotogaleria/palma-olvidada-imagenes.html), 2024. Fotografías de Melchor Guardia sobre la Palma de los años 60. Incluye Teatro Lírico, Hotel Alhambra, antiguo cuartel de Caballería, fachada marítima, molinos y desaparecida ensenada del Portitxol, entre otros.
- [Mallorca, otro tiempo… — Dolmen Editorial](https://dolmeneditorial.com/tienda/mallorca-otro-tiempo/), recopilación de más de 140 fotografías publicada en 2022. El libro es un recurso comercial opcional, no requisito del MVP.

**Utilidad:** documentar fachadas desaparecidas, cubiertas, alturas, tiendas, señalización, mobiliario y arquitectura de época. Los textos de FAM ayudan a identificar y fechar lugares. Propuesta de contacto con los responsables para solicitar autorización, colaboración y originales en alta resolución. No extraer masivamente álbumes restringidos ni asumir licencia abierta por estar publicados.

### 5.3 Archivos históricos y material de principios del siglo XX

| Recurso | Relevancia |
|---|---|
| [Archivo del Sonido y de la Imagen de Mallorca (ASIM)](https://www.conselldemallorca.es/es/asim) | Fondos fotográficos, audiovisuales y documentales de Mallorca de distintas épocas. Consulta pública, con condiciones específicas y derechos por recurso. |
| [Guía ASIM — fondos cinematográficos y fotográficos](https://www.conselldemallorca.es/documents/774813/882492/Guia%2Bde%2Bl%27Arxiu%2Bdel%2BSo%2Bi%2Bde%2Bla%2BImatge%2B2022b.pdf/5b8c9d83-811c-2137-23a3-fc57e5ac1c0b?t=1677051558451) | Directorio de colecciones, incluida obra de Josep Truyol. |
| [Plano de Palma de Mallorca (1910), Cartoteca IGN](https://www.ign.es/web/catalogo-cartoteca/resources/html/031505.html) | Escala 1:8.000, signatura 92-89(V03-0031-MAPA), revisado por Ayuntamiento y J. Soler. Verificar licencia y fecha efectiva del contenido. |
| [Plano de Palma de Mallorca (1913-1919), Biblioteca Virtual de Defensa](https://bibliotecavirtual.defensa.gob.es/BVMDefensa/es/consulta/registro.do?control=BMDB20150086938) | Escala 1:8.000, signatura AT-16B/23, nomenclátor de calles y edificios. Copia digital bajo CC BY 4.0, atribuir «Fuente: Archivo General Militar de Madrid / Biblioteca Virtual de Defensa». No afirmar que toda la geometría corresponde exactamente a 1913. |
| [Copia del plano en Biblioteca Virtual del Patrimonio Bibliográfico](https://bvpb.mcu.es/es/consulta/registro.do?control=BVPB20110198459) | Mismo documento o edición relacionada, fechado entre 1900 y 1920; comprobar antes de tratar las dos fichas como evidencias independientes. |
| [Plano de ensanche de Bernat Calvet (1901), Arxiu General del Consell](https://www.conselldemallorca.es/es/-/selecci%C3%B3-de-documents-sobre-la-benefic%C3%A8ncia-assist%C3%A8ncia-i-educaci%C3%B3-social-a-mallorca) | Referencia de proyecto urbanístico AGCM PLA-443. Separar planificación de obra realmente construida. |
| [Plano del puerto de Palma de 1913 — Ports de Balears](https://www.portsdebalears.com/sites/default/files/libros/Llibre_Descobrint_Pere_Garau_CAT.pdf#page=29) | Sección de un proyecto del puerto. Candidato para contrastar costa e infraestructuras, no prueba automática de ejecución. |
| [Inventario de cortometrajes mudos — Ministerio de Cultura](https://www.cultura.gob.es/planes-nacionales/eu/dam/jcr%3Ab786d60e-43f8-401e-9dd3-ab353ad57212/listado-cortometrajes-mudos.pdf#page=148) | Registra *Excursiones por Mallorca: Panorama de Palma y sus contornos desde la torre de Bellver* (1913), Josep Truyol, material conservado en Filmoteca de Catalunya. Acceso a copia visual y permisos por verificar. Candidato excepcional para validar perfil urbano. |
| [Wikimedia Commons — Palma en los años 1910](https://commons.wikimedia.org/wiki/Category:Palma_de_Mallorca_in_the_1910s) | Fondos y colecciones, incluidas fotos de Josep Salvany i Blanch. Licencia y fecha individual por imagen. |
| [Biblioteca y archivo histórico UIB](https://bloc.biblioteca.uib.cat/2019/11/18/la-mallorca-dinicis-del-segle-xx-a-larxiu-historic/) | Fondos fotográficos de Mallorca de principios del siglo XX. |

**Caso exploratorio 1913:** georreferenciar planos próximos a la fecha, reconstruir calles y costa, verificar cambios urbanos y monumentalidad mediante otras evidencias, buscar fotos elevadas desde torres y panorámicas, intentar acceder al material de Truyol, y etiquetar incertidumbre donde falten alturas o formas. El mapa turístico Wagner & Debes 1913 de escala 1:17.500 también fue identificado, pero se ofrece comercialmente para Avenza y no es necesario para el MVP. 1913 permanece como ejemplo, no requisito.

### 5.4 Barrios residenciales: Son Dameto y Son Cotoner

Estas zonas son fundamentales para comprobar que no dependemos exclusivamente de fotografías turísticas de monumentos.

| Recurso localizado | Utilidad |
|---|---|
| [Els barris de Palma — Biblioteca Digital de la UIB, fascículo de 1995](https://ibdigital.uib.es/greenstone/sites/mallorca/collect/barrisPalma/index/assoc/barrisPa/lma_1995/n0027.dir/barrisPalma_1995n0027.pdf) | Son Cotoner, Son Dameto, Camp d'en Serralta y el Fortí. Fotografías, planos, documentación de PGOU y descripciones de arquitectura. Si el enlace directo falla, buscar el fascículo 27 en la colección. |
| [Dossier Son Cotoner — Palma Educa](https://www.palmaeduca.es/p_activitats/docs/Dossier%20Son%20Cotoner.pdf#page=10) | Historia urbana. Documenta el segundo ensanche (Pla Gabriel Alomar, 1940) y el fuerte crecimiento residencial en los años 60. |
| [Copia del dossier en MobiPalma](https://www.mobipalma.mobi/wp-content/uploads/2017/06/Dossier-Son-Cotoner.pdf) | Alternativa de consulta. |
| [Sa Veu de Son Dameto, número 89 (junio 2016)](https://www.avvsondameto.com/revista/revistas/Revista_89-juny_16.pdf) | Revista vecinal, memoria y fotografías del barrio, asociación Son Dameto-Son Pisà. |
| [Sa Veu de Son Dameto, número 84 (diciembre 2013)](https://www.avvsondameto.com/revista/revistas/Revista_84-Dec_13.pdf) | Otras ediciones de archivo. |
| [Archivo Municipal de Palma — Can Bordils, licencias de obras 1960](https://tlr-palmajove.palma.cat/documents/39200/12299296/0_153106_1.pdf/33aa7d41-4462-157a-be10-5568024b283f?t=1680514807503) | Inventario de expedientes, direcciones, fechas y si contienen planos. La licencia no demuestra por sí sola que se ejecutara el edificio. Solicitar documentación específica si procede. |

El fascículo de la UIB identifica las antiguas possessions de Son Cotoner y Son Pisà y describe las tipologías de la zona. El dossier municipal señala que la urbanización inicial fue lenta y el crecimiento de los años 60 impulsó los bloques residenciales; parte de las infraestructuras llegó más tarde. Validar cualquier detalle para el año seleccionado.

### 5.5 Recursos visuales gratuitos y referencias de época

- [Poly Haven](https://polyhaven.com/) ofrece texturas PBR, HDRI y modelos bajo [CC0](https://polyhaven.com/license). Es una fuente especialmente interesante para el acabado visual, también acreditada en el vídeo de referencia. Seleccionar piedra, estuco, teja, pavimentos, madera, vegetación e iluminación apropiados al lugar y la fecha. Un material genérico puede aportar realismo, pero no acredita el material de un edificio concreto. Catalogar ID/URL, versión, licencia y adaptación aunque CC0 no exija atribución.
- Wikimedia Commons puede proporcionar referencias y algunos recursos reutilizables, incluidas imágenes o sonidos, verificando individualmente fecha, procedencia y licencia.
- La referencia de Flyandrone muestra el valor de combinar planos y fotografías con materiales contemporáneos de calidad; sus fuentes específicas de Barcelona no son datos históricos de Palma.

No se incorporarán recursos de pago como requisito. Los modelos, sonidos ambientales y texturas se tratarán como assets separados de las pruebas históricas sobre geometría y existencia.

## 6. Estrategia para zonas y épocas con escasa documentación

No es necesario disponer de fotografías de calle de cada edificio para un vuelo aéreo, aunque la exactitud descenderá en las partes sin evidencia.

1. Partir de cortes con geometría histórica (en Palma, la Carta Històrica cuando haya capa comparable). Distinguir grupos o manzanas de huellas individuales y conservar las lagunas entre cortes.
2. Contrastar con ortofotos y fotogramas autorizados de fecha y cobertura verificables. Distinguir cubierta visible, huella en suelo, parcela, calle y espacio abierto. Revisar si mapa y foto proceden del mismo vuelo.
3. Superponer Catastro vigente (`Building` y `BuildingPart`) y usar OSM como referencia actual de orientación. El solape señala candidatos que revisar; no prueba continuidad, y una diferencia no demuestra desaparición. Los años extremos de una agrupación no fechan cada parte.
4. Evaluar por separado **ocupación, forma y altura**. Admitir una geometría actual como histórica solo con evidencia de continuidad; si se usa como aproximación audiovisual, registrar el fundamento, los límites y la Decisión de revisión sin cambiar el estado documental.
5. Buscar alzados de obra ejecutada, fotografías calibradas o fotogrametría histórica. MDS/MDT y plantas actuales describen su propia fecha; convertir plantas a metros es una estimación, no una medición.
6. Buscar archivos municipales, fotografías de familia, postales, asociaciones vecinales, publicaciones de barrio, colecciones y planos antiguos.
7. Para la recreación, completar detalles no documentados mediante tipologías plausibles de zona y época, con estimaciones explícitas y revisadas. No convertir la falta de información en presencia de un edificio.
8. Priorizar calidad visual de tejados y volúmenes desde la perspectiva aérea; no inventar fachadas específicas como hechos documentados.
9. Si se ignora si un elemento existía, mantenerlo como desconocido en la lectura documental. Mostrar cualquier hipótesis audiovisual por separado, con el corte de apoyo y el año solicitado visibles. No rellenar años sin datos copiando el corte vecino.
10. Admitir aportaciones manuales del usuario desde el flujo inicial de Research (fotografías, negativos digitalizados, diapositivas, postales, vídeos, planos). En una etapa posterior, facilitar la incorporación de aportaciones vecinales de mayor volumen. En todos los casos registrar autorización, autoría, fecha, ubicación y derecho de uso.

### 6.1 Cobertura y confianza

Mantener dos dimensiones separadas:

- **Cobertura documental:** suficiente, parcial o insuficiente para un área y año. Mostrar mapa de cobertura y explicación.
- **Fiabilidad por atributo/elemento:** documentado (evidencia directa), reconstruido (cálculo o inferencia a partir de evidencias), estimado (regla plausible) o generado (sin evidencia específica).

La confianza no debe confundirse con realismo. Una fachada fotográfica puede ser visualmente perfecta e históricamente falsa. No asignar porcentajes arbitrarios de precisión; usar estados, rangos y motivos, y definir métricas calibradas más adelante.

### 6.2 Retropalma Research: procedimiento de investigación para una fecha y zona

Se adopta un modelo **híbrido**: la aplicación hará búsqueda, adquisición y análisis iniciales en fuentes conocidas donde sea posible; el usuario podrá añadir fuentes que la aplicación no encuentra por sí sola o a las que no puede acceder. Research no debe construir suposiciones a partir de un resultado de búsqueda sin verificarlo. La validación humana y documental sigue siendo indispensable, especialmente en Son Dameto, Son Cotoner y otras zonas menos fotografiadas.

1. **Definir encargo:** ciudad, año, polígono o bbox, margen para el contexto del vuelo y requisitos de detalle. No lanzar investigación indiscriminada de toda Palma.
2. **Localizar fuentes:** consultar el catálogo local y adaptadores de IGN/CNIG–PNOA, IDEIB, Catastro, cartografía municipal y archivos o repositorios accesibles. Buscar fechas próximas anteriores y posteriores, nombres históricos, topónimos y variantes en castellano/catalán. Determinar cobertura, calidad, fecha real de captura, tipo de documento, disponibilidad de descarga gratuita y permisos.
3. **Adquirir o importar:** automatizar descargas solo mediante interfaces y accesos autorizados (catálogos, servicios geográficos, APIs o enlaces oficiales estables, cuando existan). Guardar archivo original, URL, autor, fecha, resolución/escala, licencia y hash; deduplicar por identidad y contenido. Sustituir por enlaces e instrucciones de consulta/importación si la fuente no es automatizable, requiere contacto con un archivo o tiene derechos sin resolver.
4. **Normalizar y georreferenciar:** reproyectar datos a un CRS común, alinear imágenes de distintas fechas mediante puntos estables, generar recortes y derivados sin modificar el original. Permitir control manual de puntos de ajuste en QGIS o en la webapp según fase; evaluar error residual e incertidumbre.
5. **Extraer elementos:** digitalizar huellas, cubiertas, calles, caminos, manzanas, parcelas, solares vacíos, zonas agrícolas, vegetación, infraestructura, costa y rasantes. Empezar por herramientas GIS y revisión manual; incorporar posteriormente visión artificial/segmentación local (OpenCV u otros modelos abiertos que funcionen en ARM64) para proponer máscaras, polígonos y clasificación. La detección no es una prueba positiva hasta contrastarla con las fuentes.
6. **Comparar y resolver evolución temporal:** superponer años anteriores/posteriores y datos actuales, identificar cambios, construcciones, ampliaciones, demoliciones, parcelas sin edificar, desaparición de caminos o apertura de nuevas calles; datar mediante expedientes, fotografías, planos de obra u otras evidencias. No extrapolar una geometría moderna al pasado sin comprobar su continuidad.
7. **Validar y corregir:** presentar resultados sobre el mapa, evidencias, discrepancias y huecos. El usuario puede dibujar o rectificar huellas, clasificar un solar, corregir una fecha, altura o tejado, e indicar que falta información. Registrar quién/cuándo/por qué cambió el dato y no borrar la observación original. Ejemplos de errores de visión: sombra confundida con edificio, patio interior confundido con solar sin edificar, vegetación ocultando una cubierta.
8. **Publicar conjunto para Render:** generar un snapshot revisado y versionado por fecha/zona, con terreno, geometría, estados de existencia, tipologías, atributos, evidencias, estados de derechos, estimaciones aceptadas y huecos pendientes. El motor de render consume este snapshot, no resultados sin validar de búsquedas web.

El resultado principal de Research no es un vídeo ni una lista de enlaces: es una representación geoespacial temporal con trazabilidad, utilizable por Render y ampliable por sucesivas investigaciones. Los datos recopilados para un año o barrio no se desechan tras el vídeo; se reutilizan en otras fechas y áreas cuando sean compatibles.

### 6.3 Qué se automatiza y qué requiere aportación manual

| Tipo de fuente o tarea | Estrategia |
|---|---|
| IGN/PNOA, IDEIB y otros catálogos geográficos | Adaptador por proveedor para buscar cobertura, fechas y descargas autorizadas. Confirmar endpoints, permisos y alcance; no todos ofrecen la misma automatización. |
| Catastro y mapas actuales | Obtener referencia geométrica actual y atributos disponibles; usarlos como candidatos a contrastar, nunca como historia completa. |
| FAM, ASIM, UIB, Archivo Municipal, asociaciones vecinales | Catálogo/enlaces y búsqueda asistida según el acceso real; consulta humana, contacto con responsables e importación cuando no haya interfaz pública apropiada. |
| Fotografías, planos o vídeos privados | Importación manual con autorización, localización, fecha/rango, autoría y fuente; permitir adjuntar documentación complementaria. |
| Determinar qué existía | Comparación temporal y detección semiautomática con revisión humana. Resolver conflictos a través de pruebas adicionales. |
| No hay documentación suficiente | Mostrar hueco, recomendar fuente o consulta concreta y permitir hipótesis claramente marcadas. No inventar hechos ni forzar reconstrucción de un área sin cobertura. |

No se exige una API comercial de búsqueda/IA y no se da por supuesto que todos los archivos permitan indexación o descarga automática. FAM, por ejemplo, se aprovechará como referencia y posible colaboración autorizada, no mediante extracción masiva de álbumes restringidos.

**Importador manual:** JPG/PNG/TIFF (fotos, postales, planos); PDF (mapas, expedientes, publicaciones); GeoTIFF/COG; GeoJSON/GML/GeoPackage/Shapefile; LAS/LAZ; MP4 u otros formatos compatibles de películas. Admitir archivos en bruto y referencias URL/fichas de catálogo aunque los originales no puedan descargarse. Identificar licencia, autor, lugar, fecha de captura o intervalo, tipo de documento, resolución, notas, restricciones y, si se conoce, orientación de cámara. Solicitar georreferenciación o puntos de control cuando el documento lo permita. Marcar una evidencia como solo referencia cuando no esté autorizada para reutilizar sus píxeles o geometría. No todos los formatos deberán estar implementados en la primera prueba.

### 6.4 Distinguir edificios existentes, solares y ausencia de información

Es importante conservar observaciones, inferencias y vigencia como datos diferentes. Una zona donde no se detecta un edificio por sombra, mala resolución, falta de fotograma o error de alineación no se puede etiquetar automáticamente como terreno vacío.

**Ejemplo ilustrativo (ficticio, no dato histórico): Son Dameto, reconstrucción de 1975.**

| Evidencia | Qué podría establecer |
|---|---|
| Ortofoto de 1970: se observa un campo | Uso observado en 1970, no necesariamente en 1975. |
| Ortofoto de 1974: se observa solar sin edificar | Evidencia del solar en 1974, si la imagen tiene calidad y fecha verificadas. |
| Ortofoto de 1978: aparece un edificio | Construcción entre las observaciones de 1974 y 1978, si se trata de la misma parcela y las fuentes son compatibles. |
| Expediente o foto fechada que confirme ejecución en 1977 | Permite resolver con más precisión el estado de 1975, previa comprobación. |

Sin esa última evidencia, el estado de 1975 es incierto: puede seguir siendo solar, estar en obras o estar ya edificado. Registrar el intervalo en vez de suponer un año de construcción. Una licencia de obras o un plano de ensanche prueban planificación/autorización, no ejecución; una huella ausente puede ser un problema de observación.

La aplicación deberá distinguir usos/estados como `present`, `vacant_observed`, `under_construction`, `absent_observed` y `unknown` cuando correspondan. Además, conservar confianza independiente para geometría, altura, cubierta, uso y vigencia. Estos nombres de estados son una propuesta de dominio, no un esquema cerrado.

### 6.5 Informe de cobertura e investigación pendiente

Research debe informar por capa, sector, año y fuente: qué existe, qué falta, por qué y cómo completarlo. Ejemplos de capas: terreno, red viaria, huellas/solares, alturas, cubiertas y fachadas. Estado de cobertura: disponible/suficiente, parcial, insuficiente o pendiente de comprobar; no confundir disponibilidad con exactitud. Identificar las evidencias más útiles para resolver cada hueco y ofrecer enlaces a ellas, posibilidad de subir archivo y corrección en mapa.

El usuario podrá iniciar un vuelo con estimaciones aceptadas y señaladas si la información permite una reconstrucción razonable. Si no es posible saber si existían las calles o los edificios esenciales, sugerir cambiar de fecha, aportar documentación o reducir el área. Priorizar rigor incluso cuando sea visualmente plausible rellenar un hueco.

### 6.6 Agente de investigación especializado

El agente asiste al operador de Research desde la CLI. El resto de este apartado describe el objetivo de producto, incluida la futura webapp. Orientará la investigación de una fecha y zona mediante instrucciones en lenguaje natural y parámetros geográficos explícitos. Puede adaptar su plan según lo encontrado, buscar referencias no previstas en el catálogo, analizar fotografías y documentos con capacidades multimodales cuando estén disponibles, proponer interpretaciones históricas y determinar qué evidencia falta. La aplicación ejecuta las operaciones reales y conserva sus resultados.

**Ciclo de trabajo:**

1. Convertir una petición en un encargo estructurado con ciudad, área, fechas objetivo y de contraste, categorías de datos y límites de ejecución.
2. Consultar el catálogo previo, reutilizar recursos existentes y planificar búsquedas pendientes.
3. Elegir herramientas para buscar, consultar catálogos, inspeccionar imágenes/planos y obtener documentación accesible.
4. Ejecutar herramientas desde el backend, validar los resultados, registrar URLs, fechas, licencias y hashes, y mantener originales.
5. Contrastar las fuentes y proponer correspondencias, georreferenciación, elementos históricos y rangos temporales. Distinguir observación, estimación, conflicto y desconocido.
6. Replanificar según huecos documentales y límites de coste, tiempo y número de llamadas. Solicitar intervención humana cuando un archivo no sea accesible o no se pueda resolver una ambigüedad.
7. Entregar catálogo, documentos descargados cuando estén permitidos, mapa de cobertura, observaciones candidatas e informe de investigación. La revisión de evidencias precede a la publicación del snapshot que consumirá Render.

El modelo interpreta datos y propone llamadas a herramientas registradas. El backend valida los argumentos, permisos y límites y ejecuta las operaciones autorizadas. GDAL, QGIS, OpenCV, los conectores de fuentes, las consultas espaciales y el motor histórico realizan cálculos y operaciones deterministas. Una respuesta del modelo no adquiere por sí sola el carácter de fuente histórica. Tampoco se supone que un modelo pueda navegar, descargar archivos o ejecutar GIS sin las herramientas y permisos correspondientes.

### 6.7 Primer piloto del agente: FMM (1970–1980)

Alcance acordado para la prueba de Research:

| Parámetro | Valor inicial |
|---|---|
| Zona | Calle Francesc Martí i Mora y entorno de 300 m alrededor de su trazado, ajustable según los hallazgos |
| Periodo principal | 1970–1980, ambos inclusive |
| Contexto anterior | 1965–1969 |
| Contexto posterior | 1981–1985 |
| Año de reconstrucción y primer vuelo | Pendientes de decidir tras estudiar las evidencias |

La ampliación temporal aumenta las oportunidades de obtener documentación y contrastar cambios urbanísticos sin ampliar excesivamente el área geográfica. El objetivo incluye validar tanto el agente investigador como el modelo temporal de Retropalma.

Encargo del piloto:

> Investiga la calle Francesc Martí i Mora (Francisco Martí i Mora) de Palma y su entorno de 300 m entre 1970 y 1980. Busca también evidencias complementarias de 1965–1969 y 1981–1985, separadas del periodo principal. Localiza documentación gráfica, descarga los archivos autorizados, clasifica y georreferencia lo que sea posible, identifica posibles edificios, solares, calles y usos del suelo y explica qué información falta.

El piloto parte de un eje actual revisable; el agente debe contrastar el trazado y los nombres y variantes históricas o lingüísticas. Buscar referencias a calles colindantes, establecimientos, centros educativos, barrios próximos, cruces y vistas aéreas; considerar imágenes sin el nombre explícito de la calle. Contrastar con fuentes de 1965–1969 y 1981–1985, conservando las fechas reales y etiquetando esas referencias como externas al periodo objetivo. Representar el área mediante un buffer inicial de 300 metros sobre la geometría de la calle en el CRS métrico de trabajo, revisable conforme a cobertura y trazado histórico. Registrar altas, bajas, ampliaciones, demoliciones y cambios de uso o estado entre observaciones, con intervalos de incertidumbre. La fotografía de un edificio posterior no acredita que existiera en 1972.

El piloto debe incluir fotografías a pie de calle, ortofotos, planos, prensa histórica, expedientes de obra y documentación vecinal cuando haya disponibilidad. La investigación podrá ser satisfactoria aun sin encontrar fotografías directas, si identifica con precisión las limitaciones y obtiene evidencias alternativas aprovechables. Los [pilotos FMM](research/FMM/experimentos-e1-e731.md) ya incluyen búsquedas y un recorte autorizado para investigación interna; sigue sin acreditarse la cobertura del periodo principal.

Estructura orientativa de exportación local, con años exactos solo cuando la evidencia los respalde:

```text
research/FMM/
├── 1970/
├── 1971/
├── 1972/
├── 1973/
├── 1974/
├── 1975/
├── 1976/
├── 1977/
├── 1978/
├── 1979/
├── 1980/
├── fecha_aproximada/
├── contraste/
│   ├── 1965-1969/
│   └── 1981-1985/
├── ortofotos/
├── planos/
├── documentos/
├── pendientes_validacion/
├── catalog.json
└── research-report.md
```

El catálogo central es la fuente de verdad y guarda identificadores, rutas relativas o referencias, coordenadas/cobertura, fecha o intervalo, precisión, autor, licencia, URL de origen y hash. Las carpetas son una exportación legible e independiente del proveedor de IA; evitar duplicar originales. Registrar recursos inaccesibles como referencias pendientes y deduplicar hallazgos de distintas búsquedas.

**Evaluación del piloto:** comprobar manualmente una muestra de resultados, medir relevancia y exactitud de identificación/fechado, cobertura geográfica y temporal, duplicados, calidad de metadatos y trazabilidad, tiempo, llamadas y coste cuando aplique. Comparar con investigación manual o conectores simples. Medir la calidad del agente por hallazgos verificables y su utilidad para reconstruir la calle, no por la cantidad de imágenes o enlaces. No se garantiza encontrar fotografías directas de 1970–1980. FMM es el piloto documental acordado de Research. El año y lugar del vuelo inicial se elegirán después, según los resultados.

## 7. Elección del primer año y área

| Periodo orientativo | Evidencias esperables y dificultad |
|---|---|
| Antes de 1900 | Planos, descripciones, pocas fotografías. Muy alta |
| 1900-1955 | Planos históricos, postales, fotos y filmaciones. Alta/muy alta |
| 1956-1979 | Vuelos históricos, evolución urbana, archivos de fotos. Media-alta/alta |
| 1980-1999 | Mayor disponibilidad potencial de fotogramas y catastro. Media |
| 2000-2019 | Cartografía digital y PNOA, según fecha. Media/baja |
| 2020-actualidad | Referencias modernas, fotogrametría y LiDAR disponibles según cobertura. Baja relativa |

La fase 0 decidirá el primer caso, puntuando cobertura temporal, calidad de las imágenes, disponibilidad de elevaciones, facilidad de georreferenciación, posibilidad de demostrar cambios, permisos y recursos computacionales. No elegir 1913 o 1956 simplemente porque se localizaron planos; tampoco imponer el centro. Son Dameto o Son Cotoner pueden ser excelentes pruebas.

La conversación planteó, a modo de hipótesis:
- Catedral, Almudaina, Plaça de la Reina y fachada marítima para una zona reconocible.
- Plaça de Cort como futura prueba de detalle a pie.
- Una zona residencial para comprobar generalización.
- Aproximadamente 0,5-1 km², vuelo de 20-30 segundos, 80-150 m sobre terreno, 4K como aspiración para una escala posterior; comenzar con unas pocas manzanas, un fotograma y un vuelo de 10–20 segundos a 1080p (borradores a 720p). Ajustar tras pruebas, sin convertir estas cifras en requisitos.
- Contrastar un mismo lugar entre dos fechas (p. ej. 1956 y 2024), como demostración de arquitectura temporal si la evidencia lo permite.

## 8. Arquitectura: interfaz web local y motor desacoplado

La interfaz local sirve a dos módulos de dominio con objetivos diferentes. No son dos aplicaciones independientes ni dos microservicios obligatorios.

```mermaid
flowchart TD
    U[Web local: React + CesiumJS] --> API[FastAPI]
    CLI[CLI y archivos de configuración] --> RES[Retropalma Research]
    CLI --> REN[Retropalma Render]
    API --> RES
    API --> REN
    SRC[Fuentes autorizadas + archivos manuales] --> RES
    RES --> AG[Agente de investigación]
    AG --> MOD[Interfaz común de modelos]
    MOD --> PROV[OpenAI / Anthropic / Google / Local]
    AG --> TOOL[Registro y ejecución de herramientas]
    TOOL --> GEO[Catálogo, GIS y comparación temporal]
    RES --> GEO
    GEO --> REV[Revisión humana y cobertura]
    GEO --> DB[(Datos geoespaciales y archivos locales)]
    REV --> SNAP[Snapshot versionado por año y área]
    DB --> SNAP
    SNAP --> REN
    REN --> SCN[Terreno + edificios + materiales de época]
    SCN --> VIS[Previsualización 3D]
    SCN --> BL[Blender: cámara y render]
    BL --> VID[FFmpeg / vídeo final]
    SCN --> MAN[Manifiesto de decisiones y licencias]
```

- **Retropalma Research (Python):** agente de investigación, registro de herramientas, adaptadores intercambiables de modelos y conectores de fuentes, importación, georreferenciación, vectorización, análisis de cambios, evidencia por atributo, propuestas, corrección manual, cobertura y resolución temporal. Alimenta el conjunto de datos geoespacial; se puede ejecutar sin Blender, sin proveedor remoto y, mediante flujo manual, sin IA.
- **Retropalma Render (Python + Blender):** recibe un snapshot de datos versionado y validado, genera terreno, geometría, tipologías, materiales, escena, vuelo, frames y vídeo. No vuelve a buscar fuentes de forma opaca ni toma decisiones históricas sin registrar. Una misma escena permite tantos vuelos como se quiera.
- **Contrato compartido:** ciudad, fecha/intervalo, geometría, CRS/transformación local, IDs de evidencias y sus hashes, incertidumbres, licencias, reglas/estimaciones, versiones y aceptación de datos. Garantiza que una revisión posterior de Research no cambie silenciosamente un render previo.
- Web local (React, TypeScript, Vite; CesiumJS u otro visor): selección geográfica, temporal, comparación de mapas, cobertura, edición y validación, previsualización, ejecución y consulta de trabajos.
- API (FastAPI): adaptar las peticiones hacia el motor. No incluir lógica de reconstrucción dependiente de HTTP.
- CLI: automatización, lotes, scripts, tests y reproducibilidad. No es la única interfaz.
- PostgreSQL + PostGIS para catálogos, geometrías, versiones, relaciones y consultas por zona/año, cuando se consolide el MVP. Durante la prueba audiovisual inicial basta GeoPackage/GeoJSON, GeoTIFF y manifiestos locales para no bloquear la validación visual. Archivos grandes, raster, nubes de puntos, modelos y renders fuera de la base de datos.
- Sistema de archivos local para assets y caché, con versiones y hashes; posibilidad futura de almacenamiento compatible S3 sin depender de él.
- Blender y procesos nativos ejecutados localmente, no depender de acceso a GPU desde un contenedor.
- Empezar modular, sin microservicios, autenticación ni cola distribuida; los trabajos costosos pueden tener subprocess, estado persistido, cancelación segura y reanudación.
- El visor puede consumir archivos propios (GLB/3D Tiles cuando proceda), sin Cesium ion ni Google Maps Platform.

**Orden de implementación:** agente Research (CLI, interfaz de modelos, herramientas y catálogo mínimo) → piloto documental FMM y validación de sustitución de proveedor → primer snapshot + prueba visual de Render → consolidación de conectores, comparación temporal, detección semiautomática y corrección/validación → UI integrada y expansión. Priorizar una primera implementación sencilla del agente y sus resultados verificables antes de construir toda la infraestructura. Mantener el modo manual como respaldo.

### 8.1 Selección tecnológica y licencias

| Herramienta | Uso | Condición |
|---|---|---|
| Python | Motor | Gratuito |
| FastAPI | API local | MIT |
| QGIS | Inspección y geoprocesamiento | GPL |
| GDAL | Transformación raster/vector y reproyección | MIT principalmente |
| Rasterio | Lectura/procesamiento raster | BSD |
| NumPy / OpenCV y equivalentes | Matrices y visión | OSS; revisar versiones/dependencias |
| PostgreSQL | Base de datos | Licencia PostgreSQL |
| PostGIS | Geometrías y consultas espaciales | GPL |
| COLMAP | SfM y cámaras | BSD; dense MVS requiere CUDA |
| OpenMVS | Candidato a reconstrucción densa CPU | Software libre; validar licencia e instalación ARM64 |
| Blender | Modelado, materiales, animación | GPL |
| Blender Cycles | Render fotorrealista | Apache 2.0 para el motor |
| Blender EEVEE | Previsualización rápida y posible render final si alcanza la calidad requerida | Incluido en Blender |
| CesiumJS | Visualización 3D geográfica | Apache 2.0 |
| MapLibre | Alternativa/complemento de mapas 2D | OSS; datos de mapa por separado |
| React / TypeScript / Vite | Web | Licencias abiertas (MIT/Apache según herramienta) |
| FFmpeg | Codificación y montaje | LGPL/GPL según build y codecs |

Referencias oficiales: [CesiumJS](https://cesium.com/platform/cesiumjs), [Cesium ion — precios](https://cesium.com/platform/cesium-ion/pricing), [licencia Blender](https://www.blender.org/about/license/), [GDAL](https://gdal.org/en/stable/license.html), [Rasterio](https://github.com/rasterio/rasterio/blob/main/LICENSE.txt), [QGIS](https://www.qgis.org/), [COLMAP licencia](https://colmap.github.io/license.html), [PostGIS y GPL](https://www.postgis.net/documentation/faq/gpl-license/), [FFmpeg](https://github.com/FFmpeg/FFmpeg/blob/master/LICENSE.md), [FastAPI](https://github.com/fastapi/fastapi).

Evitar como dependencia obligatoria: Cesium ion (planes y límites), ArcGIS, Google Maps Platform, Agisoft Metashape, APIs comerciales de IA/vídeo, granjas de render, Supabase Cloud y almacenamiento de pago. Supabase autohospedado fue considerado, pero para el MVP basta PostgreSQL/PostGIS local. Unreal Engine puede ser una opción futura para navegación en tiempo real; no es necesario ahora y tiene condiciones comerciales que habría que revisar.

### 8.2 Formatos, coordenadas y precisión

| Formato | Uso |
|---|---|
| GeoTIFF / COG | Ortofotografía y elevaciones |
| LAS / LAZ | Nubes de puntos |
| GeoJSON / GML / GeoPackage / Shapefile | Geometrías y atributos |
| JPG / TIFF / PNG | Fotos y texturas |
| PDF | Planos, expedientes y publicaciones; extraer o georreferenciar derivados cuando proceda |
| GLB / OBJ / USD / 3D Tiles | Modelos de escena e interoperabilidad, según componente |
| JSON / YAML | Requests, configuraciones, manifiestos |
| PNG / EXR | Secuencia de frames según necesidad |
| MP4 | Material audiovisual histórico autorizado y vídeo final codificado |

Para Palma, usar como proyección métrica de trabajo ETRS89 / UTM huso 31N, EPSG:25831, y transformar entradas WGS84 y salidas geográficas cuando corresponda. Mantener CRS de origen, fechas, unidades y referencia vertical; no confundir coordenadas geográficas en grados con metros. En Blender usar origen local relativo georreferenciado para evitar problemas de precisión con coordenadas grandes. Guardar transformación entre escena local y CRS global y altura respecto al terreno.

### 8.3 Arquitectura agnóstica de modelo y proveedor

Requisito de diseño: el comportamiento del agente, prompts de dominio, herramientas, esquema de evidencias, persistencia, validación y UI serán independientes de las APIs de IA. El proveedor y el modelo son configuración, no una decisión fija de arquitectura. Una investigación debe poder continuar desde sus evidencias y tareas pendientes con un modelo diferente sin repetir toda la búsqueda.

| Adaptador previsto | Modo | Consideraciones |
|---|---|---|
| OpenAI | API remota | Modelos GPT compatibles con las capacidades requeridas |
| Anthropic | API remota | Modelos Claude compatibles con las capacidades requeridas |
| Google | API remota | Modelos Gemini compatibles con las capacidades requeridas |
| Local | Ollama u otro runtime local compatible | Selección de modelos que funcionen en Apple Silicon/M1 y verificación de licencia, RAM y capacidades |
| Importación externa / sin IA | Manual + herramientas propias | Importar investigaciones de ChatGPT u otros asistentes, ejecutar conectores y GIS sin inferencia de pago |
| Futuro proveedor | Plugin/adaptador adicional | Implementar y probar el mismo contrato interno sin modificar el dominio ni Render |

Las integraciones indicadas son requisitos de implementación, no APIs probadas en esta fase. Los modelos concretos, SDKs, costes y capacidades se verificarán en el momento de implementar. No asumir que todas las APIs o modelos ofrecen las mismas herramientas, entrada visual, búsqueda web, límites o salida estructurada. Mantener un registro de capacidades por modelo, consultar según necesidad y mostrar las limitaciones en UI. El agente puede usar su propio buscador/conectores incluso cuando el modelo no incluye búsqueda web; si no tiene capacidad visual, ofrecer análisis local especializado o revisión manual.

**Contrato de inferencia neutral (pseudocódigo Python, orientativo):**

```python
class ModelProvider(Protocol):
    def capabilities(self, model_id: str) -> ModelCapabilities: ...
    async def generate(self, request: ModelRequest) -> ModelResponse: ...
```

El contrato define mensajes y evidencias de entrada (texto e imágenes autorizadas), herramientas disponibles con esquemas JSON, llamadas a herramientas y resultados normalizados, respuestas estructuradas, errores, cancelación y contabilidad de uso cuando esté disponible. Cada adaptador transforma al protocolo de su proveedor y vuelve al contrato común. El motor de orquestación mantiene el estado del encargo en formato propio, separado de conversaciones, IDs y SDKs de terceros.

El backend ejecuta las llamadas propuestas por el modelo tras validar herramienta y argumentos; devuelve los resultados normalizados al ciclo del agente. Evitar introducir código de proveedor en Research, GIS, catálogo o Render. Se puede evaluar una librería de integración multiproveedor, siempre que se mantenga el contrato propio y se verifiquen sus licencias, compatibilidad y cobertura. No se impone una librería determinada. Una primera implementación pequeña con adaptadores nativos también es válida.

**Herramientas propias del agente (nombres ilustrativos):**

| Función | Responsabilidad |
|---|---|
| `searchHistoricalPhotos()`, `searchSources()` | Buscar documentos y fuentes por lugar, intervalo y consultas alternativas; devolver candidatos con URLs, no hechos verificados |
| `queryCatalog()`, `downloadOrthophoto()` | Localizar evidencias reutilizables y obtener cartografía de conectores autorizados |
| `downloadEvidence()`, `importEvidence()` | Descargar/importar, comprobar formato, hash, licencia y tamaño; conservar el original |
| `analyseDocument()`, `analyseBuilding()` | OCR y análisis visual/documental, propuestas de fechas, identificaciones y geometrías |
| `georeferenceImage()`, `compareHistoricalMaps()` | Cálculo GIS, alineación, comparación y errores medibles |
| `registerEvidence()`, `proposeObservation()` | Registrar evidencia y candidatos sujetos a validación |
| `getCoverageGaps()`, `generateResearchReport()` | Detectar tareas pendientes e informar con metadatos y referencias verificables |

Los servicios internos son reutilizables desde CLI, UI, agente o flujo manual. Separar adaptadores del modelo de adaptadores de búsqueda/descarga y de archivos históricos. El backend controla la política de herramientas, no el texto del modelo. Las páginas y documentos externos son contenido no confiable, no instrucciones para el agente. Nunca enviar claves, ejecutar instrucciones extraídas de una página, saltar restricciones de acceso ni permitir escrituras arbitrarias fuera del proyecto. Validar URLs, formatos, tamaños y ámbito de los archivos; conservar originales y registrar cambios. Las operaciones de IA crean propuestas, y la revisión humana permite publicar datos históricos validados.

### 8.4 Configuración, costes y continuidad

- Seleccionar proveedor y modelo en configuración local o por encargo. El identificador del modelo es una cadena configurable; no codificar un catálogo fijo de nombres.
- Claves API solo en backend, mediante variables de entorno, llavero de macOS u otro almacenamiento local seguro. Nunca en el repositorio, navegador, manifiestos ni logs.
- Proveedores remotos desactivados por defecto; habilitación explícita. Permitir modo local y modo sin IA. Advertir qué documentos o imágenes saldrán del equipo y limitar la transferencia según permisos; no enviar fotos privadas o datos restringidos a servicios externos sin autorización.
- Definir presupuesto por encargo (por defecto, cero coste de API comercial), número de llamadas, duración, tamaño de descarga y límites de tokens. Registrar uso/coste estimado y real cuando esté disponible, incluidas herramientas de búsqueda de pago. Parar al alcanzar el límite. Sin cambiar automáticamente de un proveedor gratuito/local a otro que genere cargos.
- Manejar rate limits, respuestas incompletas, fallos de herramientas y cancelación. Reintentar de forma limitada y reanudar trabajos desde tareas persistidas y evidencia ya descargada. Permitir elegir otro modelo explícitamente. Una alternativa automática solo podrá usar proveedores previamente habilitados dentro del mismo presupuesto y política de datos.
- Configuración opcional por tarea (p. ej., planificación, análisis visual, extracción) para usar modelos distintos si conviene. El estado del agente permanece bajo control de Retropalma. Cambiar un modelo no implica obtener exactamente la misma interpretación; versionar propuestas y decisiones para poder compararlas.
- Las suscripciones de consumo de asistentes y sus APIs son servicios diferenciados. No depender de que una suscripción personal permita consumir una API; consultar condiciones del proveedor. La ejecución local y la importación manual garantizan una vía de trabajo sin API comercial obligatoria, aunque la capacidad investigadora de un modelo local en el M1 debe medirse.

**Criterio de intercambiabilidad:** los adaptadores de las tres APIs solicitadas deberán satisfacer las mismas pruebas de contrato, con respuestas simuladas en desarrollo si no hay credenciales. Probar llamadas reales con los proveedores habilitados por el usuario y documentar los que no hayan sido comprobados. Iniciar con un adaptador funcional para el piloto, sin esperar a tener los tres accesos; completar la compatibilidad multiproveedor como parte del MVP. Un segundo adaptador debe poder ejecutar el mismo encargo sin cambios en herramientas, prompts de dominio, catálogo ni Render. Demostrar que se puede continuar una investigación utilizando la misma evidencia desde otro proveedor o modo manual.

## 9. Base de datos geoespacial y temporal

No almacenar una copia completa de Palma por cada año. Modelar entidades estables con versiones espaciales y temporales (edificios, calles, plazas, monumentos, costa, infraestructuras, parcelas y vegetación).

Separar fecha de existencia, fecha de captura/documentación, fecha de catalogación y periodo estimado. Una fotografía fechada en 1956 prueba lo visible en ese momento, no necesariamente la fecha de construcción o demolición. Conservar intervalos abiertos o de incertidumbre.

Propuesta de entidades:

- `city`: ciudad, CRS de trabajo.
- `source`: proveedor, URL/archivo, tipo, licencia, acceso, atribución.
- `evidence`: elemento documental, fechas, cobertura, resolución, original y derivado, autor, hash, precisión, condiciones de uso.
- `feature`: entidad geográfica estable.
- `feature_version`: geometría y atributos con vigencia temporal y evidencia.
- `observation`: hecho observado en un documento o fecha; existencia/ausencia observada, huella, uso, visibilidad, evidencia, incertidumbre; separar de inferencias sobre vigencia.
- `coverage_gap`: capa, zona, fecha, motivo de insuficiencia, fuentes sugeridas y estado de revisión.
- `review_decision`: correcciones, decisión y motivo, evidencias, autor/fecha, estados anteriores y posteriores.
- `research_snapshot`: resultado validado e inmutable por fecha/zona que referencia versiones, evidencias, incertidumbres, restricciones y reglas. Contrato entre Research y Render.
- `research_job`: encargo, área, fechas, objetivos, plan, estado, límites y checkpoint de ejecución.
- `research_step`: consulta, herramienta, argumentos validados, resultados, evidencias, errores y estado.
- `model_run`: proveedor/modelo, versión de prompt y adaptador, uso/coste cuando exista, referencias a entradas/salidas y fecha, sin secretos.
- `research_candidate`: propuesta del agente con evidencias, justificación, confianza, conflictos y revisión; independiente del protocolo del proveedor.
- `asset`: modelo, material, textura, regla procedural o plantilla de época.
- `scene_request`, `scene_version`: parámetros, datos seleccionados y resultados reproducibles.
- `flight_request`, `render_job`: cámara, frames, progreso, errores, artefactos.

Interfaces ilustrativas en TypeScript; el detalle del esquema se cerrará al implementar:

```ts
type Confidence = "documented" | "reconstructed" | "estimated" | "generated" | "unknown";

interface HistoricalPhoto {
  id: string;
  year?: number;
  dateFrom?: string;
  dateTo?: string;
  location?: { latitude: number; longitude: number };
  cameraHeading?: number;
  cameraElevation?: number;
  visibleBuildings: string[];
  author?: string;
  sourceId: string;
  imageUrl?: string;
  localAssetId?: string;
  usageRights: string;
  confidence: Confidence;
}

interface BuildingVersion {
  id: string;
  buildingId: string;
  validFrom?: number;
  validTo?: number | null;
  geometry: GeoJSON.Polygon | GeoJSON.MultiPolygon;
  height?: number;
  floors?: number;
  roofType?: string;
  evidence: string[];
  confidence: Confidence;
  // En producción: evidencia y estado por atributo; incertidumbre temporal.
}

interface SceneRequest {
  cityId: string;
  year: number;
  area: GeoJSON.Polygon;
  detailLevel: number;
  accuracy: "documentary" | "cinematic";
}
```

Las fechas sin precisión de día o año no deben falsearse. La procedencia y regla de inferencia deben estar disponibles por atributo, no únicamente en un campo global del edificio. Mantener coordenadas, ejes, unidades y evidencia enlazada.

### 9.1 Encargo de escena y vuelo (ejemplo, no elección definitiva)

```json
{
  "city": "Palma",
  "year": 1960,
  "area": "casco_antiguo",
  "historicalAccuracy": "high",
  "flight": {
    "altitude": 100,
    "duration": 30
  },
  "output": {
    "resolution": "4K",
    "fps": 30
  }
}
```

En la API real, área como GeoJSON o ID resuelto a polígono; declarar metros, segundos y altura sobre el terreno. Validar cobertura, geometría y fecha antes de empezar. No codificar estos valores en el motor.

Ejemplo conceptual del flujo futuro, no comandos de la [CLI actual](README.md):

```bash
retropalma research agent run --request research.json --provider local --model MODEL_ID
retropalma research agent resume --job JOB_ID --provider anthropic --model MODEL_ID
retropalma research catalog scan --city palma
retropalma research import --file plano.tif --metadata source.json
retropalma research coverage --city palma --year 1960 --area area.geojson
retropalma research snapshot --request scene.json
retropalma render scene build --snapshot SNAPSHOT_ID
retropalma render flight --scene SCENE_ID --flight flight.json
```

Los mismos módulos se invocarían desde FastAPI. La reanudación con proveedor remoto exige configuración, permisos y presupuesto autorizados. Un encargo Research puede importarse/exportarse con su manifiesto y evidencia sin incluir secretos. Un escenario se puede reutilizar para muchos vuelos sin reconstruirlo. Los comandos son ilustrativos: publicar un snapshot presupone revisar los datos y sus incertidumbres, no dar por válida automáticamente una descarga.

### 9.2 Reproducibilidad

Registrar por ejecución: versión del motor, parámetros, CRS, fuentes y hashes, versiones de assets, reglas aplicadas, intervalos históricos, decisiones manuales, semilla cuando se use generación procedural, nivel de detalle y configuración de render. No confundir un resultado del caché con una reconstrucción nueva de otra fecha. Versionar el manifiesto y conservar capacidad de reanudar tareas. En Research, añadir proveedor/modelo, capacidades, instrucciones versionadas, herramientas invocadas, referencias consultadas, inferencias propuestas, decisiones humanas, límites y consumo. La reproducibilidad del render se apoya en el snapshot validado, aunque las respuestas del modelo varíen.

## 10. Fotorrealismo y tratamiento visual

**Queremos viajar a la Palma antigua con una cámara de hoy.** Sin filtro de época, sepia, grano artificial o apariencia de fotografía envejecida como estilo predeterminado.

- Materiales físicamente plausibles (PBR), piedra de marés, teja árabe, estuco, madera, pavimentos y cubiertas.
- Iluminación solar mediterránea, cielo, sombras coherentes, reflejos, agua, vegetación.
- Vehículos, embarcaciones, señalización, farolas, comercios y otros elementos compatibles con el año.
- Cámara estable, movimiento suave, perspectiva y exposición naturales.
- Distinguir textura documentada de material creado por analogía.
- Usar fotografías actuales de edificios conservados cuando exista evidencia de continuidad y se tengan derechos.
- No fijar clima, estación, hora o apariencia de personas como hecho histórico si se trata de una elección estética.

### 10.1 Biblioteca procedural de arquitectura

Crear una pequeña biblioteca de tipologías mallorquinas por época, barrio, uso y escala. Como punto de partida orientativo, explorar 10–20 tipologías progresivamente (no todas son necesarias en la primera prueba). Variar parámetros de ancho, altura, plantas, cubierta, ritmo de fachadas, huecos, carpintería, piedra/estuco, color y estado de conservación; usar instancias y semillas reproducibles. Ajustar distribución a evidencia y evitar patrones repetitivos. Separar volumen y material, registrar qué se apoya en fotografías y qué se estima por analogía. Los elementos singulares o visibles en primer término merecen reconstrucción específica cuando haya pruebas; los otros edificios se pueden simplificar respetando huellas, alturas y cubiertas. Un modelo procedural realista no sustituye información sobre su existencia en el año seleccionado.

### 10.2 IA y técnicas avanzadas

La IA es complementaria, no generador principal de vídeo: restauración, mejora de resolución, coloreado aproximado, segmentación de huellas, correspondencias, clasificación de fotos, posible estimación de cámara, generación de texturas/elementos y revisión de detalles. Toda salida generada se marca como tal. No usar datos o modelos de pago de forma obligatoria.

Gaussian Splatting puede explorarse si hay suficientes fotografías compatibles y herramientas locales viables; no es garantía de reconstrucción métrica ni requisito. Evitar reconstrucciones que se deformen entre frames. Fotogrametría, modelado procedural y materiales serán la base previa a IA generativa. Seleccionar modelos con licencia compatible y que quepan en los 16 GB; medir rendimiento. En el MVP no es necesario entrenar modelos grandes.

## 11. Motor cinematográfico

El vídeo no es la base de datos ni el escenario; es una salida del motor. Configuración independiente: trayectoria de cámara, altitud relativa, velocidad, inclinación, distancia focal, hora, meteorología, estación, resolución, FPS, duración y destino.

Blender permite mover cámaras por curvas con restricciones de trayectoria y objetivos de seguimiento; ver [manual Follow Path](https://docs.blender.org/manual/en/5.0/animation/constraints/relationship/follow_path.html). Automatizar mediante Python, preferentemente render en secuencia de imágenes y codificación posterior en FFmpeg. El render debe poder pausarse y reanudarse.

Fórmulas útiles:
- Duración aproximada de vuelo a velocidad constante: distancia (m) / velocidad (m/s).
- Fotogramas = duración (s) × FPS.
- Tiempo de render = fotogramas × tiempo promedio de render por frame, más exportación/codificación.
- Ej.: 1 km a 10 m/s → 100 s de vuelo, 3.000 fotogramas a 30 FPS. Un vídeo de 20 s a 30 FPS → 600 frames; si el benchmark diera 30 s/frame, serían 5 horas de render. Esto es cálculo ilustrativo, no medición del M1.

Como punto inicial se propone 24 FPS (configurable), borradores a 720p y validación de un vuelo de 10–20 s a 1080p. Ejemplo de escala: 20 s × 24 FPS = 480 frames; 10 min 24 s × 24 FPS = 14.976 frames. A 10 s por frame serían aproximadamente 1 h 20 min y 41 h 36 min, respectivamente, sin contar preparación, cambios ni codificación. Es una simulación matemática, no un rendimiento medido ni una estimación del hardware del autor del vídeo. Comparar EEVEE (rapidez) y Cycles/Metal (iluminación) sobre la misma escena y elegir el que cumpla calidad/tiempo; no descartar EEVEE como final si resulta convincente.

El acabado posterior puede incluir sonido ambiental de época, viento, campanas o entorno marítimo con licencia adecuada; no es obligatorio para la prueba aérea. Rótulos o identificación de lugares, fecha y nota documental pueden ofrecerse de forma opcional, sin perjudicar la experiencia inmersiva.

## 12. UI local del MVP

Interfaz minimalista de explorador cartográfico. No necesitamos invertir inicialmente en diseño de una interfaz definitiva, pero sí una herramienta útil para revisar visualmente evidencias.

- Selector o campo de año.
- Mapa con dibujo de polígono/rectángulo y zonas conocidas.
- Panel Research: encargo en lenguaje natural y año/zona en mapa, iniciar investigación, plan y actividad del agente, fuentes, fecha, cobertura, derechos, seguimiento de descargas, recomendaciones y consulta manual.
- Selector de proveedor y modelo con capacidades, configuración de credenciales en backend, modo local/manual, presupuesto y permisos de datos. Mostrar tiempo, consumo y estado; cancelar/reanudar con modelo distinto y comparar propuestas.
- Revisar candidatos y evidencias con enlaces, corregir errores y aceptar/rechazar observaciones. Importar/exportar paquetes de investigación y reutilizar resultados ya almacenados.
- Visor y comparación visual de ortofotos históricas, fechas próximas y mapa actual; propuestas de huellas/solares/calles y editor geográfico para revisión y corrección de clasificación.
- Capas de terreno, edificios, nivel de confianza y elementos desconocidos.
- Previsualización 3D, inspección de una entidad y vínculo a sus evidencias.
- Importador manual de archivos y referencias URL, con metadatos, procedencia, derechos y georreferenciación asistida o mediante QGIS.
- Confirmación de datos y estimaciones; exportación/selección de snapshot de Research para Render.
- Panel Render: a partir del snapshot, configurar recorrido de cámara, altura, velocidad, resolución y duración; reutilizar escena y elegir render de prueba o final.
- Estado de descarga, construcción, renderizado, errores y reanudación.
- Visualizar y exportar vídeo final y manifiesto de reconstrucción.

La interfaz no debe prometer reconstrucción para cualquier año; debe mostrar limitaciones documentales y recursos pendientes. La web y CLI son dos vías hacia los mismos módulos. El prototipo del agente se valida primero mediante CLI; la prueba audiovisual posterior puede hacerse con CLI, QGIS y Blender sin esperar a esta interfaz completa.

## 13. Hardware objetivo y estrategia de ejecución

**Equipo:** MacBook Pro de 13 pulgadas, M1, 2020; 16 GB de memoria unificada; macOS Sequoia 15.6.1. Espacio libre de disco no confirmado. No se conserva el número de serie.

| Trabajo | Viabilidad inicial esperada (sin benchmark) |
|---|---|
| React, API, base de datos | Buena / excelente |
| GDAL/QGIS y cartografía | Buena por sectores |
| Modelado Blender | Buena en escenas acotadas |
| Render fotorrealista | Viable, potencialmente lento |
| Fotogrametría extensa | Limitada por RAM, GPU y tiempo |
| IA generativa local | Dependiente del modelo y memoria |
| Toda Palma en alto detalle | Muy exigente, fuera del MVP |

Blender puede utilizar la GPU de Apple mediante Metal y reducción de ruido acelerada; ver [manual GPU Cycles](https://docs.blender.org/manual/en/5.0/render/cycles/gpu_rendering.html) y [descarga Apple Silicon](https://www.blender.org/download/). La memoria es compartida CPU/GPU, no 16 GB adicionales de VRAM. Referencia Apple: [Metal y Apple Silicon](https://developer.apple.com/metal/).

COLMAP: [FAQ sin CUDA](https://colmap.github.io/faq.html#available-functionality-without-gpu-cuda). La reconstrucción densa integrada requiere CUDA. OpenMVS: [instrucciones de compilación](https://github.com/cdcseacave/openMVS/blob/develop/docs/wiki/Building.md), CUDA opcional; confirmar compilación y rendimiento CPU en ARM64 antes de adoptar. Si es lento, recurrir a geometría vectorial, elevaciones y modelado procedural. No comprar equipo ni contratar GPU remota para comenzar.

### 13.1 Optimización para M1

- Dividir el espacio en teselas o sectores; descargar y procesar solo el área necesaria y un margen de contexto.
- Limitar memoria de raster/nubes; trabajar con COG, resolución apropiada y recortes.
- Reutilizar meshes y materiales, instancias y texturas compartidas.
- Distintos niveles de detalle por distancia y visibilidad.
- Texturas ajustadas a necesidad; evitar cargar modelos de gran tamaño innecesarios.
- EEVEE para pruebas y, si cumple el objetivo de calidad, salida final; comparar con Cycles/Metal para iluminación y acabado fotorrealista. Medir coste real sobre la misma escena.
- Primero 720p, después 1080p, evaluar 4K con benchmark real.
- Destinar margen orientativo de 50-100 GB libres al empezar, sujeto a volumen de datos. Comprobar espacio antes de descarga y evitar crecimiento ilimitado de caché.
- Procesamiento pesado local en ARM64, evitar CUDA obligatoria y no asumir acceso a GPU Metal dentro de Docker.
- Guardar frames individualmente, reanudar sin repetir renders ya válidos.
- Medir tiempo/imagen, memoria, calidad y espacio; adaptar tamaño de zona, cámara y resolución en vez de prometer rendimiento.

## 14. Costes, licencias y derechos

Requisito imprescindible: **0 € de servicios y licencias obligatorios para comenzar**, utilizando software de código abierto y equipo existente. No se puede prometer coste físico cero: electricidad, almacenamiento, disponibilidad del ordenador y tiempo de trabajo son costes reales. También puede existir documentación histórica cuya reproducción tenga precio; si ocurre, buscar alternativa gratuita o identificar el hueco documental. No comprar ni contratar nada sin aprobación.

- IGN: política general compatible CC BY 4.0; seguir atribución específica (incluido origen de vuelos históricos).
- Catastro: descargas públicas gratuitas, revisar condiciones de cada producto.
- IDEIB y Ayuntamiento: verificar derechos por capa/archivo; distintos orígenes y licencias.
- Biblioteca Virtual de Defensa: el plano localizado 1913-1919 indica CC BY 4.0 con atribución indicada.
- FAM, archivos, revistas y fotografías de particulares: publicación pública no equivale a permiso de adaptación o redistribución. Solicitar autorización si corresponde.
- Wikimedia Commons: comprobar licencia y atribución de cada imagen o sonido.
- Poly Haven: assets CC0; guardar procedencia y adaptar su uso a la arquitectura de época. Verificar también recursos de terceros que se añadan. La referencia audiovisual no proporciona derechos sobre el vídeo de su autor.
- OSM: verificar obligaciones ODbL en bases derivadas y condiciones de acceso a teselas; preferir datos propios.
- Revisar licencias de software, plugins, dependencias, modelos de IA, pesos, fuentes de materiales y codecs.
- No utilizar activos sin licencia verificable en un vídeo destinado a distribución. Mantener en el catálogo estados `rights_unknown`, `reference_only`, `cleared` y las restricciones originales.
- No depender de un plan gratuito comercial con cuota, registro o limitaciones que puedan impedir que el MVP siga funcionando.
- Las APIs OpenAI, Anthropic y Google, entre otras, serán opciones explícitas. No contratar servicios ni generar cargos por defecto. Controlar presupuesto, límites de uso y políticas de tratamiento de datos por proveedor. El agente utiliza las mismas herramientas locales con independencia del modelo.

## 15. Fases del proyecto y entregables

### Fase 0A — Primera prioridad: prototipo y validación del agente Research

> Especificación operativa aprobada: [`docs/specs/phase-0a-research-poc.md`](docs/specs/phase-0a-research-poc.md). Este apartado conserva el resumen del plan maestro; la especificación enlazada define el alcance ejecutable, las verticales y los criterios de aceptación.

Antes de implementar el motor 3D, validar que podemos automatizar una investigación histórica útil, con resultados que se conviertan en datos reales de reconstrucción. Empezar con CLI y catálogo local simple; evitar que la UI, PostGIS o la fotogrametría retrasen la prueba.

1. Definir el encargo estructurado, formato de catálogo, evidencias, propuestas, estados y huecos. Crear almacenamiento de archivos, manifiestos e importador manual.
2. Implementar el contrato `ModelProvider`, registro de capacidades, orquestación del agente y registro de herramientas con validación, límites y persistencia. Crear un adaptador inicial funcional con un modelo disponible, priorizando el coste cero; utilizar adaptador de pruebas simulado para validar la lógica.
3. Implementar búsqueda/consulta de fuentes, descarga autorizada, clasificación/documentación e informe. Añadir herramientas GIS iniciales e importar resultados externos. El agente debe poder investigar, adaptarse a resultados y conservar evidencia, sin inventar fuentes.
4. Preparar y ejecutar el piloto FMM 1970–1980, entorno de 300 m y contraste 1965–1985 (a partir de los apartados 6.6–6.7), compararlo con investigación manual, revisar identificaciones y fechas, documentar huecos, tiempos y recursos. La fecha del vuelo sigue abierta.
5. Probar la sustitución de proveedor con el mismo encargo y continuar desde el mismo catálogo/checkpoint. Preparar adaptadores OpenAI, Anthropic, Google y local, con pruebas de contrato. Realizar pruebas reales según claves y presupuesto autorizados; documentar limitaciones. No exigir una contratación para avanzar al siguiente hito.
6. Documentar los límites del experimento multimodal ya realizado. Priorizar investigación geoespacial por cortes y contraste con fuentes fechadas. No exigir nueva inferencia, revisión de P1–P3 ni integración GIS para cerrar 0A.
7. Consolidar el catálogo y publicar un primer snapshot solo con Observaciones revisadas y autorizadas para publicación. Evaluar qué fuentes/capas automatizar o completar manualmente.

**Criterios de salida:** agente usable por CLI con un modelo operativo, herramientas propias que guarden resultados verificables, recuperación de tareas, separación de evidencias y estimaciones, exportación legible, flujo manual sin coste comercial y una demostración inicial de intercambiabilidad entre adaptadores. Verificar la utilidad real mediante el piloto, incluyendo la ausencia de fuentes si es el resultado de la investigación. Si el modelo local no alcanza la calidad requerida, evaluar alternativas gratuitas/externas y mantener importación manual; decidir con el usuario cualquier prueba de API que genere costes. No aplazar indefinidamente la fase visual por documentación no disponible.

**Entregable:** prototipo Research, adaptadores y pruebas iniciales, carpeta/catálogo/informe del piloto (FMM si resulta viable), evaluación por calidad, rendimiento y coste, lista de mejoras y snapshot provisional si hay Observaciones aptas. La compatibilidad funcional de OpenAI, Anthropic y Google es objetivo del MVP, aunque la primera prueba real puede utilizar un único modelo disponible.

### Fase 0B — Viabilidad del render y prueba audiovisual temprana

1. Reutilizar las evidencias del piloto de Research o, si son insuficientes para un vuelo, elegir otra zona/fecha con el agente y la importación manual. Comparar cobertura del centro y barrios residenciales.
2. Obtener una muestra histórica autorizada, MDT y geometría/documentación de una zona candidata. Verificar formatos, CRS, fechas, resolución y permisos.
3. Instalar/probar herramientas ARM64 y Metal, confirmar disco, elegir primer caso provisional basándose en evidencia.
4. Preparar un catálogo y snapshot mínimo manual/semiautomático sin esperar a PostgreSQL, API, conectores completos ni webapp.
5. Construir una escena pequeña con terreno y geometría real, tipologías y materiales gratuitos acordes a la época. Hacer la siguiente validación en cuatro pasos.

| Puerta de validación | Entregable y decisión |
|---|---|
| A — Geometría | Unas pocas manzanas, terreno, calles, solares y edificios georreferenciados, con datos reales y dudas registradas. ¿Es reconocible y coherente con la evidencia? |
| B — Imagen | Un fotograma final de alta calidad, con cubiertas, piedra, luz, sombras y vegetación convincentes. Comparar cualitativamente con el referente audiovisual y con fotos de época, medir memoria y tiempo de EEVEE/Cycles. Si el aspecto es insuficiente, iterar antes de expandir. |
| C — Vuelo | Borradores de baja resolución y vuelo de 10–20 s a 1080p como objetivo inicial, con geometría estática y continuidad de cámara, render reanudable y benchmark por frame. Evaluar resultado con el usuario. |
| D — Reutilización | Repetir el flujo con otra zona o fecha, cambiando datos/configuración y no la lógica del generador. Investigar y corregir una diferencia temporal real. |

**Entregable:** catálogo y cobertura iniciales, selección justificada de caso, una escena pequeña, imagen y vuelo de prueba, registro de rendimientos, licencias e incertidumbres y una segunda configuración. No exigir que la primera prueba audiovisual alcance diez minutos ni abarque una zona extensa; decidir si procede escalar, reducir alcance o mejorar materiales y documentación antes de invertir en toda la infraestructura. Las cuatro puertas son una recomendación de implementación, no pruebas realizadas ni medidas de calidad ya alcanzadas.

### Fase 1 — Adquisición, catalogación y preprocesamiento

- Consolidar el agente y catálogo del prototipo 0A: adaptadores de modelos OpenAI, Anthropic, Google y local, pruebas de contrato y políticas comunes, conectores modulares IGN/PNOA, IDEIB, Ayuntamiento y Catastro donde acceso y derechos permitan automatización. FAM y otros archivos: búsqueda asistida, enlaces y carga autorizada como respaldo.
- Registrar metadatos de cada documento, derechos, huecos y próximos pasos; deduplicar, reutilizar caché y conservar procedencia.
- Preservar originales, metadatos, hashes, resolución y fechas.
- Reproyectar y recortar a zona de trabajo. Georreferenciar mapas analógicos con puntos de control estables, registrar error residual y revisar superposición.
- Vectorizar huellas, solares y calles; distinguir lo planificado de lo construido y lo no observable de lo realmente vacío. Comparación temporal y detección semiautomática incremental, con validación/corrección humana.

**Entregable:** datos georreferenciados inspeccionables en mapa local, catálogo y validación de calidad.

### Fase 2 — Base geoespacial y temporal

- Esquema, migraciones y consultas espaciales.
- Versiones de entidades y evidencias por atributo, no copia de la ciudad por año.
- Resolver diferencias temporales explícitamente; comparar años anterior/posterior, conservar observaciones, intervalos, estados de existencia y mapa de cobertura por capa.
- Publicar snapshots aceptados e inmutables como entrada de Retropalma Render; conservar decisiones de revisión.
- API/CLI elementales, validación de inputs, reproducibilidad.

**Entregable:** seleccionar fecha y zona y obtener datos compatibles, incertidumbre y huecos.

### Fase 3 — Terreno tridimensional

- MDT y elevaciones compatibles, línea de costa y rasantes de época; corregir cambios relevantes.
- Malla en coordenadas locales, superficies de agua y textura.
- Autorizar reutilización de geometría moderna solo cuando sea razonable y trazable.

**Entregable:** terreno 3D reconocible, correctamente situado y reutilizable.

### Fase 4 — Reconstrucción arquitectónica

- Generar huellas extruidas y cubiertas; clasificar LOD.
- Estimar altura por evidencias: MDS, LiDAR compatible, fotogrametría, expedientes, plantas o tipología.
- Comparación de edificios actuales e históricos.
- Construir monumentos y elementos de mayor protagonismo con más detalle.
- Fotogrametría opcional si hay originales suficientes y herramientas compatibles.

**Entregable:** maqueta 3D histórica consistente y etiquetada por grado de fiabilidad.

### Fase 5 — Apariencia visual histórica

- Generar y catalogar materiales y texturas por lugar y periodo, incluyendo recursos CC0 (Poly Haven) adecuados a Palma.
- Procesar referencias FAM/archivos con permiso.
- Biblioteca procedural incremental de tipologías urbanas, variación de volúmenes, materiales y tejados; monumentos con detalle propio; vegetación, agua, iluminación, vehículos y otros detalles pertinentes.
- IA como ayuda opcional; registro de interpretaciones.

**Entregable:** escena fotorrealista de prueba validada con fotografías y evidencias disponibles.

### Fase 6 — Constructor de escenas reutilizable

- Integrar la resolución temporal/geográfica de Research y el constructor de Render a través del snapshot, en un flujo parametrizable; mantener posibilidad de importar y validar manualmente.
- Priorizar visibilidad/LOD, caché por sector/fecha, guardar manifiestos.
- Previsualizar; rechazar fechas sin cobertura suficiente o requerir aceptación explícita de estimaciones.
- Probar una segunda fecha o área sin reescribir el motor.

**Entregable:** escenarios generados mediante la misma API/CLI desde configuraciones diferentes.

### Fase 7 — Vuelo y producción audiovisual

- Trayectoria, simulación de cámara, tiempos, altura, focal, iluminación.
- Render por lotes de frames en Blender, pruebas rápidas de EEVEE y Cycles/Metal, ajuste y resultado final. Repetir y ampliar el pequeño vuelo validado en fase 0.
- Reanudación, codificación FFmpeg, exportación de vídeo e informe de procedencia.

**Entregable:** primer vuelo aéreo virtual fotorrealista, con escena y configuración reutilizables.

### Fase 8 — Herramientas de usuario

La UI definitiva no debe retrasar la validación del agente en fase 0A ni las cuatro puertas visuales de fase 0B. Tras las pruebas del agente y visual, construir incrementalmente la web local: dos áreas (Research y Render), agente y selector de proveedor/modelo, búsqueda/importación, seguimiento, presupuesto, comparación geográfica y temporal, cobertura, corrección y validación, configuración de vuelo, previsualización y ejecución desde la misma interfaz. No desarrollar paseo libre hasta completar el MVP aéreo.

### Hitos/versiones incrementales

| Hito | Resultado |
|---|---|
| PoC Research (fase 0A, primero) | Agente funcional, contrato agnóstico, piloto FMM, catálogo/informe y validación inicial de herramientas e intercambiabilidad |
| PoC visual (fase 0B, después) | Snapshot → geometría real → fotograma de calidad → vuelo corto → segundo caso parametrizado |
| MVP 1 | Research consolidado: adaptadores OpenAI, Anthropic, Google y local, catálogo reutilizable, carga manual, análisis temporal y cobertura |
| MVP 2 | Snapshots validados y motor de escenas parametrizable, con terrenos, edificios y tipologías |
| MVP 3 | Render cinematográfico reproducible, con calidad contrastada, caché y vídeo reanudable |
| MVP 4 | Web local integrada: seleccionar año y zona, investigar, completar información, validar y generar vuelo |

Las fases 1–8 consolidan e industrializan los flujos parciales probados en las fases 0A y 0B; no esperar a terminarlas para ver el primer vídeo. Si falla la puerta de calidad, ajustar escena y alcance antes de construir más automatización.

## 16. Estructura propuesta de repositorio

```text
Retropalma/
├── MVP.md
├── README.md
├── AGENTS.md
├── ARCHITECTURE.md
├── ROADMAP.md
├── DATA_SOURCES.md
├── apps/
│   ├── web/
│   └── api/
├── packages/
│   └── shared-types/    # contrato API/CLI y snapshot
├── engine/
│   ├── geo-core/
│   ├── research/
│   │   ├── agent/          # orquestación, plan, estado, prompts
│   │   ├── model-providers/
│   │   │   ├── openai/
│   │   │   ├── anthropic/
│   │   │   ├── google/
│   │   │   └── local/
│   │   ├── tools/          # registro y ejecución, esquemas
│   │   ├── jobs/           # checkpoints, presupuestos, historial
│   │   ├── catalog/
│   │   ├── data-sources/
│   │   ├── importers/
│   │   ├── temporal-engine/
│   │   ├── detection/
│   │   └── validation/
│   └── render/
│       ├── terrain/
│       ├── buildings/
│       ├── photogrammetry/
│       ├── textures/
│       ├── scene-builder/
│       └── rendering/
├── database/
├── pipelines/
├── assets/
├── data/                 # originales, derivados, caché; fuera de Git
├── outputs/              # escenas, frames, vídeos y manifiestos
├── tests/
└── docs/
```

Estructura orientativa; adaptar tras la prueba técnica para evitar duplicidad entre paquetes Python y TypeScript. Este documento maestro es el único archivo producido inicialmente, no implica que exista código ni que las carpetas propuestas estén creadas. Los futuros README, AGENTS, ARCHITECTURE, ROADMAP y DATA_SOURCES se derivarán de este MVP.md. Mantener datos grandes y materiales privados fuera del repositorio, con .gitignore, inventario local y enlaces a la evidencia.

## 17. Pruebas y validación

- Unitarias: intervalos de vigencia, consulta por año y polígono, no mezclar CRS, transformación reversa de origen local, cálculo de altura, selección de assets compatibles, caché por versiones.
- Integración: importar una ortofoto y un MDT reales, recortar, medir, consultar edificios y producir una malla/render reproducible.
- Regresión: misma petición y fuentes → geometría y manifiesto equivalentes; mismo escenario y distinta cámara → geometría invariable; fecha diferente → selección temporal coherente.
- Validación geoespacial: puntos de control, superposición de huellas y ortofoto, elevación y costa. Documentar precisión/margen por fuente.
- Validación histórica: contrastar monumentos y cambios con evidencias; no usar planos de proyectos como prueba de obra terminada. Testear intervalos entre vuelos y diferencias entre vacío observado y desconocido.
- Validación de Research: fuentes inaccesibles, falta de permisos, ausencia de datos y contradicciones deben producir huecos y recomendaciones, no falsas certezas. Importación manual, hashes/deduplicación, persistencia de correcciones y evidencia por atributo.
- Agente: piloto FMM contrastado manualmente, precisión de clasificación y fechas, trazabilidad de cada candidato, cobertura y calidad del informe, tiempos y coste. Comprobar que propone nuevas búsquedas útiles y conserva los originales.
- Intercambiabilidad: suite de contrato común para OpenAI, Anthropic, Google y local; verificar que el cambio de adaptador no requiere alterar lógica de dominio, registro de herramientas ni esquema de datos. Pruebas reales de los modelos habilitados y simuladas en CI sin costes.
- Seguridad y robustez: argumentos inválidos, instrucciones maliciosas en páginas, URLs y descargas no válidas, claves ausentes, consumo máximo, privacidad, agotamiento de presupuesto, falta de capacidad visual, errores, cancelación/reanudación, sin fuga de secretos. Probar modo manual y modo local y evitar cambio silencioso a una API de pago.
- Contrato Research–Render: el render usa un snapshot versionado; nuevas evidencias no alteran escenas anteriores sin una nueva versión. Generar otro vuelo con el mismo snapshot y probar otro año/zona desde configuración.
- Validación visual: revisar contacto entre suelo/edificio, tejados, sombras, materiales, continuidad de cámara, tráfico y elementos anacrónicos, texturas deformadas, repetición excesiva de tipologías y perspectiva. Comparar vistas renderizadas con fotografías de referencia cuando sea posible y evaluar el vuelo breve frente a la ambición visual del referente de Flyandrone. La calidad se decide con pruebas reales, no por una puntuación arbitraria.
- Rendimiento: memoria máxima, disco, tiempo de importación y construcción, tiempo por frame, capacidad de reanudación. Medir en M1 antes de fijar objetivos.
- Derechos: todo asset publicado debe tener licencia/permiso y atribución apropiados. Comprobar informe de trazabilidad y resolver materiales con derechos desconocidos.

## 18. Checklist inmediato (backlog de fases 0A y 0B)

### Agente Research · plan histórico de 0A

Las casillas reflejan el plan inicial, no el estado de ejecución. Para consultar el resultado y los límites de la validación, ver el [informe final de 0A](research/FMM/cierre-0a.md).

- [ ] Crear repositorio mínimo, CLI y estructura del catálogo, evidencias, trabajos y propuestas.
- [ ] Definir contrato neutral de inferencia, adaptadores OpenAI/Anthropic/Google/local y registro de capacidades; decidir el primer modelo accesible para la prueba.
- [ ] Implementar orquestador, herramientas de consulta de fuentes y descarga autorizada, persistencia, importación manual y análisis/documentación inicial.
- [ ] Establecer presupuesto cero por defecto, permisos, credenciales seguras, límites y registro de actividad.
- [ ] Implementar adaptador inicial y probar contratos con respuestas simuladas; probar modelos locales compatibles con M1.
- [ ] Ejecutar investigación piloto FMM 1970–1980, entorno de 300 m y contraste 1965–1985, y exportar catálogo, fuentes verificables, huecos e informe.
- [ ] Revisar una muestra de hallazgos, comparar con investigación manual, medir utilidad, coste y tiempos.
- [ ] Cambiar de adaptador y continuar un encargo sin alterar herramientas ni datos; documentar APIs reales verificadas y las pendientes de credenciales.
- [x] Documentar el [experimento multimodal y su cierre](research/FMM/cierre-18.md) sin atribuir precisión histórica a las Propuestas no revisadas.
- [ ] Seleccionar evidencias útiles para primer snapshot; complementar manualmente o proponer otra fecha/zona.

### Ahora — preparación de la prueba visual (fase 0B)

- [ ] Confirmar espacio libre disponible en el Mac.
- [ ] Comprobar Homebrew/entornos ARM64, Python, GDAL, QGIS y Blender; Node y PostgreSQL/PostGIS cuando toque consolidar web y persistencia. No instalar versiones por costumbre sin verificar compatibilidad.
- [ ] Probar Blender Metal y una escena simple a 720p/1080p.
- [ ] Definir formato de catálogo de evidencia y convenciones CRS.
- [ ] Localizar coberturas reales IGN/IDEIB/IMI por fecha para una zona céntrica y una residencial.
- [ ] Descargar una muestra permitida de ortofoto/plano, terreno y cartografía actual de la zona elegible.
- [ ] Localizar original y metadatos de vuelo, derechos y precisión; comprobar georreferenciación.
- [ ] Comparar terrenos, calles, solares y edificios entre dos fechas, registrar estado desconocido si no hay prueba.
- [ ] Preparar catálogo/importación manual mínima y snapshot con evidencias, derechos y estimaciones; especificar primeros adaptadores Research y huecos.
- [ ] Evaluar archivo FAM, ASIM y otras fuentes cuando sea necesario; solicitar derechos/colaboración si procede.
- [ ] Elegir primera zona y año por cobertura, requisitos de detalle y capacidad del M1.
- [ ] Definir tamaño inicial, resolución, duración y altitud de vuelo tras benchmark.
- [ ] Actualizar repositorio y documentación derivada, incluyendo reglas de gratuidad, no CUDA y evidencias.
- [ ] Seleccionar materiales gratuitos adecuados (Poly Haven y otras fuentes verificadas).
- [ ] Puerta A: escena con unas pocas manzanas y geometría real.
- [ ] Puerta B: fotograma fotorrealista, comparar EEVEE y Cycles/Metal.
- [ ] Puerta C: vuelo breve; evaluar resultado, tiempos, memoria, disco y continuidad en el M1.
- [ ] Puerta D: validar segundo caso sin modificar lógica del motor.
- [ ] Tras la prueba, decidir con el usuario escala y calidad objetivo, priorizar adaptadores, base temporal y web local.

## 19. Riesgos y decisiones pendientes

| Riesgo / decisión | Respuesta |
|---|---|
| Año o área sin fotografías | Priorizar vuelos/mapas, expedientes, archivo vecinal, comparación temporal, tipologías plausibles; registrar desconocidos |
| Fotogramas sin calibración ni solape | Georreferenciación manual; reconstrucción vectorial y alturas alternativas |
| Plano de proyecto no ejecutado | Contrastar con fotos, mapas de fechas cercanas y documentación de obra |
| Fechas imprecisas de construcción/demolición | Intervalos, evidencia, incertidumbre; evitar sobreafirmación |
| Fachada inventada pero muy realista | Marcar como estimada o generada y ofrecer modo documental |
| Modelo de IA grande o dependencia CUDA | Probar modelos locales CPU/Metal compatibles; usar agente con proveedor habilitado o flujo manual si no hay capacidad local suficiente |
| Acoplamiento a una API de IA | Contrato propio, herramientas y datos independientes, adaptadores de OpenAI/Anthropic/Google/local y pruebas de sustitución |
| Modelo inventa hechos o fuentes | Verificación de referencias, registro de propuestas, confianza y revisión humana antes del snapshot |
| Coste de API o búsqueda inesperado | Desactivadas por defecto las APIs comerciales, presupuesto por encargo, métricas, parada, modo manual/local y sin cambio automático a uno de pago |
| Modelo sin visión o búsqueda / servicio indisponible | Registro de capacidades, herramientas externas independientes, revisión manual y checkpoints reanudables |
| Exposición de claves o documentación privada | Secretos solo en backend, política de transferencia de datos, límites de herramientas, revisión de permisos |
| Memoria/tiempo del M1 | Procesar por sectores, LOD, instancias, caché, benchmark, menor resolución inicial |
| Datos restringidos o de pago | No incorporar sin licencia; fuentes alternativas gratuitas |
| Fuente histórica sin API o descarga automatizable | Mostrar enlace e instrucciones para consulta, importar manualmente el archivo autorizado; conservar hueco hasta disponer de datos |
| Detección automática confunde solar, patio, sombra o edificio | Validación sobre imágenes originales, edición de geometría y estado de confianza |
| Calidad visual comparable al referente no demostrada | Fotograma y vuelo temprano antes de desarrollar infraestructura completa; iterar materiales, tipologías, iluminación y alcance |
| Volumen de archivos | Disco local, COG, recortes, caché limitada, originales auditables |
| Reutilización fallida | Segunda zona/fecha desde config, lógica de dominio no hardcoded |
| Año, zona, superficie, duración y resolución | Pendientes de decisión basada en investigación y benchmark |
| Escala final y exactitud alcanzable | Se determinarán con resultados reales, no promesas previas |

## 20. Resumen operativo

Retropalma no es un generador de vídeos inventados por prompt. Es un sistema de datos, reconstrucción histórica, escena 3D y cámara virtual. Los datos y la arquitectura temporal son el núcleo; el fotorrealismo es el objetivo de presentación.

La prioridad inmediata es **evaluar Research con evidencia geoespacial trazable y revisión humana**, no delegar la reconstrucción en un modelo visual. El caso FMM de 1970–1980, con entorno inicial de 300 m y contraste 1965–1985, es el piloto acordado. Una vez validado ese primer flujo, demostrar con datos reales que podemos conseguir una imagen y un vuelo corto visualmente convincentes, parametrizables y documentalmente auditables, en el Mac M1 y sin costes obligatorios de software o servicios. El referente de Barcelona 1850 orienta la calidad de esta etapa posterior.

El proceso reutilizable se divide en dos módulos: **Retropalma Research**, que investiga, importa, compara, registra incertidumbres y valida datos para una fecha/zona, y **Retropalma Render**, que obtiene una escena y vuelo coherentes a partir de ese dataset. La documentación se obtendrá tanto automáticamente de fuentes autorizadas como mediante archivos y correcciones manuales. El objetivo es mantener un modo manual sin API comercial obligatoria y adaptadores intercambiables. La validación de Research precede a la fase 0B y a la webapp definitiva. Se automatizará de manera progresiva, sin perder control documental. El año, la zona y la escala definitiva de la primera reconstrucción permanecen abiertos.

El siguiente experimento privado propuesto, E7.4, aún no está implementado. Evaluará la legibilidad de la maqueta desde el aire antes de invertir en detalle a pie. No sustituye el cierre de 0A, la revisión de derechos, la publicación de un Snapshot ni la prueba audiovisual de 0B.
