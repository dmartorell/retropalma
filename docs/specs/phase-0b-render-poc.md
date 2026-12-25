# Fase 0B · Preparación de la prueba audiovisual

**Borrador para revisión, sin implementación.** La [auditoría de 0A](../../research/FMM/cierre-0a.md) valida Research con la corrección de #25, no el catálogo de FMM como entrada de Render. El responsable aprueba preparar 0B. Siguen abiertos la zona, la fecha y el primer vuelo.

## Primera decisión: ¿qué caso permite probar el flujo?

Comparar una zona céntrica y una residencial de Palma por corte temporal, sin elegir por atractivo visual antes de comprobar las fuentes. Para cada combinación registrar:

- Área, fecha efectiva o intervalo, procedencia y cobertura de la cartografía histórica u ortofoto autorizada. Contrastar con un segundo testigo independiente. Una ficha o una coincidencia por envolvente no prueba cobertura.
- Terreno (MDT), geometría, CRS, resolución y posibles desplazamientos. Distinguir ocupación, forma y altura. Catastro y OSM actuales aportan referencias, no continuidad histórica.
- Permisos por uso, atribución y restricciones para derivados, Snapshot y salida audiovisual. Separar datos revisados, estimaciones justificadas y Huecos. No convertir un desconocido en ausencia.
- Qué se podría mostrar desde el aire, qué sigue sin respaldo y qué comprobación resolvería cada bloqueo. El inventario CNIG de 1981–1986 es una pista, no evidencia de los años setenta.

**Entregable previo a implementar:** matriz comparativa con fuentes verificables, una recomendación provisional o un motivo para descartarlas y las decisiones que requieren aprobación. Si ninguna opción acredita cobertura y derechos, buscar otro corte o reducir el área. No forzar una selección.

## Criterios propuestos de aceptación

Antes de construir la escena, verificar espacio y compatibilidad ARM64/Metal en el M1, fijar un presupuesto de prueba y acordar el contenido mínimo del Snapshot. Render solo consumirá una versión publicada e inmutable, no el catálogo de trabajo ni las maquetas privadas. Si falta soporte para algún atributo, documentarlo antes de ampliar Research. Aplicar el [ADR 0004](../adr/0004-historically-grounded-audiovisual-recreation.md).

| Puerta del [MVP](../../MVP.md) | Evidencia para decidir si avanzar |
|---|---|
| A · Geometría | Unas pocas manzanas georreferenciadas con terreno, calles, solares y edificios. Contrastar con las fuentes y registrar desajustes e incertidumbres. |
| B · Imagen | Un fotograma evaluado con el responsable frente a referencias de época y al objetivo visual. Registrar luz, sombras, cubiertas, materiales, vegetación, memoria y tiempo de EEVEE/Cycles. Iterar si no convence. |
| C · Vuelo | Previsualización y prueba reanudable, con objetivo inicial de 10–20 s a 1080p sujeto al rendimiento medido. Comprobar continuidad de cámara, estabilidad de la geometría y tiempo por fotograma. |
| D · Reutilización | Cambiar zona o fecha mediante datos y configuración, sin modificar la lógica del generador. Investigar y corregir una diferencia temporal real. |

Registrar para cada puerta el artefacto, la configuración, los límites y la decisión de continuar, corregir o detener. La preparación no autoriza instalaciones, descargas, gastos, publicación ni desarrollo de Render. No requiere web, PostGIS, lectura multimodal ni repetir el piloto de #18.
