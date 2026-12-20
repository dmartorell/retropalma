# Retropalma

Lenguaje compartido para investigar, representar y reconstruir estados históricos de una ciudad con trazabilidad documental.

## Language

**Research**:
Parte de Retropalma que transforma un **Encargo de investigación** en **Evidencias**, **Propuestas** revisables y un **Snapshot de investigación**.
_Avoid_: Buscador, recopilador de enlaces

**Render**:
Parte de Retropalma que construye escenas y productos audiovisuales exclusivamente a partir de un **Snapshot de investigación** publicado.
_Avoid_: Generador de vídeo, investigador

**Encargo de investigación**:
Petición acotada por un **Área de investigación**, un periodo y unos objetivos documentales que inicia una ejecución de **Research**.
_Avoid_: Prompt, búsqueda libre

**Área de investigación**:
Geometría revisable que delimita el espacio sobre el que trabaja un **Encargo de investigación**, incluyendo cuando proceda su margen de contexto.
_Avoid_: Zona histórica confirmada, escena

**Fuente**:
Origen documental o proveedor del que procede una **Evidencia**, junto con sus condiciones de acceso, atribución y uso.
_Avoid_: Archivo descargado, evidencia

**Candidato de fuente**:
Recurso potencial localizado durante una búsqueda que todavía no ha sido adquirido, inspeccionado ni registrado como **Evidencia**.
_Avoid_: Evidencia, hallazgo verificado

**Evidencia**:
Elemento documental adquirido o importado, enlazado a una o varias **Fuentes** y a un contenido identificado por hash, con fecha y cobertura conocidas o explícitamente inciertas.
_Avoid_: Resultado, enlace, hecho

**Evidencia de referencia**:
**Evidencia** cuyos metadatos pueden conservarse, pero cuyo contenido no puede reutilizarse, derivarse ni enviarse a servicios externos mientras sus derechos no estén resueltos.
_Avoid_: Evidencia autorizada, recurso libre

**Catálogo de investigación**:
Registro persistente de **Evidencias**, encargos, propuestas, revisiones y relaciones conservadas por **Research**.
_Avoid_: Carpeta de archivos, lista de enlaces, exportación

**Propuesta**:
Interpretación derivada de una o varias **Evidencias** que todavía requiere revisión antes de incorporarse a un **Snapshot de investigación**.
_Avoid_: Hecho verificado, conclusión automática

**Observación histórica**:
Afirmación acotada sobre lo visible o documentado por una **Evidencia** en su fecha o intervalo, sin convertirla automáticamente en una conclusión sobre toda la vigencia del elemento.
_Avoid_: Hecho histórico, versión del elemento

**Decisión de revisión**:
Resolución humana que acepta, rechaza o corrige una **Propuesta** sin eliminar su contenido original ni su justificación.
_Avoid_: Edición, validación automática

**Hueco de cobertura**:
Carencia documentada de evidencia suficiente para una capa, área o periodo concretos, junto con su causa y posibles vías de resolución.
_Avoid_: Dato ausente, elemento inexistente

**Snapshot de investigación**:
Conjunto versionado y revisado de datos históricos, decisiones, incertidumbres y referencias a **Evidencias**, preparado para ser consumido por Render.
_Avoid_: Exportación, resultado del agente, escena
