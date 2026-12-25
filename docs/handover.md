# Retropalma · Preparar la fase 0B

**Estado al relevo:** el responsable aprobó el [cierre de 0A](../research/FMM/cierre-0a.md) con #25 y la preparación de 0B. No se ha autorizado implementar Render ni elegir el primer vuelo. El catálogo de FMM no basta para la prueba audiovisual.

## Primeros pasos

1. Lee [AGENTS.md](../AGENTS.md). Desde la raíz ejecuta `git status -sb`, `git log -5 --oneline` y `gh issue list --state open`. Usa el checkout local de `main`: hay commits locales que podrían no estar en `origin/main`.
2. Consulta `gh issue view N --comments` y `gh issue view N` para la tarea elegida. GitHub es la fuente vigente de criterios y dependencias. La [auditoría inicial](../research/FMM/auditoria-0a.md) es histórica. El informe final de #24 verificó #22, #23 y #25: 92 pruebas correctas, 4 omitidas por pesos locales.
3. Responde en español. El usuario ha preferido GPT-6.3 Astra para los encargos delegados. Confirma antes de delegar en paralelo, hacer commits, cerrar issues o cambiar de fase. Trabajar en local, sin coste remoto ni envío de material privado.

## Próximo paso

Revisar con el responsable el [borrador de 0B](specs/phase-0b-render-poc.md). Acordar cómo comparar una zona céntrica y otra residencial por cobertura histórica, derechos y viabilidad. No presuponer fecha ni zona. Después, trasladar los criterios acordados a GitHub Issues antes de implementar.

## #18 · Experimento archivado

El [veredicto inicial](../research/FMM/veredicto-0a-18.md) corresponde al intento **sin inferencia**. La repetición real usó una imagen IDEIB para análisis interno: 8 inferencias, 3 Propuestas, 1 abstención, 4 respuestas inválidas. No extrapolar a P1–P3 las opiniones sobre experimentos posteriores. No hay permiso de publicación de estos resultados ni obligación de generar un Snapshot vacío.

Conservar `~/retropalma-fmm.j9DGs2RG/results/frozen/` intacto. No repetir inferencias ni solicitar revisión de P1–P3. Siguen pendientes y excluidas de publicación. El informe de #24 recoge que no se evaluó la precisión histórica ni se registró tiempo de revisión. La auditoría anterior refleja los criterios previos al cambio.

## Contexto de producto, solo cuando haga falta

- [ADR 0004](adr/0004-historically-grounded-audiovisual-recreation.md) y [MVP](../MVP.md): priorizar el sobrevuelo. Separar ocupación, forma y altura; las estimaciones audiovisuales no cambian la evidencia documental. La IA asiste, no determina la historia.
- [Experimentos y rutas locales](../research/FMM/experimentos-e1-e731.md#cómo-reanudar) y [viabilidad E7](../research/FMM/viabilidad-e7.md): la Carta Històrica aporta grupos o manzanas; Catastro y OSM aportan referencias actuales. El ajuste visual fue prometedor, no demuestra continuidad. Los prototipos privados no son funcionalidades integradas ni entregables de Render.
- Última maqueta: `open ~/retropalma-e731/index.html`. El operador reconoció el barrio y valoró bien la corrección de las torres SO. Su testimonio se limita a presencia en 1984. Los años 1972–1983 son hipótesis, no cortes observados. E7.4 (vuelo cinematográfico) queda propuesto, sin implementar ni elegir el primer vuelo. No sustituye las pruebas de 0B.
